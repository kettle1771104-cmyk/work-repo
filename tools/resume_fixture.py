"""Synthetic transactional checkpoint fixture. Never executes external jobs."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

STEPS = ('prepare', 'verify')


def utc_stamp(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value):
        raise ValueError('invalid UTC timestamp')
    datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    return value


def current_utc():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def run_fixture(path, run_id, target_sha, *, simulate=None, window_start_utc=None, due_utc=None, now=current_utc):
    if not re.fullmatch('[0-9a-f]{32}', run_id) or not re.fullmatch('[0-9a-f]{40}', target_sha) or simulate not in (None, 'interrupt', 'error'):
        raise ValueError('invalid fixture parameters')
    window = None
    if window_start_utc is not None or due_utc is not None:
        window = (utc_stamp(window_start_utc), utc_stamp(due_utc))
        if window[0] >= window[1]:
            raise ValueError('invalid time window')
    last_time = None

    def sample():
        nonlocal last_time
        stamp = utc_stamp(now())
        if last_time is not None and stamp < last_time:
            return None
        last_time = stamp
        return stamp

    def window_status(stamp):
        if stamp is None: return 'clock_error'
        if stamp < window[0]: return 'not_yet_due'
        if stamp >= window[1]: return 'expired'
        return None

    result = {'schema_version': 1, 'run_id': run_id, 'target_sha': target_sha,
              'status': 'unknown', 'completed_steps': [], 'executed_steps': [], 'next_step': None}
    if window is not None:
        result['completed_at_utc'] = None
        status = window_status(sample())
        if status and not Path(path).exists():
            result['status'] = status
            return result
    conn = None
    try:
        conn = sqlite3.connect(Path(path), timeout=2, isolation_level=None)
        while True:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('CREATE TABLE IF NOT EXISTS identity (id INTEGER PRIMARY KEY CHECK(id=1), run_id TEXT NOT NULL, sha TEXT NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS receipts (position INTEGER PRIMARY KEY, step TEXT NOT NULL, value INTEGER NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS window_contract (id INTEGER PRIMARY KEY CHECK(id=1), start_utc TEXT NOT NULL, due_utc TEXT NOT NULL, completed_at_utc TEXT)')
            saved_window = conn.execute('SELECT start_utc, due_utc, completed_at_utc FROM window_contract WHERE id=1').fetchone()
            identity = conn.execute('SELECT run_id, sha FROM identity WHERE id=1').fetchone()
            rows = conn.execute('SELECT position,step,value FROM receipts ORDER BY position').fetchall()
            if identity is None and not rows and saved_window is None:
                conn.execute('INSERT INTO identity VALUES (1,?,?)', (run_id,target_sha))
                if window is not None:
                    conn.execute('INSERT INTO window_contract VALUES (1,?,?,NULL)', window)
                    saved_window = (*window, None)
            elif identity != (run_id,target_sha):
                conn.rollback(); result['status']='identity_mismatch'; return result
            if (saved_window is None) != (window is None) or (saved_window is not None and saved_window[:2] != window):
                conn.rollback(); result['status']='identity_mismatch'; return result
            expected = [(0,'prepare',10),(1,'verify',10)]
            if rows != expected[:len(rows)] or len(rows)>len(STEPS):
                conn.rollback(); result['status']='invalid_checkpoint'; return result
            done = [r[1] for r in rows]
            result['completed_steps'] = done
            if window is not None:
                recorded = saved_window[2]
                if len(done)==len(STEPS):
                    try:
                        valid = window[0] <= utc_stamp(recorded) < window[1]
                    except ValueError:
                        valid = False
                    if not valid:
                        conn.rollback(); result['status']='invalid_checkpoint'; return result
                    result['completed_at_utc'] = recorded
                elif recorded is not None:
                    conn.rollback(); result['status']='invalid_checkpoint'; return result
            if len(done)==len(STEPS):
                conn.commit(); result.update(status='completed' if result['executed_steps'] else 'already_completed',next_step=None); return result
            if window is not None:
                status = window_status(sample())
                if status:
                    conn.rollback(); result.update(status=status,next_step=None); return result
            step = STEPS[len(done)]
            result['next_step']=step
            try:
                if step=='verify' and simulate=='interrupt': raise KeyboardInterrupt()
                if step=='verify' and simulate=='error': raise ValueError('synthetic failure')
                value = sum((2,3,5)) if step=='prepare' else rows[0][2]
                if value!=10: raise ValueError('fixture mismatch')
                conn.execute('INSERT INTO receipts VALUES (?,?,?)',(len(done),step,value))
                if window is not None:
                    stamp = sample()
                    status = window_status(stamp)
                    if status:
                        conn.rollback(); result.update(status=status,next_step=None); return result
                    if step=='verify':
                        conn.execute('UPDATE window_contract SET completed_at_utc=? WHERE id=1',(stamp,))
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
    parser.add_argument('--window-start-utc'); parser.add_argument('--due-utc')
    args=parser.parse_args()
    try: result=run_fixture(args.database,args.run_id,args.sha,simulate=args.simulate,window_start_utc=args.window_start_utc,due_utc=args.due_utc)
    except ValueError: print(json.dumps({'status':'input_error'})); return 2
    print(json.dumps(result,sort_keys=True)); return 0 if result['status'] in ('completed','already_completed') else 1

if __name__=='__main__': raise SystemExit(main())
