"""Generate a frozen evaluation set, with literal source validation and type quotas."""
import random
from collections import Counter
from .schemas import EvalBatch, EvalCase, Chunking, RetrievalParams, CoverageVerdict
from .llm import prompt, LLMError, BudgetExceeded
from .retrieval import normalize

TYPES=('answerable','out_of_scope','ambiguous','multi_doc','near_miss')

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
            phrase=normalize(fact.text)
            if len(phrase)<3 or f' {phrase} ' not in f' {normalize(corpus.texts[fact.document])} ':return 'nonliteral fact'
            if phrase in normalize(draft.question):return 'question leaks full fact'
    return None

def generate_eval(req,corpus,index,llm,diagnostics=None,progress=None):
    diagnostics=diagnostics if diagnostics is not None else []
    rng=random.Random(llm.config.seed); chunks=list(index.chunks); rng.shuffle(chunks)
    n=llm.config.eval_count; multi=3 if len(corpus.documents)>1 else 0
    targets={'out_of_scope':4,'near_miss':3,'ambiguous':3,'multi_doc':multi,'answerable':n-10-multi}
    if not multi:diagnostics.append('Single-document corpus: cross-document cases are impossible; quota reassigned to answerable.')
    cases=[]; seen=set(); counts=Counter(); used_facts=Counter()
    for attempt in range(llm.config.max_eval_batches):
        unmet=[t for t in TYPES if counts[t]<targets[t]]
        if not unmet:break
        # Interleave case types to avoid spending the whole budget on answerable questions.
        t=unmet[attempt%len(unmet)]; need=min(5,targets[t]-counts[t]); offset=attempt%len(chunks)
        sample=[chunks[(offset+i)%len(chunks)] for i in range(min(5,len(chunks)))]
        if t=='multi_doc' and len({c.document for c in sample})<2:
            sample[-1]=next(c for c in chunks if c.document!=sample[0].document)
        evidence=[dict(document=c.document,location=c.location,text=c.text) for c in sample]
        try:
            batch=llm.generate('evalgen',prompt('evalgen',scope=req.scope,must_answer_topics=req.must_answer_topics,must_refuse_topics=req.must_refuse_topics,
              requested_type=t,count=need,evidence=evidence,previous_questions=[c.question for c in cases], exhausted_facts=[{'document':doc,'text':fact} for (doc,fact),count in used_facts.items() if count>=3]),EvalBatch)
        except BudgetExceeded:raise
        except LLMError as e:diagnostics.append(str(e));continue
        for d in batch.cases:
            if counts[t]>=targets[t]:break
            norm=normalize(d.question); error=validate_case(d,corpus)
            if d.case_type!=t:error='unexpected case type'
            if norm in seen:error='duplicate question'
            if not error and any(used_facts[(f.document,normalize(f.text))]>=3 for f in d.key_facts):error='repeated key fact'
            if not error:
                # Independent semantic check: answerable must be in scope and refusal must truly be outside scope or insufficiently specified.
                hits=index.search(d.question,RetrievalParams(top_k=5,min_score=0),ignore_threshold=True)
                try:
                    v=llm.generate('eval_validate',prompt('eval_validate',scope=req.scope,topics=req.must_answer_topics,refusals=req.must_refuse_topics,
                        case=d.model_dump(),evidence=[h.payload() for h in hits]),CoverageVerdict,model=llm.config.judge_model or llm.config.model,temperature=0)
                    if v.status!='supported':error='semantic validation: '+v.reason
                except BudgetExceeded:raise
                except LLMError as e:error='semantic validation unavailable: '+str(e)
            if error:diagnostics.append(f'Batch {attempt+1}: dropped {t}: {error}');continue
            cases.append(EvalCase(**d.model_dump(),id=f'E{len(cases)+1:03}')); seen.add(norm); counts[t]+=1
            used_facts.update((f.document,normalize(f.text)) for f in d.key_facts)
            if progress:progress(cases)
    # Randomized order is stable given the seed. Never send cases to generator or runtime prompt except the question being evaluated.
    rng.shuffle(cases)
    diagnostics.append(f'Validated case counts: {dict(counts)}; target {targets}')
    return cases, all(counts[t]>=targets[t] for t in TYPES)
