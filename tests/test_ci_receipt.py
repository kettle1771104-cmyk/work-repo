import copy
import unittest
from tools.ci_receipt import check

EXPECTED = {'repository': 'example/project', 'run_id': 42, 'run_attempt': 2,
            'head_sha': 'a'*40, 'checked_sha': 'b'*40,
            'job_name': 'verify', 'required_steps': ['build', 'test']}
OBSERVED = {'repository': 'example/project', 'run_id': 42, 'run_attempt': 2,
            'head_sha': 'a'*40, 'checked_sha': 'b'*40,
            'run_status': 'completed', 'run_conclusion': 'success',
            'job_id': 99, 'job_run_id': 42, 'job_run_attempt': 2,
            'job_name': 'verify', 'job_status': 'completed', 'job_conclusion': 'success',
            'steps': [{'name': 'build', 'status': 'completed', 'conclusion': 'success'},
                      {'name': 'test', 'status': 'completed', 'conclusion': 'success'}]}


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.actual = copy.deepcopy(OBSERVED)

    def status(self):
        return check(EXPECTED, self.actual)['status']

    def test_success(self):
        self.assertEqual(self.status(), 'pass')

    def test_old_run_or_wrong_repo(self):
        for key, value in [('run_id', 41), ('run_attempt', 1), ('repository', 'other/project'),
                           ('head_sha', 'c'*40), ('job_run_id', 41), ('job_run_attempt', 1),
                           ('job_name', 'other')]:
            with self.subTest(key=key):
                self.actual = dict(OBSERVED, **{key: value})
                self.assertEqual(self.status(), 'fail')

    def test_checked_sha_independent_of_head(self):
        self.actual['checked_sha'] = 'a'*40
        self.assertEqual(self.status(), 'fail')

    def test_missing_checkout_evidence(self):
        self.actual['checked_sha'] = None
        self.assertEqual(self.status(), 'incomplete')

    def test_pending_run(self):
        self.actual.update(run_status='in_progress', run_conclusion=None)
        self.assertEqual(self.status(), 'incomplete')

    def test_failed_or_skipped_run(self):
        for result in ['failure', 'skipped', 'cancelled', 'neutral', 'timed_out']:
            with self.subTest(result=result):
                self.actual['run_conclusion'] = result
                self.assertEqual(self.status(), 'fail')

    def test_skipped_required_step(self):
        self.actual['steps'][1]['conclusion'] = 'skipped'
        self.assertEqual(self.status(), 'fail')

    def test_pending_or_missing_required_step(self):
        self.actual['steps'][1].update(status='in_progress', conclusion=None)
        self.assertEqual(self.status(), 'incomplete')
        self.actual['steps'].pop()
        self.assertEqual(self.status(), 'incomplete')

    def test_failed_job(self):
        self.actual['job_conclusion'] = 'failure'
        self.assertEqual(self.status(), 'fail')

    def test_duplicate_step_rejected(self):
        self.actual['steps'].append(self.actual['steps'][0])
        with self.assertRaises(ValueError):
            self.status()

    def test_malformed_identity_rejected(self):
        self.actual['job_id'] = True
        with self.assertRaises(ValueError):
            self.status()

    def test_output_does_not_echo_identity(self):
        self.assertEqual(check(EXPECTED, self.actual), {'status': 'pass', 'reasons': []})
