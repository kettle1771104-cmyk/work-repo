"""Check a small explicit repository index; never execute referenced code."""
import argparse
import ast
import json
from pathlib import Path
import re
import stat

MAX_BYTES = 1024 * 1024


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def read_text(path):
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise OverflowError('size limit')
    return raw.decode('utf-8'), len(raw)


def target(root, name):
    if (not isinstance(name, str) or not name or len(name) > 512 or
            any(c in name for c in '\\:\x00') or
            any(p in ('', '.', '..') or p.casefold() == '.git' or p.endswith(('.', ' '))
                for p in name.split('/'))):
        raise ValueError('unsafe path')
    path = root
    for part in name.split('/'):
        path = path / part
        if path.is_symlink():
            raise ValueError('unsafe path')
    if not path.resolve().is_relative_to(root):
        raise ValueError('unsafe path')
    if not stat.S_ISREG(path.stat().st_mode):
        raise OSError('not a regular file')
    return path


def check(root, index):
    root = Path(root).resolve(strict=True)
    if not isinstance(index, dict) or set(index) != {'entrypoints', 'tasks'}:
        raise ValueError('invalid index')
    entries, tasks = index['entrypoints'], index['tasks']
    if not isinstance(entries, dict) or not 1 <= len(entries) <= 16 or not isinstance(tasks, dict) or not 1 <= len(tasks) <= 64:
        raise ValueError('invalid entries or tasks')
    if any(type(b) is not int or not 1 <= b <= MAX_BYTES for b in entries.values()):
        raise ValueError('invalid budget')
    if any(not isinstance(v, list) or not v for v in tasks.values()) or sum(map(len, tasks.values())) > 128:
        raise ValueError('invalid task references')
    result = {'schema_version': 1, 'entry_bytes': 0, 'references': 0, 'errors': []}

    def error(where, code):
        result['errors'].append({'where': where, 'code': code})

    def resolve(name, where):
        try:
            return target(root, name)
        except (ValueError, RuntimeError):
            error(where, 'unsafe_path')
        except OSError:
            error(where, 'missing_or_unreadable')
        return None

    def read(path, where):
        try:
            return read_text(path)
        except OverflowError:
            error(where, 'size_limit')
        except UnicodeError:
            error(where, 'invalid_content')
        except OSError:
            error(where, 'missing_or_unreadable')
        return None

    for i, (name, budget) in enumerate(entries.items()):
        where = f'entrypoints[{i}]'
        path = resolve(name, where)
        loaded = read(path, where) if path else None
        if loaded:
            _, size = loaded
            result['entry_bytes'] += size
            if size > budget:
                error(where, 'over_budget')
    for i, refs in enumerate(tasks.values()):
        for j, ref in enumerate(refs):
            where = f'tasks[{i}][{j}]'
            result['references'] += 1
            if not isinstance(ref, dict) or 'path' not in ref or len(ref) > 2 or set(ref) - {'path', 'heading', 'symbol', 'key'}:
                raise ValueError('invalid reference')
            selector = next((k for k in ref if k != 'path'), None)
            if selector and (not isinstance(ref[selector], str) or not ref[selector] or len(ref[selector]) > 512):
                raise ValueError('invalid selector')
            path = resolve(ref['path'], where)
            if not path or not selector:
                continue
            loaded = read(path, where)
            if not loaded:
                continue
            text, _ = loaded
            value = ref[selector]
            try:
                if selector == 'heading':
                    found = path.suffix.lower() == '.md' and bool(re.fullmatch(r'#{1,6} .+', value)) and value in text.splitlines()
                elif selector == 'symbol':
                    found = path.suffix.lower() == '.py' and any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == value for node in ast.parse(text).body)
                else:
                    data = json.loads(text, object_pairs_hook=unique_pairs)
                    found = path.suffix.lower() == '.json' and isinstance(data, dict) and value in data
            except (ValueError, SyntaxError, RecursionError):
                error(where, 'invalid_content')
                continue
            if not found:
                error(where, 'selector_missing')
    result['status'] = 'invalid' if result['errors'] else 'ok'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--index', required=True, type=Path)
    args = parser.parse_args()
    try:
        raw, _ = read_text(args.index)
        result = check(args.root, json.loads(raw, object_pairs_hook=unique_pairs))
    except (ValueError, OSError, OverflowError, RecursionError, RuntimeError):
        print(json.dumps({'status': 'input_error'}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
