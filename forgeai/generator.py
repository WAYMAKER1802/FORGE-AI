from .schemas import Agent, AgentDraft, ToolChoice
from .llm import prompt
from .tools import registry_info, permitted, capability_quotes
from .retrieval import quote_contains, tokens

STOP=set('the a an and or of to in for is are be with on at by as from this that it'.split())

def generate(req,corpus,llm,docs_path):
    if req.halted:raise ValueError('Groundability guard halted build')
    available=[x for x in registry_info() if permitted(x['name'],req.brief,corpus)]
    draft=llm.generate('generator',prompt('generator',requirements=req.model_dump(exclude={'documents','coverage','warnings'}),tools=available,
                documents=[{'name':d.name,'sample':d.sample[:400]} for d in corpus.documents[:20]]),AgentDraft)
    accepted=[]; seen=set()
    for tool in draft.tools:
        # Tool must be independently authorized from the original brief + corpus.
        positive=capability_quotes(tool.name,req.brief,corpus)
        if tool.name in seen or not positive:
            req.warnings.append(f'Rejected unjustified or duplicate tool: {tool.name}')
            continue
        if (quote_contains(tool.requirement_quote,req.brief)
                and any(quote_contains(q,tool.requirement_quote) or (quote_contains(tool.requirement_quote,q) and len(tool.requirement_quote.split())>=2) for q in positive)):
            accepted.append(tool); seen.add(tool.name); continue
        qt=set(tokens(tool.requirement_quote))-STOP
        matched=next((q for q in positive if len(qt&(set(tokens(q))-STOP))>=1),None)
        if matched and quote_contains(tool.requirement_quote,req.brief):
            accepted.append(ToolChoice(name=tool.name,justification=tool.justification,requirement_quote=matched)); seen.add(tool.name)
            req.warnings.append(f'Canonicalized tool quote for {tool.name} to brief phrase: {matched}')
            continue
        if matched or (not quote_contains(tool.requirement_quote,req.brief) and len(set(tokens(tool.justification))&set(tokens(req.brief))-STOP)>=2):
            accepted.append(ToolChoice(name=tool.name,justification=tool.justification,requirement_quote=positive[0])); seen.add(tool.name)
            req.warnings.append(f'Canonicalized paraphrased tool quote for {tool.name} to brief phrase: {positive[0]}')
            continue
        req.warnings.append(f'Rejected unjustified or duplicate tool: {tool.name}')
    data=draft.model_dump(); data['tools']=[t.model_dump() for t in accepted]
    if len(corpus.segments)>1 and data['retrieval']['top_k']<3:
        data['retrieval']['top_k']=4
        req.warnings.append('Raised generator retrieval.top_k to 4 for multi-chunk corpus.')
    if data['retrieval']['min_score']>0.35:
        data['retrieval']['min_score']=0.22
        req.warnings.append('Lowered generator retrieval.min_score to 0.22 to prevent empty retrieval.')
    return Agent(**data,docs_path=docs_path,scope=req.scope,audience=req.audience,tone=req.tone,must_answer_topics=req.must_answer_topics,must_refuse_topics=req.must_refuse_topics)
