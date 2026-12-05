import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from eval_examples.core import (strict_json, ratio, labels_summary, agreement,
                                weighted_scores, error_bounds, validate_assessment,
                                check_schedule, audit_record, ordinal_comparison, decompose)

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / 'examples' / (name + '.json')).read_text(encoding='utf-8'))


class StatisticsTests(unittest.TestCase):
    def test_unknown_and_na_not_negative(self):
        result = labels_summary(['positive', 'unknown', 'not_applicable'])
        self.assertEqual(result['conditional_positive_rate'], ratio(1, 1))
        self.assertEqual(result['determinate_coverage'], ratio(1, 3))

    def test_empty_denominator_is_unknown(self):
        self.assertIsNone(labels_summary([])['conditional_positive_rate']['value'])
        self.assertIsNone(agreement(['unknown'], ['negative'])['agreement']['value'])
        self.assertIsNone(error_bounds(0, 0, 0)['lower']['value'])

    def test_agreement_cannot_be_accuracy(self):
        result = agreement(['positive'], ['positive'])
        self.assertEqual(result['agreement']['value'], 1)
        self.assertIsNone(result['accuracy'])

    def test_invalid_labels_rejected(self):
        for labels in [['false'], [False], [None]]:
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                labels_summary(labels)

    def test_pair_length_required(self):
        with self.assertRaises(ValueError):
            agreement([], ['positive'])

    def test_repeat_weight_changes_target(self):
        result = weighted_scores(fixture('analysis')['scores'])
        self.assertEqual(result['record_mean'], 1.4)
        self.assertEqual(result['equal_question_mean'], 3)

    def test_duplicate_identity_rejected(self):
        row = fixture('analysis')['scores'][0]
        with self.assertRaises(ValueError):
            weighted_scores([row, row])

    def test_boolean_score_rejected(self):
        for value in [True, float('nan'), float('inf'), '5', 0, 6]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                weighted_scores([dict(record_id='r', question_id='q', score=value)])

    def test_bounds_preserve_unresolved(self):
        b = error_bounds(100, 80, 10)
        self.assertEqual((b['lower']['value'], b['upper']['value']), (.1, .3))
        self.assertEqual(error_bounds(4, 0, 0)['upper']['value'], 1)

    def test_inconsistent_counts_rejected(self):
        for values in [(10, 11, 0), (10, 5, 6), (-1, 0, 0), (True, 1, 0)]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                error_bounds(*values)

    def test_ordinal_ranking_can_reverse(self):
        result = ordinal_comparison([1, 5], [4, 4], [1, 2, 3, 4, 10])
        self.assertEqual(result['original_means'], [3, 4])
        self.assertEqual(result['recoded_means'], [5.5, 4])
        with self.assertRaises(ValueError):
            ordinal_comparison([1], [5], [1, 2, 2, 4, 5])

    def test_decomposition_is_identity(self):
        d = decompose([1, 2], [0, 1], [1, 1], [2, 5])
        self.assertAlmostEqual(sum(d['terms']), d['own_gap'])
        self.assertIsNone(decompose([0, 0], [0, 0], [0, 0], [0, 0])['terms'])

    def test_common_support_counts_cannot_be_swapped(self):
        for pairs in [([1, 2], [0, 1], [1, 2], [2, 5]),
                      ([0, 2], [1, 1], [1, 1], [2, 5]),
                      ([1, 2], [0, 3], [1, 3], [2, 5])]:
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                decompose(*pairs)


