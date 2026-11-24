"""ForgeAI local Streamlit interface. Intended for trusted local users only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import streamlit as st
from forgeai.cli import build
from forgeai.llm import load_config, LLM
from forgeai.runner import AgentRunner
from forgeai.retrieval import Corpus
from forgeai.schemas import Agent
from forgeai.ui_support import DOCUMENT_TYPES, save_uploads, read_json, available_runs

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / 'runs'
st.set_page_config(page_title='ForgeAI | Agent Factory', page_icon='⚙', layout='wide')


def config():
    return load_config(st.session_state.get('config_path') or ROOT / 'config.yaml')


def upload_documents(key):
    mode = st.radio('Document source', ['Upload folder', 'Upload files', 'Local folder'],
                    horizontal=True, key=f'{key}_mode')
    if mode == 'Local folder':
        local = st.text_input('Document folder path', key=f'{key}_local',
                              placeholder=str(ROOT / 'demos' / 'hr' / 'documents'))
        return local, []
    files = st.file_uploader('Choose document folder' if mode == 'Upload folder' else 'Choose documents',
                             type=list(DOCUMENT_TYPES), accept_multiple_files='directory' if mode == 'Upload folder' else True,
                             key=f'{key}_files_{mode}')
    if files:
        st.caption(f'{len(files)} file(s) selected · {sum(f.size for f in files)/1024:.1f} KB')
    return '', files or []


def build_page():
    st.header('Build an agent')
    st.caption('Describe the job. Supply the knowledge. ForgeAI generates, tests and improves the agent.')
    brief = st.text_area('Agent brief', height=180, placeholder='I need an assistant that answers…')
    local, files = upload_documents('build')
    name = st.text_input('Run name (optional)', placeholder='Automatically generated if blank').strip()
    if not st.button('Run factory', type='primary', disabled=not (brief.strip() and (local.strip() or files))):
        return
    if name and (len(name)>80 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in name)):
        st.error('Run name must be up to 80 letters, digits, underscores or hyphens.'); return
    path = RUNS / (name or f'ui_{uuid4().hex[:12]}')
    if path.exists():
        st.error('That run name already exists. Choose a new name.'); return
    bar = st.progress(0, text='Preparing the run…')
    status = st.status('Factory running', expanded=True)
    detail = status.empty()
    last_stage = None
    last_fraction = 0.0

    def on_progress(stage, fraction, message):
        nonlocal last_stage, last_fraction
        last_fraction = max(last_fraction, min(1.0, fraction))
        bar.progress(last_fraction, text=f'{stage} · {message}')
        if stage != last_stage:
            status.write(stage)
            last_stage = stage
        detail.caption(message)

    try:
        with TemporaryDirectory(prefix='forgeai_upload_') as temp:
            docs = Path(local).expanduser().resolve() if local else Path(temp)
            if files: save_uploads(files, docs)
            state = build(brief, docs, path, config(), auto=True, progress=on_progress)
        st.session_state['last_run'] = str(path)
        st.session_state.pop('result_run',None)
        st.session_state.pop('chat_run',None)
        status.update(label=f'Run {state.status}', state='complete' if state.status=='complete' else 'error', expanded=False)
        if state.status == 'complete': st.success('Agent selected. Review its measured quality on Results.')
        elif state.status == 'halted': st.warning(state.reason)
        else: st.error(state.reason)
        st.caption('Select Results in the sidebar to inspect the generated artifacts.')
    except Exception as exc:
        if (path/'state.json').exists(): st.session_state['last_run'] = str(path)
        status.update(label='Run interrupted', state='error')
        st.error(str(exc))


def choose_run(label, key, *, final_only=False):
    choices = available_runs(RUNS)
    if final_only: choices = [p for p in choices if (p/'agent_final.json').is_file()]
    if not choices: return None
    previous = Path(st.session_state.get('last_run',''))
    index = choices.index(previous) if previous in choices else 0
    return st.selectbox(label, choices, index=index, format_func=lambda p:p.name, key=key)


def artifact_download(path, name, label, mime):
    file = path/name
    if file.is_file(): st.download_button(label, file.read_bytes(), file_name=name, mime=mime, key=f'dl_{path.name}_{name}')


def results_page():
    st.header('Results & quality evidence')
    path = choose_run('Select a run', 'result_run')
    if path is None:
        st.info('No runs found. Start a build first.'); return
    try:
        state = read_json(path,'state.json',{})
        req = read_json(path,'requirements.json',{})
        history = read_json(path,'iteration_history.json',[])
        final = read_json(path,'results_final.json',[])
        cases = read_json(path,'evalset.json',[])
        report_path = path/'report.md'
        report = report_path.read_text(encoding='utf-8') if report_path.is_file() else ''
        if 'TEST FIXTURE ONLY' in report or path.name.startswith('fixture_'):
            st.warning('Scripted integration fixture — not evidence of live Ollama quality.')
        a,b,c,d = st.columns(4)
        a.metric('Status', state.get('status','unknown').title())
        b.metric('Validated cases', len(cases))
        c.metric('Evaluation rounds', len(history))
        d.metric('Selected score', f'{sum(r["passed"] for r in final)/len(final):.1%}' if final and len(final)==len(cases) else 'Not measured')
        st.write(state.get('reason',''))
        st.subheader('Requirements')
        if req:
            cols = st.columns(3)
            for col, field in zip(cols, ['scope','audience','tone']):
                col.caption(field.replace('_',' ').title()); col.write(req.get(field,''))
            st.markdown('**Must answer**'); st.write(req.get('must_answer_topics',[]))
            st.markdown('**Must refuse**'); st.write(req.get('must_refuse_topics',[]))
            with st.expander('Full requirements JSON'): st.json(req)
        else: st.info('Requirements have not been produced.')
        st.subheader('Groundability coverage')
        if req.get('coverage'):
            st.dataframe([{'Topic': x['topic'], 'Coverage': x['status'], 'Retrieval score': round(x['retrieval_score'],3), 'Explanation': x['reason']} for x in req['coverage']], hide_index=True, use_container_width=True)
        else: st.info('Coverage has not been measured.')
        if req.get('warnings'):
            for warning in req['warnings']: st.warning(warning)
        st.subheader('Scorecard per iteration')
        if history:
            st.dataframe([{'Round':h['iteration']+1,'Version':f'v{h["iteration"]}', 'Before':f'{h["score_before"]:.1%}' if h['score_before'] is not None else '—', 'After':f'{h["score_after"]:.1%}' if h['score_after'] is not None else 'Not measured', 'Evaluated':f'{h["evaluated"]}/{h["total"]}', 'Accepted':h['accepted']} for h in history], hide_index=True, use_container_width=True)
        else: st.info('No evaluation round completed.')
        scorecard = path/'scorecard.md'
        if scorecard.is_file():
            with st.expander('Detailed scores by case type and failure category'): st.markdown(scorecard.read_text(encoding='utf-8'))
        st.subheader('Honest quality report')
        if report: st.markdown(report)
        else: st.info('Report not available yet.')
        with st.expander('Iteration changes and rollback decisions'):
            log = path/'iteration_log.md'
            if log.is_file(): st.markdown(log.read_text(encoding='utf-8'))
            else: st.caption('No iteration log available.')
        artifact_download(path,'report.md','Download report','text/markdown')
        artifact_download(path,'agent_final.json','Download final definition','application/json')
        artifact_download(path,'requirements.json','Download requirements','application/json')
        artifact_download(path,'scorecard.md','Download scorecard','text/markdown')
    except (OSError,ValueError,KeyError,TypeError) as exc: st.error(f'Could not read run artifacts: {exc}')


def chat_page():
    st.header('Chat with an agent')
    st.caption('Load any generated agent definition. Answers use its configured retrieval and tools.')
    mode=st.radio('Agent source',['Saved run','Local JSON path','Upload JSON'],horizontal=True)
    path=None; uploaded=None
    if mode=='Saved run':
        run=choose_run('Select generated agent','chat_run',final_only=True)
        if run: path=run/'agent_final.json'
        else: st.info('No completed definitions yet. Build an agent or load your own JSON.')
    elif mode=='Local JSON path':
        value=st.text_input('Agent definition path',placeholder='runs/example/agent_final.json').strip()
        if value: path=Path(value).expanduser().resolve()
    else: uploaded=st.file_uploader('Agent definition JSON',type=['json'],key='chat_agent')
    override=st.checkbox('Provide a different document folder',value=mode=='Upload JSON',key=f'override_{mode}',disabled=mode=='Upload JSON')
    local,files=upload_documents('chat') if override else ('',[])
    if st.button('Load agent',type='primary',disabled=not (path or uploaded) or (override and not (local.strip() or files))):
        temp=None
        try:
            with st.spinner('Validating definition and building index…'):
                agent=Agent.model_validate_json(uploaded.getvalue() if uploaded else path.read_bytes())
                if files:
                    temp=TemporaryDirectory(prefix='forgeai_chat_');docs=Path(temp.name);save_uploads(files,docs)
                elif override: docs=Path(local).expanduser().resolve()
                else: docs=(path.parent/agent.docs_path).resolve()
                cfg=config(); runner=AgentRunner(agent,Corpus(docs,cfg.max_document_chars),LLM(cfg))
            old=st.session_state.get('chat_temp')
            if old: old.cleanup()
            st.session_state.update(runner=runner,chat_temp=temp,chat_messages=[],loaded_agent=(uploaded.name if uploaded else str(path)))
        except Exception as exc:
            if temp: temp.cleanup()
            st.error(f'Agent not loaded: {exc}. Any previously loaded agent remains active.')
    runner=st.session_state.get('runner')
    if runner is None: return
    st.success(f'Loaded: {st.session_state["loaded_agent"]}')
    st.caption(f'Scope: {runner.agent.scope} · Tools: '+(', '.join(t.name for t in runner.agent.tools) or 'None'))
    if st.button('Clear chat history'): st.session_state['chat_messages']=[]
    def show_answer(answer, error=None):
        if answer['refused']: st.warning('Refused · the agent did not provide a grounded answer.')
        st.write(answer['answer'])
        st.caption(f'Model-reported confidence: {answer["confidence"]:.0%} (not calibrated)')
        if answer['sources']:
            st.markdown('**Sources**')
            st.dataframe(answer['sources'],hide_index=True,use_container_width=True)
        else: st.caption('No document sources cited.')
        if error: st.warning(error)
    for item in st.session_state.get('chat_messages',[]):
        with st.chat_message(item['role']):
            if item['role']=='user': st.write(item['text'])
            else: show_answer(item['answer'],item.get('error'))
    question=st.chat_input('Ask a question about the supplied documents')
    if question:
        st.session_state['chat_messages'].append({'role':'user','text':question})
        with st.chat_message('user'): st.write(question)
        with st.chat_message('assistant'):
            try:
                with st.spinner('Retrieving evidence and generating answer…'): trace=runner.ask(question)
                answer=trace.answer.model_dump(mode='json')
                st.session_state['chat_messages'].append({'role':'assistant','answer':answer,'error':trace.error})
                show_answer(answer,trace.error)
            except Exception as exc: st.error(f'Could not answer: {exc}')


st.sidebar.title('ForgeAI')
st.sidebar.caption('LOCAL AGENT FACTORY')
page=st.sidebar.radio('Navigation',['Build','Results','Chat'],label_visibility='collapsed')
with st.sidebar.expander('Model configuration'):
    st.text_input('Config path',value=str(ROOT/'config.yaml'),key='config_path')
    st.caption('Ollama must be running locally. Models are configured in YAML.')
st.sidebar.caption('Trusted local use · no public hosting')
{'Build':build_page,'Results':results_page,'Chat':chat_page}[page]()
