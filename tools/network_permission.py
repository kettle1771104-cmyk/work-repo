"""Read-only comparison of approved fixed-fixture direct TCP observations."""
import argparse
import json
from pathlib import Path

FIXTURE = 'example-https-v1'
FAMILIES = ('ipv4', 'ipv6')


def observations(receipt):
    if (not isinstance(receipt, dict) or type(receipt.get('schema_version')) is not int
            or receipt['schema_version'] != 1 or receipt.get('route') != 'direct'
            or receipt.get('fixture') != FIXTURE or receipt.get('dns') not in ('ok', 'error', 'no_address')):
        raise ValueError('incompatible receipt')
    attempts = receipt.get('attempts')
    if not isinstance(attempts, list) or len(attempts) > 2 or (receipt['dns'] != 'ok' and attempts):
        raise ValueError('invalid attempts')
    result = {}
    for a in attempts:
        if not isinstance(a, dict):
            raise ValueError('invalid attempt')
        family, tcp, err = a.get('family'), a.get('tcp'), a.get('error')
        if family not in FAMILIES or family in result or tcp not in ('ok', 'error', 'blocked_address'):
            raise ValueError('invalid attempt')
        if tcp != 'ok' and (a.get('tls') != 'not_checked' or a.get('http') != 'not_checked' or a.get('status') is not None):
            raise ValueError('inconsistent TCP failure')
        if tcp == 'error' and (not isinstance(err, str) or not err):
            raise ValueError('missing TCP error')
        result[family] = 'allowed' if tcp == 'ok' else 'denied' if tcp == 'error' and err == 'PermissionError' else 'unknown'
    return result


def compare(baseline, actual, *, expected):
    if expected not in ('allowed', 'denied'):
        raise ValueError('invalid expectation')
    base, current = observations(baseline), observations(actual)
    families = {}
    for family in FAMILIES:
        b, a = base.get(family, 'unknown'), current.get(family, 'unknown')
        # Any established TCP connection contradicts a denial expectation,
        # even if the control did not reach that particular address family.
        if a == 'allowed' and expected == 'denied':
            check = 'fail'
        elif b != 'allowed' or a == 'unknown':
            check = 'not_checked'
        else:
            check = 'pass' if a == expected else 'fail'
        families[family] = {'control': b, 'observed': a, 'check': check}
    checks = [v['check'] for v in families.values()]
    return {'schema_version': 1, 'fixture': FIXTURE, 'scope': 'direct_tcp_observed_families_only',
            'expected': expected, 'families': families,
            'status': 'fail' if 'fail' in checks else 'incomplete' if 'not_checked' in checks else 'pass'}


def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError('duplicate JSON key')
        obj[k] = v
    return obj


def load(path):
    with Path(path).open('rb') as f:
        data = f.read(65537)
    if len(data) > 65536:
        raise ValueError('receipt too large')
    return json.loads(data, object_pairs_hook=unique_pairs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline'); p.add_argument('actual')
    p.add_argument('--expected', choices=('allowed', 'denied'), required=True)
    a = p.parse_args()
    try:
        r = compare(load(a.baseline), load(a.actual), expected=a.expected)
    except (ValueError, OSError, TypeError, RecursionError):
        print(json.dumps({'status': 'input_error'})); return 2
    print(json.dumps(r, sort_keys=True)); return 0 if r['status'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
