import json
import tempfile
import unittest
from pathlib import Path
from tools.asset_check import inspect

class Assets(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)/'dist'; self.root.mkdir()
        self.put('index.html','<script src="js/app.js?v=1"></script><link rel="stylesheet" href="/a.css">')
        self.put('js/app.js','console.log(1)'); self.put('a.css','body {}')
        self.put('model/model.json',json.dumps({'weightsManifest':[{'paths':['weights.bin'],'weights':[]}]})); self.put('model/weights.bin',b'abc')
    def put(self,path,data):
        p=self.root/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data.encode() if isinstance(data,str) else data)
    def run_check(self): return inspect(self.root,'index.html',['model/model.json'])
    def test_complete(self):
        r=self.run_check(); self.assertEqual(r['status'],'ok'); self.assertEqual(r['checked'],5)
    def test_missing_script(self):
        (self.root/'js/app.js').unlink(); self.assertEqual(self.run_check()['findings']['missing'],1)
    def test_empty_weight(self):
        self.put('model/weights.bin',b''); self.assertEqual(self.run_check()['findings']['empty'],1)
    def test_bad_manifest(self):
        self.put('model/model.json','<html>fallback</html>'); self.assertEqual(self.run_check()['findings']['invalid_manifest'],1)
    def test_external(self):
        self.put('index.html','<script src="https://other.example/x.js"></script>'); self.assertEqual(self.run_check()['status'],'review'); self.assertEqual(self.run_check()['findings']['external'],1)
    def test_symlink(self):
        (self.root/'js/app.js').unlink(); outside=self.root.parent/'secret'; outside.write_text('secret'); (self.root/'js/app.js').symlink_to(outside); self.assertEqual(self.run_check()['findings']['unsafe_path'],1)
    def test_fallback(self):
        self.put('js/app.js','<!doctype html><html>error</html>'); self.assertEqual(self.run_check()['findings']['html_fallback'],1)
    def test_ambiguous(self):
        self.put('index.html','<base href="/sub/"><script src="a.js"></script>'); self.assertEqual(self.run_check()['findings']['unsupported_base'],1)
    def test_encoded_traversal(self):
        self.put('model/model.json',json.dumps({'weightsManifest':[{'paths':['%2e%2e/secret'],'weights':[]}]})); self.assertEqual(self.run_check()['findings']['unsafe_path'],1)
    def test_invalid_manifest_structure(self):
        self.put('model/model.json','{"weightsManifest":[]}'); self.assertEqual(self.run_check()['findings']['invalid_manifest'],1)
    def test_bom_fallback_script(self):
        self.put('js/app.js',b'\xef\xbb\xbf<!DOCTYPE html><html>error</html>')
        r=self.run_check(); self.assertEqual(r['status'],'error'); self.assertEqual(r['findings'].get('html_fallback'),1)
    def test_bom_fallback_weight(self):
        self.put('model/weights.bin',b'\xef\xbb\xbf \n<html>error</html>')
        r=self.run_check(); self.assertEqual(r['status'],'error'); self.assertEqual(r['findings'].get('html_fallback'),1)
    def test_trailing_slash_script(self):
        self.put('index.html','<script src="/js/app.js/?v=1"></script>')
        r=self.run_check(); self.assertEqual(r['status'],'error'); self.assertEqual(r['findings'].get('unsafe_path'),1)
    def test_trailing_slash_weight(self):
        self.put('model/model.json',json.dumps({'weightsManifest':[{'paths':['weights.bin/'],'weights':[]}]}))
        r=self.run_check(); self.assertEqual(r['status'],'error'); self.assertEqual(r['findings'].get('unsafe_path'),1)
    def test_valid_bom_script(self):
        self.put('js/app.js',b'\xef\xbb\xbfconsole.log(1)')
        self.assertEqual(self.run_check()['status'],'ok')

    def test_duplicate_asset_attributes(self):
        for html in ('<script src="missing.js" src="js/app.js"></script>',
                     '<link rel="stylesheet" href="missing.css" href="a.css">',
                     '<link rel="stylesheet" rel="alternate" href="missing.css">',
                     '<base href="/x/" href="/"><script src="js/app.js"></script>'):
            with self.subTest(html=html):
                r=self.run_html(html); self.assertNotEqual(r['status'],'ok')
                self.assertIn('ambiguous_attributes',r['findings'])

    def run_html(self,html):
        self.put('index.html',html); return self.run_check()

    def test_duplicate_manifest_keys(self):
        for raw in ('{"weightsManifest":[{"paths":["missing.bin"],"paths":["weights.bin"]}]}',
                    '{"weightsManifest":[],"weightsManifest":[{"paths":["weights.bin"]}]}'):
            with self.subTest(raw=raw):
                self.put('model/model.json',raw)
                self.assertIn('invalid_manifest',self.run_check()['findings'])

    def test_literal_asset_markup(self):
        for tag in ('textarea','title','xmp','iframe','noembed','noframes'):
            with self.subTest(tag=tag):
                r=self.run_html(f'<{tag}><script src="missing.js"></script></{tag}><script src="js/app.js"></script>')
                self.assertEqual(r['status'],'ok')
                self.assertNotIn('missing',r['findings'])
                self.assertTrue(any(x['path']=='js/app.js' for x in r['files']))

    def test_plaintext_is_ambiguous(self):
        r=self.run_html('<plaintext><script src="js/app.js"></script>')
        self.assertNotEqual(r['status'],'ok')
        self.assertFalse(any(x['path']=='js/app.js' for x in r['files']))
