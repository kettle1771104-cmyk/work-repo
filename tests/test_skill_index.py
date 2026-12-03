import json
import pathlib
import tempfile
import unittest
import zipfile
from tools.sync_skill_index import render, package, check

TEMPLATE = '---\nname: work-repo-selector\ndescription: Use when blocked.\n---\n\n{{CATALOG}}\n'
CATALOG = '# Tools\n\n| ID | Use / boundary | Environment; evidence | Guide |\n|---|---|---|---|\n| example | verify | local | docs/example.md |\n'

class IndexTests(unittest.TestCase):
    def test_deterministic(self):
        output = render(TEMPLATE, CATALOG)
        self.assertIn('| example | verify | local | docs/example.md |', output)
        self.assertEqual(output, render(TEMPLATE, CATALOG))
        self.assertNotIn('{{CATALOG}}', output)
    def test_catalog_change(self):
        self.assertNotEqual(render(TEMPLATE,CATALOG),render(TEMPLATE,CATALOG.replace('verify','inspect')))
    def test_invalid_template(self):
        for invalid in ['',TEMPLATE+TEMPLATE]:
            with self.assertRaises(ValueError): render(invalid,CATALOG)
    def test_check_stale(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'skill.md'
            self.assertFalse(check(p,'expected'))
            p.write_text('old',encoding='utf-8'); self.assertFalse(check(p,'expected'))
            p.write_text('expected',encoding='utf-8'); self.assertTrue(check(p,'expected'))
    def test_package_preserves_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d); (p/'.codex-plugin').mkdir()
            original={'name':'work-repo-selector','version':'0.1.0','description':'unchanged','author':{'name':'synthetic'},'extensions':{'com.openai':{'interface':{'defaultPrompt':['a','b']}}}}
            overlay={'name':'work-repo-selector','version':'0.1.0','interface':{'defaultPrompt':['a','b']}}
            (p/'plugin.json').write_text(json.dumps(original)); (p/'.codex-plugin/plugin.json').write_text(json.dumps(overlay))
            out=p/'update.zip'; skill=render(TEMPLATE,CATALOG); package(p,out,skill)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(set(z.namelist()),{'plugin.json','.codex-plugin/plugin.json','skills/work-repo-selector/SKILL.md'})
                self.assertEqual(json.loads(z.read('plugin.json')),dict(original,version='0.1.1'))
                self.assertEqual(json.loads(z.read('.codex-plugin/plugin.json')),dict(overlay,version='0.1.1'))
                self.assertEqual(z.read('skills/work-repo-selector/SKILL.md').decode(),skill)
    def test_package_rejects_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d); (p/'.codex-plugin').mkdir()
            (p/'plugin.json').write_text(json.dumps({'name':'work-repo-selector','version':'0.1.0'})); (p/'.codex-plugin/plugin.json').write_text(json.dumps({'name':'other','version':'0.1.0'}))
            with self.assertRaises(ValueError): package(p,p/'update.zip',render(TEMPLATE,CATALOG))
            self.assertFalse((p/'update.zip').exists())
