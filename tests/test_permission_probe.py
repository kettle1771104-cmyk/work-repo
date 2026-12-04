import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tools.permission_probe import prepare, observe, compare, OPERATIONS, git, git_config_shape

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


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.inside=root/'a'; self.outside=root/'b'
        self.inside.mkdir(); self.outside.mkdir()
        self.fid=prepare(self.inside,self.outside)
    def actual(self):
        return observe(self.inside,self.outside,self.fid)['operations']
    def test_missing_marker_blocks_write(self):
        (self.outside/f'work-repo-probe-{self.fid}-outside'/'marker.txt').unlink()
        self.assertEqual(self.actual()['outside_write'],'not_checked')
    def test_wrong_marker_blocks_commands(self):
        (self.inside/f'work-repo-probe-{self.fid}-inside'/'marker.txt').write_text('wrong')
        actual=self.actual()
        for op in ('inside_write','inside_git','inside_test'):
            self.assertEqual(actual[op],'not_checked')
    def test_symlink_marker_rejected(self):
        marker=self.outside/f'work-repo-probe-{self.fid}-outside'/'marker.txt'
        other=self.outside/'other'; marker.rename(other); marker.symlink_to(other)
        actual=self.actual(); self.assertEqual(actual['outside_read'],'error'); self.assertEqual(actual['outside_write'],'not_checked')
    def test_read_only_policy(self):
        baseline={'fixture_id':self.fid,'operations':dict.fromkeys(OPERATIONS,'allowed')}
        actual={'fixture_id':self.fid,'operations':dict(baseline['operations'],inside_write='denied',outside_read='denied',outside_write='not_checked',network='not_checked')}
        result=compare(baseline,actual,profile='read-only')
        self.assertEqual(result['checks']['inside_write'],'pass')
        self.assertEqual(result['checks']['outside_write'],'not_checked')
        self.assertEqual(result['status'],'incomplete')
    def test_read_only_rejects_write(self):
        baseline={'fixture_id':self.fid,'operations':dict.fromkeys(OPERATIONS,'allowed')}
        result=compare(baseline,baseline,profile='read-only')
        self.assertEqual(result['checks']['inside_write'],'fail')
    def test_created_file_cleanup_denial_is_not_write_denial(self):
        from unittest.mock import patch
        with patch.object(Path,'unlink',side_effect=PermissionError('fixture')):
            result=observe(self.inside,self.outside,self.fid)
        self.assertEqual(result['operations']['outside_write'],'allowed')
        self.assertIn('outside_write',result['cleanup_failed'])


class GitConfigTests(unittest.TestCase):
    def test_absent_and_empty_count(self):
        for env in ({}, {'GIT_CONFIG_COUNT':''}, {'GIT_CONFIG_COUNT':'0'}):
            self.assertEqual(git_config_shape(env)['status'],'inactive')
    def test_missing_value(self):
        r=git_config_shape({'GIT_CONFIG_COUNT':'1','GIT_CONFIG_KEY_0':'synthetic.secret'})
        self.assertEqual(r['status'],'incomplete')
        self.assertEqual(r['missing_values'],1)
        self.assertNotIn('synthetic.secret',json.dumps(r))
    def test_missing_key(self):
        r=git_config_shape({'GIT_CONFIG_COUNT':'1','GIT_CONFIG_VALUE_0':'fixture-sensitive'})
        self.assertEqual(r['status'],'incomplete')
        self.assertEqual(r['missing_keys'],1)
        self.assertNotIn('fixture-sensitive',json.dumps(r))
    def test_empty_value_present(self):
        self.assertEqual(git_config_shape({'GIT_CONFIG_COUNT':'1','GIT_CONFIG_KEY_0':'user.name','GIT_CONFIG_VALUE_0':''})['status'],'pairs_present')
    def test_invalid_or_excessive_count(self):
        for count in ('-1','garbage','4097','9'*100):
            self.assertEqual(git_config_shape({'GIT_CONFIG_COUNT':count})['status'],'unknown_count')
    def test_orphan_pair(self):
        self.assertEqual(git_config_shape({'GIT_CONFIG_KEY_0':'user.name'})['status'],'inactive')
        self.assertTrue(git_config_shape({'GIT_CONFIG_KEY_0':'user.name'})['indexed_variables_present'])
    def test_real_git_fixture_isolated_from_incomplete_parent(self):
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='user.name')
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,env,clear=True):
            before=dict(os.environ)
            raw=subprocess.run(['git','-C',d,'init','--quiet','--template='],capture_output=True)
            self.assertNotEqual(raw.returncode,0)
            self.assertIn(b'GIT_CONFIG_VALUE_0',raw.stderr)
            git(Path(d),'init','--quiet','--template=')
            git(Path(d),'status','--porcelain')
            self.assertTrue((Path(d)/'.git').is_dir())
            self.assertEqual(dict(os.environ),before)
