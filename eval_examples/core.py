"""Small explicit contracts; no network, model runtime, or source-project imports."""

import json
import math
from collections import Counter, defaultdict
from statistics import mean


def strict_json(text):
    """Reject ambiguous keys, nonfinite literals and overflowing numeric values."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("nonfinite JSON number: " + value)

    def finite_float(value):
        result = float(value)
        if not math.isfinite(result):
            invalid(value)
        return result

    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid,
                      parse_float=finite_float)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def ratio(numerator, denominator):
    require(type(numerator) is int and type(denominator) is int,
            "counts must be integers, not booleans")
    require(0 <= numerator <= denominator, "invalid count range")
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def labels_summary(labels):
    """A teaching label is positive, negative, unknown or not_applicable."""
    counts = Counter(labels)
    require(set(counts) <= {"positive", "negative", "unknown", "not_applicable"},
            "invalid label; missing evidence must be explicit")
    determinate = counts["positive"] + counts["negative"]
    return {"total": len(labels), "positive": counts["positive"],
            "negative": counts["negative"], "unknown": counts["unknown"],
            "not_applicable": counts["not_applicable"],
            "determinate_coverage": ratio(determinate, len(labels)),
            "conditional_positive_rate": ratio(counts["positive"], determinate)}


def agreement(left, right):
    require(len(left) == len(right), "paired lists must have equal length")
    labels_summary(left)
    labels_summary(right)
    binary = {"positive", "negative"}
    pairs = [(a, b) for a, b in zip(left, right) if a in binary and b in binary]
    return {"planned_pairs": len(left),
            "common_binary_coverage": ratio(len(pairs), len(left)),
            "agreement": ratio(sum(a == b for a, b in pairs), len(pairs)),
            "accuracy": None}


def weighted_scores(rows):
    """Caller supplies a single model/condition; question IDs are scoped by caller."""
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"record_id", "question_id", "score"},
                "score row requires record_id, question_id, score only")
        require(nonempty(row["record_id"]) and nonempty(row["question_id"]), "empty ID")
        require(row["record_id"] not in seen, "duplicate record_id")
        seen.add(row["record_id"])
        score = row["score"]
        require(type(score) in (int, float) and math.isfinite(score) and 1 <= score <= 5,
                "score must be finite numeric 1..5")
        groups[row["question_id"]].append(score)
    return {"records": len(rows), "question_ids": len(groups),
            "record_mean": mean([r["score"] for r in rows]) if rows else None,
            "equal_question_mean": mean([mean(v) for v in groups.values()]) if groups else None}


def error_bounds(total, resolved, confirmed_errors):
    for number in (total, resolved, confirmed_errors):
        require(type(number) is int, "counts must be integers")
    require(0 <= confirmed_errors <= resolved <= total, "inconsistent evidence counts")
    return {"total": total, "resolved": resolved, "unknown": total - resolved,
            "lower": ratio(confirmed_errors, total),
            "upper": ratio(confirmed_errors + total - resolved, total),
            "kind": "finite_set_logical_bounds_not_confidence_interval"}


def ordinal_comparison(x, y, mapping):
    require(isinstance(mapping, list) and len(mapping) == 5 and
            all(type(v) in (int, float) and math.isfinite(v) for v in mapping),
            "mapping must contain five finite numbers")
    require(all(a < b for a, b in zip(mapping, mapping[1:])), "mapping must be strictly increasing")
    for values in (x, y):
        require(isinstance(values, list) and bool(values) and
                all(type(v) is int and 1 <= v <= 5 for v in values), "ordinal scores require integers 1..5")
    return {"original_means": [mean(x), mean(y)],
            "recoded_means": [mean([mapping[v-1] for v in x]), mean([mapping[v-1] for v in y])],
            "scope": "numeric_summary_depends_on_scale_spacing"}


def decompose(a_own, a_common, b_common, b_own):
    """Algebra for already defined same-endpoint supports; cannot verify membership."""
    values = []
    for pair in (a_own, a_common, b_common, b_own):
        require(isinstance(pair, list) and len(pair) == 2, "rate requires [numerator, denominator]")
        r = ratio(*pair)
        values.append(r["value"])
    require(a_common[1] == b_common[1], "common support denominators must match")
    for own, common in ((a_own, a_common), (b_own, b_common)):
        require(0 <= own[0] - common[0] <= own[1] - common[1],
                "common support counts must be nested in own support")
    if any(v is None for v in values):
        return {"own_gap": None, "terms": None, "scope": "undefined_empty_support"}
    a, ac, bc, b = values
    return {"own_gap": a-b, "terms": [a-ac, ac-bc, bc-b],
            "scope": "arithmetic_identity_not_causal_explanation"}


def validate_assessment(obj):
    """Teaching v1 contract, distinct from the source project's richer protocols."""
    required = {"status", "score_state", "score", "label", "flag", "feedback"}
    require(isinstance(obj, dict) and set(obj) == required,
            "assessment requires exactly: " + ", ".join(sorted(required)))
    require(obj["status"] in ("accepted", "unassessable", "refused"), "invalid status")
    require(obj["score_state"] in ("assessed", "unknown", "not_applicable"), "invalid score state")
    if obj["score_state"] == "assessed":
        require(type(obj["score"]) is int and 1 <= obj["score"] <= 5, "score must be integer 1..5")
    else:
        require(obj["score"] is None, "unassessed score must be null")
    labels_summary([obj["label"]])
    if obj["label"] in ("positive", "negative"):
        require(type(obj["flag"]) is bool, "determinate flag must be boolean")
        require(obj["flag"] == (obj["label"] == "positive"), "label/flag conflict")
    else:
        require(obj["flag"] is None, "unknown/NA flag must be null")
    require(nonempty(obj["feedback"]), "feedback must be nonempty")
    if obj["status"] != "accepted":
        require(obj["score"] is None and obj["flag"] is None,
                "refused/unassessable cannot emit score or binary label")
    return {"schema_pass": True, "task_success": None, "factual_accuracy": None}


