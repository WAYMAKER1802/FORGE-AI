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
    history=json.loads((out/'iteration_history.json').read_text());assert len(history)<=1+cfg.max_iterations
    for h in history[1:]:assert h['accepted']==(h['score_after'] is not None and h['score_after']>h['score_before'])
    assert (out/'documents').is_dir() and 'SCRIPTED TEST FIXTURE' in (out/'report.md').read_text()
    for file in out.glob('results_iter*.json'):
        for r in json.loads(file.read_text()):assert (r['category'] is None)==r['passed']
    # Gold facts and questions never embedded into the document corpus or generated agent prompt.
    assert all(c['question'] not in a.system_prompt for c in cases)
    assert not any(p.name=='evalset.json' for p in (out/'documents').rglob('*'))

def test_run_folder_cannot_leak_into_docs(tmp_path):
    with pytest.raises(ValueError,match='outside'):build('brief',tmp_path,tmp_path/'run',Config(),llm=LLM(Config(),session=FixtureSession()))

# Audit regressions: tool-derived numbers, unseen brief capabilities, literal
# source validation, and the baseline/patch attempt boundary.
@pytest.mark.parametrize('value',[75,75.0])
def test_calculator_numeric_grounding(value):
    case=EvalCase(id='E100',question='What is the cost of 3 seals?',case_type='answerable',expected_sources=['prices.csv'],key_facts=[Fact(document='prices.csv',text='25 per seal')],should_refuse=False,rationale='documented unit price')
    hit=Hit(Chunk('prices.csv','row 2','25 per seal','p1'),.9)
    answer=Answer(answer='At 25 per seal, the total is 75.',sources=[Source(document='prices.csv',location='row 2',chunk_id='p1')],confidence=.9,refused=False)
    tools=[{'name':'calculator','result':{'result':value}}]
    assert not deterministic(case,answer,[hit]).grounded
    assert deterministic(case,answer,[hit],tools).grounded
    assert deterministic(case,answer,[hit],tools).correct
    invented=answer.model_copy(update={'answer':'At 25 per seal, the total is 999.'})
    assert not deterministic(case,invented,[hit],tools).grounded
    assert not deterministic(case,invented,[hit],tools).correct
    assert not deterministic(case,answer,[hit],[{'name':'calculator','error':'failed to compute 75','arguments':{'expression':'75'}}]).grounded
    assert not deterministic(case,answer.model_copy(update={'sources':[]}),[hit],tools).grounded

def test_tool_evidence_reaches_both_judges():
    from forgeai.judge import judge
    from forgeai.llm import prompt
    from tests.fixture_backend import MARKER
    case=sample_case();h=Hit(Chunk('guide.md','document','Calibration interval: 60 days.','abc'),.9)
    a=Answer(answer='60 days; 120 days for two intervals.',sources=[Source(document='guide.md',location='document',chunk_id='abc')],confidence=.8,refused=False)
    tools=[{'name':'calculator','result':{'result':120}},{'name':'calculator','error':'999'}]
    class Judge:
        config=Config()
        def generate(self,stage,content,schema,**kwargs):
            data=json.loads(content.split(MARKER)[1]);assert data['tool_results']==tools[:1]
            return JudgeVerdict(grounded=True,correct=True,correctly_refused=True,reason='fixture')
    result=judge(case,a,[h],Judge(),tool_results=tools)
    assert result.passed and result.tool_results==tools

@pytest.mark.parametrize('brief,expected',[
    ('Find the unit cost for a given model and work out the final bill for the requested quantity.',{'csv_lookup','calculator'}),
    ('Show matching product records by identifier. Tell users how much five of each item would cost.',{'csv_lookup','calculator'}),
    ('Answer questions about listed prices and specifications.',{'csv_lookup'}),
    ('Explain the leave policy and total leave entitlement.',set()),
    ('Find matching product records. Never calculate totals or use weather forecasts or the current date.',{'csv_lookup'}),
    ('Do not use table lookup or pricing math. Answer prose questions only.',set()),
    ('Find parts and work out the final bill. No external tools.',{'csv_lookup','calculator'}),
    ('Find parts. Calculator and current date are not needed. Weather is out of scope.',{'csv_lookup'}),
    ('Fetch the current weather forecast and provide the current date.',{'http_api','current_date'}),
    ('Fetch the current weather forecast. Do not use weather forecasts.',set()),
    ('Use no tools. Find matching product records.',set()),
])
def test_unseen_tool_intent(tmp_path,brief,expected):
    from forgeai.tools import REGISTRY
    (tmp_path/'data.csv').write_text('model,price\nA,25\n');c=Corpus(tmp_path)
    assert {name for name in REGISTRY if permitted(name,brief,c)}==expected

