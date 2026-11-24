"""Unattended factory command and frozen-eval regression command."""
import argparse, json, re, shutil, sys, traceback
from datetime import datetime, timezone
from pathlib import Path
from pydantic import BaseModel
from .llm import LLM, LLMError, BudgetExceeded, load_config, ROOT
from .schemas import RunState, Agent, EvalCase, Chunking
from .retrieval import Corpus, Index
from .intake import intake
from .groundability import guard
from .generator import generate
from .evalgen import generate_eval, validate_case
from .optimizer import optimize, evaluate
from .report import write_report, log_text, breakdown

def serialize(obj):
    if isinstance(obj,BaseModel):return obj.model_dump(mode='json')
    if isinstance(obj,list):return [serialize(x) for x in obj]
    return obj

def save_json(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(serialize(obj),indent=2,ensure_ascii=False)+'\n',encoding='utf-8');tmp.replace(path)

def build(brief,docs,run_dir,cfg,auto=True,checkpoint=False,llm=None,backend='Ollama',progress=None):
    path=Path(run_dir).resolve(); source=Path(docs).resolve()
    if path.is_relative_to(source):raise ValueError('Run directory must be outside the input document folder to prevent artifact/evaluation leakage.')
    path.mkdir(parents=True,exist_ok=False)
    llm=llm or LLM(cfg,path/'llm_calls.jsonl'); req=None;agent=None;cases=[];results=[];history=[];diagnostics=[];state=RunState();stop='Build did not reach evaluation.'
    def emit(stage, fraction, detail):
        if progress is not None: progress(stage, fraction, detail)
    def save(name,obj):save_json(path/name,obj)
    def log(hist):
        save('iteration_history.json',hist);(path/'iteration_log.md').write_text(log_text(hist),encoding='utf-8')
    save('config_used.json',cfg);save('state.json',state);(path/'brief.txt').write_text(brief,encoding='utf-8')
    try:
        emit("Documents", 0.02, "Loading and snapshotting documents")
        corpus=Corpus(docs,cfg.max_document_chars)
        # Snapshot loaded documents for portable, reproducible agent definitions. Never index run outputs.
        snapshot=path/'documents';snapshot.mkdir()
        for d in corpus.documents:
            target=snapshot/d.name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(corpus.path/d.name,target)
        original_warnings=corpus.warnings; corpus=Corpus(snapshot,cfg.max_document_chars);corpus.warnings=original_warnings+corpus.warnings
        emit('Intake', 0.08, 'Extracting structured requirements')
        print('[1/9] Intake',flush=True);req=intake(brief,corpus,llm,auto);save('requirements.json',req)
        if checkpoint and not auto:
            print('Edit requirements.json if needed; enter to approve or type abort.'); reply=input().strip().lower()
            if reply=='abort':raise ValueError('Requester aborted at checkpoint')
            from .schemas import Requirements
            req=Requirements.model_validate_json((path/'requirements.json').read_text(encoding='utf-8'))
            req.documents=corpus.documents;req.brief=brief
        emit('Groundability', 0.18, 'Checking document coverage against requested topics')
        print('[2/9] Groundability',flush=True);idx=Index(corpus,llm,Chunking());req=guard(req,idx,llm);save('requirements.json',req)
        (path/'coverage.md').write_text('| Topic | Status | Retrieval | Explanation |\n|---|---|---:|---|\n'+'\n'.join(f'| {c.topic.replace("|","/")} | {c.status} | {c.retrieval_score:.3f} | {c.reason.replace("|","/").replace(chr(10)," ")} |' for c in req.coverage)+'\n',encoding='utf-8')
        if req.halted:state=RunState(status='halted',reason='Mostly ungroundable brief. See coverage.md and requirements.json.');stop=state.reason
        else:
            emit('Agent generator', 0.30, 'Generating prompt, retrieval settings and tools')
            print('[3/9] Agent generator',flush=True);initial=generate(req,corpus,llm,'documents');save('agent_v0.json',initial);save('requirements.json',req)
            emit('Eval generation', 0.40, 'Generating and validating document-derived test cases')
            print('[4/9] Eval generation',flush=True);cases,complete=generate_eval(req,corpus,idx,llm,diagnostics,lambda items:(save('evalset.json',items),emit('Eval generation',0.40+0.14*min(1,len(items)/cfg.eval_count),f'{len(items)} validated cases collected')));save('evalset.json',cases)
            if not complete or len(cases)<20:
                state=RunState(status='incomplete',reason='Insufficient validated eval cases or missing required case types; agent is not certified.');stop=state.reason
            else:
                print('[5–7/9] Runner, judge, optimization (baseline + max 3 patches)',flush=True)
                selected,results,history,stop=optimize(initial,cases,corpus,llm,save,log,progress=emit)
                if results and len(results)==len(cases):
                    agent=selected;save('agent_final.json',agent);save('results_final.json',results)
                    state=RunState(status='complete',reason='Agent selected on complete generated evaluation; see scorecard for limitations.',selected_version=agent.version)
                else:state=RunState(status='incomplete',reason='No complete evaluation round; no final agent shipped.')
    except (ValueError,OSError,LLMError,EOFError) as exc:
        state=RunState(status='incomplete',reason=str(exc));stop=str(exc)
    except Exception as exc:
        (path/'internal_error.txt').write_text(traceback.format_exc(),encoding='utf-8');state=RunState(status='incomplete',reason=f'Unexpected internal error: {exc}');stop=state.reason
    finally:
        # Keep partial stage artifacts if budget or service failures interrupt the build.
        if req:save('requirements.json',req)
        if not (path/'evalset.json').exists():save('evalset.json',cases)
        elif not cases:cases=[EvalCase.model_validate(item) for item in json.loads((path/'evalset.json').read_text(encoding='utf-8'))]
        save('eval_generation_audit.json',diagnostics);save('state.json',state);save('budget.json',llm.stats())
        round_results={}
        for f in sorted(path.glob('results_iter*.json')):
            from .schemas import CaseResult
            i=int(f.stem.removeprefix('results_iter'));round_results[i]=[CaseResult.model_validate(x) for x in json.loads(f.read_text(encoding='utf-8'))]
        if not history and (path/'iteration_history.json').exists():history=json.loads((path/'iteration_history.json').read_text(encoding='utf-8'))
        emit('Report', 0.96, 'Writing scorecard, limitations and final artifacts')
        write_report(path,req,agent,cases,results,history,round_results,llm.stats(),state,stop,diagnostics,cfg,backend)
        print(f'[8–9/9] {state.status}: {path / "report.md"}',flush=True)
    emit(state.status.title(), 1.0, state.reason)
    return state

