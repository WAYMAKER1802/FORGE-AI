"""Verify the local Ollama installation and the three requested live runs.

Usage from repository root: python scripts/verify_live.py --archive-incomplete
This is a real-model verification script; it never imports fixture transports.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import requests
from forgeai.llm import load_config
from forgeai.schemas import Answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive-incomplete', action='store_true', help='Move existing incomplete attempts to the audit folder; never overwrite a completed run.')
    args = parser.parse_args()
    cfg = load_config()
    try:
        response = requests.get(cfg.base_url.rstrip('/') + '/api/tags', timeout=10)
        response.raise_for_status()
        models = {m['name'] for m in response.json()['models']}
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        print(f'Ollama preflight failed: {exc}', file=sys.stderr)
        return 2
    def tagged(model):
        return model if ':' in model.rsplit('/', 1)[-1] else model + ':latest'
    missing = [m for m in (cfg.model, cfg.judge_model or cfg.model, cfg.embedding_model) if tagged(m) not in {tagged(x) for x in models}]
    if missing:
        print('Missing models: ' + ', '.join(missing), file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    audit = ROOT / 'audit' / f'live_verify_{stamp}'
    audit.mkdir(parents=True)
    (audit / 'models.json').write_text(json.dumps(sorted(models), indent=2), encoding='utf-8')
    domains = ('hr', 'procurement', 'trap')
    # Preflight existing destinations before moving any run.
    archive = []
    for domain in domains:
        run = ROOT / 'runs' / f'{domain}_live'
        if run.exists():
            try:
                state = json.loads((run / 'state.json').read_text(encoding='utf-8'))['status']
            except (OSError, ValueError, KeyError):
                state = 'unknown'
            if not args.archive_incomplete or state != 'incomplete':
                print(f'Existing run {run}: rename it manually; no overwrite.', file=sys.stderr)
                return 2
            archive.append(run)
    for run in archive:
        shutil.move(str(run), str(audit / f'previous_{run.name}'))
    summary = {}
    questions = {'hr': 'How many working days of annual leave are shore staff entitled to?', 'procurement': 'What is the total price in USD for 3 BW-101 mechanical seals?'}
    for domain in domains:
        docs = 'demos/hr/documents' if domain == 'trap' else f'demos/{domain}/documents'
        cmd = [sys.executable, '-m', 'forgeai.cli', 'build', '--brief-file', f'demos/{domain}/brief.txt', '--docs', docs, '--auto', '--run-name', f'{domain}_live']
        print('Running:', ' '.join(cmd), flush=True)
        log = audit / f'{domain}.log'
        with log.open('w', encoding='utf-8') as f:
            proc = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
        run = ROOT / 'runs' / f'{domain}_live'
        try:
            state = json.loads((run / 'state.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            state = {'status': 'missing'}
        final = run / 'agent_final.json'
        expected = ('halted', 2) if domain == 'trap' else ('complete', 0)
        ok = (state.get('status'), proc.returncode) == expected and final.exists() == (domain != 'trap')
        record = {'exit_code': proc.returncode, 'state': state, 'expected': expected, 'build_verified': ok}
        if domain != 'trap' and ok:
            runner = subprocess.run([sys.executable, '-m', 'forgeai.runner', '--agent', str(final), '--question', questions[domain]], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
            (audit / f'{domain}_runner.json').write_text(runner.stdout, encoding='utf-8')
            (audit / f'{domain}_runner.stderr.log').write_text(runner.stderr, encoding='utf-8')
            try:
                answer = Answer.model_validate_json(runner.stdout)
                # Smoke check only, not an independent semantic correctness test.
                record['runner_verified'] = runner.returncode == 0 and not answer.refused and bool(answer.sources)
            except ValueError:
                record['runner_verified'] = False
            record['runner_exit_code'] = runner.returncode
        summary[domain] = record
        print(domain, record, flush=True)
        (audit / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('Live verification evidence:', audit)
    return 0 if all(r['build_verified'] and r.get('runner_verified', True) for r in summary.values()) else 2


if __name__ == '__main__':
    raise SystemExit(main())
