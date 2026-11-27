"""Frozen document-derived evals. Literal validation precedes semantic review."""
import random
from collections import Counter
from typing import Literal
import numpy as np
from pydantic import Field
from .schemas import EvalBatch, EvalCase, RetrievalParams, CoverageVerdict, Schema
from .llm import prompt, LLMError, BudgetExceeded, ROOT
from .groundability import _diverse_hits
from .retrieval import normalize, quote_contains, quote_tokens, tokens

class _AnswerAudit(Schema):
    reason: str = Field(max_length=400)
    valid: bool

class _RefusalAudit(Schema):
    reason: str = Field(max_length=400)
    verdict: Literal['unanswerable', 'answered']

TYPES=('answerable','out_of_scope','ambiguous','multi_doc','near_miss')
STOP=set('the a an and or of to in for is are be with on at by as from this that it may must should can will not'.split())

def validate_case(draft, corpus):
    sources=set(draft.expected_sources); actual=set(corpus.texts)
    if len(sources)!=len(draft.expected_sources) or not sources<=actual:return 'invalid sources'
    if draft.should_refuse:
        if draft.case_type not in {'out_of_scope','near_miss','ambiguous'} or sources or draft.key_facts:return 'refusal must have no answer facts or sources'
    else:
        if draft.case_type in {'out_of_scope','near_miss'} or not sources or not draft.key_facts:return 'answer needs sources and facts'
        if draft.case_type=='multi_doc' and len(sources)<2:return 'multi_doc needs two documents'
        if {f.document for f in draft.key_facts}!=sources:return 'every cited document needs a fact'
        for fact in draft.key_facts:
            if len(' '.join(quote_tokens(fact.text)))<3 or not quote_contains(fact.text,corpus.texts[fact.document]):return 'nonliteral fact'
            if quote_contains(fact.text,draft.question):return 'question leaks full fact'
    return None

def related_pairs(index,seed=42):
    """Bounded nearest cross-document pairs, lexical/entity overlap + cosine.

    Sample anchors for large corpora; pair each with nearest other documents.
    Never construct an unbounded N x N matrix. Low-overlap pairs are kept as
    candidates, not automatically accepted: semantic review must establish need.
    """
    chunks=index.chunks; n=len(chunks)
    if len({c.document for c in chunks})<2:return []
    rng=random.Random(seed); anchors=list(range(n));rng.shuffle(anchors)
    anchors=anchors[:min(n,128)]
    words=[set(tokens(c.text))-STOP for c in chunks]; docs=np.array([c.document for c in chunks]); pairs={}
    for i in anchors:
        sims=index.matrix @ index.matrix[i]
        eligible=np.flatnonzero(docs!=docs[i]); shortlist=eligible[np.argsort(-sims[eligible],kind='stable')[:min(12,len(eligible))]]
        for j in shortlist:
            j=int(j); a,b=words[i],words[j]; lexical=len(a&b)/max(1,len(a|b))
            quality=.65*max(0,float(sims[j]))+.35*lexical
            pairs[tuple(sorted((i,j)))]=quality
    return [(chunks[i],chunks[j]) for (i,j),_ in sorted(pairs.items(),key=lambda x:(-x[1],x[0]))]

def _evidence(chunk):return dict(document=chunk.document,location=chunk.location,text=chunk.text,chunk_id=chunk.id)
def _gen_evidence(chunk):return dict(document=chunk.document,location=chunk.location,text=chunk.text)

def _refusal_audit_prompt(draft,refusals,hits):
    template=(ROOT/'prompts'/'eval_validate_refusal.md').read_text(encoding='utf-8').strip()
    passages='\n\n'.join(f'[C{i} | {h.chunk.document}]\n{h.chunk.text}' for i,h in enumerate(hits,1))
    return f'Question: {draft.question}\nCase type: {draft.case_type}\nRefusal topics: {", ".join(refusals) or "none"}\n\nPassages:\n{passages}\n\n{template}'

