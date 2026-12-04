"""Compare saved HTTP evidence and inspect conservative static page markers."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, urljoin

LIMIT = 8 * 1024 * 1024
STAGES = {'complete', 'dns_error', 'tcp_error', 'tls_error', 'http_error',
          'incomplete_body', 'body_limit', 'not_checked'}


def require(value):
    if not value:
        raise ValueError('invalid input')


def url(value):
    if not isinstance(value, str) or not 0 < len(value) <= 2048 or any(ord(c) <= 32 for c in value):
        return False
    u = urlsplit(value)
    return u.scheme in ('http', 'https') and bool(u.hostname) and not u.username and u.password is None and not u.fragment and (u.port is None or 1 <= u.port <= 65535)


def mime(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+', value) is not None and len(value) <= 100


def restricted(value):
    return bool(re.search(r'(?<![\w-])(?:noindex|none)(?![\w-])', value, re.I))


class Markers(HTMLParser):
    CDATA_CONTENT_ELEMENTS = HTMLParser.CDATA_CONTENT_ELEMENTS + ('textarea', 'title', 'xmp', 'iframe', 'noembed', 'noframes')
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.head = False
        self.canonicals = []
        self.reasons = set()
        self.opaque = False

    def handle_starttag(self, tag, attrs):
        if self.opaque:
            return
        if tag == 'plaintext':
            self.opaque = True
            self.reasons.add('unsupported_context')
            return
        a = dict(attrs)
        if tag == 'head':
            self.head = True
        if tag == 'body':
            self.head = False
        if tag in ('meta', 'link', 'base') and len(a) != len(attrs):
            self.reasons.add('ambiguous_attributes')
        if tag == 'base':
            self.reasons.add('base_review')
        if tag == 'meta' and (a.get('name') or '').lower() in ('robots', 'googlebot'):
            if restricted(a.get('content') or ''):
                self.reasons.add('indexing_directive_marker')
        if tag == 'link' and 'canonical' in (a.get('rel') or '').lower().split():
            if self.head and not any(k in a for k in ('hreflang', 'lang', 'media', 'type')):
                self.canonicals.append(a.get('href'))
            else:
                self.reasons.add('canonical_ambiguous')

    def handle_startendtag(self, tag, attrs):
        if tag in self.CDATA_CONTENT_ELEMENTS or tag == 'plaintext':
            self.opaque = True
            self.reasons.add('unsupported_context')
            return
        super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == 'head':
            self.head = False


def check(expected, actual, body):
    require(isinstance(expected, dict) and set(expected) == {'url', 'mime', 'size', 'sha256', 'canonical'})
    require(isinstance(actual, dict) and set(actual) == {'url', 'stage', 'status', 'mime', 'x_robots_tag', 'link_headers'})
    require(url(expected['url']) and url(actual['url']) and mime(expected['mime']))
    require(expected['canonical'] is None or (expected['mime'] == 'text/html' and url(expected['canonical'])))
    require(type(expected['size']) is int and 0 <= expected['size'] <= LIMIT)
    require(isinstance(expected['sha256'], str) and re.fullmatch('[0-9a-f]{64}', expected['sha256']))
    require(isinstance(actual['stage'], str) and actual['stage'] in STAGES)
    status = actual['status']
    require(status is None or (type(status) is int and 100 <= status <= 599))
    require(actual['mime'] is None or mime(actual['mime']))
    for key in ('x_robots_tag', 'link_headers'):
        values = actual[key]
        require(values is None or (isinstance(values, list) and len(values) <= 32 and all(isinstance(x, str) and len(x) <= 2048 for x in values)))
    require(body is None or (isinstance(body, bytes) and len(body) <= LIMIT))
    fail, incomplete = [], []
    if actual['url'] != expected['url']:
        fail.append('url_mismatch')
    if status is not None and status != 200:
        fail.append('redirect_response' if 300 <= status < 400 else 'http_non200')
    if actual['stage'] != 'complete' or status is None:
        incomplete.append('response_unconfirmed')
    if actual['mime'] is None:
        incomplete.append('mime_unconfirmed')
    elif actual['mime'] != expected['mime']:
        fail.append('mime_mismatch')
    if body is None:
        incomplete.append('body_unavailable')
    elif actual['stage'] == 'complete':
        if len(body) != expected['size'] or hashlib.sha256(body).hexdigest() != expected['sha256']:
            fail.append('body_mismatch')
    result = {'delivery': 'fail' if fail else 'incomplete' if incomplete else 'pass',
              'reasons': fail+incomplete, 'page_markers': 'not_checked', 'indexing': 'not_checked'}
    if result['delivery'] != 'pass' or expected['mime'] != 'text/html':
        return result
    parser = Markers()
    try:
        parser.feed(body.decode('utf-8-sig'))
        parser.close()
    except (UnicodeError, ValueError):
        parser.reasons.add('html_unconfirmed')
    if len(parser.canonicals) > 1:
        parser.reasons.add('canonical_ambiguous')
    if expected['canonical'] is not None and parser.canonicals != [expected['canonical']]:
        parser.reasons.add('canonical_mismatch_or_missing')
    if actual['x_robots_tag'] is None or actual['link_headers'] is None:
        parser.reasons.add('headers_unconfirmed')
    if any(restricted(v) for v in (actual['x_robots_tag'] or [])):
        parser.reasons.add('indexing_directive_marker')
    if any(':' in v for v in (actual['x_robots_tag'] or [])):
        parser.reasons.add('robots_header_review')
    if actual['link_headers']:
        parser.reasons.add('link_header_review')
    result['page_markers'] = 'review' if parser.reasons else 'clear'
    result['reasons'] += sorted(parser.reasons)
    return result


def plain_path(value):
    return isinstance(value, str) and re.fullmatch(r'/[A-Za-z0-9_./~!+-]*', value) is not None


def robots_prefix(body, path):
    """Only the simple saved ASCII prefix-rule subset for Googlebot."""
    if not plain_path(path) or len(path) > 2048 or len(body) > 512000:
        return 'unknown'
    try:
        text = body.decode('utf-8-sig')
    except UnicodeError:
        return 'unknown'
    groups = []
    agents, rules = [], []
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        key, sep, value = line.partition(':')
        key, value = key.strip().lower(), value.strip()
        if not sep:
            return 'unknown'
        if key == 'sitemap':
            continue
        if key == 'user-agent':
            if value.lower() not in ('*', 'googlebot'):
                return 'unknown'
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif key in ('allow', 'disallow') and agents:
            if value and not plain_path(value):
                return 'unknown'
            rules.append((key, value))
        else:
            return 'unknown'
    if agents:
        groups.append((agents, rules))
    agent = 'googlebot' if any('googlebot' in a for a, _ in groups) else '*'
    matches = [(len(v), k == 'allow') for a, rr in groups if agent in a for k, v in rr if v and path.startswith(v)]
    return 'disallowed_by_saved_rules' if matches and not max(matches)[1] else 'allowed_by_saved_rules'


REDIRECT_STATUSES = {301, 302, 303, 307, 308}


def chain_text(value):
    return (isinstance(value, str) and 0 < len(value) <= 2048 and
            all(33 <= ord(c) <= 126 for c in value) and
            not any(c in value for c in '\\%#'))


def chain_url(value):
    require(chain_text(value))
    u = urlsplit(value)
    require(u.scheme in ('http', 'https') and
            re.fullmatch(r'[A-Za-z0-9.-]+(?::[0-9]+)?', u.netloc) and
            u.hostname and not u.username and u.password is None)
    port = u.port if u.port is not None else (443 if u.scheme == 'https' else 80)
    require(1 <= port <= 65535)
    path = u.path or '/'
    require(path.startswith('/') and not any(p in ('.', '..') for p in path.split('/')))
    return (u.scheme, u.hostname.lower(), port, path, u.query)


def check_redirect_chain(start, final, hops):
    """Check a saved same-origin chain; never make HTTP requests."""
    first, last = chain_url(start), chain_url(final)
    require(isinstance(hops, list))
    redirects = 0

    def result(status, reason):
        return {'status': status, 'reason': reason, 'redirects': redirects}

    if first[:3] != last[:3]:
        return result('fail', 'cross_origin')
    if len(hops) > 11:
        return result('fail', 'hop_limit')
    expected, seen = first, set()
    for i, hop in enumerate(hops):
        require(isinstance(hop, dict) and set(hop) == {'url', 'status', 'location'})
        key = chain_url(hop['url'])
        status, location = hop['status'], hop['location']
        require(status is None or (type(status) is int and 100 <= status <= 599))
        require(location is None or (isinstance(location, str) and len(location) <= 2048))
        if key[:3] != first[:3]:
            return result('fail', 'cross_origin')
        if key in seen:
            return result('fail', 'redirect_cycle')
        if key != expected:
            return result('fail', 'unexpected_hop')
        seen.add(key)
        if status is None:
            return result('incomplete', 'status_unconfirmed')
        if status not in REDIRECT_STATUSES:
            if i != len(hops)-1:
                return result('fail', 'extra_hop')
            if status != 200:
                return result('fail', 'terminal_non200')
            if key != last:
                return result('fail', 'unexpected_final')
            return result('pass', 'none')
        redirects += 1
        if redirects > 10:
            return result('fail', 'hop_limit')
        if not location:
            return result('incomplete', 'location_unconfirmed')
        require(chain_text(location))
        target = urlsplit(location)
        require(not (target.scheme or location.startswith('//')) or bool(target.netloc))
        expected = chain_url(urljoin(hop['url'], location))
        if expected[:3] != first[:3]:
            return result('fail', 'cross_origin')
        if expected in seen:
            return result('fail', 'redirect_cycle')
    return result('incomplete', 'terminal_unconfirmed')


def read(path, limit):
    with path.open('rb') as handle:
        value = handle.read(limit+1)
    require(len(value) <= limit)
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def load(path):
    return json.loads(read(path, 65536).decode('utf-8'), object_pairs_hook=unique)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('expected', type=Path)
    p.add_argument('actual', type=Path)
    p.add_argument('--body', type=Path)
    p.add_argument('--robots', type=Path, help='confirmed saved same-origin HTTP 200 robots.txt only')
    p.add_argument('--chain', type=Path, help='saved ordered GET response metadata only')
    p.add_argument('--start-url', help='independently expected initial URL for --chain')
    args = p.parse_args()
    try:
        require((args.chain is None) == (args.start_url is None))
        expected = load(args.expected)
        result = check(expected, load(args.actual), read(args.body, LIMIT) if args.body else None)
        if args.chain is not None:
            result['redirect_chain'] = check_redirect_chain(args.start_url, expected['url'], load(args.chain))
        u = urlsplit(expected['url'])
        result['robots'] = robots_prefix(read(args.robots, 512000), u.path or '/') if args.robots and not u.query else 'not_checked'
    except (OSError, ValueError, RecursionError):
        result = {'delivery': 'input_error', 'indexing': 'not_checked'}
    print(json.dumps(result, separators=(',', ':')))
    if result['delivery'] == 'pass' and args.chain is not None and result['redirect_chain']['status'] != 'pass':
        return 1
    return {'pass': 0, 'fail': 1, 'incomplete': 1, 'input_error': 2}[result['delivery']]


if __name__ == '__main__':
    raise SystemExit(main())
