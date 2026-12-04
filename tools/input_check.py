"""Inspect saved flat CSV/JSON input against an independent text-row contract."""
import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 50000


def nonblank(value):
    return isinstance(value, str) and bool(value.strip()) and '\x00' not in value


def iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError('date format')
    return date.fromisoformat(value)


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key')
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError('nonstandard JSON constant')


def parse_json(text):
    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=reject_constant)


def validate_contract(contract):
    if not isinstance(contract, dict) or set(contract) - {'columns','key','date_column','start','end','expected_keys'}:
        raise ValueError('invalid contract')
    columns, keys = contract.get('columns'), contract.get('key')
    for names in (columns, keys):
        if not isinstance(names, list) or not 1 <= len(names) <= 128 or not all(nonblank(x) for x in names) or len(set(names)) != len(names):
            raise ValueError('invalid columns or key')
    day = contract.get('date_column')
    if not set(keys) <= set(columns) or day not in keys:
        raise ValueError('date must be a key column')
    start, end = iso_date(contract.get('start')), iso_date(contract.get('end'))
    if start > end:
        raise ValueError('invalid range')
    expected = None
    if 'expected_keys' in contract:
        rows = contract['expected_keys']
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
            raise ValueError('invalid expected keys')
        expected = set()
        for row in rows:
            if not isinstance(row, list) or len(row) != len(keys) or not all(nonblank(x) for x in row):
                raise ValueError('invalid expected key')
            if not start <= iso_date(row[keys.index(day)]) <= end or tuple(row) in expected:
                raise ValueError('invalid expected key range or duplicate')
            expected.add(tuple(row))
    return columns, keys, day, start, end, expected


def inspect(data, contract, fmt):
    columns, keys, day, start, end, expected = validate_contract(contract)
    if fmt not in ('csv','json'):
        raise ValueError('unknown format')
    findings = Counter()
    result = {'schema_version':1, 'format':fmt, 'bytes':len(data), 'sha256':None,
              'rows':0, 'valid_unique_keys':0, 'coverage':'not_checked',
              'acquisition':'not_checked', 'computation':'not_checked'}
    def finish(status, code=None):
        if code: findings[code] += 1
        result.update(status=status, findings=dict(sorted(findings.items())))
        return result
    if len(data) > MAX_BYTES:
        return finish('limit','size_limit')
    result['sha256'] = hashlib.sha256(data).hexdigest()
    try:
        text = data.decode('utf-8-sig')
        if fmt == 'csv':
            reader = csv.reader(io.StringIO(text, newline=''), strict=True)
            header = next(reader, None)
            if header != columns:
                return finish('invalid','header_mismatch')
            rows = (dict(zip(header,row)) if len(row)==len(header) else None for row in reader)
        else:
            rows = parse_json(text)
            if not isinstance(rows, list):
                return finish('invalid','not_row_array')
        seen = set()
        for row in rows:
            result['rows'] += 1
            if result['rows'] > MAX_ROWS:
                return finish('limit','row_limit')
            if not isinstance(row, dict) or set(row) != set(columns):
                findings['row_schema'] += 1; continue
            if not all(nonblank(v) for v in row.values()):
                findings['invalid_cell'] += 1; continue
            try:
                current = iso_date(row[day])
            except ValueError:
                findings['invalid_date'] += 1; continue
            if not start <= current <= end:
                findings['outside_range'] += 1; continue
            key = tuple(row[k] for k in keys)
            if key in seen:
                findings['duplicate_key'] += 1
            seen.add(key)
        result['valid_unique_keys'] = len(seen)
    except (UnicodeError, ValueError, csv.Error, RecursionError):
        return finish('invalid','parse_error')
    if not result['rows']:
        return finish('invalid','empty')
    if expected is not None:
        missing, unexpected = len(expected-seen), len(seen-expected)
        if missing: findings['missing_key'] = missing
        if unexpected: findings['unexpected_key'] = unexpected
        result['coverage'] = 'incomplete' if missing or unexpected else 'complete'
    if set(findings)-{'missing_key'}:
        return finish('invalid')
    return finish('ok' if result['coverage']=='complete' else 'incomplete')


def read_bounded(path):
    with Path(path).open('rb') as f:
        return f.read(MAX_BYTES+1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input'); p.add_argument('--contract',required=True); p.add_argument('--format',choices=('csv','json'),required=True)
    a = p.parse_args()
    try:
        raw = read_bounded(a.contract)
        if len(raw)>MAX_BYTES: raise ValueError('contract too large')
        result = inspect(read_bounded(a.input), parse_json(raw.decode('utf-8-sig')), a.format)
    except (OSError, ValueError, TypeError, RecursionError):
        print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(result,sort_keys=True))
    return 0 if result['status']=='ok' else 1


if __name__=='__main__':
    raise SystemExit(main())
