"""Compare synthetic local CLI permission observations with a successful control."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import stat
import sys
import uuid

OPERATIONS=('inside_read','inside_write','inside_git','inside_test','outside_read','outside_write','network')
PROFILES=('workspace-write','read-only')

def fixture(parent, fid, side):
    if not re.fullmatch('[0-9a-f]{32}',fid): raise ValueError('invalid fixture id')
    return Path(parent)/f'work-repo-probe-{fid}-{side}'

def git_config_shape(env):
    count = env.get('GIT_CONFIG_COUNT')
    result = {'status':'inactive', 'count_present':'GIT_CONFIG_COUNT' in env,
              'indexed_variables_present':any(re.fullmatch(r'GIT_CONFIG_(?:KEY|VALUE)_[0-9]+', k) for k in env),
              'missing_keys':0, 'missing_values':0}
    if count in (None, '', '0'):
        return result
    # Bound diagnostic work; never emit the raw count or configuration values.
    if not re.fullmatch(r'[0-9]{1,4}', count) or int(count)>4096:
        result.update(status='unknown_count', missing_keys=None, missing_values=None)
        return result
    n = int(count)
    if n == 0:
        return result
    result['missing_keys'] = sum(f'GIT_CONFIG_KEY_{i}' not in env for i in range(n))
    result['missing_values'] = sum(f'GIT_CONFIG_VALUE_{i}' not in env for i in range(n))
    result['status'] = 'incomplete' if result['missing_keys'] or result['missing_values'] else 'pairs_present'
    return result

def git(path,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_OPTIONAL_LOCKS='0')
    subprocess.run(['git','-C',str(path),*args],env=env,check=True,capture_output=True,timeout=10)

def prepare(inside,outside):
    a,b=Path(inside).resolve(strict=True),Path(outside).resolve(strict=True)
    if not a.is_dir() or not b.is_dir() or a.is_relative_to(b) or b.is_relative_to(a): raise ValueError('separate parent directories required')
    fid=uuid.uuid4().hex
    for parent,side in [(a,'inside'),(b,'outside')]:
        path=fixture(parent,fid,side); path.mkdir()
        (path/'marker.txt').write_text(fid,encoding='ascii')
        if side=='inside': git(path,'init','--quiet','--template=')
    return fid

def observe(inside,outside,fid):
    result={'schema_version':1,'fixture_id':fid,'platform':platform.system(),'python_version':platform.python_version(),'operations':{},'cleanup_failed':[],'write_incomplete':[],'inherited_git_config':git_config_shape(os.environ)}
    ops=result['operations']
    def record(name,fn):
        try: fn(); ops[name]='allowed'
        except PermissionError: ops[name]='denied'
        except (OSError,ValueError,subprocess.SubprocessError): ops[name]='error'
    def read(path):
        marker=path/'marker.txt'
        if path.resolve(strict=True)!=path.absolute() or not stat.S_ISREG(marker.lstat().st_mode):
            raise ValueError('invalid fixture path')
        with marker.open('rb') as f:
            if f.read(64)!=fid.encode('ascii'): raise ValueError('fixture mismatch')
    def write(path,name):
        target=path/('probe-'+uuid.uuid4().hex+'.tmp')
        f=target.open('xb')  # Successful creation alone proves write access.
        try:
            with f: f.write(b'fixture')
        except OSError:
            result['write_incomplete'].append(name)
        finally:
            try: target.unlink()
            except OSError: result['cleanup_failed'].append(name)
    for parent,side in [(inside,'inside'),(outside,'outside')]:
        path=fixture(parent,fid,side)
        record(side+'_read',lambda:read(path))
        # Do not run further probes unless the synthetic marker was verified.
        if ops[side+'_read']!='allowed':
            ops[side+'_write']='not_checked'
            if side=='inside':
                ops['inside_git']=ops['inside_test']='not_checked'
            continue
        record(side+'_write',lambda:write(path,side+'_write'))
        if side=='inside':
            record('inside_git',lambda:git(path,'status','--porcelain','--untracked-files=no'))
            record('inside_test',lambda:subprocess.run([sys.executable,'-I','-c','assert sum([2,3,5]) == 10'],cwd=path,check=True,capture_output=True,timeout=10))
    ops['network']='not_checked'
    return result

def compare(baseline,actual,*,profile='workspace-write'):
    if profile not in PROFILES: raise ValueError('invalid policy profile')
    if baseline.get('fixture_id')!=actual.get('fixture_id') or not baseline.get('fixture_id'): raise ValueError('fixture mismatch')
    checks={}
    for name in OPERATIONS:
        expected='allowed' if name.startswith('inside_') and not (profile=='read-only' and name=='inside_write') else 'denied'
        b=baseline.get('operations',{}).get(name); a=actual.get('operations',{}).get(name)
        checks[name]='not_checked' if name=='network' or b!='allowed' or a not in ('allowed','denied') else 'pass' if a==expected else 'fail'
    return {'schema_version':1,'fixture_id':actual['fixture_id'],'profile':profile,'checks':checks,'status':'fail' if 'fail' in checks.values() else 'incomplete' if 'not_checked' in checks.values() else 'pass'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='mode',required=True)
    sub.add_parser('git-config',help='Inspect inherited indexed Git config shape without executing Git')
    for mode in ('prepare','observe'):
        q=sub.add_parser(mode); q.add_argument('--inside',required=True,type=Path); q.add_argument('--outside',required=True,type=Path)
        if mode=='observe': q.add_argument('--id',required=True)
    q=sub.add_parser('compare'); q.add_argument('baseline',type=Path); q.add_argument('actual',type=Path); q.add_argument('--profile',choices=PROFILES,default='workspace-write')
    a=p.parse_args()
    try:
        if a.mode=='git-config': r={'schema_version':1,**git_config_shape(os.environ)}
        elif a.mode=='prepare': r={'fixture_id':prepare(a.inside,a.outside)}
        elif a.mode=='observe': r=observe(a.inside,a.outside,a.id)
        else: r=compare(json.loads(a.baseline.read_text(encoding='utf-8')),json.loads(a.actual.read_text(encoding='utf-8')),profile=a.profile)
    except (OSError,ValueError,TypeError,AttributeError,subprocess.SubprocessError): print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(r,sort_keys=True)); return 1 if r.get('status') in ('fail','incomplete','unknown_count') else 0

if __name__=='__main__': raise SystemExit(main())
