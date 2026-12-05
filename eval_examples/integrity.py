"""Canonical JSON and hashes adapted from the research project's edge_eval/common.py.

Original project attribution: Copyright 2026 Aaryan Karlapalem, Apache-2.0.
Modified 2026-12-05: extracted three helpers; removed all research paths and
runtime imports; added teaching-module names and documentation. See NOTICE.
"""
import hashlib
import json
from pathlib import Path


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def file_hash(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            result.update(block)
    return result.hexdigest()
