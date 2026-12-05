import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest

from eval_examples.table import analyze_table, COLUMNS
from eval_examples.templates import check_study, check_human, audit_batch
from eval_examples.integrity import canonical, digest, file_hash

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / 'examples' / (name + '.json')).read_text(encoding='utf-8'))


class TableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'input.csv'
        with (ROOT / 'examples/records.csv').open(encoding='utf-8') as f:
            self.rows = list(csv.DictReader(f))

    def write(self, rows, columns=COLUMNS):
        with self.path.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader(); writer.writerows(rows)

    def test_identity_join_is_independent_of_row_order(self):
        self.write(list(reversed(self.rows)))
        result = analyze_table(self.path)
        expected = analyze_table(ROOT / 'examples/records.csv')
        result.pop('input_sha256'); expected.pop('input_sha256')
        self.assertEqual(result, expected)

    def test_common_binary_and_score_support_differ(self):
        result = analyze_table(ROOT / 'examples/records.csv')
        pair = result['pairs'][0]
        self.assertEqual(pair['common_binary_record_ids'], ['r1'])
        self.assertEqual(pair['common_score_record_ids'], ['r1', 'r3'])
        self.assertEqual(pair['common_score_weights']['A']['equal_question_mean'], 3)
        self.assertEqual(result['summaries'][0]['unknown'], 2)
        self.assertIsNone(result['accuracy'])

    def test_duplicate_record_condition_rejected(self):
        self.write(self.rows + [self.rows[0]])
        with self.assertRaises(ValueError): analyze_table(self.path)

    def test_reused_record_different_question_rejected(self):
        self.rows[-4]['question_id'] = 'different-question'
        self.write(self.rows)
        with self.assertRaises(ValueError): analyze_table(self.path)

    def test_failure_cannot_emit_negative_or_score(self):
        for key, value in [('label', 'negative'), ('score', '3')]:
            rows = copy.deepcopy(self.rows); rows[3][key] = value; self.write(rows)
            with self.subTest(key=key), self.assertRaises(ValueError): analyze_table(self.path)

    def test_kinds_never_pooled(self):
        rows = copy.deepcopy(self.rows[:4]); rows[1]['data_kind'] = 'local_measurement'
        self.write(rows)
        with self.assertRaises(ValueError): analyze_table(self.path)

    def test_language_and_model_strata_separate(self):
        extra = [{**r, 'record_id': 'extra-'+r['record_id'], 'language': 'en', 'model': 'other-model'} for r in self.rows]
        self.write(self.rows+extra)
        result = analyze_table(self.path)
        self.assertEqual(len(result['summaries']), 4)
        self.assertEqual(len(result['pairs']), 2)

    def test_missing_condition_not_silently_dropped(self):
        self.write(self.rows[:-1])
        pair = analyze_table(self.path)['pairs'][0]
        self.assertEqual(pair['missing_from_b'], ['r4'])
        self.assertEqual(pair['planned_pairs'], 4)

    def test_malformed_headers_and_empty_table(self):
        for content in ['record_id,record_id\na,b\n', ','.join(COLUMNS)+'\n', 'id,label\na,negative\n']:
            self.path.write_text(content, encoding='utf-8')
            with self.subTest(content=content), self.assertRaises(ValueError): analyze_table(self.path)

    def test_score_is_not_a_binary_label(self):
        for value in ['0', 'true', '5.0', 'NaN', '6']:
            rows = copy.deepcopy(self.rows); rows[0]['score'] = value; self.write(rows)
            with self.subTest(value=value), self.assertRaises(ValueError): analyze_table(self.path)


class TemplateTests(unittest.TestCase):
    def test_blank_study_retains_missing_fields(self):
        obj = json.loads((ROOT / 'templates/falsifiable_study.json').read_text(encoding='utf-8'))
        self.assertFalse(check_study(obj)['design_ready_for_review'])
        self.assertIn('falsifying_observation', check_study(obj)['missing'])

    def test_filled_design_does_not_claim_execution(self):
        result = check_study(load('study'))
        self.assertTrue(result['design_ready_for_review'])
        self.assertFalse(result['executed'])

    def test_development_confirmation_overlap_rejected(self):
        obj = load('study'); obj['task_cluster_confirmation_ids'] = obj['task_cluster_development_ids']
        with self.assertRaises(ValueError): check_study(obj)

    def test_unexecuted_results_and_bool_counts_rejected(self):
        for change in [dict(executed_model_calls=1), dict(executed_model_calls=False),
                       dict(observed_results='great result'), dict(planned_model_calls=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_study({**load('study'), **change})

    def test_human_example_and_no_mutation(self):
        obj = load('human'); original = copy.deepcopy(obj)
        self.assertEqual(check_human(obj)['finding'], 'contradicted')
        self.assertIsNone(check_human(obj)['factual_accuracy'])
        self.assertEqual(obj, original)

    def test_absent_source_not_automatically_contradiction(self):
        for key in ['source_completeness', 'source_excerpt_locator']:
            obj = load('human'); obj[key] = 'unknown' if key == 'source_completeness' else None
            with self.subTest(key=key), self.assertRaises(ValueError): check_human(obj)

    def test_changed_judgment_needs_separate_adjudication(self):
        obj = load('human'); obj['finding'] = 'supported'
        with self.assertRaises(ValueError): check_human(obj)
        obj['adjudication'] = dict(finding='supported', actor='reviewer-2', reason='new independent material', evidence_ref='doc-v2:line1')
        self.assertTrue(check_human(obj)['structure_pass'])
        self.assertEqual(obj['initial_independent_values'][0]['finding'], 'contradicted')

    def test_exposure_not_certified_independent(self):
        obj = load('human'); obj['reviewer_exposure_to_model_judgment'] = 'exposed'
        self.assertEqual(check_human(obj)['independence'], 'not_established')

    def test_unresolved_overall_does_not_erase_initial_evidence_requirement(self):
        obj = load('human'); obj['finding'] = 'unresolved'
        obj['initial_independent_values'][0]['evidence_ref'] = None
        with self.assertRaises(ValueError): check_human(obj)

    def test_blank_template_cannot_claim_work_performed(self):
        obj = load('human'); obj['kind'] = 'template_not_executed'
        with self.assertRaises(ValueError): check_human(obj)

    def test_batch_rejects_duplicate_ids(self):
        obj = load('audit_batch')
        with self.assertRaises(ValueError): audit_batch(obj+obj)
        self.assertEqual(audit_batch(obj)['records_with_findings'], 1)

    def test_empty_batch_does_not_claim_accuracy(self):
        self.assertEqual(audit_batch([])['total'], 0)
        self.assertIsNone(audit_batch([])['accuracy'])


class ExtractedHelperTests(unittest.TestCase):
    def test_canonical_and_digest_preserve_types(self):
        self.assertEqual(digest({'a': 1, 'b': 2}), digest({'b': 2, 'a': 1}))
        self.assertNotEqual(digest(True), digest(1))
        with self.assertRaises(ValueError): canonical(float('nan'))
        self.assertEqual(file_hash(ROOT / 'examples/records.csv'), analyze_table(ROOT / 'examples/records.csv')['input_sha256'])
