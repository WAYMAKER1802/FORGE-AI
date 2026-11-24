"""Reports distinguish measured case scores, missing evaluations and real vs fixture backends."""
from collections import Counter
import json
from .optimizer import score

def md(s):return str(s).replace('|','\\|').replace('\n',' ')
def pct(value):return 'not measured' if value is None else f'{100*value:.1f}%'
def breakdown(results, label):
    if not results:return '_No evaluated cases._\n'
    lines=['| '+label+' | Cases | Passed | Grounded | Correct | Refusal behavior |','|---|---:|---:|---:|---:|---:|']
    groups={'Overall':results}
    for t in sorted({r.case_type for r in results}):groups[t]=[r for r in results if r.case_type==t]
    for name,rs in groups.items():lines.append('| '+name+' | '+str(len(rs))+' | '+ ' | '.join(f'{sum(getattr(r,k) for r in rs)}/{len(rs)}' for k in ('passed','grounded','correct','correctly_refused'))+' |')
    return '\n'.join(lines)+'\n'
def log_text(history):
    lines=['# Iteration log','Baseline v0 plus at most three targeted optimization attempts. Equal or lower scores trigger rollback; another failure category may be tried.']
    for h in history:
        lines.extend([f"\n## Round {h['iteration']} / agent_v{h['iteration']}",f"Before: {pct(h['score_before'])}; after: {pct(h['score_after'])}; accepted: {h['accepted']}; cases: {h['evaluated']}/{h['total']}"])
        lines.extend('- '+r for r in h['reasons'])
        for c,ids in h['targeted_failures'].items():lines.append(f'- Target {c}: '+', '.join(ids))
        if h['error']:lines.append('Stopped: '+h['error'])
        if h['diff']:lines.extend(['```diff',h['diff'],'```'])
    return '\n'.join(lines)+'\n'
def write_report(path,req,agent,cases,results,history,round_results,stats,state,stop,diagnostics,config,backend='Ollama'):
    header=f'# ForgeAI quality report\n\n**Status:** {state.status} — {state.reason}\n\n**Backend:** {backend}. Generation: `{config.model}`; judge: `{config.judge_model or config.model}`; embeddings: `{config.embedding_model}`.\n'
    if backend!='Ollama':header+='\n**TEST FIXTURE ONLY — scripted responses, not live model quality evidence.**\n'
    lines=[header,'## Groundability']
    if req:
        lines += [f'Brief: {req.brief}', '| Topic | Coverage | Retrieval score | Explanation |','|---|---|---:|---|']
        for c in req.coverage:lines.append(f'| {md(c.topic)} | {c.status} | {c.retrieval_score:.3f} | {md(c.reason)} |')
        lines+=['\nWarnings and limitations identified at intake:']+['- '+w for w in req.warnings]
        lines+=['\nRefusal boundaries: '+('; '.join(req.must_refuse_topics) or 'outside scope')]
    else:lines.append('Requirements were not produced.')
    lines+=['\n## Evaluation and selection',f'Validated cases: {len(cases)}. Selected agent version: {state.selected_version}. Stop reason: {stop}.',
           f'Final verified case-pass score: {pct(score(results) if results and len(results)==len(cases) else None)}. A generated test set is not a population-wide accuracy estimate; optimization on the same set can overfit. No independent holdout is claimed.',
           f'Judge model differs from generation model: {(config.judge_model or config.model)!=config.model}. Single-response rubric, randomized evidence order and strict deterministic/LLM agreement used.']
    compared=[r for r in results if r.disagreement is not None]; disagreements=sum(bool(r.disagreement) for r in compared)
    lines+=[f'Judge disagreement (any of three verdicts): {disagreements}/{len(compared)} ({pct(disagreements/len(compared) if compared else None)}); missing judge verdicts: {len(results)-len(compared)}.']
    score_lines=['# Scorecard','| Round | Pass score | Evaluated | Accepted |','|---|---:|---:|---|']
    for h in history:score_lines.append(f"| {h['iteration']} | {pct(h['score_after'])} | {h['evaluated']}/{h['total']} | {h['accepted']} |")
    for i,rs in sorted(round_results.items()):
        score_lines.extend([f'\n## Round {i}: metrics by case type',breakdown(rs,'Case type'),'Failure category counts:'])
        counts=Counter(r.category for r in rs if not r.passed)
        score_lines.extend(f'- {c}: {counts[c]}' for c in ('retrieval_miss','prompt_defect','hallucination','wrong_refusal'))
    lines+=['\n## Per-iteration scorecard','\n'.join(score_lines[1:]),'\n## Selected scorecard',breakdown(results,'Case type'),'## Remaining failures']
    if not results:lines.append('No complete evaluation is available. Do not interpret this as zero failures.')
    elif all(r.passed for r in results):lines.append('No failures observed on the selected generated set. Unseen questions, adversarial instructions, unsupported claims and distribution shift remain untested; no guarantee of perfect quality.')
    else:
        failures=[r for r in results if not r.passed]; counts=Counter(r.category for r in failures)
        lines.extend(f'- {k}: {counts[k]}' for k in ('retrieval_miss','prompt_defect','hallucination','wrong_refusal'))
        by_id={c.id:c for c in cases}
        for r in failures:
            c=by_id[r.case_id];lines.extend([f'\n### {r.case_id} — {r.category}',f'Question: {c.question}',f'Expected refusal: {c.should_refuse}; expected facts: '+('; '.join(f.text for f in c.key_facts) or 'none'),f'Actual answer: {r.answer.answer}',f'Reason: {r.reason}',f'Deterministic: {r.deterministic.reason}',f'Judge: {r.llm.reason if r.llm else "Unavailable"}'])
    if compared and disagreements:lines+=['\nDisagreement case IDs: '+', '.join(r.case_id for r in compared if r.disagreement)]
    lines+=['\n## Evaluation generation audit']+(['- '+d for d in diagnostics] or ['No audit messages.'])
    lines+=['\n## Budget used','```json',json.dumps(stats,indent=2),'```','\n## Known limitations',
      '- Small local models can misread scope, output malformed JSON, miss paraphrases, or approve weak tests. Schema validity is not semantic correctness.',
      '- Literal facts and fuzzy matching can penalize valid paraphrases; numeric checks are intentionally conservative and may reject legitimate rounding or conversions; successful tool result numbers are recognized.',
      '- Refusals and citations are syntactically guarded, not formally proven. LLM prompt injection defenses and heuristic tool authorization are not a security sandbox.',
      '- Retrieval thresholds are heuristic, not calibrated probabilities. Scanned PDFs require external OCR; large corpora are bounded by configured limits.',
      '- Tools are read-only, with a fixed weather endpoint; tool results are passed to both judges, but successful execution does not prove that the chosen operands or tool invocation were correct. Document-only evals do not fully exercise derived calculations.',
      '- The optimization set is reused for patch selection, but never inserted into agent retrieval or system prompt. An external held-out regression set is recommended.',
      '- Ollama token counts may be estimated for missing metrics/failed calls; network and model scheduling can overshoot a wall-clock deadline. Confidence is not calibrated.']
    if agent:lines+=['\n## Final agent definition','```json',agent.model_dump_json(indent=2),'```']
    (path/'iteration_log.md').write_text(log_text(history),encoding='utf-8')
    (path/'scorecard.md').write_text('\n'.join(score_lines)+'\n',encoding='utf-8')
    (path/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