def test_generator_no_blind_attachment_or_negative_override(tmp_path):
    from forgeai.generator import generate
    (tmp_path/'data.csv').write_text('model,price\nA,25\n');c=Corpus(tmp_path)
    req=Requirements(brief='Find the unit cost for a given model and work out the final bill. Never use weather forecasts.',scope='pricing',audience='buyers',tone='plain',must_answer_topics=['prices'],must_refuse_topics=['weather'],documents=c.documents)
    class Generator:
        def __init__(self,tools):self.tools=tools
        def generate(self,*a,**kw):return AgentDraft(system_prompt='Answer only the documented pricing questions.',chunking=Chunking(),retrieval=RetrievalParams(),tools=self.tools,refusal_policy='Refuse unsupported requests.')
    # Model omission stays an omission; a negative literal quote cannot authorize a tool.
    weather=ToolChoice(name='http_api',justification='Weather forecast.',requirement_quote='weather forecasts')
    assert not generate(req,c,Generator([weather]),'documents').tools
    csv=ToolChoice(name='csv_lookup',justification='Find model price rows.',requirement_quote='Find the unit cost for a given model')
    calc=ToolChoice(name='calculator',justification='Compute the requested bill.',requirement_quote='work out the final bill')
    assert {t.name for t in generate(req,c,Generator([csv,calc,weather]),'documents').tools}=={'csv_lookup','calculator'}
    assert not permitted('csv_lookup',req.brief,SimpleNamespace(documents=[]))

@pytest.mark.parametrize('fact,text,valid',[
    ('25 kg','Max load: 25-kg.',True),('25 kg','Max load: 25kg.',True),('1,250.50 USD','Price: 1250.50 USD.',True),('10%','Discount: 10 %.',True),('60 days','Interval: 60\n days.',True),('25 kg','Max load: 250 kg.',False),('25 kg','Max load: -25 kg.',False),('10%','Discount: 10 days.',False),('1.5 kg','Mass: 15 kg.',False),('10 mg','Mass: 10 mg/kg.',True),
])
def test_literal_quote_normalization(fact,text,valid):
    case=sample_case().model_copy(update={'key_facts':[Fact(document='guide.md',text=fact)]});c=SimpleNamespace(texts={'guide.md':text})
    assert (validate_case(case,c) is None)==valid
    if valid:
        leak=case.model_copy(update={'question':f'Is the answer {fact}?'});assert validate_case(leak,c)=='question leaks full fact'

def test_related_pairs_prioritize_shared_topic():
    from forgeai.evalgen import related_pairs
    chunks=[Chunk('a.txt','document','pump seal gasket marine maintenance','a'),Chunk('b.txt','document','pump seal gasket replacement','b'),Chunk('c.txt','document','vacation employee payroll','c')]
    matrix=np.array([[1.,0.],[.99,.01],[0.,1.]]);matrix/=np.linalg.norm(matrix,axis=1,keepdims=True)
    pairs=related_pairs(SimpleNamespace(chunks=chunks,matrix=matrix))
    assert {c.id for c in pairs[0]}=={'a','b'}
    assert all(a.document!=b.document for a,b in pairs)

