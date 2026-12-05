"""Compare CLI results with reviewed golden outputs. No network or installation."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [("analysis", "analyze", 0), ("assessment", "assessment", 0),
         ("assessment_invalid", "assessment", 2), ("schedule", "schedule", 0),
         ("schedule_conflict", "schedule", 1), ("audit", "audit", 1)]
EXTRA_CASES = [('table', 'table', 'examples/records.csv', 0),
               ('study', 'study', 'examples/study.json', 0),
               ('study_blank', 'study', 'templates/falsifiable_study.json', 1),
               ('human', 'human', 'examples/human.json', 0),
               ('audit_batch', 'audit-batch', 'examples/audit_batch.json', 1)]


def check():
    cases = [(name, command, 'examples/' + name + '.json', code) for name, command, code in CASES]
    for name, command, source, code in cases + EXTRA_CASES:
        p = subprocess.run([sys.executable, "-m", "eval_examples", command,
                            source], cwd=ROOT,
                           capture_output=True, text=True, encoding='utf-8')
        expected = json.loads((ROOT / "examples/expected" / (name + ".json")).read_text(encoding='utf-8'))
        actual = json.loads(p.stderr if code == 2 else p.stdout)
        if p.returncode != code or actual != expected:
            raise AssertionError((name, p.returncode, p.stdout, p.stderr))
        print("PASS", name, "exit", code)
    p = subprocess.run([sys.executable, 'tools/ledger_demo.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if p.returncode != 0 or json.loads(p.stdout) != json.loads((ROOT / 'examples/expected/ledger.json').read_text(encoding='utf-8')):
        raise AssertionError(('ledger', p.stdout, p.stderr))
    print('PASS ledger exit 0')


if __name__ == "__main__":
    check()
