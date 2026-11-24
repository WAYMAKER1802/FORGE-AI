"""Run full pipeline with SCRIPTED transport, not live Ollama. Artifacts are test evidence only."""
from pathlib import Path
from forgeai.llm import LLM,load_config
from forgeai.cli import build
from tests.fixture_backend import FixtureSession
ROOT=Path(__file__).resolve().parents[1]
def main():
    for domain in ('hr','procurement'):
        out=ROOT/'runs'/f'fixture_{domain}';cfg=load_config().model_copy(update={'max_eval_batches':35,'max_tokens':600000})
        llm=LLM(cfg,out/'llm_calls.jsonl',session=FixtureSession(domain,fail_first=True))
        state=build((ROOT/'demos'/domain/'fixture_brief.txt').read_text(),ROOT/'demos'/domain/'documents',out,cfg,llm=llm,backend='SCRIPTED TEST FIXTURE (not Ollama)')
        if state.status!='complete':raise RuntimeError(f'{domain}: {state.reason}')
        print(domain,state.status)
if __name__=='__main__':main()
