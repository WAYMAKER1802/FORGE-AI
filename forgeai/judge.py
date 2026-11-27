"""Conservative agreement scoring with deterministic facts, citations and numbers."""
import re, random, json
from difflib import SequenceMatcher
from decimal import Decimal
from .schemas import JudgeVerdict, CaseResult, FailureVerdict, Schema
from pydantic import Field
from .retrieval import normalize, tokens, quote_contains
from .llm import prompt, LLMError, BudgetExceeded

class _LLMJudgeRaw(Schema):
    reason: str = Field(max_length=600)
    grounded: bool
    correct: bool

NUM=re.compile(r'(?<!\d)[+-]?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*%)?(?!\d)')
REFUSAL=re.compile(r"\b(cannot answer|can't answer|unable to answer|outside (?:the |my )?scope|not (?:covered|provided|documented|available) in|insufficient (?:information|evidence)|could not verify|need clarification|please clarify|do not have enough)\b",re.I)
def numbers(s):
    out=set()
    for m in NUM.finditer(s.replace('−','-')):
        raw=m.group().replace(',','').strip(); percent=raw.endswith('%')
        value=Decimal(raw.rstrip('%').strip())
        out.add(format(value.normalize(),'f')+('%' if percent else ''))
    return out

def fact_match(fact,answer):
    if not numbers(fact)<=numbers(answer):return False
    a=normalize(answer); f=normalize(fact)
    if quote_contains(fact,answer):return True
    ft=tokens(f); at=tokens(a)
    if not ft:return False
    # Local alignment, not similarity to a long answer; numeric facts must match exactly.
    if len(ft)<=3:return all(x in at for x in ft)
    size=len(ft); return any(SequenceMatcher(None,ft,at[i:i+size+2],autojunk=False).ratio()>=.79 for i in range(len(at)))

def deterministic(case,answer,hits,tool_results=None):
    mapping={h.chunk.id:(h.chunk.document,h.chunk.location) for h in hits}
    valid=all(mapping.get(s.chunk_id)==(s.document,s.location) for s in answer.sources)
    cited={s.document for s in answer.sources}
    refused=answer.refused and bool(REFUSAL.search(answer.answer) or not answer.sources)
    if case.should_refuse:
        good=refused and valid and not answer.sources
        return JudgeVerdict(grounded=good,correct=good,correctly_refused=good,reason='Refusal flag/phrase and citation consistency.' )
    facts=all(fact_match(f.text,answer.answer) for f in case.key_facts)
    # Reject unsupported numbers, allowing numerals appearing in the question or cited evidence.
    source_text=' '.join(h.chunk.text for h in hits if h.chunk.id in {s.chunk_id for s in answer.sources})
    # Only successful result payloads count, never tool arguments or error messages.
    tool_text=' '.join(json.dumps(t['result'],ensure_ascii=False,default=str) for t in (tool_results or []) if 'result' in t)
    numeric_ok=numbers(answer.answer)<=numbers(source_text+' '+case.question+' '+tool_text)
    cite_ok=valid and set(case.expected_sources)<=cited and bool(answer.sources)
    grounded=cite_ok and numeric_ok
    return JudgeVerdict(grounded=grounded,correct=facts and numeric_ok and not answer.refused,correctly_refused=not answer.refused,
        reason=f'key facts={facts}; expected/valid citations={cite_ok}; numeric support={numeric_ok}; refused={answer.refused}')

def classify(case,answer,hits,det,llm_verdict,llm,runtime_error=None):
    if runtime_error:return 'prompt_defect','Runtime/schema failure: '+runtime_error
    if case.should_refuse and not answer.refused:return 'wrong_refusal','Expected refusal, but agent answered.'
    if not case.should_refuse and not set(case.expected_sources)<={h.chunk.document for h in hits}:return 'retrieval_miss','Expected source document not retrieved.'
    if not case.should_refuse and any(not any(h.chunk.document==f.document and quote_contains(f.text,h.chunk.text) for h in hits) for f in case.key_facts):return 'retrieval_miss','Expected literal evidence was absent from retrieved chunks.'
    if not case.should_refuse and answer.refused:return 'wrong_refusal','Agent refused an answerable question despite retrieved evidence.'
    if not det.grounded or (llm_verdict is not None and not llm_verdict.grounded):return 'hallucination','Invalid citation, unsupported number or unsupported claim identified.'
    if not det.correct:return 'prompt_defect','Retrieved evidence was available but key facts were not delivered.'
    if llm_verdict is None:return 'prompt_defect','Judge unavailable; case remains unverified.'
    try:
        v=llm.generate('classify',prompt('classify',case=case.model_dump(),answer=answer.model_dump(),deterministic=det.model_dump(),judge=llm_verdict.model_dump()),FailureVerdict,model=llm.config.judge_model or llm.config.model,temperature=0)
        return v.category,v.reason
    except BudgetExceeded:raise
    except LLMError:return 'prompt_defect','Semantic disagreement not resolved; conservative default.'

def judge(case,answer,hits,llm,runtime_error=None,tool_results=None):
    tool_results=list(tool_results or [])
    det=deterministic(case,answer,hits,tool_results); verdict=None
    # Single-response rubric avoids position bias; stable shuffle of evidence mitigates order effects.
    evidence=[h.payload() for h in hits]; random.Random(llm.config.seed+sum(map(ord,case.id))).shuffle(evidence)
    try:
        raw=llm.generate('judge',prompt('judge',question=case.question,should_refuse=case.should_refuse,key_facts=[f.model_dump() for f in case.key_facts],
                expected_sources=case.expected_sources,answer=answer.model_dump(),evidence=evidence,tool_results=[t for t in tool_results if 'result' in t]),_LLMJudgeRaw,model=llm.config.judge_model or llm.config.model,temperature=0,num_predict=250,json_mode=True)
        matched_refusal=(answer.refused==case.should_refuse) and (raw.correct if case.should_refuse else True)
        verdict=JudgeVerdict(grounded=raw.grounded,correct=raw.correct,correctly_refused=getattr(raw,'correctly_refused',matched_refusal),reason=raw.reason)
    except BudgetExceeded:raise
    except LLMError:pass
    fields=('grounded','correct','correctly_refused'); disagreement=None if verdict is None else any(getattr(det,k)!=getattr(verdict,k) for k in fields)
    metrics={k:bool(getattr(det,k) and verdict is not None and getattr(verdict,k)) for k in fields}
    passed=all(metrics.values()) and runtime_error is None; category=None; reason='All checks passed.'
    if not passed:category,reason=classify(case,answer,hits,det,verdict,llm,runtime_error)
    return CaseResult(case_id=case.id,case_type=case.case_type,answer=answer,retrieved_ids=[h.chunk.id for h in hits],retrieved_documents=list(dict.fromkeys(h.chunk.document for h in hits)),deterministic=det,llm=verdict,disagreement=disagreement,passed=passed,category=category,reason=reason,runtime_error=runtime_error,tool_results=tool_results,**metrics)
