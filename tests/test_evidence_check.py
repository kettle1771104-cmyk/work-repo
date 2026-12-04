import copy
import json
import unittest
from tools.evidence_check import check

EXPECTED = {'kind': 'observation', 'version': 'v2', 'state': 'stage-2',
            'forms': ['dom', 'screenshot'], 'min_groups': 1}
OBSERVED = {'sources': [
    {'id': 'a', 'group': 'source-1', 'form': 'dom', 'retrieval': 'ok',
     'version': 'v2', 'state': 'stage-2', 'review': 'confirmed', 'captured_utc': '2026-12-04T12:00:00Z'},
    {'id': 'b', 'group': 'source-1', 'form': 'screenshot', 'retrieval': 'ok',
     'version': 'v2', 'state': 'stage-2', 'review': 'confirmed', 'captured_utc': '2026-12-04T12:00:01Z'}],
    'task': {'reach': 'pass', 'content': 'pass', 'citation': 'pass', 'human': 'not_checked',
             'actions': 2, 'scrolls': 1, 'mechanical_ms': 300, 'reading_ms': None}}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.actual = copy.deepcopy(OBSERVED)
        self.expected = copy.deepcopy(EXPECTED)

    def result(self):
        return check(self.expected, self.actual)

    def test_complete_not_human_validation(self):
        result = self.result()
        self.assertEqual(result['claim'], 'complete')
        self.assertEqual(result['task'], 'pass')
        self.assertEqual(result['human'], 'not_checked')
        self.assertEqual(result['kind'], 'observation')

    def test_excerpt_does_not_replace_rendered_dom(self):
        self.actual['sources'][0]['form'] = 'excerpt'
        self.assertEqual(self.result()['claim'], 'incomplete')

    def test_failed_transition_or_wrong_version(self):
        for field, value in [('state', 'default'), ('version', 'v1'), ('review', 'contradicted')]:
            with self.subTest(field=field):
                self.actual = copy.deepcopy(OBSERVED)
                self.actual['sources'][0][field] = value
                self.assertEqual(self.result()['claim'], 'fail')

    def test_unobserved_state_and_review(self):
        for field, value in [('state', None), ('review', 'not_checked'), ('captured_utc', None)]:
            with self.subTest(field=field):
                self.actual = copy.deepcopy(OBSERVED)
                self.actual['sources'][0][field] = value
                self.assertEqual(self.result()['claim'], 'incomplete')

    def test_retrieval_failed(self):
        self.actual['sources'][0]['retrieval'] = 'failed'
        self.assertEqual(self.result()['claim'], 'incomplete')

    def test_independent_group_count(self):
        self.expected['min_groups'] = 2
        self.assertEqual(self.result()['claim'], 'incomplete')
        self.actual['sources'][1]['group'] = 'source-2'
        self.assertEqual(self.result()['claim'], 'complete')

    def test_successful_reach_does_not_mean_content_success(self):
        self.actual['task']['content'] = 'fail'
        self.assertEqual(self.result()['task'], 'fail')
        self.actual['task']['content'] = 'not_checked'
        self.assertEqual(self.result()['task'], 'incomplete')

    def test_invalid_timestamp_or_duplicate_id(self):
        self.actual['sources'][0]['captured_utc'] = '2026-02-31T12:00:00Z'
        with self.assertRaises(ValueError):
            self.result()
        self.actual = copy.deepcopy(OBSERVED)
        self.actual['sources'][1]['id'] = 'a'
        with self.assertRaises(ValueError):
            self.result()

    def test_machine_time_not_reading_time(self):
        self.actual['task']['reading_ms'] = 300
        with self.assertRaises(ValueError):
            self.result()

    def test_receipt_omits_source_values(self):
        self.assertNotIn('source-1', json.dumps(self.result()))
        self.assertNotIn('stage-2', json.dumps(self.result()))
