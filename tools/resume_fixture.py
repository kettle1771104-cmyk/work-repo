"""Synthetic transactional checkpoint fixture. Never executes external jobs."""
import argparse
import json
from pathlib import Path
import re
import sqlite3

STEPS = ('prepare', 'verify')


def run_fixture(path, run_id, target_sha, *, simulate=None):
    if not re.fullmatch('[0-9a-f]{32}', run_id) or not re.fullmatch('[0-9a-f]{40}', target_sha) or simulate not in (None, 'interrupt', 'error'):
        raise ValueError('invalid fixture parameters')
    result = {'schema_version': 1, 'run_id': run_id, 'target_sha': target_sha,
              'status': 'unknown', 'completed_steps': [], 'executed_steps': [], 'next_step': None}
    conn = None
    try:
        conn = sqlite3.connect(Path(path), timeout=2, isolation_level=None)
        while True:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('CREATE TABLE IF NOT EXISTS identity (id INTEGER PRIMARY KEY CHECK(id=1), run_id TEXT NOT NULL, sha TEXT NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS receipts (position INTEGER PRIMARY KEY, step TEXT NOT NULL, value INTEGER NOT NULL)')
            identity = conn.execute('SELECT run_id, sha FROM identity WHERE id=1').fetchone()
            rows = conn.execute('SELECT position,step,value FROM receipts ORDER BY position').fetchall()
            if identity is None and not rows:
                conn.execute('INSERT INTO identity VALUES (1,?,?)', (run_id,target_sha))
            elif identity != (run_id,target_sha):
                conn.rollback(); result['status']='identity_mismatch'; return result
            expected = [(0,'prepare',10),(1,'verify',10)]
            if rows != expected[:len(rows)] or len(rows)>len(STEPS):
                conn.rollback(); result['status']='invalid_checkpoint'; return result
            done = [r[1] for r in rows]
            result['completed_steps'] = done
            if len(done)==len(STEPS):
                conn.commit(); result.update(status='completed' if result['executed_steps'] else 'already_completed',next_step=None); return result
            step = STEPS[len(done)]
            result['next_step']=step
            try:
                if step=='verify' and simulate=='interrupt': raise KeyboardInterrupt()
                if step=='verify' and simulate=='error': raise ValueError('synthetic failure')
                value = sum((2,3,5)) if step=='prepare' else rows[0][2]
                if value!=10: raise ValueError('fixture mismatch')
                conn.execute('INSERT INTO receipts VALUES (?,?,?)',(len(done),step,value))
                conn.commit()
            except (KeyboardInterrupt, ValueError) as exc:
                conn.rollback(); result['status']='interrupted' if isinstance(exc,KeyboardInterrupt) else 'step_error'; return result
            result['executed_steps'].append(step)
    except sqlite3.Error:
        # An ambiguous storage failure must never yield permission to retry.
        result.update(status='storage_error',next_step=None)
        return result
    finally:
        if conn is not None: conn.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path); parser.add_argument('--run-id',required=True); parser.add_argument('--sha',required=True)
    parser.add_argument('--simulate',choices=('interrupt','error'))
    args=parser.parse_args()
    try: result=run_fixture(args.database,args.run_id,args.sha,simulate=args.simulate)
    except ValueError: print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(result,sort_keys=True)); return 0 if result['status'] in ('completed','already_completed') else 1

if __name__=='__main__': raise SystemExit(main())
