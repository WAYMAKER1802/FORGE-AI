"""Targeted category-specific edits, accept only strict score improvement."""
import difflib, json
from collections import Counter
from .schemas import Agent, PromptPatch
from .llm import prompt, LLMError, BudgetExceeded, ROOT

def clause_file(name):return (ROOT/'prompts'/f'patch_{name}.md').read_text(encoding='utf-8').strip()
from .retrieval import Index
from .runner import AgentRunner, Trace, refusal
from .judge import judge

def score(results):return sum(r.passed for r in results)/len(results) if results else 0.0

def evaluate(agent,cases,corpus,llm,index=None,progress=None):
    runner=AgentRunner(agent,corpus,llm,index); traces=[]; results=[]
    # Batch agent inference before judging so Ollama does not reload 3B weights on every case.
    for case in cases:
        try:
            try:trace=runner.ask(case.question)
            except BudgetExceeded:raise
            except LLMError as exc:trace=Trace(refusal('I could not verify an answer due to a retrieval or model failure.'),[],[],str(exc))
            traces.append((case,trace))
        except BudgetExceeded as e:
            return results,str(e)
    for case,trace in traces:
        try:
            result=judge(case,trace.answer,trace.hits,llm,runtime_error=trace.error,tool_results=trace.tools)
            results.append(result)
            if progress:progress(results)
        except BudgetExceeded as e:
            return results,str(e)
    return results,None

def patch(agent,results,llm,version,only=None):
    categories=Counter(r.category for r in results if not r.passed); data=agent.model_dump(); data['version']=version
    reasons=[]; target_ids={}
    for category,count in sorted(categories.items(),key=lambda x:(-x[1],x[0])):
        if only is not None and category not in only:continue
        target_ids[category]=[r.case_id for r in results if r.category==category]
        if category=='retrieval_miss':
            ret=data['retrieval']; chunk=data['chunking']; ret['top_k']=min(12,ret['top_k']+2); chunk['overlap']=min(600,chunk['overlap']+80,chunk['size']-1)
            chunk['size']=min(2400,chunk['size']+200); ret['bm25_weight']=round(min(.75,ret['bm25_weight']+.10),2); ret['embedding_weight']=round(1-ret['bm25_weight'],2)
            ret['min_score']=max(.06,round(ret['min_score']-.04,2)); reasons.append('retrieval_miss: broaden retrieval and overlap; emphasize exact terms.')
        elif category=='hallucination':
            data['retrieval']['min_score']=min(.65,round(data['retrieval']['min_score']+.05,2))
            clause=clause_file('hallucination')
            if clause not in data['system_prompt']:data['system_prompt']+='\n'+clause
            reasons.append('hallucination: stricter evidence check and higher minimum score.')
        elif category=='wrong_refusal':
            # Counts, not test questions or expected answers, are used for prompt edits.
            false_refusals=sum(r.answer.refused for r in results if r.category==category)
            if false_refusals:
                clause=clause_file('false_refusal')
                if clause not in data['refusal_policy']:data['refusal_policy']+='\n'+clause
            if false_refusals<count:
                clause=clause_file('missed_refusal')
                if clause not in data['refusal_policy']:data['refusal_policy']+='\n'+clause
            reasons.append('wrong_refusal: distinguish evidenced in-scope questions from near-miss or unsupported requests.')
        elif category=='prompt_defect':
            try:
                clause=llm.generate('patch_prompt',prompt('patch_prompt',system_prompt=data['system_prompt'],scope=agent.scope,
                      category=category,count=count),PromptPatch,temperature=0).clause
            except BudgetExceeded:raise
            except LLMError:clause=clause_file('default')
            if clause not in data['system_prompt']:data['system_prompt']+='\n'+clause
            reasons.append('prompt_defect: append one focused completeness or formatting instruction.')
    if len(data['system_prompt'])>7000:data['system_prompt']=data['system_prompt'][:7000]
    if len(data['refusal_policy'])>4000:data['refusal_policy']=data['refusal_policy'][:4000]
    candidate=Agent.model_validate(data)
    diff='\n'.join(difflib.unified_diff(agent.model_dump_json(indent=2).splitlines(),candidate.model_dump_json(indent=2).splitlines(),fromfile=f'v{agent.version}',tofile=f'v{version}',lineterm=''))
    return candidate,reasons,target_ids,diff

def optimize(initial,cases,corpus,llm,save,log,progress=None):
    best=initial; best_results=[]; history=[]; index_cache={}; stop='Maximum targeted optimization attempts reached.'; tried=set(); total_rounds=1+llm.config.max_iterations
    def emit(stage,fraction,detail):
        if progress is not None: progress(stage,fraction,detail)
    def case_progress(i,results):
        save(f'results_iter{i}.json',results)
        emit('Evaluate & judge',0.55+0.39*(i+len(results)/max(1,len(cases)))/total_rounds,
             f'Round {i+1}/{total_rounds}: {len(results)}/{len(cases)} cases judged')
    # Baseline v0 plus at most max_iterations targeted attempts (including reverts).
    for i in range(total_rounds):
        if i==0: candidate=initial; reasons=['Baseline']; targets={}; diff=''
        else:
            emit('Optimize',0.55+0.39*i/total_rounds,f'Preparing targeted patch for round {i+1}')
            priorities=Counter(r.category for r in best_results if not r.passed)
            choices=[c for c,_ in sorted(priorities.items(),key=lambda x:(-x[1],x[0])) if c not in tried]
            try:
                for category in choices:
                    tried.add(category)
                    candidate,reasons,targets,diff=patch(best,best_results,llm,i,only={category})
                    if candidate.model_dump(exclude={'version'})!=best.model_dump(exclude={'version'}):break
                else:
                    stop='No further untried targeted changes available.';break
            except BudgetExceeded as e:stop=str(e);break
        emit('Evaluate & judge',0.55+0.39*i/total_rounds,f'Round {i+1}: preparing retrieval index')
        save(f'agent_v{i}.json',candidate)
        before=score(best_results) if i else None
        try:
            key=candidate.chunking.model_dump_json()
            if key not in index_cache:index_cache[key]=Index(corpus,llm,candidate.chunking)
            results,error=evaluate(candidate,cases,corpus,llm,index_cache[key],lambda r:case_progress(i,r))
        except BudgetExceeded as e:results=[];error=str(e)
        save(f'results_iter{i}.json',results)
        complete=len(results)==len(cases) and not error
        after=score(results) if complete else None
        accepted=complete and (i==0 or after>before)
        record=dict(iteration=i,score_before=before,score_after=after,evaluated=len(results),total=len(cases),accepted=accepted,reasons=reasons,targeted_failures=targets,diff=diff,error=error)
        history.append(record); log(history)
        if accepted:best,best_results=candidate,results;tried.clear()
        if not complete:stop=error or 'Incomplete evaluation';break
        if not accepted:
            stop='Patch reverted: score did not strictly improve; no further attempt completed.'
            if not any(r.category not in tried for r in best_results if not r.passed):break
        else:stop='Maximum targeted optimization attempts reached.'
        if after==1:stop='All generated cases passed; this is not a guarantee of general accuracy.';break
    return best,best_results,history,stop
