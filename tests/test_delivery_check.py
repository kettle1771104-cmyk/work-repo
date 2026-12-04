import hashlib
import unittest
from tools.delivery_check import check, robots_prefix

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
