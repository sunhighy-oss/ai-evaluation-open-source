import copy
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from eval_examples import ledger

ROOT = Path(__file__).resolve().parents[1]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'ledger.sqlite'
        self.data = json.loads((ROOT / 'examples/ledger_walkthrough.json').read_text(encoding='utf-8'))
        ledger.create(self.path, self.data['metadata'])
        ledger.add_task(self.path, self.data['tasks'][0])

    def fill(self, count=4):
        for event in self.data['events'][:count]:
            ledger.append(self.path, event)

    def test_creation_refuses_overwrite(self):
        before = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            ledger.create(self.path, self.data['metadata'])
        self.assertEqual(self.path.read_bytes(), before)

    def test_reader_does_not_create_database(self):
        missing = self.path.with_name('missing.sqlite')
        with self.assertRaises(sqlite3.Error):
            ledger.report(missing)
        self.assertFalse(missing.exists())

    def test_other_database_is_not_migrated(self):
        other = self.path.with_name('other.sqlite')
        with closing(sqlite3.connect(other)) as db, db:
            db.execute('CREATE TABLE user_data(value TEXT)')
        before = other.read_bytes()
        with self.assertRaises(ValueError):
            ledger.add_task(other, self.data['tasks'][0])
        self.assertEqual(before, other.read_bytes())

    def test_task_identity_immutable_and_idempotent(self):
        self.assertFalse(ledger.add_task(self.path, self.data['tasks'][0])['added'])
        changed = {**self.data['tasks'][0], 'question_id': 'different-question'}
        with self.assertRaises(ValueError):
            ledger.add_task(self.path, changed)

    def test_event_idempotency_and_conflict(self):
        event = self.data['events'][0]
        self.assertTrue(ledger.append(self.path, event)['appended'])
        self.assertFalse(ledger.append(self.path, event)['appended'])
        changed = copy.deepcopy(event); changed['payload']['request_ref'] = 'other-request'
        with self.assertRaises(ValueError):
            ledger.append(self.path, changed)

    def test_concurrent_duplicate_events_commit_once(self):
        event = self.data['events'][0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: ledger.append(self.path, event), range(2)))
        self.assertEqual(sum(r['appended'] for r in results), 1)
        self.assertEqual(len(ledger.report(self.path)['tasks'][0]['events']), 1)

    def test_invalid_event_rolls_back(self):
        with self.assertRaises(ValueError):
            ledger.append(self.path, self.data['events'][1])
        self.assertEqual(ledger.report(self.path)['tasks'][0]['events'], [])

    def test_unknown_task_rejected(self):
        event = {**self.data['events'][0], 'task_id': 'absent'}
        with self.assertRaises(ValueError):
            ledger.append(self.path, event)

    def test_assessment_requires_response(self):
        ledger.append(self.path, self.data['events'][0])
        with self.assertRaises(ValueError):
            ledger.append(self.path, self.data['events'][2])

    def test_started_and_unknown_block_another_attempt(self):
        self.fill(1)
        new = copy.deepcopy(self.data['events'][0])
        new.update(event_id='new-start'); new['payload']['attempt_id'] = 'a2'
        with self.assertRaises(ValueError):
            ledger.append(self.path, new)
        finish = copy.deepcopy(self.data['events'][1]); finish['payload'].update(state='unknown', response_ref=None)
        ledger.append(self.path, finish)
        with self.assertRaises(ValueError):
            ledger.append(self.path, new)
        resolution = copy.deepcopy(finish)
        resolution.update(event_id='resolved', kind='attempt_resolved')
        resolution['payload'].update(state='technical_failure', reason='operator checked local evidence')
        ledger.append(self.path, resolution)
        self.assertTrue(ledger.append(self.path, new)['appended'])

    def test_technical_failure_not_negative(self):
        self.fill(1)
        finish = copy.deepcopy(self.data['events'][1]); finish['payload'].update(state='technical_failure', response_ref=None)
        ledger.append(self.path, finish)
        report = ledger.report(self.path)
        self.assertEqual(report['summaries'][0]['unknown'], 1)
        self.assertIsNone(report['summaries'][0]['conditional_positive_rate']['value'])

    def test_original_and_revisions_kept_separate(self):
        self.fill()
        task = ledger.report(self.path)['tasks'][0]
        original = task['assessments']['e3']
        self.assertEqual(original['raw']['label'], 'negative')
        self.assertEqual(original['effective']['label'], 'positive')
        self.assertEqual(original['revisions'][0]['reason'], '合成补证示例')

    def test_revision_requires_actor_reason_rule(self):
        self.fill(3)
        revision = copy.deepcopy(self.data['events'][3]); revision['payload']['actor'] = ''
        with self.assertRaises(ValueError):
            ledger.append(self.path, revision)

    def test_new_attempt_does_not_inherit_old_label(self):
        self.fill()
        new = copy.deepcopy(self.data['events'][0])
        new.update(event_id='new-start'); new['payload']['attempt_id'] = 'a2'
        ledger.append(self.path, new)
        self.assertEqual(ledger.report(self.path)['tasks'][0]['effective_label'], 'unknown')

    def test_append_only_triggers(self):
        self.fill()
        with closing(sqlite3.connect(self.path)) as db, db:
            for sql in ["DELETE FROM events", "UPDATE tasks SET value='{}'", "DELETE FROM metadata"]:
                with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)

    def test_report_is_readonly_and_repeatable(self):
        self.fill()
        before = self.path.read_bytes()
        self.assertEqual(ledger.report(self.path), ledger.report(self.path))
        self.assertEqual(before, self.path.read_bytes())

    def test_invalid_data_kind(self):
        path = self.path.with_name('bad.sqlite')
        with self.assertRaises(ValueError):
            ledger.create(path, {**self.data['metadata'], 'data_kind': 'historical_results'})
        self.assertFalse(path.exists())

    def test_cli_and_synthetic_demo_expected(self):
        p = subprocess.run([sys.executable, 'tools/ledger_demo.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), json.loads((ROOT / 'examples/expected/ledger.json').read_text(encoding='utf-8')))
        p = subprocess.run([sys.executable, '-m', 'eval_examples.ledger', 'report', str(self.path)],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)['tasks'][0]['state'], 'planned')

    def test_cli_full_workflow_and_idempotent_resume(self):
        database = self.path.with_name('cli.sqlite')
        input_path = self.path.with_name('input.json')
        def call(command, data=None):
            args = [sys.executable, '-m', 'eval_examples.ledger', command, str(database)]
            if data is not None:
                input_path.write_text(json.dumps(data), encoding='utf-8')
                args.append(str(input_path))
            result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        call('init', self.data['metadata'])
        call('task', self.data['tasks'][0])
        for event in self.data['events'][:4]: call('event', event)
        self.assertFalse(call('event', self.data['events'][3])['appended'])
        self.assertEqual(call('report')['tasks'][0]['effective_label'], 'positive')

    def test_legacy_terminal_encoding_does_not_corrupt_chinese_json(self):
        self.fill()
        result = subprocess.run([sys.executable, '-m', 'eval_examples.ledger', 'report', str(self.path)],
                                cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                                env={**os.environ, 'PYTHONIOENCODING': 'ascii'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['metadata']['description'], self.data['metadata']['description'])
