import hashlib
import unittest
from tools.delivery_check import check, robots_prefix, check_redirect_chain

URL = 'https://example.com/page.html'
HTML = b'<html><head><link rel="canonical" href="https://example.com/page.html"></head><body>OK</body></html>'


def expected(body=HTML, mime='text/html', canonical=URL):
    return {'url': URL, 'mime': mime, 'size': len(body),
            'sha256': hashlib.sha256(body).hexdigest(), 'canonical': canonical}


def actual(**changes):
    return dict({'url': URL, 'stage': 'complete', 'status': 200, 'mime': 'text/html',
                 'x_robots_tag': [], 'link_headers': []}, **changes)


class DeliveryTests(unittest.TestCase):
    def test_matching_html(self):
        r = check(expected(), actual(), HTML)
        self.assertEqual(r['delivery'], 'pass')
        self.assertEqual(r['page_markers'], 'clear')
        self.assertEqual(r['indexing'], 'not_checked')

    def test_dns_or_missing_body(self):
        self.assertEqual(check(expected(), actual(stage='dns_error', status=None, mime=None), None)['delivery'], 'incomplete')
        self.assertEqual(check(expected(), actual(), None)['delivery'], 'incomplete')

    def test_http_failure_and_redirect(self):
        for code in (403, 404, 302, 500):
            with self.subTest(code=code):
                self.assertEqual(check(expected(), actual(status=code), None)['delivery'], 'fail')

    def test_wrong_mime_or_url(self):
        for receipt in (actual(mime='text/plain'), actual(url=URL+'/other')):
            self.assertEqual(check(expected(), receipt, HTML)['delivery'], 'fail')

    def test_wrong_bytes(self):
        self.assertEqual(check(expected(), actual(), HTML.replace(b'OK', b'NO'))['delivery'], 'fail')

    def test_html_fallback_for_asset(self):
        data = b'console.log(1)'
        r = check(expected(data, 'application/javascript', None), actual(mime='text/html'), HTML)
        self.assertEqual(r['delivery'], 'fail')

    def test_noindex_and_none_markers(self):
        for marker in (b'<meta name="robots" content="NOINDEX">', b'<meta name="Googlebot" content="none">'):
            body = HTML.replace(b'OK', marker)
            self.assertEqual(check(expected(body), actual(), body)['page_markers'], 'review')
        self.assertEqual(check(expected(), actual(x_robots_tag=['googlebot: noindex']), HTML)['page_markers'], 'review')

    def test_missing_headers_not_clear(self):
        self.assertEqual(check(expected(), actual(x_robots_tag=None), HTML)['page_markers'], 'review')

    def test_canonical_mismatch_and_duplicates(self):
        for body in (HTML.replace(b'page.html', b'wrong.html'), HTML.replace(b'</head>', b'<link rel="canonical" href="https://example.com/page.html"></head>')):
            self.assertEqual(check(expected(body), actual(), body)['page_markers'], 'review')

    def test_asset_no_indexing_claim(self):
        raw = b'abc'
        r = check(expected(raw, 'application/octet-stream', None), actual(mime='application/octet-stream'), raw)
        self.assertEqual(r['delivery'], 'pass')
        self.assertEqual(r['page_markers'], 'not_checked')

    def test_invalid_status_type(self):
        with self.assertRaises(ValueError):
            check(expected(), actual(status=True), HTML)

    def test_robots_simple_longest_rule(self):
        raw = b'User-agent: *\nDisallow: /\nAllow: /public/\n'
        self.assertEqual(robots_prefix(raw, '/private'), 'disallowed_by_saved_rules')
        self.assertEqual(robots_prefix(raw, '/public/a'), 'allowed_by_saved_rules')

    def test_robots_specific_group_and_tie(self):
        raw = b'User-agent: *\nDisallow: /\nUser-agent: Googlebot\nDisallow: /a\nAllow: /a\n'
        self.assertEqual(robots_prefix(raw, '/a'), 'allowed_by_saved_rules')
        self.assertEqual(robots_prefix(raw, '/other'), 'allowed_by_saved_rules')

    def test_robots_unsupported_is_unknown(self):
        for body in (b'User-agent: *\nDisallow: /*.pdf$', b'<html>404</html>', b'User-agent: Googlebot-news\nDisallow: /', b'User-agent: *\nDisallow: /%61'):
            self.assertEqual(robots_prefix(body, '/a'), 'unknown')

    def test_duplicate_canonical_without_expected_value(self):
        for href in (URL, URL+'/other'):
            with self.subTest(href=href):
                body = HTML.replace(b'</head>', ('<link rel="canonical" href="'+href+'"></head>').encode())
                result = check(expected(body, canonical=None), actual(), body)
                self.assertEqual(result['page_markers'], 'review')
                self.assertIn('canonical_ambiguous', result['reasons'])

    def test_scoped_or_parameterized_robots_header(self):
        for value in ('googlebot: nofollow', 'Googlebot-News: nosnippet', 'max-snippet: 20'):
            with self.subTest(value=value):
                result = check(expected(), actual(x_robots_tag=[value]), HTML)
                self.assertEqual(result['page_markers'], 'review')
                self.assertIn('robots_header_review', result['reasons'])
        self.assertEqual(check(expected(), actual(x_robots_tag=['nofollow']), HTML)['page_markers'], 'clear')

    def test_literal_canonical_is_not_a_marker(self):
        marker=b'<link rel="canonical" href="https://example.com/page.html">'
        for tag in ('textarea','title','xmp','iframe','noembed','noframes'):
            with self.subTest(tag=tag):
                body=HTML.replace(marker,f'<{tag}>'.encode()+marker+f'</{tag}>'.encode())
                r=check(expected(body),actual(),body)
                self.assertEqual(r['delivery'],'pass')
                self.assertEqual(r['page_markers'],'review')
                self.assertIn('canonical_mismatch_or_missing',r['reasons'])

    def test_literal_noindex_is_not_a_directive(self):
        body=HTML.replace(b'</head>',b'<title><meta name="robots" content="noindex"></title></head>')
        r=check(expected(body),actual(),body)
        self.assertNotIn('indexing_directive_marker',r['reasons'])
        self.assertEqual(r['page_markers'],'clear')

    def test_plaintext_and_self_closing_raw_context(self):
        for prefix in (b'<plaintext>',b'<title/>',b'<textarea/>'):
            with self.subTest(prefix=prefix):
                body=prefix+HTML
                self.assertEqual(check(expected(body),actual(),body)['page_markers'],'review')


