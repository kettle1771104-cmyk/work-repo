import hashlib
import pathlib
import stat
import tempfile
import unittest
import warnings
import zipfile
from tools.artifact_verify import inspect_zip, VerifyError

class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=pathlib.Path(self.tmp.name)/'test.zip'
    def make(self, entries):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(self.path,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for name,data in entries: z.writestr(name,data)
    def test_valid(self):
        self.make([('dir/a.txt',b'abc'),('b.bin',b'\x00\x01')])
        result=inspect_zip(self.path)
        self.assertEqual(result['file_count'],2)
        self.assertEqual(result['total_bytes'],5)
        self.assertEqual(result['files'][0],{'path':'b.bin','size':2,'sha256':hashlib.sha256(b'\x00\x01').hexdigest()})
        self.assertFalse(result['manifest_verified'])
    def test_manifest_exact(self):
        self.make([('a',b'abc')])
        expected=[{'path':'a','size':3,'sha256':hashlib.sha256(b'abc').hexdigest()}]
        self.assertTrue(inspect_zip(self.path,expected=expected)['manifest_verified'])
        for bad in [[],[dict(expected[0],size=2)],[dict(expected[0],sha256='0'*64)],expected*2]:
            with self.subTest(bad=bad),self.assertRaises(VerifyError): inspect_zip(self.path,expected=bad)
    def test_unsafe_paths(self):
        for name in ['../bad','/absolute','C:/absolute','a\\b','a/../b','a//b','a/./b','CON.txt','trailing.','a:stream']:
            with self.subTest(name=name):
                self.make([(name,b'x')])
                with self.assertRaises(VerifyError): inspect_zip(self.path)
    def test_duplicates_and_case_collision(self):
        for names in [('a','a'),('A','a'),('A/x','a/y'),('a','a/x')]:
            with self.subTest(names=names):
                self.make([(n,b'x') for n in names])
                with self.assertRaises(VerifyError): inspect_zip(self.path)
    def test_symlink(self):
        entry=zipfile.ZipInfo('link'); entry.create_system=3; entry.external_attr=(stat.S_IFLNK|0o777)<<16
        self.make([(entry,b'../outside')])
        with self.assertRaises(VerifyError): inspect_zip(self.path)
    def test_limits(self):
        self.make([('a',b'a'*100),('b',b'b'*100)])
        for args in [dict(max_bytes=199),dict(max_files=1),dict(max_archive_bytes=10)]:
            with self.subTest(args=args),self.assertRaises(VerifyError): inspect_zip(self.path,**args)
    def test_corrupt(self):
        self.path.write_bytes(b'not a zip')
        with self.assertRaises(VerifyError): inspect_zip(self.path)
    def test_directories(self):
        self.make([('dir/',b''),('dir/a',b'abc')])
        self.assertEqual(inspect_zip(self.path)['file_count'],1)
