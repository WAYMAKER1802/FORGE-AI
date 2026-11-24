"""Optional local Streamlit UI. Only run for trusted local users (filesystem access)."""
import uuid
from pathlib import Path
import streamlit as st
from forgeai.cli import build
from forgeai.llm import load_config,LLM
from forgeai.runner import AgentRunner
from forgeai.retrieval import Corpus
from forgeai.schemas import Agent
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='ForgeAI',page_icon='⚙',layout='wide')
st.title('ForgeAI · Agent factory')
st.caption('Local Ollama · generated evals · bounded optimization')
factory,chat=st.tabs(['Factory','Chat runner'])
with factory:
    brief=st.text_area('One-paragraph brief',height=160)
    docs=st.text_input('Local document folder',value=str(ROOT/'demos'/'hr'/'documents'))
    conf=st.text_input('Config file',value=str(ROOT/'config.yaml'))
    if st.button('Build agent',disabled=not brief.strip()):
        try:
            path=ROOT/'runs'/('ui_'+uuid.uuid4().hex[:12])
            with st.spinner('Running the local factory; see console for stages...'):
                state=build(brief,docs,path,load_config(conf),auto=True)
            st.session_state['last_run']=str(path);st.write(state.model_dump())
        except Exception as exc:st.error(str(exc))
    if st.session_state.get('last_run'):
        p=Path(st.session_state['last_run']);st.markdown((p/'report.md').read_text(encoding='utf-8'));st.download_button('Quality report',(p/'report.md').read_bytes(),'report.md')
        if (p/'agent_final.json').exists():st.download_button('Final agent',(p/'agent_final.json').read_bytes(),'agent_final.json')
with chat:
    default=str(Path(st.session_state['last_run'])/'agent_final.json') if st.session_state.get('last_run') else ''
    agent_path=st.text_input('Agent JSON path',value=default)
    if st.button('Load agent'):
        try:
            p=Path(agent_path).resolve();a=Agent.model_validate_json(p.read_text(encoding='utf-8'));cfg=load_config(conf)
            st.session_state['runner']=AgentRunner(a,Corpus(p.parent/a.docs_path,cfg.max_document_chars),LLM(cfg));st.success('Agent loaded')
        except Exception as exc:st.error(str(exc))
    q=st.text_input('Question')
    if st.button('Ask',disabled=not q.strip() or 'runner' not in st.session_state):
        try:
            with st.spinner('Retrieving evidence and generating answer...'):trace=st.session_state['runner'].ask(q)
            st.json(trace.answer.model_dump())
            if trace.error:st.warning(trace.error)
        except Exception as exc:st.error(str(exc))
