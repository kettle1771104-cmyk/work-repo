"""Fixed local shell fixture for CI failure propagation; no remote operations."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(shutil.which('bash') and shutil.which('tee'), 'requires bash and tee')
class PipelineTests(unittest.TestCase):
    def test_failure_stops_following_step(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                ['bash', '--noprofile', '--norc', '-eo', 'pipefail', '-c',
                 '"$1" -c "raise AssertionError(\'fixture\')" | tee result.txt; touch promoted',
                 'fixture', sys.executable], cwd=temp, capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'AssertionError: fixture', result.stderr)
            self.assertFalse((Path(temp) / 'promoted').exists())

    def test_success_allows_following_step(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                ['bash', '--noprofile', '--norc', '-eo', 'pipefail', '-c',
                 '"$1" -c "print(\'fixture passed\')" | tee result.txt; touch promoted',
                 'fixture', sys.executable], cwd=temp, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0)
            self.assertTrue((Path(temp) / 'promoted').is_file())
            self.assertEqual((Path(temp) / 'result.txt').read_text().strip(), 'fixture passed')
