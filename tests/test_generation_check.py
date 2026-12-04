import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from tools.generation_check import check


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE).strip().decode()


def generate(root):
    # Fixed synthetic build, 1 MiB output, no external inputs or dependencies.
    raw = ('<!doctype html><p>' + 'x'*1048576 + '</p>\n').encode()
    (root/'out.html').write_bytes(raw)
    return raw


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        git(self.root, 'init', '-q')
        git(self.root, 'config', 'user.email', 'fixture@example.invalid')
        git(self.root, 'config', 'user.name', 'Fixture')
        git(self.root, 'config', 'core.autocrlf', 'false')
        (self.root/'source.txt').write_text('fixture', encoding='utf-8')
        git(self.root, 'add', 'source.txt')
        git(self.root, 'commit', '-qm', 'base')
        self.base = git(self.root, 'rev-parse', 'HEAD')
        raw = generate(self.root)
        self.expected = {'out.html': {'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}}
        self.assertEqual(generate(self.root), raw)
        self.head = self.commit()

    def commit(self):
        git(self.root, 'add', '--all')
        git(self.root, 'commit', '-qm', 'candidate')
        return git(self.root, 'rev-parse', 'HEAD')

    def verify(self, head=None, allowed=None):
        return check(self.root, self.base, head or self.head, self.expected, allowed or ['out.html'])

    def test_deterministic_generation_matches(self):
        self.assertEqual(self.verify()['status'], 'pass')

    def test_stale_output(self):
        (self.root/'out.html').write_bytes(b'stale')
        self.assertEqual(self.verify(self.commit())['status'], 'fail')

    def test_missing_output(self):
        (self.root/'out.html').unlink()
        self.assertEqual(self.verify(self.commit())['status'], 'fail')

    def test_unapproved_change(self):
        (self.root/'source.txt').write_text('unexpected')
        result = self.verify(self.commit())
        self.assertEqual(result['status'], 'fail')
        self.assertIn('unapproved_change', result['reasons'])

    def test_wrong_head(self):
        (self.root/'source.txt').write_text('new')
        self.commit()
        self.assertEqual(self.verify()['status'], 'fail')

    def test_uncommitted_output_change(self):
        (self.root/'out.html').write_bytes(b'local only')
        self.assertEqual(self.verify()['status'], 'fail')

    def test_symlink_not_output(self):
        (self.root/'out.html').unlink()
        (self.root/'out.html').symlink_to('source.txt')
        self.assertEqual(self.verify(self.commit())['status'], 'fail')

    def test_invalid_manifest(self):
        self.expected['../out.html'] = self.expected['out.html']
        with self.assertRaises(ValueError):
            self.verify()

    def test_bounded_receipt(self):
        self.assertLess(len(json.dumps(self.verify())), 512)

    def test_gitlink_change_not_hidden_by_ignore_config(self):
        git(self.root, 'update-index', '--add', '--cacheinfo', '160000,'+self.base+',vendor')
        git(self.root, 'commit', '-qm', 'initial gitlink')
        baseline = git(self.root, 'rev-parse', 'HEAD')
        git(self.root, 'update-index', '--cacheinfo', '160000,'+self.head+',vendor')
        git(self.root, 'commit', '-qm', 'updated gitlink')
        head = git(self.root, 'rev-parse', 'HEAD')
        git(self.root, 'config', 'diff.ignoreSubmodules', 'all')
        (self.root/'vendor').mkdir()
        self.assertEqual(git(self.root, 'status', '--porcelain', '--ignore-submodules=none'), '')
        result = check(self.root, baseline, head, self.expected, ['out.html'])
        self.assertIn('unapproved_change', result['reasons'])
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(check(self.root, baseline, head, self.expected, ['out.html', 'vendor'])['status'], 'pass')
