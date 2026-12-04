"""Bounded JSON record selection and guarded single-field candidate creation."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import stat

MAX_INPUT = 8 * 1024 * 1024
MAX_REQUEST = 65536
MAX_OUTPUT = 65536
MAX_CANDIDATE = 16 * 1024 * 1024


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('nonstandard number')


def checked_number(token, convert):
    # Inspect the numeric token before int/float loses a negative zero sign.
    # JSON has already validated the number grammar; exponent digits are irrelevant.
    if token.startswith('-') and all(c in '0.' for c in token[1:].lower().split('e', 1)[0]):
        raise ValueError('negative zero unsupported')
    return convert(token)


def parse(raw, *, exact=False):
    if len(raw) > MAX_INPUT:
        raise ValueError('input limit')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant,
                      parse_int=lambda token: checked_number(token, int),
                      parse_float=lambda token: checked_number(token, Decimal if exact else float))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False,
                       separators=(',', ':')) + '\n').encode('utf-8')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def name(value):
    return isinstance(value, str) and 0 < len(value) <= 256


def record(data, ident):
    if not name(ident) or not isinstance(data, dict) or not isinstance(data.get(ident), dict):
        raise ValueError('missing record or unsupported shape')
    return data[ident]


def inspect(raw, ident, fields, budget):
    if (not isinstance(fields, list) or not 1 <= len(fields) <= 16 or
            not all(name(field) for field in fields) or len(set(fields)) != len(fields) or
            type(budget) is not int or not 1 <= budget <= MAX_OUTPUT):
        raise ValueError('invalid selection')
    selected = record(parse(raw), ident)
    exact = record(parse(raw, exact=True), ident)
    if any(field not in selected for field in fields):
        raise ValueError('missing field')
    subset = {field: selected[field] for field in fields}
    # Reject a selection that cannot round-trip without numeric precision loss.
    if parse(encode(subset), exact=True) != {field: exact[field] for field in fields}:
        raise ValueError('numeric precision loss')
    result = {'status': 'ok', 'sha256': digest(raw), 'record': subset}
    return result if len(encode(result)) <= budget else {'status': 'output_limit'}


def candidate(raw, expected_sha, ident, field, old, new):
    if expected_sha != digest(raw):
        raise ValueError('stale input')
    if not name(field) or not isinstance(old, str) or not isinstance(new, str) or old == new:
        raise ValueError('unsupported or unchanged patch')
    data, exact = parse(raw), parse(raw, exact=True)
    selected = record(data, ident)
    if field not in selected or not isinstance(selected[field], str) or selected[field] != old:
        raise ValueError('old value mismatch')
    selected[field] = new
    record(exact, ident)[field] = new
    out = encode(data)
    if len(out) > MAX_INPUT or len(out) > MAX_CANDIDATE:
        raise ValueError('candidate limit')
    if parse(out, exact=True) != exact:
        raise ValueError('candidate changed unrelated values')
    return {'status': 'ok', 'input_sha256': expected_sha,
            'candidate_sha256': digest(out), 'candidate_bytes': len(out),
            'changed_fields': 1}, out


def read_bounded(path, limit):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError('not a regular file')
    with path.open('rb') as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('file limit')
    return raw


def write_new(path, raw):
    with Path(path).open('xb') as handle:
        handle.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    select = modes.add_parser('select')
    select.add_argument('source', type=Path)
    select.add_argument('--id', required=True)
    select.add_argument('--field', action='append', required=True)
    select.add_argument('--max-output-bytes', type=int, default=8192)
    patch = modes.add_parser('candidate')
    patch.add_argument('source', type=Path)
    patch.add_argument('--request', type=Path, required=True)
    patch.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        raw = read_bounded(args.source, MAX_INPUT)
        if args.mode == 'select':
            if not 256 <= args.max_output_bytes <= MAX_OUTPUT:
                raise ValueError('invalid output budget')
            result = inspect(raw, args.id, args.field, args.max_output_bytes)
        else:
            request = parse(read_bounded(args.request, MAX_REQUEST))
            if not isinstance(request, dict) or set(request) != {'expected_sha256', 'id', 'field', 'old', 'new'}:
                raise ValueError('invalid request')
            result, out = candidate(raw, request['expected_sha256'], request['id'],
                                    request['field'], request['old'], request['new'])
            write_new(args.output, out)
    except (OSError, ValueError, TypeError, RecursionError, ArithmeticError):
        result = {'status': 'input_error'}
    import sys
    sys.stdout.buffer.write(encode(result))
    return 0 if result['status'] == 'ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
