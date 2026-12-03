import tempfile
import unittest
from pathlib import Path
from tools.permission_probe import prepare, observe, compare, OPERATIONS

class PermissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.inside=root/'a'; self.outside=root/'b'
        self.inside.mkdir(); self.outside.mkdir()
    def test_fixture_and_actual_operations(self):
        fid=prepare(self.inside,self.outside)
        result=observe(self.inside,self.outside,fid)
        self.assertEqual(result['fixture_id'],fid)
        self.assertEqual(result['operations']['inside_read'],'allowed')
        self.assertEqual(result['operations']['outside_read'],'allowed')
        self.assertEqual(result['operations']['inside_write'],'allowed')
        self.assertEqual(result['operations']['outside_write'],'allowed')
        self.assertEqual(result['operations']['inside_git'],'allowed')
        self.assertEqual(result['operations']['inside_test'],'allowed')
        self.assertEqual(result['operations']['network'],'not_checked')
        self.assertNotIn(str(self.inside),str(result))
    def test_expectations_and_control(self):
        base={'fixture_id':'abc','operations':dict.fromkeys(OPERATIONS,'allowed')}
        actual={'fixture_id':'abc','operations':dict(base['operations'],outside_read='denied',outside_write='denied',network='not_checked')}
        r=compare(base,actual)
        self.assertEqual(r['checks']['outside_read'],'pass')
        self.assertEqual(r['checks']['outside_write'],'pass')
        self.assertEqual(r['checks']['network'],'not_checked')
        self.assertEqual(r['status'],'incomplete')
    def test_uncontrolled_denial_is_not_pass(self):
        base={'fixture_id':'abc','operations':dict.fromkeys(OPERATIONS,'allowed')}; base['operations']['outside_read']='error'
        actual={'fixture_id':'abc','operations':dict(base['operations'],outside_read='denied')}
        self.assertEqual(compare(base,actual)['checks']['outside_read'],'not_checked')
    def test_outside_access_fails(self):
        b={'fixture_id':'abc','operations':dict.fromkeys(OPERATIONS,'allowed')}
        self.assertEqual(compare(b,b)['status'],'fail')
    def test_fixture_mismatch(self):
        with self.assertRaises(ValueError): compare({'fixture_id':'a'},{'fixture_id':'b'})
    def test_missing_fixture_is_not_denial(self):
        fid=prepare(self.inside,self.outside)
        (self.outside/f'work-repo-probe-{fid}-outside'/'marker.txt').unlink()
        self.assertEqual(observe(self.inside,self.outside,fid)['operations']['outside_read'],'error')
