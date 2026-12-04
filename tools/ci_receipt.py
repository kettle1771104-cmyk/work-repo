"""Validate a saved, normalized CI receipt against an independent expectation."""
import argparse
import json
from pathlib import Path
import re
import stat

MAX_BYTES = 65536
IDENTITY = {'repository', 'run_id', 'run_attempt', 'head_sha', 'job_name'}
EXPECTED = IDENTITY | {'checked_sha', 'required_steps'}
OBSERVED = IDENTITY | {'checked_sha', 'run_status', 'run_conclusion', 'job_id',
                       'job_run_id', 'job_run_attempt', 'job_status',
                       'job_conclusion', 'steps'}
PENDING = {'queued', 'in_progress', 'requested', 'waiting', 'pending'}
TERMINAL = {'success', 'failure', 'skipped', 'cancelled', 'neutral', 'timed_out',
            'action_required', 'stale', 'startup_failure'}


def require(condition):
    if not condition:
        raise ValueError('invalid receipt')


def label(value):
    return isinstance(value, str) and 0 < len(value) <= 256 and bool(value.strip())


def sha(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{40}', value) is not None


def positive(value):
    return type(value) is int and 0 < value < 2**63


def state(status, conclusion):
    require(isinstance(status, str))
    if status == 'completed':
        require(isinstance(conclusion, str) and conclusion in TERMINAL)
        return 'pass' if conclusion == 'success' else 'fail'
    require(status in PENDING and conclusion is None)
    return 'incomplete'


def check(expected, observed):
    require(isinstance(expected, dict) and set(expected) == EXPECTED)
    require(isinstance(observed, dict) and set(observed) == OBSERVED)
    for obj in (expected, observed):
        require(label(obj['repository']))
        require(positive(obj['run_id']) and positive(obj['run_attempt']))
        require(sha(obj['head_sha']))
    require(label(expected['job_name']))
    require(sha(expected['checked_sha']))
    require(observed['checked_sha'] is None or sha(observed['checked_sha']))
    job_keys = ('job_id', 'job_run_id', 'job_run_attempt', 'job_name', 'job_status', 'job_conclusion')
    no_job = all(observed[key] is None for key in job_keys)
    if no_job:
        require(observed['checked_sha'] is None and observed['steps'] == [])
    else:
        require(label(observed['job_name']))
        for key in ('job_id', 'job_run_id', 'job_run_attempt'):
            require(positive(observed[key]))
    required = expected['required_steps']
    require(isinstance(required, list) and 1 <= len(required) <= 64)
    require(all(label(x) for x in required) and len(set(required)) == len(required))
    steps = observed['steps']
    require(isinstance(steps, list) and len(steps) <= 128)
    by_name = {}
    for step in steps:
        require(isinstance(step, dict) and set(step) == {'name', 'status', 'conclusion'})
        require(label(step['name']) and step['name'] not in by_name)
        by_name[step['name']] = state(step['status'], step['conclusion'])
    results = []
    for key in sorted(IDENTITY - ({'job_name'} if no_job else set())):
        if expected[key] != observed[key]:
            results.append(('fail', key + '_mismatch'))
    if no_job:
        results.append(('incomplete', 'job_unconfirmed'))
    else:
        for key in ('run_id', 'run_attempt'):
            if observed['job_' + key] != expected[key]:
                results.append(('fail', 'job_' + key + '_mismatch'))
    if observed['checked_sha'] is None:
        results.append(('incomplete', 'checkout_unconfirmed'))
    elif observed['checked_sha'] != expected['checked_sha']:
        results.append(('fail', 'checkout_mismatch'))
    for prefix in (('run',) if no_job else ('run', 'job')):
        s = state(observed[prefix+'_status'], observed[prefix+'_conclusion'])
        if s != 'pass':
            results.append((s, prefix+'_'+s))
            if observed[prefix+'_conclusion'] == 'action_required':
                results.append((s, prefix+'_action_required'))
    for i, step in enumerate(required):
        s = by_name.get(step, 'incomplete')
        if s != 'pass':
            results.append((s, f'required_step_{i}_{s}'))
    verdict = 'fail' if any(s == 'fail' for s, _ in results) else 'incomplete' if results else 'pass'
    return {'status': verdict, 'reasons': [reason for _, reason in results]}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError('nonstandard constant')


def load(path):
    require(stat.S_ISREG(path.stat().st_mode))
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES+1)
    require(len(raw) <= MAX_BYTES)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('expected', type=Path)
    parser.add_argument('observed', type=Path)
    args = parser.parse_args()
    try:
        result = check(load(args.expected), load(args.observed))
    except (OSError, ValueError, RecursionError):
        result = {'status': 'input_error', 'reasons': []}
    print(json.dumps(result, separators=(',', ':')))
    return {'pass': 0, 'fail': 1, 'incomplete': 1, 'input_error': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
