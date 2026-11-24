from .schemas import Agent, AgentDraft, ToolChoice
from .llm import prompt
from .tools import registry_info, permitted
from .retrieval import normalize

def generate(req,corpus,llm,docs_path):
    if req.halted:raise ValueError('Groundability guard halted build')
    available=[x for x in registry_info() if permitted(x['name'],req.brief,corpus)]
    draft=llm.generate('generator',prompt('generator',requirements=req.model_dump(exclude={'documents'}),tools=available,
                documents=[{'name':d.name,'sample':d.sample[:400]} for d in corpus.documents[:20]]),AgentDraft)
    accepted=[]; seen=set(); requirement_text=normalize(req.brief)
    for tool in draft.tools:
        # Quote must come from the actual brief, name must independently match a need.
        if tool.name not in seen and permitted(tool.name,req.brief,corpus) and normalize(tool.requirement_quote) in requirement_text and normalize(tool.requirement_quote):
            # Require the quote itself to evidence this specific tool, not just any arbitrary phrase.
            if permitted(tool.name,tool.requirement_quote,corpus):accepted.append(tool); seen.add(tool.name); continue
        req.warnings.append(f'Rejected unjustified or duplicate tool: {tool.name}')
    # Do not let a model omit obvious explicitly required capabilities: attach only with a literal triggering phrase.
    import re
    from .tools import PATTERNS
    for item in available:
        n=item['name']
        if n not in seen:
            quote=next((m.group(0) for m in re.finditer(PATTERNS[n],req.brief,re.I) if len(m.group(0))>=3),None)
            if quote:
                accepted.append(ToolChoice(name=n,justification=f'Explicit brief capability: {quote}. {item["description"]}',requirement_quote=quote)); seen.add(n)
                req.warnings.append(f'Added independently supported tool omitted by generator: {n}')
    data=draft.model_dump(); data['tools']=[t.model_dump() for t in accepted]
    return Agent(**data,docs_path=docs_path,scope=req.scope,audience=req.audience,tone=req.tone,must_answer_topics=req.must_answer_topics,must_refuse_topics=req.must_refuse_topics)
