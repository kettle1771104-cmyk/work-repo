"""Bounded lexical checks for a saved HTML page and explicit JSON record contract."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import stat

LIMIT = 8 * 1024 * 1024
MAX_RECORDS = 50000
REVIEW = {'ambiguous_attributes', 'unsupported_fragment', 'unsupported_id',
          'unsupported_idref', 'unsupported_context', 'base_element'}


def require(condition):
    if not condition:
        raise ValueError('invalid input')


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,256}', value) is not None


class Page(HTMLParser):
    CDATA_CONTENT_ELEMENTS = HTMLParser.CDATA_CONTENT_ELEMENTS + ('textarea', 'title', 'xmp', 'iframe', 'noembed', 'noframes')
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []
        self.versions = []
        self.findings = Counter()
        self.inert = []
        self.opaque = False

    def handle_starttag(self, tag, attrs):
        if self.opaque:
            return
        if tag == 'plaintext':
            self.opaque = True
            self.findings['unsupported_context'] += 1
            return
        # These contexts are not reliably represented by a lexical HTML parser.
        if tag in ('template', 'noscript', 'svg', 'math'):
            self.inert.append(tag)
            self.findings['unsupported_context'] += 1
            return
        if self.inert:
            return
        a = {}
        for key, value in attrs:
            if key in a:
                self.findings['ambiguous_attributes'] += 1
            else:
                a[key] = value
        if tag == 'base':
            self.findings['base_element'] += 1
        if 'id' in a:
            value = a['id']
            if not identifier(value):
                self.findings['unsupported_id'] += 1
            elif value in self.ids:
                self.findings['duplicate_html_id'] += 1
            else:
                self.ids.add(value)
        if tag == 'meta' and (a.get('name') or '').lower() == 'build-version':
            self.versions.append(a.get('content'))
        if tag == 'a' and (a.get('href') or '').startswith('#'):
            value = a['href'][1:]
            if value and identifier(value) and value.lower() != 'top':
                self.refs.append(('missing_fragment', value))
            elif value:
                self.findings['unsupported_fragment'] += 1
        for attr in ('for', 'aria-labelledby', 'aria-describedby', 'aria-controls'):
            if attr not in a or (attr == 'for' and tag != 'label'):
                continue
            values = (a[attr] or '').split()
            if not values or (attr == 'for' and len(values) != 1) or not all(identifier(x) for x in values):
                self.findings['unsupported_idref'] += 1
            else:
                self.refs.extend(('missing_idref', x) for x in values)

    def handle_startendtag(self, tag, attrs):
        if tag in self.CDATA_CONTENT_ELEMENTS or tag == 'plaintext':
            self.opaque = True
            self.findings['unsupported_context'] += 1
            return
        super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag):
        if self.inert and tag == self.inert[-1]:
            self.inert.pop()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError('nonstandard constant')


def check(html, data, version):
    require(isinstance(html, bytes) and isinstance(data, bytes) and 0 < len(html) <= LIMIT and 0 < len(data) <= LIMIT)
    require(identifier(version))
    page = Page()
    page.feed(html.decode('utf-8-sig'))
    page.close()
    findings = page.findings
    if page.versions != [version]:
        findings['html_version'] += 1
    # If a context/attribute/ID/base is ambiguous, absent lexical targets are
    # not proof of a broken DOM reference. Retain the review marker instead.
    if not findings.keys() & {'unsupported_context', 'ambiguous_attributes', 'unsupported_id', 'base_element'}:
        for code, target in page.refs:
            if target not in page.ids:
                findings[code] += 1
    obj = json.loads(data.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject_constant)
    require(isinstance(obj, dict) and set(obj) == {'version', 'records'})
    require(identifier(obj['version']) and isinstance(obj['records'], list) and len(obj['records']) <= MAX_RECORDS)
    if obj['version'] != version:
        findings['json_version'] += 1
    ids = set()
    for item in obj['records']:
        require(isinstance(item, dict) and identifier(item.get('id')))
        if item['id'] in ids:
            findings['duplicate_record_id'] += 1
        ids.add(item['id'])
    return {'status': 'fail' if findings.keys() - REVIEW else 'review' if findings else 'pass',
            'findings': dict(sorted(findings.items())), 'records': len(obj['records']),
            'html_ids': len(page.ids), 'runtime': 'not_checked'}


def read(path):
    require(stat.S_ISREG(path.stat().st_mode))
    with path.open('rb') as handle:
        raw = handle.read(LIMIT+1)
    require(len(raw) <= LIMIT)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', type=Path)
    parser.add_argument('json', type=Path)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    try:
        result = check(read(args.html), read(args.json), args.version)
    except (OSError, ValueError, RecursionError):
        result = {'status': 'input_error', 'findings': {}, 'runtime': 'not_checked'}
    print(json.dumps(result, separators=(',', ':')))
    return {'pass': 0, 'review': 1, 'fail': 1, 'input_error': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
