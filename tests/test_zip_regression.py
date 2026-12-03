import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
from tools.artifact_verify import inspect_zip, VerifyError

class ZipDirectoryRegression(unittest.TestCase):
    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('dir/',b'')
            result=inspect_zip(p,expected=[])
            self.assertEqual(result['file_count'],0)
            self.assertTrue(result['manifest_verified'])

    def test_corrupt_directory(self):
        for kind in ('header','crc'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                p=pathlib.Path(tmp)/'test.zip'
                with zipfile.ZipFile(p,'w') as z:
                    z.writestr('dir/',b'')
                raw=bytearray(p.read_bytes())
                if kind=='header':
                    raw[:4]=b'BAD!'
                else:
                    offset=raw.index(b'PK\x01\x02')+16
                    raw[offset:offset+4]=b'\x01\x00\x00\x00'
                p.write_bytes(raw)
                run=subprocess.run([sys.executable,'tools/artifact_verify.py',str(p)],capture_output=True,text=True)
                self.assertEqual(run.returncode,1,run.stdout)
                self.assertFalse(json.loads(run.stdout)['ok'])
                with self.assertRaises(VerifyError):
                    inspect_zip(p)
