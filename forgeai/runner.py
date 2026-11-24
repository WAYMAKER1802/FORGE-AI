"""Load any ForgeAI definition and run it without access to its evaluation set."""
import argparse, json, sys
from pathlib import Path
from dataclasses import dataclass
from .schemas import Agent, Answer, ToolPlan
from .retrieval import Corpus, Index, Hit
from .tools import registry_info, execute
from .llm import LLM, load_config, prompt, LLMError, BudgetExceeded

@dataclass
class Trace:
    answer: Answer
    hits: list[Hit]
    tools: list[dict]
    error: str | None = None

def refusal(message='I cannot answer from the available documented evidence.'):
    return Answer(answer=message,sources=[],confidence=0,refused=True)

class AgentRunner:
    def __init__(self,agent,corpus,llm,index=None):
        self.agent=agent; self.corpus=corpus; self.llm=llm
        self.index=index if index is not None else Index(corpus,llm,agent.chunking)
    def ask(self,question):
        question=question.strip()
        if not question:return Trace(refusal('Please clarify your question.'),[],[])
        if len(question)>4000:return Trace(refusal('Please clarify with a shorter question.'),[],[])
        hits=self.index.search(question,self.agent.retrieval)
        # Keep evidence below a conservative context budget; only judge citations actually sent.
        limit=max(1000,min(14000,(self.llm.config.num_ctx-self.llm.config.num_predict)*3-len(self.agent.system_prompt)-len(question)-4500))
        selected=[]; used=0
        for h in hits:
            if used+len(h.chunk.text)>limit and selected:break
            selected.append(h);used+=len(h.chunk.text)
        hits=selected; evidence=[h.payload() for h in hits]; tool_results=[]
        allowed={t.name for t in self.agent.tools}
        if not hits and not allowed:return Trace(refusal(),hits,[])
        if allowed:
            try:
                plan=self.llm.generate('tool_plan',prompt('tool_plan',question=question,scope=self.agent.scope,refusal_policy=self.agent.refusal_policy,
                    tools=[r for r in registry_info() if r['name'] in allowed],documents=[d.name for d in self.corpus.documents],evidence=evidence),ToolPlan,temperature=0)
                for call in plan.calls:
                    try:
                        timeout=min(8,self.llm.remaining()); value=execute(call.name,call.arguments,self.corpus,allowed,timeout)
                        tool_results.append(dict(name=call.name,result=value))
                        if call.name=='csv_lookup':
                            # A lookup is a retrieval operation: expose exact matched row chunks as citeable evidence.
                            rows={f'row {row["row"]}' for row in value['matches']}
                            existing={h.chunk.id for h in hits}
                            for chunk in self.index.chunks:
                                if chunk.document==value['document'] and chunk.location in rows and chunk.id not in existing:
                                    if used+len(chunk.text)>limit:break
                                    hits.append(Hit(chunk,1.0));used+=len(chunk.text);existing.add(chunk.id)
                            evidence=[h.payload() for h in hits]
                    except BudgetExceeded:raise
                    except Exception as e:tool_results.append(dict(name=call.name,error=str(e)[:300]))
            except BudgetExceeded:raise
            except LLMError as e:tool_results.append(dict(error=str(e)))
        if not hits and not any('result' in t for t in tool_results):return Trace(refusal(),hits,tool_results)
        payload=dict(question=question,agent_prompt=self.agent.system_prompt,scope=self.agent.scope,audience=self.agent.audience,tone=self.agent.tone,
                     must_answer_topics=self.agent.must_answer_topics,must_refuse_topics=self.agent.must_refuse_topics,
                     refusal_policy=self.agent.refusal_policy,evidence=evidence,tool_results=tool_results)
        try:
            answer=self.llm.generate('agent_answer',prompt('answer',**payload),Answer,temperature=0)
            valid={(h.chunk.document,h.chunk.location,h.chunk.id) for h in hits}
            if any((s.document,s.location,s.chunk_id) not in valid for s in answer.sources) or (not answer.refused and not answer.sources and not any('result' in t for t in tool_results)):
                # Retry once at the semantic boundary; wrapper separately handles invalid JSON.
                answer=self.llm.generate('agent_citation_repair',prompt('answer',**payload,citation_error='Previous answer had absent or invalid citations. Cite only exact supplied document, location and chunk_id tuples or refuse.'),Answer,temperature=0)
            if any((s.document,s.location,s.chunk_id) not in valid for s in answer.sources) or (not answer.refused and not answer.sources and not any('result' in t for t in tool_results)):
                return Trace(refusal('I could not verify citations in the available evidence.'),hits,tool_results,'Invalid or missing citations after repair')
            if answer.refused:answer.sources=[];answer.confidence=min(answer.confidence,.5)
            return Trace(answer,hits,tool_results)
        except BudgetExceeded:raise
        except LLMError as e:return Trace(refusal('I could not verify an answer because the model response failed validation.'),hits,tool_results,str(e))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--agent',required=True);p.add_argument('--docs');p.add_argument('--config');p.add_argument('--question');args=p.parse_args(argv)
    try:
        path=Path(args.agent).resolve(); agent=Agent.model_validate_json(path.read_text(encoding='utf-8')); cfg=load_config(args.config)
        docs=Path(args.docs).resolve() if args.docs else (path.parent/agent.docs_path).resolve()
        llm=LLM(cfg); runner=AgentRunner(agent,Corpus(docs,cfg.max_document_chars),llm)
        if args.question is not None:print(runner.ask(args.question).answer.model_dump_json(indent=2));return 0
        print('ForgeAI agent ready. Enter a question or /quit.')
        while True:
            try:q=input('You: ')
            except EOFError:break
            if q.strip().lower() in {'/quit','/exit'}:break
            print(runner.ask(q).answer.model_dump_json(indent=2))
        return 0
    except (ValueError,OSError,LLMError) as e:print(f'Runner stopped: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
