"""Check release metadata, local links and selected Git contents, not legal rights."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify():
    index = json.loads((ROOT / 'EPISODE_LINKS.json').read_text(encoding='utf-8'))
    status = json.loads((ROOT / 'OPEN_SOURCE_STATUS.json').read_text(encoding='utf-8'))
    base = status['remote_url']
    assert base == index['remote_url']
    assert base is None or base == 'https://github.com/sunhighy-oss/ai-evaluation-open-source'
    assert len(index['episodes']) == 20
    for row in index['episodes']:
        expected_url = (base + '/blob/' + row['git_ref'] + '/' + row['local_entry']) if base else None
        assert row['remote_url'] == expected_url
        assert row['git_ref'] == status['git_ref'] == index['git_ref']
        for field in ('local_entry', 'artifact'):
            path = (ROOT / row[field]).resolve()
            assert path.is_relative_to(ROOT) and path.is_file(), row[field]
    for path in ROOT.rglob('*.md'):
        if '.git' in path.parts:
            continue
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            if '://' in target or target.startswith('#'):
                continue
            linked = (path.parent / target.split('#')[0]).resolve()
            assert linked.is_relative_to(ROOT) and linked.exists(), (path, target)
    manifest = json.loads((ROOT / 'docs/SOURCE_MANIFEST.json').read_text(encoding='utf-8'))
    for row in manifest['files']:
        assert not Path(row['path']).is_absolute()
        assert '..' not in Path(row['path']).parts
        assert len(row['sha256']) == 64 and not row['redistributed']
    for row in manifest.get('extracted_code', []):
        assert not Path(row['path']).is_absolute() and '..' not in Path(row['path']).parts
        assert len(row['sha256']) == 64 and row['scope']
    assert (ROOT / 'NOTICE').is_file()
    p = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True)
    assert p.returncode == 0, 'initialize and stage the reviewed local repository first'
    files = [name.decode() for name in p.stdout.split(b'\0') if name]
    assert files, 'no tracked files'
    allowed = {'.py', '.md', '.json', '.txt', '.csv', '.yml'}
    for name in files:
        path = ROOT / name
        assert name != '开源项目会话交接.txt'
        assert not any(part in {'.venv', 'venv', '__pycache__', 'local'} for part in path.parts)
        assert path.suffix in allowed or name in {'.gitignore', '.gitattributes', 'LICENSE', 'NOTICE'}, name
        assert path.stat().st_size < 250_000, name
        text = path.read_text(encoding='utf-8')
        assert not re.search(r'/(?:Users|Volumes)/', text), ('private absolute path', name)
        assert not re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', text), name
    print(json.dumps({'metadata_and_links': 'passed', 'tracked_text_files': len(files),
                      'source_version_records': len(manifest['files']),
                      'selected_code_extractions': len(manifest.get('extracted_code', [])),
                      'scope': 'structural_checks_not_complete_secret_or_rights_audit'}, indent=2))


if __name__ == '__main__':
    verify()
