"""Compare CLI results with reviewed golden outputs. No network or installation."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [("analysis", "analyze", 0), ("assessment", "assessment", 0),
         ("assessment_invalid", "assessment", 2), ("schedule", "schedule", 0),
         ("schedule_conflict", "schedule", 1), ("audit", "audit", 1)]


def check():
    for name, command, code in CASES:
        p = subprocess.run([sys.executable, "-m", "eval_examples", command,
                            "examples/" + name + ".json"], cwd=ROOT,
                           capture_output=True, text=True)
        expected = json.loads((ROOT / "examples/expected" / (name + ".json")).read_text())
        actual = json.loads(p.stderr if code == 2 else p.stdout)
        if p.returncode != code or actual != expected:
            raise AssertionError((name, p.returncode, p.stdout, p.stderr))
        print("PASS", name, "exit", code)


if __name__ == "__main__":
    check()
