"""Explicit local SQLite ledger; never sends requests or opens research databases.

Append-only triggers prevent accidental updates, not a database owner's tampering.
One database is one immutable run and data kind. Read paths use SQLite mode=ro.
"""
import argparse
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys

from .core import require, nonempty, strict_json, validate_assessment, labels_summary
from .integrity import canonical, digest
from .io_utils import utf8_output

VERSION = 1
APPLICATION_ID = 1095320908
SCHEMA = '''
CREATE TABLE metadata(singleton INTEGER PRIMARY KEY CHECK(singleton=1), value TEXT NOT NULL);
CREATE TABLE tasks(task_id TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE events(seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
 task_id TEXT NOT NULL REFERENCES tasks(task_id), kind TEXT NOT NULL,
 payload TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX events_task ON events(task_id,seq);
'''


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), 'required fields: ' + keys)


def create(path, meta):
    fields(meta, 'run_id data_kind description')
    require(nonempty(meta['run_id']) and nonempty(meta['description']), 'run ID and description required')
    require(meta['data_kind'] in ('synthetic_teaching', 'local_measurement'), 'invalid data kind')
    path = Path(path)
    # Exclusive creation: existing files, including unrelated research databases, are untouched.
    with path.open('xb'):
        pass
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.executescript(SCHEMA)
            db.execute('PRAGMA user_version=1')
            db.execute(f'PRAGMA application_id={APPLICATION_ID}')
            db.execute('INSERT INTO metadata VALUES(1,?)', (canonical(meta),))
            for table in ('metadata', 'tasks', 'events'):
                for operation in ('UPDATE', 'DELETE'):
                    db.execute(f"CREATE TRIGGER protect_{table}_{operation} BEFORE {operation} ON {table} "
                               "BEGIN SELECT RAISE(ABORT,'append-only ledger'); END")
    return {'created': True, 'run_id': meta['run_id'], 'data_kind': meta['data_kind']}


def connect(path, write=False):
    uri = Path(path).resolve().as_uri() + ('?mode=rw' if write else '?mode=ro')
    db = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        require(db.execute('PRAGMA application_id').fetchone()[0] == APPLICATION_ID, 'not an evaluation ledger')
        require(db.execute('PRAGMA user_version').fetchone()[0] == VERSION, 'unsupported ledger version')
        require(db.execute('SELECT count(*) FROM metadata').fetchone()[0] == 1, 'invalid ledger metadata')
        return db
    except Exception:
        db.close()
        raise