def _answer_audit_prompt(draft,req,evidence):
    template=(ROOT/'prompts'/'eval_validate.md').read_text(encoding='utf-8').strip()
    passages='\n\n'.join(f'[C{i} | {h["document"]}]\n{h["text"]}' for i,h in enumerate(evidence,1))
    facts='\n'.join(f'- ({f.document}) {f.text}' for f in draft.key_facts) or 'none'
    return (f'Question: {draft.question}\nCase type: {draft.case_type}\nScope: {req.scope}\n'
            f'Allowed topics: {", ".join(req.must_answer_topics) or "none"}\n'
            f'Expected sources: {", ".join(draft.expected_sources) or "none"}\n'
            f'Key facts:\n{facts}\n\nPassages:\n{passages}\n\n{template}')

def validation_evidence(draft,index):
    # Include actual chunks containing gold quotes, not only search hits. This
    # prevents retrieval misses from incorrectly invalidating good QA cases.
    hits=index.search(draft.question,RetrievalParams(top_k=4,min_score=0),ignore_threshold=True)
    evidence={}
    for fact in draft.key_facts:
        for c in index.chunks:
            if c.document==fact.document and quote_contains(fact.text,c.text):
                evidence[c.id]=_evidence(c);break
    for h in hits:evidence.setdefault(h.chunk.id,h.payload())
    return list(evidence.values())

