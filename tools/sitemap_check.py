"""Offline sitemap and robots declaration inspection; never fetch or follow URLs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
MAX_BYTES = 5 * 1024 * 1024  # conservative tool limit, not protocol limit
MAX_ENTRIES = 50000


def parsed_url(value):
    if not value or len(value) > 2048 or any(ord(c) <= 32 or ord(c) == 127 or c == '\\' for c in value) or '#' in value:
        raise ValueError('invalid URL')
    if re.search(r'%(?![0-9a-fA-F]{2})', value):
        raise ValueError('invalid percent escape')
    p = urlsplit(value)
    path = p.path or '/'
    if p.scheme not in ('http', 'https') or not p.hostname or p.username is not None or p.password is not None or not path.startswith('/'):
        raise ValueError('invalid URL')
    port = p.port
    if port == 0:
        raise ValueError('invalid port')
    decoded = unquote(path)
    if '\\' in decoded or any(ord(c) < 32 for c in decoded) or any(x in ('.', '..') for x in decoded.split('/')) or re.search(r'%2f|%5c|%25', p.path, re.I):
        raise ValueError('ambiguous URL path')
    return (p.scheme, p.hostname.lower(), port if port is not None else (443 if p.scheme == 'https' else 80)), path, p.query


def inspect_sitemap(body, sitemap_url, *, format='xml', max_bytes=MAX_BYTES, max_entries=MAX_ENTRIES):
    base, path, query = parsed_url(sitemap_url)
    directory = path.rsplit('/', 1)[0] + '/'
    result = {'schema_version': 1, 'format': format, 'status': 'invalid', 'entries': 0, 'findings': {}, 'bytes': len(body), 'sha256': None, 'indexing': 'not_checked'}
    findings = Counter()
    def finish(status, code=None):
        if code: findings[code] += 1
        result.update(status=status, findings=dict(sorted(findings.items())))
        return result
    if len(body) > max_bytes: return finish('limit', 'size_limit')
    result['sha256'] = hashlib.sha256(body).hexdigest()
    try: text = body.decode('utf-8-sig')
    except UnicodeError: return finish('invalid', 'not_utf8')
    if '\x00' in text: return finish('invalid', 'not_utf8')
    if format == 'xml':
        if re.search(r'<!\s*(DOCTYPE|ENTITY)\b', text, re.I): return finish('invalid', 'dtd_or_entity')
        decl = re.match(r'<\?xml\s+[^?]*?encoding\s*=\s*[\'\"]([^\'\"]+)', text, re.I)
        if decl and decl.group(1).lower() != 'utf-8': return finish('invalid', 'not_utf8')
        try: root = ET.fromstring(text)
        except (ET.ParseError, ValueError): return finish('invalid', 'xml_parse_error')
        if root.tag == NS+'sitemapindex': return finish('unsupported', 'index_not_checked')
        if root.tag != NS+'urlset': return finish('invalid', 'unexpected_root_or_namespace')
        def locations():
            for node in root:
                loc = node.findall(NS+'loc')
                yield loc[0].text if node.tag == NS+'url' and len(loc)==1 and not len(loc[0]) else None
        entries = locations()
    elif format == 'text': entries = (line.strip() for line in text.splitlines() if line.strip())
    else: raise ValueError('unknown format')
    seen = set()
    for value in entries:
        result['entries'] += 1
        if result['entries'] > max_entries: return finish('limit', 'entry_limit')
        if not value: findings['invalid_loc'] += 1; continue
        try: origin, urlpath, q = parsed_url(value)
        except ValueError: findings['invalid_url'] += 1; continue
        if origin != base: findings['outside_origin'] += 1
        elif not urlpath.startswith(directory): findings['outside_directory'] += 1
        key = (origin, urlpath, q)
        if key in seen: findings['duplicate'] += 1
        seen.add(key)
    if result['entries'] == 0: return finish('invalid', 'empty')
    if findings.keys() & {'invalid_loc','invalid_url'}: return finish('invalid')
    return finish('review' if findings else 'ok')


def inspect_robots(body, sitemap_url):
    result = {'declaration': 'unknown', 'crawl_permission': 'not_checked', 'declarations': 0}
    if len(body)>512000: return result
    try: text = body.decode('utf-8-sig')
    except UnicodeError: return result
    if text.lstrip().startswith('<') or '\x00' in text: return result
    target = parsed_url(sitemap_url)
    result['declaration'] = 'missing'
    for line in text.splitlines():
        key, sep, val = line.split('#',1)[0].partition(':')
        if sep and key.strip().lower() == 'sitemap':
            result['declarations'] += 1
            try:
                if parsed_url(val.strip()) == target: result['declaration'] = 'present'
            except ValueError: pass
    return result


def read_bounded(path, limit):
    with Path(path).open('rb') as f: return f.read(limit+1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sitemap'); parser.add_argument('--url', required=True)
    parser.add_argument('--format', choices=('xml','text'),default='xml'); parser.add_argument('--robots')
    args=parser.parse_args()
    try:
        r=inspect_sitemap(read_bounded(args.sitemap, MAX_BYTES),args.url,format=args.format)
        if args.robots: r['robots']=inspect_robots(read_bounded(args.robots,512000),args.url)
    except (OSError,ValueError):
        print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(r,sort_keys=True)); return 0 if r['status']=='ok' else 1


if __name__=='__main__': raise SystemExit(main())
