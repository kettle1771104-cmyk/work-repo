import sqlite3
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
