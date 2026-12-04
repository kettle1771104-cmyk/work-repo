"""Compare reviewed generated blobs with an independent expected manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024


def require(condition):
    if not condition:
        raise ValueError('invalid contract')


def hexid(value, length):
    return isinstance(value, str) and len(value) == length and re.fullmatch('[0-9a-f]+', value) is not None


def safe_path(value):
    return (isinstance(value, str) and 0 < len(value) <= 512 and
            re.fullmatch(r'[A-Za-z0-9_. /-]+', value) is not None and
            all(p not in ('', '.', '..') and p.lower() != '.git' for p in value.split('/')))


def git(root, *args):
    return subprocess.check_output(['git', '--no-optional-locks', '--literal-pathspecs',
                                    '-c', 'core.fsmonitor=false', '-C', str(root), *args],
                                   stderr=subprocess.PIPE, timeout=20)


def check(root, base, head, expected, allowed):
    require(hexid(base, 40) and hexid(head, 40))
    require(isinstance(expected, dict) and 1 <= len(expected) <= 64)
    require(isinstance(allowed, list) and 1 <= len(allowed) <= 128)
    require(all(safe_path(p) for p in allowed) and len(set(allowed)) == len(allowed))
    total = 0
    for path, item in expected.items():
        require(safe_path(path) and path in allowed)
        require(isinstance(item, dict) and set(item) == {'size', 'sha256'})
        require(type(item['size']) is int and 0 <= item['size'] <= MAX_FILE and hexid(item['sha256'], 64))
        total += item['size']
    require(total <= MAX_TOTAL)
    root = Path(root).resolve(strict=True)
    require(Path(git(root, 'rev-parse', '--show-toplevel').decode().strip()).resolve() == root)
    reasons = set()
    if git(root, 'rev-parse', 'HEAD').decode().strip() != head:
        reasons.add('head_mismatch')
    if git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none'):
        reasons.add('dirty_checkout')
    try:
        git(root, 'merge-base', '--is-ancestor', base, head)
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
        reasons.add('base_not_ancestor')
    changes = git(root, 'diff', '--no-ext-diff', '--no-renames', '--ignore-submodules=none', '--name-only', '-z', base, head, '--')
    changed = set(changes.rstrip(b'\0').split(b'\0')) if changes else set()
    if not changed.issubset({p.encode() for p in allowed}):
        reasons.add('unapproved_change')
    verified = 0
    for path, item in expected.items():
        entry = git(root, 'ls-tree', '-z', head, '--', path)
        if not entry:
            reasons.add('missing_output')
            continue
        mode, sep, rest = entry.partition(b' ')
        if not sep or mode not in (b'100644', b'100755') or not rest.startswith(b'blob '):
            reasons.add('not_regular_blob')
            continue
        spec = head + ':' + path
        size = int(git(root, 'cat-file', '-s', spec))
        if size != item['size']:
            reasons.add('size_mismatch')
            continue
        raw = git(root, 'cat-file', 'blob', spec)
        if len(raw) != size or hashlib.sha256(raw).hexdigest() != item['sha256']:
            reasons.add('hash_mismatch')
            continue
        verified += 1
    if git(root, 'rev-parse', 'HEAD').decode().strip() != head:
        reasons.add('head_mismatch')
    if git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none'):
        reasons.add('dirty_checkout')
    return {'status': 'fail' if reasons else 'pass', 'reasons': sorted(reasons),
            'checked_outputs': verified, 'changed_paths': len(changed)}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--contract', required=True, type=Path)
    args = parser.parse_args()
    try:
        with args.contract.open('rb') as handle:
            raw = handle.read(65537)
        require(len(raw) <= 65536)
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
        require(isinstance(data, dict) and set(data) == {'base', 'head', 'expected', 'allowed'})
        result = check(args.root, **data)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        result = {'status': 'input_error', 'reasons': []}
    print(json.dumps(result, separators=(',', ':')))
    return {'pass': 0, 'fail': 1, 'input_error': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