def regression(agent_file,eval_file,docs,cfg,out):
    agent_path=Path(agent_file).resolve();agent=Agent.model_validate_json(agent_path.read_text(encoding='utf-8'))
    cases=[EvalCase.model_validate(x) for x in json.loads(Path(eval_file).read_text(encoding='utf-8'))]
    path=Path(out);path.mkdir(parents=True,exist_ok=False);llm=LLM(cfg,path/'llm_calls.jsonl');corpus=Corpus(docs or agent_path.parent/agent.docs_path,cfg.max_document_chars)
    stale={c.id:err for c in cases if (err:=validate_case(c,corpus))};valid=[c for c in cases if c.id not in stale]
    rs,error=evaluate(agent,valid,corpus,llm);save_json(path/'results.json',rs);save_json(path/'stale_cases.json',stale)
    (path/'report.md').write_text('# Regression report\n\nStale gold facts/sources (review, not agent failures): '+str(stale)+'\n\n'+breakdown(rs,'Case type')+'\nFailed IDs: '+', '.join(r.case_id for r in rs if not r.passed)+'\n\nInterrupted: '+str(error)+'\n',encoding='utf-8')
    return 2 if error else 0

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build');g=b.add_mutually_exclusive_group(required=True);g.add_argument('--brief');g.add_argument('--brief-file');b.add_argument('--docs',required=True);b.add_argument('--auto',action='store_true');b.add_argument('--checkpoint',action='store_true');b.add_argument('--run-name');b.add_argument('--runs-dir',default=str(ROOT/'runs'));b.add_argument('--config')
    r=sub.add_parser('regression');r.add_argument('--agent',required=True);r.add_argument('--evalset',required=True);r.add_argument('--docs');r.add_argument('--config');r.add_argument('--out',required=True)
    args=p.parse_args(argv)
    try:
        cfg=load_config(args.config)
        if args.cmd=='regression':return regression(args.agent,args.evalset,args.docs,cfg,args.out)
        brief=args.brief if args.brief is not None else Path(args.brief_file).read_text(encoding='utf-8')
        name=args.run_name or datetime.now(timezone.utc).strftime('run_%Y%m%d_%H%M%S_%f')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name):raise ValueError('Invalid run name')
        state=build(brief,args.docs,Path(args.runs_dir)/name,cfg,args.auto or not sys.stdin.isatty(),args.checkpoint)
        return 0 if state.status=='complete' else 2
    except (ValueError,OSError,LLMError) as e:print(f'ForgeAI: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
