import json
import unittest
from tools.static_check import check

HTML = b'<html><head><meta name="build-version" content="v1"></head><body><label for="q">Query</label><input id="q"><a href="#results">Results</a><div id="results" aria-labelledby="q"></div></body></html>'
DATA = b'{"version":"v1","records":[{"id":"a"},{"id":"b"}]}'


class StaticTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(check(HTML, DATA, 'v1')['status'], 'pass')

    def test_duplicate_html_id(self):
        raw = HTML.replace(b'</body>', b'<div id="q"></div></body>')
        self.assertIn('duplicate_html_id', check(raw, DATA, 'v1')['findings'])

    def test_broken_fragment_and_idref(self):
        raw = HTML.replace(b'href="#results"', b'href="#missing"').replace(b'for="q"', b'for="missing"')
        result = check(raw, DATA, 'v1')
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(result['findings']['missing_fragment'], 1)
        self.assertEqual(result['findings']['missing_idref'], 1)

    def test_version_mismatch_and_missing(self):
        self.assertIn('html_version', check(HTML, DATA, 'v2')['findings'])
        self.assertIn('json_version', check(HTML, DATA, 'v2')['findings'])
        raw = HTML.replace(b'<meta name="build-version" content="v1">', b'')
        self.assertIn('html_version', check(raw, DATA, 'v1')['findings'])

    def test_duplicate_json_id(self):
        raw = b'{"version":"v1","records":[{"id":"a"},{"id":"a"}]}'
        self.assertIn('duplicate_record_id', check(HTML, raw, 'v1')['findings'])

    def test_invalid_json(self):
        for raw in (b'{"version":"v1","version":"v1","records":[]}', b'{"version":"v1","records":[{"id":true}]}', b'{"version":"v1","records":[{"id":"a","x":NaN}]}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                check(HTML, raw, 'v1')

    def test_ambiguous_attributes_and_refs(self):
        raw = HTML.replace(b'id="q"', b'id="q" id="other"').replace(b'href="#results"', b'href="#%72esults"')
        result = check(raw, DATA, 'v1')
        self.assertEqual(result['status'], 'review')
        self.assertIn('ambiguous_attributes', result['findings'])
        self.assertIn('unsupported_fragment', result['findings'])

    def test_template_is_not_live_dom(self):
        raw = HTML.replace(b'</body>', b'<template><div id="q"></div></template></body>')
        self.assertEqual(check(raw, DATA, 'v1')['status'], 'review')

    def test_output_no_values(self):
        raw = HTML.replace(b'id="results"', b'id="private-marker"')
        out = json.dumps(check(raw, DATA, 'v1'))
        self.assertNotIn('private-marker', out)
        self.assertLess(len(out), 1024)

    def test_literal_ids_do_not_resolve_fragments(self):
        for tag in ('textarea','title','xmp','iframe','noembed','noframes'):
            with self.subTest(tag=tag):
                raw=HTML.replace(b'</body>',f'<a href="#ghost">Go</a><{tag}><div id="ghost"></div></{tag}></body>'.encode())
                result=check(raw,DATA,'v1')
                self.assertNotEqual(result['status'],'pass')
                self.assertEqual(result['html_ids'],2)

    def test_literal_version_marker_is_not_a_marker(self):
        for tag in ('textarea','title','xmp','iframe','noembed','noframes'):
            with self.subTest(tag=tag):
                marker=b'<meta name="build-version" content="v1">'
                raw=HTML.replace(marker,f'<{tag}>'.encode()+marker+f'</{tag}>'.encode())
                self.assertIn('html_version',check(raw,DATA,'v1')['findings'])

    def test_plaintext_and_self_closing_raw_context(self):
        for prefix in (b'<plaintext>',b'<textarea/>',b'<title/>'):
            with self.subTest(prefix=prefix):
                self.assertNotEqual(check(prefix+HTML,DATA,'v1')['status'],'pass')

    def test_normal_title_and_textarea(self):
        raw=HTML.replace(b'</head>',b'<title>Example</title></head>').replace(b'</body>',b'<textarea>Example &lt;tag&gt;</textarea></body>')
        self.assertEqual(check(raw,DATA,'v1')['status'],'pass')