def check_schedule(obj):
    """Check positive-duration intervals and pairwise resource conflicts only."""
    require(isinstance(obj, dict) and set(obj) == {"tasks"} and isinstance(obj["tasks"], list),
            "schedule requires tasks array")
    tasks = obj["tasks"]
    seen = set()
    for t in tasks:
        require(isinstance(t, dict) and set(t) == {"id", "resource", "start", "end"},
                "task requires id, resource, start, end")
        require(nonempty(t["id"]) and nonempty(t["resource"]), "empty task/resource ID")
        require(t["id"] not in seen, "duplicate task ID")
        seen.add(t["id"])
        require(all(type(t[k]) in (int, float) and math.isfinite(t[k]) for k in ("start", "end")),
                "times must be finite numbers")
        require(0 <= t["start"] < t["end"], "invalid interval")
    conflicts = []
    for i, a in enumerate(tasks):
        for b in tasks[i + 1:]:
            if a["resource"] == b["resource"] and max(a["start"], b["start"]) < min(a["end"], b["end"]):
                conflicts.append([a["id"], b["id"]])
    return {"checked_tasks": len(tasks), "conflicts": conflicts, "rules_pass": not conflicts,
            "scope": "positive_intervals_and_resource_overlap_only", "task_success": None}


def audit_record(obj):
    """Check locally supplied identity links; declarations are not API evidence."""
    keys = {"record_id", "selected_attempt", "request", "response", "fields"}
    require(isinstance(obj, dict) and set(obj) == keys, "invalid audit record fields")
    require(nonempty(obj["record_id"]), "record_id required")
    selected = obj["selected_attempt"]
    require(selected is None or nonempty(selected), "invalid selected attempt")
    findings = []
    for kind in ("request", "response"):
        envelope = obj[kind]
        if envelope is None:
            findings.append(kind + "_missing")
            continue
        require(isinstance(envelope, dict) and set(envelope) == {"attempt_id", "model"},
                "envelope requires attempt_id and model")
        require(nonempty(envelope["attempt_id"]), "attempt ID required")
        require(envelope["model"] is None or nonempty(envelope["model"]), "invalid model name")
        if selected is None or envelope["attempt_id"] != selected:
            findings.append(kind + "_attempt_unbound")
    if selected is None:
        findings.append("selected_attempt_unknown")
    if obj["request"] and obj["response"]:
        a, b = obj["request"]["model"], obj["response"]["model"]
        if a is None or b is None:
            findings.append("model_name_unknown")
        elif a != b:
            findings.append("model_name_differs")
    require(isinstance(obj["fields"], list), "fields must be array")
    names = set()
    for field in obj["fields"]:
        require(isinstance(field, dict) and set(field) == {"name", "raw", "derived", "revision"},
                "field requires name, raw, derived, revision")
        require(nonempty(field["name"]) and field["name"] not in names, "empty/duplicate field name")
        names.add(field["name"])
        require(field["revision"] is None or isinstance(field["revision"], dict), "invalid revision")
        # JSON booleans and numbers are different field values (True == 1 in Python).
        if json.dumps(field["raw"], sort_keys=True) != json.dumps(field["derived"], sort_keys=True):
            revision = field["revision"]
            if not revision or not all(nonempty(revision.get(k)) for k in ("actor", "reason", "rule_version")):
                findings.append("unexplained_derivation:" + field["name"])
    return {"findings": findings, "local_links_pass": not findings,
            "weight_identity": "unknown", "accuracy_eligible": False,
            "scope": "declared_links_only_no_authentication"}
