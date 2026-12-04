import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from tools.json_guard import inspect, candidate, write_new

RAW = '{"a":{"name":"旧","count":2},"b":{"name":"keep","count":3}}'.encode()
SHA = hashlib.sha256(RAW).hexdigest()


class JsonGuardTests(unittest.TestCase):
    def test_select(self):
        r = inspect(RAW, 'a', ['name'], 1024)
        self.assertEqual(r['record'], {'name':'旧'})
        self.assertEqual(r['sha256'], SHA)
        self.assertNotIn('keep', json.dumps(r))

    def test_output_limit(self):
        r = inspect(RAW, 'a', ['name'], 1)
        self.assertEqual(r['status'], 'output_limit')
        self.assertNotIn('record', r)

    def test_missing_selection(self):
        for ident, fields in [('missing',['name']), ('a',['missing'])]:
            with self.subTest(ident=ident, fields=fields), self.assertRaises(ValueError):
                inspect(RAW, ident, fields, 1024)

    def test_candidate_changes_one_field(self):
        result, data = candidate(RAW, SHA, 'a', 'name', '旧', '新')
        expected = json.loads(RAW)
        expected['a']['name'] = '新'
        self.assertEqual(json.loads(data), expected)
        self.assertEqual(result['candidate_sha256'], hashlib.sha256(data).hexdigest())
        self.assertEqual(result['changed_fields'], 1)
        self.assertNotIn('新', json.dumps(result, ensure_ascii=False))

    def test_stale_sha_and_old_value(self):
        for sha, old in [('0'*64,'旧'), (SHA,'wrong')]:
            with self.subTest(sha=sha), self.assertRaises(ValueError):
                candidate(RAW, sha, 'a', 'name', old, '新')

    def test_no_creation_or_nonstring(self):
        for ident, field, old in [('missing','name','旧'),('a','missing','旧'),('a','count','2')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                candidate(RAW, SHA, ident, field, old, '新')

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            inspect(b'{"a":{"name":"x","name":"y"}}', 'a', ['name'], 1024)

    def test_nonfinite_and_precision_loss(self):
        for number in ('NaN','1e999','0.12345678901234567890123456789'):
            data = ('{"a":{"name":"old","n":'+number+'}}').encode()
            with self.subTest(number=number), self.assertRaises(ValueError):
                candidate(data, hashlib.sha256(data).hexdigest(), 'a','name','old','new')

    def test_large_input_small_receipt(self):
        data = json.dumps({'a':{'name':'old'},'b':{'body':'x'*2900000}}).encode()
        r, out = candidate(data, hashlib.sha256(data).hexdigest(),'a','name','old','new')
        self.assertLess(len(json.dumps(r)), 512)
        self.assertEqual(json.loads(out)['b']['body'], 'x'*2900000)

    def test_exclusive_output(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'candidate.json'
            write_new(path, b'one')
            with self.assertRaises(FileExistsError):
                write_new(path, b'two')
            self.assertEqual(path.read_bytes(), b'one')

    def test_cli_preserves_source_and_bounds_output(self):
        import subprocess
        import sys
        script = Path(__file__).resolve().parents[1]/'tools/json_guard.py'
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root/'source.json'
            request = root/'request.json'
            output = root/'candidate.json'
            source.write_bytes(RAW)
            request.write_text(json.dumps({'expected_sha256':SHA,'id':'a','field':'name','old':'旧','new':'新'}), encoding='utf-8')
            cmd = [sys.executable, str(script), 'candidate', str(source), '--request', str(request), '--output', str(output)]
            first = subprocess.run(cmd, capture_output=True, check=True)
            self.assertEqual(json.loads(first.stdout)['candidate_sha256'], hashlib.sha256(output.read_bytes()).hexdigest())
            self.assertEqual(source.read_bytes(), RAW)
            second = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(json.loads(second.stdout), {'status':'input_error'})
            self.assertEqual(output.read_bytes(), candidate(RAW,SHA,'a','name','旧','新')[1])
            selected = subprocess.run([sys.executable,str(script),'select',str(source),'--id','a','--field','name','--max-output-bytes','256'], capture_output=True, check=True)
            self.assertLessEqual(len(selected.stdout),256)
            self.assertEqual(json.loads(selected.stdout)['record'], {'name':'旧'})

    def test_candidate_rejects_negative_zero_anywhere(self):
        for token in ('-0', '-0.0', '-0.000e+5', '-0E-20'):
            raw = ('{"a":{"name":"old"},"b":{"nested":[' + token + ']}}').encode()
            with self.subTest(token=token), self.assertRaises(ValueError):
                candidate(raw, hashlib.sha256(raw).hexdigest(), 'a', 'name', 'old', 'new')

    def test_selection_rejects_negative_zero_anywhere(self):
        for token in ('-0', '-0.0', '-0.00E+9'):
            raw = ('{"a":{"name":"old"},"b":{"number":' + token + '}}').encode()
            with self.subTest(token=token), self.assertRaises(ValueError):
                inspect(raw, 'a', ['name'], 1024)

    def test_ordinary_zero_and_negative_numbers_still_work(self):
        raw = b'{"a":{"name":"old","values":[0,0.0,0e-9,-1,-0.125,"-0"]}}'
        result, out = candidate(raw, hashlib.sha256(raw).hexdigest(), 'a', 'name', 'old', 'new')
        self.assertEqual(json.loads(out), {'a':{'name':'new','values':[0,0.0,0.0,-1,-0.125,'-0']}})
        self.assertEqual(inspect(raw, 'a', ['values'], 1024)['record']['values'], [0,0.0,0.0,-1,-0.125,'-0'])
        self.assertEqual(result['changed_fields'], 1)

    def test_cli_negative_zero_leaves_no_candidate(self):
        import subprocess
        import sys
        script = Path(__file__).resolve().parents[1]/'tools/json_guard.py'
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source, request, output = (root/name for name in ('source.json','request.json','candidate.json'))
            raw = b'{"a":{"name":"old","number":-0}}'
            source.write_bytes(raw)
            request.write_text(json.dumps({'expected_sha256':hashlib.sha256(raw).hexdigest(),'id':'a','field':'name','old':'old','new':'new'}), encoding='utf-8')
            completed = subprocess.run([sys.executable,str(script),'candidate',str(source),'--request',str(request),'--output',str(output)],capture_output=True)
            self.assertNotEqual(completed.returncode, 0)
            self.assertEqual(json.loads(completed.stdout), {'status':'input_error'})
            self.assertEqual(source.read_bytes(), raw)
            self.assertFalse(output.exists())
