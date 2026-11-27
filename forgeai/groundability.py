from .schemas import Coverage, CoverageVerdict, RetrievalParams
from .llm import LLMError, BudgetExceeded, ROOT

def _diverse_hits(index, topic):
    pool=index.search(topic,RetrievalParams(top_k=max(8,min(12,len(index.chunks))),min_score=0),ignore_threshold=True)
    selected=[]; seen_docs=set(); seen_ids=set()
    # Reserve slots for distinct documents first so multi-row CSVs cannot crowd out policy PDFs.
    for h in pool:
        if h.chunk.document not in seen_docs:
            selected.append(h); seen_docs.add(h.chunk.document); seen_ids.add(h.chunk.id)
        if len(selected)>=5: break
    for h in pool:
        if len(selected)>=8: break
        if h.chunk.id not in seen_ids:
            selected.append(h); seen_ids.add(h.chunk.id)
    selected.sort(key=lambda h:(-h.score,h.chunk.id))
    return selected[:4]

def _coverage_prompt(topic, hits):
    template=(ROOT/'prompts'/'coverage.md').read_text(encoding='utf-8').strip()
    passages='\n\n'.join(f'[C{i} | {h.chunk.document}]\n{h.chunk.text}' for i,h in enumerate(hits,1))
    return f'Topic: {topic}\n\nPassages:\n{passages}\n\n{template}'

def guard(req, index, llm):
    coverage=[]; allowed=[]; refused=list(req.must_refuse_topics)
    for topic in req.must_answer_topics:
        hits=_diverse_hits(index,topic)
        score=max((h.score for h in hits),default=0.)
        alias_map={f'C{i}':h.chunk.id for i,h in enumerate(hits,1)}
        for h in hits: alias_map[h.chunk.id]=h.chunk.id
        try:
            v=llm.generate('coverage',_coverage_prompt(topic,hits),CoverageVerdict,temperature=0,num_predict=220,json_mode=True)
            mapped=[alias_map.get(eid,eid) for eid in v.evidence_ids]
            v=CoverageVerdict(status=v.status,evidence_ids=list(dict.fromkeys(mapped)),reason=v.reason)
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
