"""JSON-in / JSON-out interface. Exit 0 pass, 1 rule finding, 2 invalid input."""

import argparse
import json
import sys
from pathlib import Path

from .core import (strict_json, validate_assessment, check_schedule, audit_record,
                   labels_summary, agreement, weighted_scores, error_bounds, require)
from .table import analyze_table
from .templates import check_study, check_human, audit_batch
from .io_utils import utf8_output


def analyze(obj):
    require(isinstance(obj, dict) and set(obj) == {"labels", "other_labels", "scores", "evidence"},
            "analysis requires labels, other_labels, scores, evidence")
    require(all(isinstance(obj[k], list) for k in ("labels", "other_labels", "scores")),
            "labels and scores must be arrays")
    e = obj["evidence"]
    require(isinstance(e, dict) and set(e) == {"total", "resolved", "confirmed_errors"},
            "invalid evidence counts")
    return {"labels": labels_summary(obj["labels"]),
            "paired": agreement(obj["labels"], obj["other_labels"]),
            "weights": weighted_scores(obj["scores"]),
            "error_bounds": error_bounds(**e)}


def main(argv=None):
    utf8_output()
    parser = argparse.ArgumentParser(description="离线教学检查器；通过不认证任务成功或事实真值")
    parser.add_argument("command", choices=["analyze", "assessment", "schedule", "audit",
                                            "table", "study", "human", "audit-batch"])
    parser.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'table':
            result = analyze_table(args.input)
        else:
            obj = strict_json(args.input.read_text(encoding="utf-8"))
            func = {"analyze": analyze, "assessment": validate_assessment,
                    "schedule": check_schedule, "audit": audit_record,
                    "study": check_study, "human": check_human, "audit-batch": audit_batch}[args.command]
            result = func(obj)
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if any(result.get(k) is False for k in
                    ('rules_pass', 'local_links_pass', 'design_ready_for_review')) else 0


if __name__ == "__main__":
    sys.exit(main())
