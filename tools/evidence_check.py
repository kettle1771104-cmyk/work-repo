"""Compare one claim's saved evidence metadata and separately recorded task outcomes."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import stat

LIMIT = 65536
FORMS = {'excerpt', 'text', 'dom', 'screenshot', 'metadata', 'measurement'}
OUTCOMES = {'pass', 'fail', 'not_checked'}


def require(condition):
    if not condition:
        raise ValueError('invalid evidence receipt')


def token(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', value) is not None


def choice(value, allowed):
    return isinstance(value, str) and value in allowed


def timestamp(value):
    if value is None:
        return True
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value):
        return False
    datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    return True


def check(expected, actual):
    require(isinstance(expected, dict) and set(expected) == {'kind', 'version', 'state', 'forms', 'min_groups'})
    require(choice(expected['kind'], {'specification', 'observation', 'inference'}))
    require(token(expected['version']) and (expected['state'] is None or token(expected['state'])))
    forms = expected['forms']
    require(isinstance(forms, list) and 1 <= len(forms) <= len(FORMS) and all(choice(f, FORMS) for f in forms) and len(set(forms)) == len(forms))
    require(type(expected['min_groups']) is int and 1 <= expected['min_groups'] <= 32)
    require(isinstance(actual, dict) and set(actual) == {'sources', 'task'})
    require(isinstance(actual['sources'], list) and len(actual['sources']) <= 32)
    seen, groups, available = set(), set(), set()
    bad, missing = set(), set()
    for source in actual['sources']:
        require(isinstance(source, dict) and set(source) == {'id', 'group', 'form', 'retrieval', 'version', 'state', 'review', 'captured_utc'})
        require(token(source['id']) and token(source['group']) and source['id'] not in seen)
        seen.add(source['id'])
        require(choice(source['form'], FORMS) and choice(source['retrieval'], {'ok', 'failed', 'not_checked'}))
        require(choice(source['review'], {'confirmed', 'contradicted', 'not_checked'}))
        require(all(source[k] is None or token(source[k]) for k in ('version', 'state')) and timestamp(source['captured_utc']))
        if source['retrieval'] != 'ok':
            missing.add('retrieval_unconfirmed')
            continue
        eligible = True
        for key in ('version', 'state'):
            if expected[key] is not None:
                if source[key] is None:
                    missing.add(key+'_unconfirmed')
                    eligible = False
                elif source[key] != expected[key]:
                    bad.add(key+'_mismatch')
                    eligible = False
        if source['review'] != 'confirmed':
            (bad if source['review'] == 'contradicted' else missing).add('review_'+source['review'])
            eligible = False
        if source['captured_utc'] is None:
            missing.add('capture_time_unconfirmed')
            eligible = False
        if eligible:
            groups.add(source['group'])
            available.add(source['form'])
    if not set(forms).issubset(available):
        missing.add('required_forms_unconfirmed')
    if len(groups) < expected['min_groups']:
        missing.add('source_groups_unconfirmed')
    task = actual['task']
    require(isinstance(task, dict) and set(task) == {'reach', 'content', 'citation', 'human', 'actions', 'scrolls', 'mechanical_ms', 'reading_ms'})
    require(all(choice(task[k], OUTCOMES) for k in ('reach', 'content', 'citation', 'human')))
    require(all(task[k] is None or (type(task[k]) is int and 0 <= task[k] < 2**31) for k in ('actions', 'scrolls', 'mechanical_ms', 'reading_ms')))
    require(task['human'] != 'not_checked' or task['reading_ms'] is None)
    outcomes = {task[k] for k in ('reach', 'content', 'citation')}
    return {'claim': 'fail' if bad else 'incomplete' if missing else 'complete',
            'kind': expected['kind'], 'claim_reasons': sorted(bad | missing),
            'task': 'fail' if 'fail' in outcomes else 'incomplete' if 'not_checked' in outcomes else 'pass',
            'human': task['human'], 'source_groups': len(groups)}


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def load(path):
    require(stat.S_ISREG(path.stat().st_mode))
    with path.open('rb') as handle:
        raw = handle.read(LIMIT+1)
    require(len(raw) <= LIMIT)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('expected', type=Path)
    p.add_argument('observed', type=Path)
    args = p.parse_args()
    try:
        result = check(load(args.expected), load(args.observed))
    except (OSError, ValueError, RecursionError):
        print('{"status":"input_error"}')
        return 2
    print(json.dumps(result, separators=(',', ':')))
    return 0 if result['claim'] == 'complete' and result['task'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
