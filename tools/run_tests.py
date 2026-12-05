"""Run the suite; expose failed test tracebacks as annotations in GitHub Actions."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run():
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        for test, trace in result.failures + result.errors:
            message = (test.id() + '\n' + trace).replace(str(ROOT), '<repo>')[-20000:]
            message = message.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
            print('::error title=Offline test failure::' + message)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(run())
