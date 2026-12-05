"""Explicit teaching CSV adapter; does not infer legacy identities or labels."""
from collections import defaultdict
import csv
from itertools import combinations

from .core import (require, nonempty, labels_summary, agreement, weighted_scores,
                   decompose)
from .integrity import file_hash

COLUMNS = ['record_id', 'question_id', 'language', 'model', 'condition',
           'data_kind', 'generation_state', 'label', 'score']


def read_table(path):
    with open(path, encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames is not None and len(reader.fieldnames) == len(set(reader.fieldnames)),
                'missing/duplicate CSV columns')
        require(set(reader.fieldnames) == set(COLUMNS), 'CSV must contain exactly: ' + ','.join(COLUMNS))
        rows = list(reader)
    require(bool(rows), 'empty teaching CSV')
    seen, identities, kinds = set(), {}, set()
    for number, row in enumerate(rows, 2):
        require(None not in row and all(v is not None for v in row.values()), f'malformed CSV row {number}')
        require(all(nonempty(row[k]) and row[k] == row[k].strip() for k in COLUMNS if k != 'score'),
                f'blank identity/state or surrounding whitespace in row {number}')
        require(row['data_kind'] in ('synthetic_teaching', 'local_measurement'), 'invalid data kind')
        kinds.add(row['data_kind'])
        key = (row['record_id'], row['condition'])
        require(key not in seen, 'duplicate record/condition identity')
        seen.add(key)
        identity = tuple(row[k] for k in ('question_id', 'language', 'model', 'data_kind', 'generation_state'))
        require(row['record_id'] not in identities or identities[row['record_id']] == identity,
                'record ID reused with different generation identity')
        identities[row['record_id']] = identity
        require(row['generation_state'] in ('responded', 'technical_failure', 'unknown', 'planned'),
                'invalid generation state')
        labels_summary([row['label']])
        if row['score'] == '':
            row['score'] = None
        else:
            require(row['score'] in ('1', '2', '3', '4', '5'), 'score must be empty or integer 1..5')
            row['score'] = int(row['score'])
        if row['generation_state'] != 'responded':
            require(row['label'] == 'unknown' and row['score'] is None,
                    'nonresponse cannot emit a label or score')
    require(len(kinds) == 1, 'do not pool synthetic teaching and measured data')
    return rows


def analyze_table(path):
    snapshot_hash = file_hash(path)
    rows = read_table(path)
    require(file_hash(path) == snapshot_hash, 'CSV changed during reading')
    groups, strata = defaultdict(list), defaultdict(dict)
    for row in rows:
        group = tuple(row[k] for k in ('data_kind', 'language', 'model', 'condition'))
        groups[group].append(row)
        strata[group[:3]].setdefault(row['condition'], {})[row['record_id']] = row
    summaries = []
    for (kind, lang, model, condition), records in sorted(groups.items()):
        scores = [{k: r[k] for k in ('record_id', 'question_id', 'score')}
                  for r in records if r['score'] is not None]
        summaries.append({'data_kind': kind, 'language': lang, 'model': model,
                          'condition': condition, **labels_summary([r['label'] for r in records]),
                          'score_weights': weighted_scores(scores)})
    paired = []
    for (kind, lang, model), conditions in sorted(strata.items()):
        for a, b in combinations(sorted(conditions), 2):
            left, right = conditions[a], conditions[b]
            ids = sorted(set(left) | set(right))
            label = lambda d, i: d[i]['label'] if i in d else 'unknown'
            x, y = [label(left, i) for i in ids], [label(right, i) for i in ids]
            binary = {'positive', 'negative'}
            common = [i for i in ids if label(left, i) in binary and label(right, i) in binary]
            own_a, own_b = labels_summary(x), labels_summary(y)
            common_a = sum(label(left, i) == 'positive' for i in common)
            common_b = sum(label(right, i) == 'positive' for i in common)
            def counts(summary):
                rate = summary['conditional_positive_rate']
                return [rate['numerator'], rate['denominator']]
            score_ids = [i for i in sorted(set(left) & set(right))
                         if left[i]['score'] is not None and right[i]['score'] is not None]
            paired.append({'data_kind': kind, 'language': lang, 'model': model,
                           'condition_a': a, 'condition_b': b,
                           'common_binary_record_ids': common, 'union_record_ids': ids,
                           'missing_from_a': sorted(set(right)-set(left)),
                           'missing_from_b': sorted(set(left)-set(right)),
                           **agreement(x, y),
                           'positive_gap_decomposition': decompose(counts(own_a), [common_a, len(common)],
                                                                  [common_b, len(common)], counts(own_b)),
                           'common_score_record_ids': score_ids,
                           'common_score_weights': {
                               name: weighted_scores([{k: records[i][k] for k in ('record_id', 'question_id', 'score')}
                                                      for i in score_ids])
                               for name, records in ((a, left), (b, right))}})
    return {'input_sha256': snapshot_hash, 'rows': len(rows), 'summaries': summaries,
            'pairs': paired, 'accuracy': None,
            'scope': 'explicit_record_ids_no_semantic_or_service_identity_certification'}
