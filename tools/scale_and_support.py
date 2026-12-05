"""Synthetic scale/support demo. Run from any working directory."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval_examples.core import ordinal_comparison, decompose

print(json.dumps({
    "data_kind": "synthetic_teaching",
    "ordinal": ordinal_comparison([1, 5], [4, 4], [1, 2, 3, 4, 10]),
    "support": decompose([1, 2], [0, 1], [1, 1], [2, 5])
}, ensure_ascii=False, indent=2))
