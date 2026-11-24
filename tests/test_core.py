import json, tempfile
from pathlib import Path
from types import SimpleNamespace
import pytest, numpy as np
from forgeai.schemas import *
from forgeai.llm import LLM, LLMError, BudgetExceeded, load_config
from forgeai.retrieval import Corpus, Index, Hit, Chunk
from forgeai.tools import calculate, execute, permitted
from forgeai.evalgen import validate_case
from forgeai.judge import deterministic, fact_match
from forgeai.groundability import guard
from forgeai.optimizer import optimize
from forgeai.cli import build
from tests.fixture_backend import FixtureSession, Response

class RetrySession:
    def __init__(self):self.requests=[]
    def post(self,url,json,timeout):
        self.requests.append(json)
        text='not-json' if len(self.requests)==1 else '{"answer":"ok","sources":[],"confidence":0,"refused":true}'
        return Response({'message':{'content':text},'prompt_eval_count':12,'eval_count':4})

def test_wrapper_retry_logs_error_feedback(tmp_path):
    s=RetrySession();llm=LLM(Config(),tmp_path/'calls.jsonl',s)
    assert llm.generate('test','test',Answer).refused
    assert len(s.requests)==2 and 'Previous attempt failed' in s.requests[1]['messages'][1]['content']
    assert llm.tokens==32 and 'validation_or_request_failure' in (tmp_path/'calls.jsonl').read_text()

def test_budget_prevents_call():
    s=RetrySession();llm=LLM(Config(max_tokens=1),session=s)
    with pytest.raises(BudgetExceeded):llm.generate('test','test',Answer)
    assert not s.requests

@pytest.mark.parametrize('expression',['__import__("os").system("ls")','2**1000','[1,2]','1/0','True+1'])
def test_calculator_rejects(expression):
    with pytest.raises((ValueError,ZeroDivisionError,SyntaxError)):calculate(expression)

def test_tools_are_allowlisted(tmp_path):
    (tmp_path/'parts.csv').write_text('sku,price\nA-1,25\n');c=Corpus(tmp_path)
    assert calculate('3*(2+4)')==18
    assert execute('csv_lookup',{'document':'parts.csv','column':'sku','value':'a-1'},c,{'csv_lookup'})['matches'][0]['values']['price']=='25'
    with pytest.raises(ValueError):execute('csv_lookup',{'document':'../outside.csv','column':'sku','value':'x'},c,{'csv_lookup'})
    with pytest.raises(ValueError):execute('current_date',{},c,set())
    assert not permitted('http_api','Answer HR policy; never use weather forecasts.',c)
    assert not permitted('calculator','Explain listed prices.',c)
    assert permitted('calculator','Calculate order totals.',c)

def test_loaders_and_index(tmp_path):
    from docx import Document
    (tmp_path/'guide.md').write_text('The calibration interval is 60 days.');(tmp_path/'notes.txt').write_text('Blue badges are temporary.');(tmp_path/'parts.csv').write_text('sku,material\nA1,bronze\n');d=Document();d.add_paragraph('Inspect the sensor before installation.');d.save(tmp_path/'sensor.docx')
    c=Corpus(tmp_path);assert len(c.documents)==4
    llm=LLM(Config(),session=FixtureSession());idx=Index(c,llm,Chunking())
    assert idx.search('calibration interval',RetrievalParams(top_k=1,min_score=0))[0].chunk.document=='guide.md'
    assert idx.search('sensor installation',RetrievalParams(top_k=1,min_score=0))[0].chunk.document=='sensor.docx'

def sample_case():return EvalCase(id='E001',question='What is the calibration interval?',case_type='answerable',expected_sources=['guide.md'],key_facts=[Fact(document='guide.md',text='60 days')],should_refuse=False,rationale='documented')
def test_gold_and_numeric_checks():
    c=sample_case();corpus=SimpleNamespace(texts={'guide.md':'Calibration interval: 60 days.'});assert validate_case(c,corpus) is None
    assert validate_case(c.model_copy(update={'key_facts':[Fact(document='guide.md',text='90 days')]}),corpus)=='nonliteral fact'
    h=Hit(Chunk('guide.md','document','Calibration interval: 60 days.','abc'),.9)
    a=Answer(answer='60 days',sources=[Source(document='guide.md',location='document',chunk_id='abc')],confidence=.8,refused=False)
    assert deterministic(c,a,[h]).correct
    assert not deterministic(c,a.model_copy(update={'answer':'90 days'}),[h]).correct
    assert not deterministic(c,a.model_copy(update={'sources':[Source(document='guide.md',location='document',chunk_id='fake')]}),[h]).grounded
    assert not fact_match('60 days','16 days')

def test_majority_groundability_halts(tmp_path):
    (tmp_path/'a.txt').write_text('Calibration interval: 60 days.');c=Corpus(tmp_path)
    class NoEvidence:
        def generate(self,*args,**kwargs):return CoverageVerdict(status='supported',evidence_ids=['invented'],reason='claimed')
    req=Requirements(brief='Calibration and warranty',scope='maintenance',audience='technicians',tone='plain',must_answer_topics=['calibration','warranty','price'],must_refuse_topics=[],documents=c.documents)
    idx=Index(c,LLM(Config(),session=FixtureSession()),Chunking());r=guard(req,idx,NoEvidence());assert r.halted and not r.must_answer_topics and len(r.must_refuse_topics)==3

def test_invalid_config():
    with pytest.raises(ValueError):RetrievalParams(bm25_weight=.7,embedding_weight=.7)
    with pytest.raises(ValueError):Config(max_iterations=4)
    with pytest.raises(ValueError):Chunking(size=300,overlap=300)

@pytest.mark.parametrize('domain',['hr','procurement'])
def test_end_to_end_fixture(tmp_path,domain):
    root=Path(__file__).resolve().parents[1];cfg=load_config().model_copy(update={'max_eval_batches':35,'max_tokens':600000});out=tmp_path/'run'
    llm=LLM(cfg,session=FixtureSession(domain,fail_first=True));state=build((root/'demos'/domain/'fixture_brief.txt').read_text(),root/'demos'/domain/'documents',out,cfg,llm=llm,backend='SCRIPTED TEST FIXTURE')
    assert state.status=='complete';a=Agent.model_validate_json((out/'agent_final.json').read_text());expected=set() if domain=='hr' else {'csv_lookup','calculator'}
    assert {t.name for t in a.tools}==expected
    cases=json.loads((out/'evalset.json').read_text());assert len(cases)>=20 and len({c['case_type'] for c in cases})==5
    history=json.loads((out/'iteration_history.json').read_text());assert len(history)<=3
    for h in history[1:]:assert h['accepted']==(h['score_after'] is not None and h['score_after']>h['score_before'])
    assert (out/'documents').is_dir() and 'SCRIPTED TEST FIXTURE' in (out/'report.md').read_text()
    for file in out.glob('results_iter*.json'):
        for r in json.loads(file.read_text()):assert (r['category'] is None)==r['passed']
    # Gold facts and questions never embedded into the document corpus or generated agent prompt.
    assert all(c['question'] not in a.system_prompt for c in cases)
    assert not any(p.name=='evalset.json' for p in (out/'documents').rglob('*'))

def test_run_folder_cannot_leak_into_docs(tmp_path):
    with pytest.raises(ValueError,match='outside'):build('brief',tmp_path,tmp_path/'run',Config(),llm=LLM(Config(),session=FixtureSession()))
