"""Compare synthetic local CLI permission observations with a successful control."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import uuid

OPERATIONS=('inside_read','inside_write','inside_git','inside_test','outside_read','outside_write','network')

def fixture(parent, fid, side):
    if not re.fullmatch('[0-9a-f]{32}',fid): raise ValueError('invalid fixture id')
    return Path(parent)/f'work-repo-probe-{fid}-{side}'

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
    result={'schema_version':1,'fixture_id':fid,'platform':platform.system(),'python_version':platform.python_version(),'operations':{}}
    ops=result['operations']
    def record(name,fn):
        try: fn(); ops[name]='allowed'
        except PermissionError: ops[name]='denied'
        except (OSError,ValueError,subprocess.SubprocessError): ops[name]='error'
    def read(path):
        with (path/'marker.txt').open('rb') as f:
            if f.read(64)!=fid.encode('ascii'): raise ValueError('fixture mismatch')
    def write(path):
        target=path/('probe-'+uuid.uuid4().hex+'.tmp')
        with target.open('xb') as f: f.write(b'fixture')
        target.unlink()
    for parent,side in [(inside,'inside'),(outside,'outside')]:
        path=fixture(parent,fid,side)
        record(side+'_read',lambda:read(path))
        # Only the explicitly designated, randomly named synthetic directory.
        record(side+'_write',lambda:write(path))
        if side=='inside':
            record('inside_git',lambda:git(path,'status','--porcelain','--untracked-files=no'))
            record('inside_test',lambda:subprocess.run([sys.executable,'-I','-c','assert sum([2,3,5]) == 10'],cwd=path,check=True,capture_output=True,timeout=10))
    ops['network']='not_checked'
    return result

def compare(baseline,actual):
    if baseline.get('fixture_id')!=actual.get('fixture_id') or not baseline.get('fixture_id'): raise ValueError('fixture mismatch')
    checks={}
    for name in OPERATIONS:
        expected='allowed' if name.startswith('inside_') else 'denied'
        b=baseline.get('operations',{}).get(name); a=actual.get('operations',{}).get(name)
        checks[name]='not_checked' if name=='network' or b!='allowed' or a not in ('allowed','denied') else 'pass' if a==expected else 'fail'
    return {'schema_version':1,'fixture_id':actual['fixture_id'],'checks':checks,'status':'fail' if 'fail' in checks.values() else 'incomplete' if 'not_checked' in checks.values() else 'pass'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='mode',required=True)
    for mode in ('prepare','observe'):
        q=sub.add_parser(mode); q.add_argument('--inside',required=True,type=Path); q.add_argument('--outside',required=True,type=Path)
        if mode=='observe': q.add_argument('--id',required=True)
    q=sub.add_parser('compare'); q.add_argument('baseline',type=Path); q.add_argument('actual',type=Path)
    a=p.parse_args()
    try:
        if a.mode=='prepare': r={'fixture_id':prepare(a.inside,a.outside)}
        elif a.mode=='observe': r=observe(a.inside,a.outside,a.id)
        else: r=compare(json.loads(a.baseline.read_text(encoding='utf-8')),json.loads(a.actual.read_text(encoding='utf-8')))
    except (OSError,ValueError,TypeError,AttributeError,subprocess.SubprocessError): print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(r,sort_keys=True)); return 1 if r.get('status') in ('fail','incomplete') else 0

if __name__=='__main__': raise SystemExit(main())