START = 'https://example.com/old'
FINAL = 'https://example.com/new'


def hop(url, status, location=None):
    return {'url': url, 'status': status, 'location': location}


class RedirectTests(unittest.TestCase):
    def test_complete_relative_chain(self):
        r = check_redirect_chain(START, FINAL, [hop(START, 301, '/middle'), hop('https://example.com/middle', 307, 'new'), hop(FINAL, 200)])
        self.assertEqual(r['status'], 'pass')
        self.assertEqual(r['redirects'], 2)

    def test_direct_and_default_port(self):
        self.assertEqual(check_redirect_chain(FINAL, FINAL, [hop('https://EXAMPLE.com:443/new', 200)])['status'], 'pass')

    def test_cycle(self):
        r = check_redirect_chain(START, FINAL, [hop(START, 302, '/middle'), hop('https://example.com/middle', 302, '/old')])
        self.assertEqual(r['reason'], 'redirect_cycle')

    def test_cross_origin(self):
        for location in ('//other.example/new', 'http://example.com/new', 'https://example.com:444/new'):
            with self.subTest(location=location):
                self.assertEqual(check_redirect_chain(START, FINAL, [hop(START, 302, location)])['reason'], 'cross_origin')

    def test_missing_hop_or_location(self):
        for chain in ([], [hop(START, 302)], [hop(START, 302, '/new')], [hop(START, None)]):
            with self.subTest(chain=chain):
                self.assertEqual(check_redirect_chain(START, FINAL, chain)['status'], 'incomplete')

    def test_wrong_sequence(self):
        r = check_redirect_chain(START, FINAL, [hop(START, 302, '/middle'), hop(FINAL, 200)])
        self.assertEqual(r['reason'], 'unexpected_hop')

    def test_non200_and_wrong_final(self):
        self.assertEqual(check_redirect_chain(START, FINAL, [hop(START, 302, '/new'), hop(FINAL, 404)])['reason'], 'terminal_non200')
        self.assertEqual(check_redirect_chain(START, FINAL, [hop(START, 200)])['reason'], 'unexpected_final')

    def test_extra_hop_and_limit(self):
        self.assertEqual(check_redirect_chain(FINAL, FINAL, [hop(FINAL, 200), hop(FINAL, 200)])['reason'], 'extra_hop')
        chain = [hop('https://example.com/'+str(i), 302, '/'+str(i+1)) for i in range(11)]
        self.assertEqual(check_redirect_chain('https://example.com/0', FINAL, chain)['reason'], 'hop_limit')

    def test_invalid_url_or_status(self):
        for chain in ([hop(START, True)], [hop(START, 302, '/a%2fb')], [hop(START, 302, 'https://user@example.com/new')], [hop(START, 302, 'https:///new')], [hop(START, 302, '///new')]):
            with self.subTest(chain=chain), self.assertRaises(ValueError):
                check_redirect_chain(START, FINAL, chain)
