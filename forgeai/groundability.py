from .schemas import Coverage, CoverageVerdict, RetrievalParams
from .llm import prompt, LLMError, BudgetExceeded

def guard(req, index, llm):
    coverage=[]; allowed=[]; refused=list(req.must_refuse_topics)
    params=RetrievalParams(top_k=7,min_score=0)
    for topic in req.must_answer_topics:
        hits=index.search(topic,params,ignore_threshold=True)
        score=max((h.score for h in hits),default=0.)
        try:
            v=llm.generate('coverage',prompt('coverage',topic=topic,evidence=[h.payload() for h in hits]),CoverageVerdict,temperature=0)
            known={h.chunk.id for h in hits if h.score>=.08}
            if v.status!='unsupported' and (not v.evidence_ids or not set(v.evidence_ids)<=known):
                v=CoverageVerdict(status='unsupported',evidence_ids=[],reason='Coverage claim has no valid retrieved evidence identifiers.')
            if v.status=='supported' and score<.12:
                v=CoverageVerdict(status='partial',evidence_ids=v.evidence_ids,reason='Weak retrieval despite model coverage claim: '+v.reason)
        except BudgetExceeded: raise
        except LLMError as exc: v=CoverageVerdict(status='unsupported',evidence_ids=[],reason=f'Coverage could not be verified: {exc}')
        coverage.append(Coverage(topic=topic,retrieval_score=score,**v.model_dump()))
        if v.status=='unsupported':
            refused.append(topic); req.warnings.append(f'Unsupported must-answer topic moved to refusal list: {topic}')
        else:
            allowed.append(topic)
            if v.status=='partial': req.warnings.append(f'Partial coverage: {topic}; answer only documented portions and state gaps.')
    req.coverage=coverage; req.must_answer_topics=allowed; req.must_refuse_topics=list(dict.fromkeys(refused))
    unsupported=sum(c.status=='unsupported' for c in coverage)
    req.halted=not allowed or unsupported>len(coverage)/2
    if req.halted: req.warnings.append('Mostly ungroundable brief; no agent will be shipped.')
    return req
