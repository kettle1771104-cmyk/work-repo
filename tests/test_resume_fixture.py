import sqlite3
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
import tempfile
import unittest
from pathlib import Path
from tools.resume_fixture import run_fixture

RUN='a'*32
SHA='b'*40

class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'fixture.db'
    def run_job(self, **kwargs):
        return run_fixture(self.db, RUN, SHA, **kwargs)
    def test_success(self):
        r=self.run_job(); self.assertEqual(r['status'],'completed'); self.assertEqual(r['completed_steps'],['prepare','verify']); self.assertIsNone(r['next_step'])
    def test_interruption_and_resume(self):
        r=self.run_job(simulate='interrupt'); self.assertEqual(r['status'],'interrupted'); self.assertEqual(r['completed_steps'],['prepare']); self.assertEqual(r['next_step'],'verify')
        r=self.run_job(); self.assertEqual(r['executed_steps'],['verify']); self.assertEqual(r['status'],'completed')
    def test_failure_and_retry(self):
        r=self.run_job(simulate='error'); self.assertEqual(r['status'],'step_error'); self.assertEqual(r['next_step'],'verify'); self.assertEqual(r['completed_steps'],['prepare'])
        self.assertEqual(self.run_job()['executed_steps'],['verify'])
    def test_already_complete(self):
        self.run_job(); r=self.run_job(); self.assertEqual(r['status'],'already_completed'); self.assertEqual(r['executed_steps'],[])
    def test_stale_sha(self):
        self.run_job(simulate='interrupt'); r=run_fixture(self.db,RUN,'c'*40); self.assertEqual(r['status'],'identity_mismatch'); self.assertEqual(r['executed_steps'],[]); self.assertEqual(self.run_job()['executed_steps'],['verify'])
    def test_different_run(self):
        self.run_job(simulate='interrupt'); self.assertEqual(run_fixture(self.db,'d'*32,SHA)['status'],'identity_mismatch')
    def test_storage_error(self):
        self.db.mkdir(); r=self.run_job(); self.assertEqual(r['status'],'storage_error'); self.assertIsNone(r['next_step']); self.assertEqual(r['executed_steps'],[])
    def test_invalid_input(self):
        with self.assertRaises(ValueError): run_fixture(self.db,'bad',SHA)
        self.assertFalse(self.db.exists())
    def test_corrupt_receipt(self):
        self.run_job(simulate='interrupt')
        with sqlite3.connect(self.db) as conn: conn.execute('UPDATE receipts SET value=9')
        r=self.run_job(); self.assertEqual(r['status'],'invalid_checkpoint'); self.assertEqual(r['executed_steps'],[]); self.assertIsNone(r['next_step'])
    def test_writer_lock(self):
        self.run_job(simulate='interrupt')
        with sqlite3.connect(self.db) as conn:
            conn.execute('BEGIN IMMEDIATE')
            r=self.run_job(); self.assertEqual(r['status'],'storage_error'); self.assertIsNone(r['next_step']); self.assertEqual(r['executed_steps'],[])
        self.assertEqual(self.run_job()['executed_steps'],['verify'])

    def run_window(self, now, **kwargs):
        return self.run_job(window_start_utc='2026-01-01T10:00:00Z',
                            due_utc='2026-01-01T10:10:00Z', now=lambda: now, **kwargs)
    def test_window_before_start_no_work(self):
        r=self.run_window('2026-01-01T09:59:59Z')
        self.assertEqual(r['status'],'not_yet_due')
        self.assertEqual(r['executed_steps'],[])
        self.assertIsNone(r['next_step'])
        self.assertFalse(self.db.exists())
    def test_window_at_deadline_no_new_work(self):
        r=self.run_window('2026-01-01T10:10:00Z')
        self.assertEqual(r['status'],'expired')
        self.assertEqual(r['executed_steps'],[])
        self.assertIsNone(r['next_step'])
        self.assertFalse(self.db.exists())
    def test_window_interruption_and_expired_retry(self):
        r=self.run_window('2026-01-01T10:00:00Z',simulate='interrupt')
        self.assertEqual(r['status'],'interrupted')
        self.assertEqual(r['completed_steps'],['prepare'])
        r=self.run_window('2026-01-01T10:10:01Z')
        self.assertEqual(r['status'],'expired')
        self.assertEqual(r['completed_steps'],['prepare'])
        self.assertEqual(r['executed_steps'],[])
        self.assertIsNone(r['next_step'])
    def test_window_complete_remains_complete_after_deadline(self):
        r=self.run_window('2026-01-01T10:00:00Z')
        self.assertEqual(r['status'],'completed')
        self.assertEqual(r['completed_at_utc'],'2026-01-01T10:00:00Z')
        r=self.run_window('2026-01-01T10:11:00Z')
        self.assertEqual(r['status'],'already_completed')
        self.assertEqual(r['completed_at_utc'],'2026-01-01T10:00:00Z')
        self.assertEqual(r['executed_steps'],[])
    def test_window_contract_cannot_be_changed_or_removed(self):
        self.run_window('2026-01-01T10:00:00Z',simulate='interrupt')
        r=self.run_job(window_start_utc='2026-01-01T10:00:00Z',
                       due_utc='2026-01-01T10:20:00Z',now=lambda:'2026-01-01T10:05:00Z')
        self.assertEqual(r['status'],'identity_mismatch')
        self.assertEqual(self.run_job()['status'],'identity_mismatch')
    def test_window_crossing_deadline_does_not_commit_verify(self):
        times=iter(['2026-01-01T10:00:00Z']*4+['2026-01-01T10:10:00Z']*8)
        r=self.run_job(window_start_utc='2026-01-01T10:00:00Z',
                       due_utc='2026-01-01T10:10:00Z',now=lambda:next(times))
        self.assertEqual(r['status'],'expired')
        self.assertEqual(r['completed_steps'],['prepare'])
        self.assertNotIn('verify',r['executed_steps'])
        self.assertIsNone(r['completed_at_utc'])
    def test_bad_window_rejected_before_database_creation(self):
        for start,due in [('2026-01-01T10:00:00Z',None),('2026-01-01T10:00:00Z','2026-01-01T10:00:00Z'),
                          ('2026-02-30T10:00:00Z','2026-03-01T10:00:00Z')]:
            with self.subTest(start=start,due=due), self.assertRaises(ValueError):
                self.run_job(window_start_utc=start,due_utc=due)
        self.assertFalse(self.db.exists())

    def test_clock_moves_backwards_before_commit(self):
        times=iter(['2026-01-01T10:00:01Z','2026-01-01T10:00:01Z','2026-01-01T10:00:00Z'])
        r=self.run_job(window_start_utc='2026-01-01T10:00:00Z',
                       due_utc='2026-01-01T10:10:00Z',now=lambda:next(times))
        self.assertEqual(r['status'],'clock_error')
        self.assertEqual(r['executed_steps'],[])
        self.assertIsNone(r['next_step'])
        self.assertEqual(self.run_window('2026-01-01T10:00:02Z')['executed_steps'],['prepare','verify'])
    def test_unattended_cli_with_closed_stdin(self):
        now=datetime.now(timezone.utc)
        fmt='%Y-%m-%dT%H:%M:%SZ'
        start=(now-timedelta(hours=1)).strftime(fmt)
        due=(now+timedelta(hours=1)).strftime(fmt)
        command=[sys.executable, str(Path(__file__).resolve().parents[1]/'tools'/'resume_fixture.py'),
                 str(self.db),'--run-id',RUN,'--sha',SHA,
                 '--window-start-utc',start,'--due-utc',due]
        first=subprocess.run(command,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
        self.assertEqual(first.returncode,0,first.stderr)
        receipt=json.loads(first.stdout)
        self.assertEqual(receipt['status'],'completed')
        self.assertEqual(receipt['executed_steps'],['prepare','verify'])
        self.assertTrue(start<=receipt['completed_at_utc']<due)
        second=subprocess.run(command,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
        self.assertEqual(second.returncode,0,second.stderr)
        retry=json.loads(second.stdout)
        self.assertEqual(retry['status'],'already_completed')
        self.assertEqual(retry['completed_at_utc'],receipt['completed_at_utc'])
        self.assertEqual(retry['executed_steps'],[])
