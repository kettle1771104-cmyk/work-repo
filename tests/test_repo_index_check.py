import tempfile
import unittest
from pathlib import Path
from tools.repo_index_check import check


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'AGENTS.md').write_bytes('入口\n'.encode('utf-8'))
        (self.root / 'guide.md').write_text('# Guide\n## Edit\n', encoding='utf-8')
        (self.root / 'code.py').write_text('def run():\n    pass\n', encoding='utf-8')
        (self.root / 'data.json').write_text('{"items": []}', encoding='utf-8')
        self.index = {'entrypoints': {'AGENTS.md': 8}, 'tasks': {'edit': [
            {'path': 'guide.md', 'heading': '## Edit'},
            {'path': 'code.py', 'symbol': 'run'},
            {'path': 'data.json', 'key': 'items'}]}}

    def codes(self):
        return [e['code'] for e in check(self.root, self.index)['errors']]

    def test_valid(self):
        r = check(self.root, self.index)
        self.assertEqual(r['status'], 'ok')
        self.assertEqual(r['entry_bytes'], 7)
        self.assertEqual(r['references'], 3)

    def test_utf8_budget(self):
        self.index['entrypoints']['AGENTS.md'] = 6
        self.assertIn('over_budget', self.codes())

    def test_missing_target(self):
        (self.root / 'guide.md').unlink()
        self.assertIn('missing_or_unreadable', self.codes())

    def test_missing_heading(self):
        self.index['tasks']['edit'][0]['heading'] = '## Missing'
        self.assertIn('selector_missing', self.codes())

    def test_nested_symbol_not_top_level(self):
        (self.root / 'code.py').write_text('class A:\n    def run(self):\n        pass\n')
        self.assertIn('selector_missing', self.codes())

    def test_nested_key_not_top_level(self):
        (self.root / 'data.json').write_text('{"nested":{"items":[]}}')
        self.assertIn('selector_missing', self.codes())

    def test_bad_utf8_and_json(self):
        (self.root / 'AGENTS.md').write_bytes(b'\xff')
        (self.root / 'data.json').write_text('{"items":1,"items":2}')
        self.assertEqual(self.codes().count('invalid_content'), 2)

    def test_unsafe_path(self):
        self.index['tasks']['edit'][0]['path'] = '../outside.md'
        self.assertIn('unsafe_path', self.codes())

    def test_symlink_rejected(self):
        (self.root / 'alias.md').symlink_to(self.root / 'guide.md')
        self.index['tasks']['edit'][0]['path'] = 'alias.md'
        self.assertIn('unsafe_path', self.codes())

    def test_large_selector_target(self):
        (self.root / 'guide.md').write_bytes(b'x' * (1024 * 1024 + 1))
        self.assertIn('size_limit', self.codes())

    def test_bad_contract(self):
        self.index['entrypoints']['AGENTS.md'] = True
        with self.assertRaises(ValueError):
            check(self.root, self.index)

    def test_git_case_alias_and_ambiguous_suffix(self):
        for name in ('.GIT/config','.Git/config','.git./config','.git /config','guide.md.','guide.md '):
            with self.subTest(name=name):
                self.index['tasks']['edit'][0]={'path':name}
                self.assertIn('unsafe_path',self.codes())