def generate_eval(req,corpus,index,llm,diagnostics=None,progress=None):
    diagnostics=diagnostics if diagnostics is not None else []
    rng=random.Random(llm.config.seed); chunks=list(index.chunks); rng.shuffle(chunks)
    n=llm.config.eval_count; multi=3 if len(corpus.documents)>1 else 0
    targets={'out_of_scope':4,'near_miss':3,'ambiguous':3,'multi_doc':multi,'answerable':n-10-multi}
    if not multi:diagnostics.append('Single-document corpus: cross-document cases are impossible; quota reassigned to answerable.')
    # At least 20 cases and representation of each feasible type is mandatory.
    # Prefer configured quotas; if a type repeatedly fails, permit a documented
    # shortfall only once all minimum type quotas and 20 total cases are met.
    minimum={'out_of_scope':2,'near_miss':2,'ambiguous':2,'multi_doc':2 if multi else 0,'answerable':8}
    cases=[]; seen=set(); counts=Counter(); used_facts=Counter(); attempts=Counter(); feedback={}; pairs=related_pairs(index,llm.config.seed) if multi else []
    def enough():return len(cases)>=20 and all(counts[t]>=minimum[t] for t in TYPES)
    for attempt in range(llm.config.max_eval_batches):
        unmet=[t for t in TYPES if counts[t]<targets[t]]
        if not unmet:break
        # Give each deficient type a turn; prioritize minimum quotas first.
        priority=[t for t in unmet if counts[t]<minimum[t]] or unmet
        t=min(priority,key=lambda k:(attempts[k],TYPES.index(k)));offset=attempts[t];attempts[t]+=1
        need=min(1 if feedback.get(t) and offset>=3 else 2,targets[t]-counts[t]); start=(attempt*3+offset)%len(chunks)
        if t=='answerable':
            # Rotate single focused chunks so answerable questions stay scoped to one chunk's facts.
            sample=[chunks[offset%len(chunks)]]
        elif t=='multi_doc':
            a,b=pairs[offset%len(pairs)];sample=[a,b]
        else:
            sample=[chunks[(start+i)%len(chunks)] for i in range(min(3,len(chunks)))]
        if t in {'out_of_scope','near_miss','ambiguous'}:
            evidence=[]; doc_names=[d.name for d in corpus.documents] if t in {'near_miss','ambiguous'} else []
            if t=='out_of_scope': answer_topics=[]; gen_scope=f'OUTSIDE THE SCOPE OF: {req.scope}'
            elif t=='near_miss' and req.must_refuse_topics: answer_topics=[]; gen_scope=req.scope
            elif t=='ambiguous' and req.must_answer_topics:
                answer_topics=[req.must_answer_topics[offset%len(req.must_answer_topics)]]; gen_scope=req.scope
            else: answer_topics=req.must_answer_topics; gen_scope=req.scope
            prev_qs=[c.question for c in cases if c.should_refuse]
        else:
            evidence=[_gen_evidence(c) for c in sample]; doc_names=list(dict.fromkeys(c.document for c in sample))
            answer_topics=req.must_answer_topics; gen_scope=req.scope
            prev_qs=[c.question for c in cases if not c.should_refuse]
        try:
            temp=min(0.85,max(llm.config.temperature,0.5)+0.05*max(0,offset-3))
            batch=llm.generate('evalgen',prompt('evalgen',scope=gen_scope,must_answer_topics=answer_topics,must_refuse_topics=req.must_refuse_topics,
              requested_type=t,count=need,documents=doc_names,evidence=evidence,previous_questions=prev_qs, exhausted_facts=[{'document':doc,'text':fact} for (doc,fact),count in used_facts.items() if count>=1], rejection_feedback=feedback.get(t,[])),EvalBatch,
              temperature=temp,seed=llm.config.seed+attempt)
        except BudgetExceeded:
            if enough():diagnostics.append('Eval generation stopped at budget with minimum valid coverage.');break
            raise
        except LLMError as e:diagnostics.append(str(e));continue
        errors=Counter()
        for d in batch.cases:
            if counts[t]>=targets[t]:break
            norm=normalize(d.question); error=validate_case(d,corpus)
            if d.case_type!=t:error='unexpected case type'
            if norm in seen:error='duplicate question'
            if not error and any(used_facts[(f.document,normalize(f.text))]>=3 for f in d.key_facts):error='repeated key fact'
            if not error and any(f.text.count('|')>1 for f in d.key_facts):error='key_fact copies whole multi-column row instead of atomic fact'
            # A generated fact must be in the supplied sample, not merely a lucky
            # guess in the corpus. The latter alone is insufficient provenance.
            if not error and evidence and any(not any(c.document==f.document and quote_contains(f.text,c.text) for c in sample) for f in d.key_facts):error='fact not present in supplied generation chunks'
            if not error:
                hits=index.search(d.question,RetrievalParams(top_k=4,min_score=0),ignore_threshold=True)
                if d.should_refuse and hits and hits[0].score>=0.72:
                    error='refusal question closely matches documented evidence'
            if not error:
                try:
                    if d.should_refuse:
                        v=llm.generate('eval_validate',_refusal_audit_prompt(d,req.must_refuse_topics,_diverse_hits(index,d.question)),
                            _RefusalAudit,model=llm.config.model,temperature=0,num_predict=200,json_mode=True)
                        if v.verdict=='answered':error='semantic validation: '+v.reason
                    else:
                        v=llm.generate('eval_validate',_answer_audit_prompt(d,req,validation_evidence(d,index)),
                            _AnswerAudit,model=llm.config.model,temperature=0,num_predict=200,json_mode=True)
                        if not v.valid:error='semantic validation: '+v.reason
                except BudgetExceeded:raise
                except LLMError as e:error='semantic validation unavailable: '+str(e)
            if error:
                errors[error.split(':')[0]]+=1;diagnostics.append(f'Batch {attempt+1}: dropped {t}: {error}');continue
            cases.append(EvalCase(**d.model_dump(),id=f'E{len(cases)+1:03}')); seen.add(norm); counts[t]+=1
            used_facts.update((f.document,normalize(f.text)) for f in d.key_facts)
            if progress:progress(cases)
        feedback[t]=[f'{reason} ({count})' for reason,count in errors.most_common(4)]
    rng.shuffle(cases)
    complete=all(counts[t]>=targets[t] for t in TYPES)
    if not complete and enough():diagnostics.append('Configured target not fully met; accepted minimum of 20 valid cases and minimum case-type quotas. No validation was bypassed.')
    diagnostics.append(f'Validated case counts: {dict(counts)}; target {targets}; minimum {minimum}')
    return cases,complete or enough()