def add_task(path, task):
    fields(task, 'task_id question_id model condition')
    require(all(nonempty(v) for v in task.values()), 'task identity fields must be nonempty strings')
    encoded = canonical(task)
    with closing(connect(path, write=True)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        old = db.execute('SELECT value FROM tasks WHERE task_id=?', (task['task_id'],)).fetchone()
        if old:
            require(old[0] == encoded, 'task ID already has different immutable identity')
            return {'added': False, 'task_id': task['task_id']}
        db.execute('INSERT INTO tasks VALUES(?,?)', (task['task_id'], encoded))
    return {'added': True, 'task_id': task['task_id']}


def replay(events):
    """Replay ordered events; original assessments and all revisions remain visible."""
    attempts = {}
    latest = None
    assessments = {}
    for event in events:
        kind, p = event['kind'], event['payload']
        if kind == 'attempt_started':
            fields(p, 'attempt_id request_ref')
            require(nonempty(p['attempt_id']), 'attempt ID required')
            require(p['request_ref'] is None or nonempty(p['request_ref']), 'invalid request reference')
            require(p['attempt_id'] not in attempts, 'attempt ID reused')
            require(latest is None or attempts[latest]['state'] not in ('started', 'unknown'),
                    'resolve started/unknown attempt before recording another attempt')
            latest = p['attempt_id']
            attempts[latest] = {'state': 'started', 'request_ref': p['request_ref'], 'response_ref': None}
        elif kind in ('attempt_finished', 'attempt_resolved'):
            fields(p, 'attempt_id state response_ref actor reason')
            require(p['attempt_id'] == latest and latest in attempts, 'attempt is not current')
            previous = attempts[latest]['state']
            require(previous == ('unknown' if kind == 'attempt_resolved' else 'started'),
                    'invalid attempt transition')
            allowed = ('responded', 'technical_failure') if kind == 'attempt_resolved' else ('responded', 'technical_failure', 'unknown')
            require(p['state'] in allowed, 'invalid completion state')
            require(nonempty(p['actor']) and nonempty(p['reason']), 'actor and reason required')
            require(p['response_ref'] is None or nonempty(p['response_ref']), 'invalid response reference')
            require(p['state'] != 'responded' or nonempty(p['response_ref']), 'responded requires response reference')
            attempts[latest].update(state=p['state'], response_ref=p['response_ref'])
        elif kind == 'assessment_recorded':
            fields(p, 'attempt_id assessment')
            require(p['attempt_id'] == latest and latest in attempts and attempts[latest]['state'] == 'responded',
                    'assessment requires current responded attempt')
            require(not any(v['attempt_id'] == latest for v in assessments.values()),
                    'assessment already exists; append an explicit revision')
            validate_assessment(p['assessment'])
            assessments[event['event_id']] = {'attempt_id': latest, 'raw': p['assessment'],
                                              'effective': p['assessment'], 'revisions': []}
        elif kind == 'assessment_revised':
            fields(p, 'assessment_event_id replacement actor reason rule_version')
            require(p['assessment_event_id'] in assessments, 'unknown original assessment')
            require(all(nonempty(p[k]) for k in ('actor', 'reason', 'rule_version')), 'revision provenance required')
            validate_assessment(p['replacement'])
            original = assessments[p['assessment_event_id']]
            original['effective'] = p['replacement']
            original['revisions'].append({'event_id': event['event_id'], **p})
        else:
            raise ValueError('unsupported event kind')
    selected = next((a for a in assessments.values() if a['attempt_id'] == latest), None)
    label = 'unknown'
    if selected and selected['effective']['status'] == 'accepted':
        label = selected['effective']['label']
    return {'latest_attempt': latest, 'state': attempts[latest]['state'] if latest else 'planned',
            'attempts': attempts, 'assessments': assessments, 'effective_label': label}


def event_rows(db, task_id):
    return [{'event_id': r['event_id'], 'kind': r['kind'], 'payload': strict_json(r['payload']),
             'created_at': r['created_at']} for r in db.execute(
                 'SELECT * FROM events WHERE task_id=? ORDER BY seq', (task_id,))]


def append(path, event):
    fields(event, 'event_id task_id kind payload')
    require(all(nonempty(event[k]) for k in ('event_id', 'task_id', 'kind')), 'event IDs and kind required')
    encoded = canonical(event['payload'])
    with closing(connect(path, write=True)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        require(db.execute('SELECT 1 FROM tasks WHERE task_id=?', (event['task_id'],)).fetchone(), 'unknown task')
        old = db.execute('SELECT task_id,kind,payload FROM events WHERE event_id=?', (event['event_id'],)).fetchone()
        if old:
            require(tuple(old) == (event['task_id'], event['kind'], encoded), 'event ID conflicts with stored event')
            return {'appended': False, 'event_id': event['event_id']}
        replay(event_rows(db, event['task_id']) + [event])
        db.execute('INSERT INTO events(event_id,task_id,kind,payload,created_at) VALUES(?,?,?,?,?)',
                   (event['event_id'], event['task_id'], event['kind'], encoded,
                    datetime.now(timezone.utc).isoformat()))
    return {'appended': True, 'event_id': event['event_id']}


def report(path):
    with closing(connect(path)) as db:
        db.execute('BEGIN')  # One consistent snapshot for tasks and events.
        meta = strict_json(db.execute('SELECT value FROM metadata').fetchone()[0])
        tasks, groups = [], defaultdict(list)
        for row in db.execute('SELECT value FROM tasks ORDER BY task_id'):
            task = strict_json(row[0])
            events = event_rows(db, task['task_id'])
            state = replay(events)
            tasks.append({**task, **state, 'events': events})
            groups[(task['model'], task['condition'])].append(state['effective_label'])
        summaries = [{'model': m, 'condition': c, **labels_summary(labels)}
                     for (m, c), labels in sorted(groups.items())]
    return {'metadata': meta, 'tasks': tasks, 'summaries': summaries,
            'accuracy': None, 'record_digest': digest({'metadata': meta, 'tasks': tasks}),
            'scope': 'locally_recorded_events_not_authenticated_remote_execution'}


def main(argv=None):
    utf8_output()
    p = argparse.ArgumentParser(description='本地追加式记录器；不发送请求、不自动重试')
    p.add_argument('command', choices=['init', 'task', 'event', 'report'])
    p.add_argument('database', type=Path)
    p.add_argument('input', type=Path, nargs='?')
    args = p.parse_args(argv)
    try:
        if args.command == 'report':
            require(args.input is None, 'report takes no input JSON')
            result = report(args.database)
        else:
            require(args.input is not None, 'input JSON required')
            data = strict_json(args.input.read_text(encoding='utf-8'))
            result = {'init': create, 'task': add_task, 'event': append}[args.command](args.database, data)
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