class CheckerTests(unittest.TestCase):
    def test_unknown_preserved_without_mutation(self):
        obj = fixture('assessment'); before = copy.deepcopy(obj)
        self.assertTrue(validate_assessment(obj)['schema_pass'])
        self.assertEqual(obj, before)
        self.assertIsNone(validate_assessment(obj)['task_success'])

    def test_unknown_cannot_be_false(self):
        with self.assertRaises(ValueError):
            validate_assessment(fixture('assessment_invalid'))

    def test_type_and_state_conflicts(self):
        original = fixture('assessment')
        for change in [dict(score_state='assessed', score=True), dict(score=5),
                       dict(label='negative', flag='false'), dict(label='negative', flag=True),
                       dict(feedback=' '), dict(extra='unrecognized'),
                       dict(status='refused', score_state='assessed', score=5),
                       dict(status='unassessable', label='positive', flag=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_assessment({**original, **change})

    def test_strict_json(self):
        for text in ['{"a":1,"a":2}', '{"x":{"a":1,"a":2}}',
                     '[NaN]', '[Infinity]', '[1e9999]', '{bad']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                strict_json(text)

    def test_adjacent_and_different_resources(self):
        obj = fixture('schedule')
        self.assertTrue(check_schedule(obj)['rules_pass'])
        obj['tasks'][1].update(start=0, resource='other')
        self.assertTrue(check_schedule(obj)['rules_pass'])

    def test_conflict_and_empty_scope(self):
        self.assertEqual(check_schedule(fixture('schedule_conflict'))['conflicts'], [['t1', 't2']])
        result = check_schedule({'tasks': []})
        self.assertTrue(result['rules_pass'])
        self.assertIsNone(result['task_success'])

    def test_invalid_interval_and_duplicate_task(self):
        for change in [dict(start=True), dict(end=0), dict(end=float('inf'))]:
            obj = fixture('schedule'); obj['tasks'][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_schedule(obj)
        t = fixture('schedule')['tasks'][0]
        with self.assertRaises(ValueError):
            check_schedule({'tasks': [t, t]})

    def test_audit_retains_raw_and_unknown(self):
        obj = fixture('audit'); before = copy.deepcopy(obj)
        findings = audit_record(obj)['findings']
        self.assertIn('response_missing', findings)
        self.assertIn('unexplained_derivation:score', findings)
        self.assertEqual(obj, before)

    def test_audit_binding_and_revision(self):
        obj = fixture('audit')
        obj['response'] = dict(attempt_id='a2', model='other-model')
        obj['fields'][0]['revision'] = dict(actor='program', reason='teaching rule', rule_version='v1')
        findings = audit_record(obj)['findings']
        self.assertEqual(findings, ['response_attempt_unbound', 'model_name_differs'])
        obj['response'] = dict(attempt_id='a1', model='teaching-model')
        result = audit_record(obj)
        self.assertTrue(result['local_links_pass'])
        self.assertFalse(result['accuracy_eligible'])
        self.assertEqual(result['weight_identity'], 'unknown')

    def test_missing_attempt_never_invented(self):
        obj = fixture('audit'); obj['selected_attempt'] = None
        self.assertIn('selected_attempt_unknown', audit_record(obj)['findings'])

    def test_boolean_numeric_derivation_requires_revision(self):
        obj = fixture('audit')
        obj['fields'][0].update(raw=1, derived=True)
        self.assertIn('unexplained_derivation:score', audit_record(obj)['findings'])

    def test_core_does_not_use_network(self):
        with patch('socket.socket', side_effect=AssertionError('network forbidden')):
            validate_assessment(fixture('assessment'))
            check_schedule(fixture('schedule'))
            audit_record(fixture('audit'))
            weighted_scores(fixture('analysis')['scores'])


class IntegrationTests(unittest.TestCase):
    def test_reviewed_golden_outputs_and_exit_codes(self):
        result = subprocess.run([sys.executable, 'tools/check_examples.py'], cwd=ROOT,
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count('PASS'), 12)

    def test_cli_invalid_input(self):
        for command in ['analyze', 'assessment', 'schedule', 'audit']:
            result = subprocess.run([sys.executable, '-m', 'eval_examples', command,
                                     'examples/expected/assessment.json'], cwd=ROOT,
                                    capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 2)
            self.assertIn('error', json.loads(result.stderr))

    def test_episode_index_complete_and_local(self):
        d = json.loads((ROOT / 'EPISODE_LINKS.json').read_text(encoding='utf-8'))
        self.assertEqual([r['episode'] for r in d['episodes']], [f'EP{i:02}' for i in range(20)])
        for row in d['episodes']:
            expected = (d['remote_url'] + '/blob/' + row['git_ref'] + '/' + row['local_entry']) if d['remote_url'] else None
            self.assertEqual(row['remote_url'], expected)
            self.assertTrue((ROOT / row['local_entry']).is_file())
            self.assertTrue(row['git_ref'])


if __name__ == '__main__':
    unittest.main()