def test_optimizer_ambiguous_refusal_direction():
    from forgeai.optimizer import patch,clause_file
    agent=Agent(system_prompt='Answer using documented facts and citations.',chunking=Chunking(),retrieval=RetrievalParams(),tools=[],refusal_policy='Refuse unsupported requests.',docs_path='documents',scope='policy',audience='staff',tone='plain',must_answer_topics=['policy'],must_refuse_topics=[])
    # An ambiguous case expecting refusal was answered; tighten, do not loosen.
    result=SimpleNamespace(case_id='E1',case_type='ambiguous',category='wrong_refusal',passed=False,answer=SimpleNamespace(refused=False))
    candidate,_,_,_=patch(agent,[result],None,1)
    assert clause_file('missed_refusal') in candidate.refusal_policy and clause_file('false_refusal') not in candidate.refusal_policy
    result.answer.refused=True
    candidate,_,_,_=patch(agent,[result],None,1)
    assert clause_file('false_refusal') in candidate.refusal_policy and clause_file('missed_refusal') not in candidate.refusal_policy

def test_optimizer_baseline_plus_three_and_rollback_fallback(monkeypatch):
    import forgeai.optimizer as op
    agent=Agent(system_prompt='Answer using documented facts and citations.',chunking=Chunking(),retrieval=RetrievalParams(),tools=[],refusal_policy='Refuse unsupported requests.',docs_path='documents',scope='policy',audience='staff',tone='plain',must_answer_topics=['policy'],must_refuse_topics=[])
    def results(passed,failed):
        return [SimpleNamespace(passed=True,category=None,case_id=f'P{i}') for i in range(passed)]+[SimpleNamespace(passed=False,category=c,case_id=f'F{i}',answer=SimpleNamespace(refused=False)) for i,c in enumerate(failed)]
    rounds=[results(0,['retrieval_miss','retrieval_miss','hallucination','wrong_refusal']),results(0,['retrieval_miss','retrieval_miss','hallucination','wrong_refusal']),results(1,['retrieval_miss','retrieval_miss','wrong_refusal']),results(2,['retrieval_miss','wrong_refusal'])]
    def evaluate(*args):return rounds.pop(0),None
    monkeypatch.setattr(op,'Index',lambda *a:object());monkeypatch.setattr(op,'evaluate',evaluate)
    best,rs,hist,stop=op.optimize(agent,[0]*4,None,SimpleNamespace(config=Config()),lambda *a:None,lambda *a:None)
    assert len(hist)==4 and [h['accepted'] for h in hist]==[True,False,True,True]
    assert set(hist[1]['targeted_failures'])=={'retrieval_miss'} and set(hist[2]['targeted_failures'])=={'hallucination'}
    assert best.version==3 and op.score(rs)==.5


def test_trap_halts_with_exit_2_using_scripted_transport(tmp_path,monkeypatch):
    import forgeai.cli as cli
    class TrapSession(FixtureSession):
        def respond(self,schema,content,d):
            if schema=='RequirementsDraft':return dict(scope='Benefits',audience='staff',tone='plain',must_answer_topics=['health insurance claims','stock option vesting','maternity hospital tie-ups'],must_refuse_topics=[],questions=[])
            if schema=='CoverageVerdict':return dict(status='unsupported',evidence_ids=[],reason='No supporting document in this fixture.')
            raise AssertionError('Trap must stop before generation')
    root=Path(__file__).resolve().parents[1]
    monkeypatch.setattr(cli,'LLM',lambda cfg,path:LLM(cfg,path,session=TrapSession()))
    code=cli.main(['build','--brief-file',str(root/'demos/trap/brief.txt'),'--docs',str(root/'demos/hr/documents'),'--auto','--runs-dir',str(tmp_path),'--run-name','trap_fixture'])
    assert code==2
    run=tmp_path/'trap_fixture';assert json.loads((run/'state.json').read_text())['status']=='halted'
    assert not (run/'agent_final.json').exists()


def test_evaluate_passes_trace_tools(monkeypatch):
    import forgeai.optimizer as op
    case=sample_case();hit=Hit(Chunk('guide.md','document','Calibration interval: 60 days.','abc'),.9)
    answer=Answer(answer='60 days; 120 days for two intervals.',sources=[Source(document='guide.md',location='document',chunk_id='abc')],confidence=.8,refused=False)
    tools=[{'name':'calculator','result':{'result':120}}]
    monkeypatch.setattr(op,'AgentRunner',lambda *args:SimpleNamespace(ask=lambda q:op.Trace(answer,[hit],tools)))
    class Judge:
        config=Config()
        def generate(self,stage,content,schema,**kwargs):
            assert '"result": 120' in content
            return JudgeVerdict(grounded=True,correct=True,correctly_refused=True,reason='fixture')
    results,error=op.evaluate(None,[case],None,Judge())
    assert error is None and results[0].passed and results[0].tool_results==tools


