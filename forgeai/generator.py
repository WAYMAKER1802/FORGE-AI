from .schemas import Agent, AgentDraft
from .llm import prompt
from .tools import registry_info, permitted, capability_quotes
from .retrieval import quote_contains

def generate(req,corpus,llm,docs_path):
    if req.halted:raise ValueError('Groundability guard halted build')
    available=[x for x in registry_info() if permitted(x['name'],req.brief,corpus)]
    draft=llm.generate('generator',prompt('generator',requirements=req.model_dump(exclude={'documents'}),tools=available,
                documents=[{'name':d.name,'sample':d.sample[:400]} for d in corpus.documents[:20]]),AgentDraft)
    accepted=[]; seen=set()
    for tool in draft.tools:
        # Literal quote must both occur in the original brief and overlap a
        # positive independently authorized capability phrase. A model may omit
        # a tool; eligibility is not an instruction to auto-attach it.
        positive=capability_quotes(tool.name,req.brief,corpus)
        if (tool.name not in seen and quote_contains(tool.requirement_quote,req.brief)
                and any(quote_contains(q,tool.requirement_quote) or (quote_contains(tool.requirement_quote,q) and len(tool.requirement_quote.split())>=2) for q in positive)):
            accepted.append(tool); seen.add(tool.name); continue
        req.warnings.append(f'Rejected unjustified or duplicate tool: {tool.name}')
    data=draft.model_dump(); data['tools']=[t.model_dump() for t in accepted]
    return Agent(**data,docs_path=docs_path,scope=req.scope,audience=req.audience,tone=req.tone,must_answer_topics=req.must_answer_topics,must_refuse_topics=req.must_refuse_topics)
