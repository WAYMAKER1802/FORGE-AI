from .schemas import Requirements, RequirementsDraft
from .llm import prompt, LLMError, BudgetExceeded

def intake(brief, corpus, llm, auto=True, input_fn=input):
    if not brief.strip(): raise ValueError('Brief cannot be empty')
    docs=[d.model_dump() for d in corpus.documents]
    # Distribute samples across documents, rather than allowing a single file to consume the context.
    sample_limit=max(120, min(1800, 10000//max(1,len(docs))))
    inventory=[{**d,'sample':d['sample'][:sample_limit]} for d in docs[:80]]
    draft=llm.generate('intake',prompt('intake',brief=brief,documents=inventory,auto=auto),RequirementsDraft)
    answers={}
    for q in draft.questions[:5]:
        if auto: answers[q]='Use the brief and documented facts only; default to a concise professional answer, no unsupported assumptions.'
        else:
            try: answers[q]=input_fn(q+' [Enter for conservative default] ').strip() or 'Conservative document-only default.'
            except EOFError: answers[q]='Conservative document-only default.'
    warnings=list(corpus.warnings)
    if len(docs)>80: warnings.append('Intake sampled first 80 files; retrieval indexes all loaded files.')
    if answers and not auto:
        try: draft=llm.generate('intake_refine',prompt('intake_refine',brief=brief,draft=draft.model_dump(),answers=answers),RequirementsDraft)
        except BudgetExceeded: raise
        except LLMError: warnings.append('Clarification refinement failed; initial requirements retained.')
    return Requirements(**draft.model_dump(),brief=brief,documents=corpus.documents,clarifications=answers,warnings=warnings)