def test_corpus_specific_field_intent_and_no_generic_forecast(tmp_path):
    (tmp_path/'members.csv').write_text('member,branch,membership_status,dues\nAda,North,active,10\n');c=Corpus(tmp_path)
    assert permitted('csv_lookup','For a member, show their branch and membership status.',c)
    assert not permitted('http_api','Provide a sales forecast based on documented orders.',c)
    assert not permitted('http_api','Explain the current temperature limits in the maintenance guide.',c)
    assert not permitted('csv_lookup','Do not show the branch or membership status.',c)


def test_groundability_diverse_hits_prevents_csv_starvation(tmp_path):
    from forgeai.groundability import _diverse_hits
    rows='\n'.join(f'S-{i},Part {i},10' for i in range(12))
    (tmp_path/'catalogue.csv').write_text('sku,description,price\n'+rows+'\n')
    (tmp_path/'supplier.pdf').write_text('Warranty term: 12 months from recorded delivery.')
    # Build a corpus with 12 CSV row segments and 1 text policy file.
    (tmp_path/'supplier.md').write_text('Warranty term: 12 months from recorded delivery. Payment Net 30.')
    (tmp_path/'supplier.pdf').unlink()
    c=Corpus(tmp_path)
    idx=Index(c,LLM(Config(),session=FixtureSession()),Chunking())
    hits=_diverse_hits(idx,'compare supplier ordering and warranty policies')
    assert 'supplier.md' in {h.chunk.document for h in hits}


def test_groundability_maps_short_aliases(tmp_path):
    (tmp_path/'a.txt').write_text('Annual leave entitlement: 24 working days.');c=Corpus(tmp_path)
    class AliasLLM:
        def generate(self,*args,**kwargs):return CoverageVerdict(status='supported',evidence_ids=['C1'],reason='Found in C1.')
    req=Requirements(brief='Leave',scope='hr',audience='staff',tone='plain',must_answer_topics=['annual leave'],must_refuse_topics=[],documents=c.documents)
    idx=Index(c,LLM(Config(),session=FixtureSession()),Chunking())
    r=guard(req,idx,AliasLLM())
    assert not r.halted and r.must_answer_topics==['annual leave']
    assert r.coverage[0].evidence_ids==[idx.chunks[0].id]


def test_generator_canonicalizes_paraphrased_quote_and_clamps_retrieval(tmp_path):
    from forgeai.generator import generate
    (tmp_path/'data.csv').write_text('sku,price\nA,25\nB,30\n');c=Corpus(tmp_path)
    req=Requirements(brief='Look up SKUs in the catalogue CSV and calculate order totals.',scope='pricing',audience='buyers',tone='plain',must_answer_topics=['prices'],must_refuse_topics=[],documents=c.documents)
    class ParaphrasingGenerator:
        def generate(self,*a,**kw):
            return AgentDraft(
                system_prompt='Answer only documented pricing questions concisely.',
                chunking=Chunking(),
                retrieval=RetrievalParams(top_k=1,bm25_weight=.45,embedding_weight=.55,min_score=.50),
                tools=[
                    ToolChoice(name='csv_lookup',justification='Look up SKUs in the catalogue CSV.',requirement_quote='search catalogue SKUs'),
                    ToolChoice(name='calculator',justification='Calculate order totals and costs.',requirement_quote='compute order totals'),
                    ToolChoice(name='http_api',justification='Weather check.',requirement_quote='check weather')
                ],
                refusal_policy='Refuse unsupported requests.')
    agent=generate(req,c,ParaphrasingGenerator(),'documents')
    assert {t.name for t in agent.tools}=={'csv_lookup','calculator'}
    assert agent.retrieval.top_k>=3 and agent.retrieval.min_score<=0.35
