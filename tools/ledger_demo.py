"""Execute synthetic ledger actions in a temporary directory; emit a stable summary."""
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eval_examples.ledger import create, add_task, append, report
from eval_examples.core import strict_json
from eval_examples.io_utils import utf8_output


def demo():
    data = strict_json((ROOT / 'examples/ledger_walkthrough.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'teaching.sqlite'
        create(path, data['metadata'])
        for task in data['tasks']:
            add_task(path, task)
        for event in data['events']:
            append(path, event)
        result = report(path)
    return {'data_kind': result['metadata']['data_kind'], 'summaries': result['summaries'],
            'states': {t['task_id']: t['state'] for t in result['tasks']},
            'raw_labels': {t['task_id']: [a['raw']['label'] for a in t['assessments'].values()]
                           for t in result['tasks']},
            'effective_labels': {t['task_id']: t['effective_label'] for t in result['tasks']},
            'accuracy': result['accuracy']}


if __name__ == '__main__':
    utf8_output()
    print(json.dumps(demo(), ensure_ascii=False, indent=2))
