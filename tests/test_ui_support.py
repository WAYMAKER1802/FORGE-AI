import io
import tomllib
from pathlib import Path
import pytest
from forgeai.ui_support import save_uploads, available_runs
from forgeai.cli import build
from forgeai.llm import LLM, load_config
from tests.fixture_backend import FixtureSession

ROOT=Path(__file__).resolve().parents[1]

def upload(name, content=b'test'):
    f=io.BytesIO(content);f.name=name;return f

def test_upload_preserves_nested_names_but_strips_selected_root(tmp_path):
    saved=save_uploads([upload('policies/a.txt'),upload('policies/sub/b.md')],tmp_path)
    assert saved==[tmp_path/'a.txt',tmp_path/'sub/b.md']
    assert saved[0].read_bytes()==b'test'

@pytest.mark.parametrize('name',['../bad.txt','/bad.txt','C:\\bad.txt','root/../../bad.txt','a.exe'])
def test_upload_rejects_unsafe_names(tmp_path,name):
    with pytest.raises(ValueError):save_uploads([upload(name)],tmp_path)
    assert not list(tmp_path.rglob('*'))

def test_duplicate_upload_rejected(tmp_path):
    with pytest.raises(ValueError,match='Duplicate'):save_uploads([upload('x.txt'),upload('x.txt')],tmp_path)

def test_theme_exact():
    theme=tomllib.loads((ROOT/'.streamlit/config.toml').read_text())['theme']
    assert theme==dict(base='light',primaryColor='#2563EB',backgroundColor='#FFFFFF',secondaryBackgroundColor='#F3F6FB',textColor='#1F2937')

def test_live_progress_callbacks_with_fixture(tmp_path):
    events=[];cfg=load_config().model_copy(update={'max_eval_batches':35,'max_tokens':600000})
    out=tmp_path/'run'
    state=build((ROOT/'runs/fixture_hr/brief.txt').read_text(),ROOT/'demos/hr/documents',out,cfg,
                llm=LLM(cfg,session=FixtureSession('hr')),backend='SCRIPTED TEST FIXTURE',progress=lambda *event:events.append(event))
    assert state.status=='complete'
    assert {'Documents','Intake','Groundability','Agent generator','Eval generation','Evaluate & judge','Report','Complete'} <= {x[0] for x in events}
    assert any('24/24 cases judged' in x[2] for x in events)
    assert [x[1] for x in events]==sorted(x[1] for x in events)
    assert events[-1][1]==1.0
    assert available_runs(tmp_path)==[out]
