import hashlib
import unittest
from tools.input_check import inspect

CONTRACT = {'columns':['id','date','value'], 'key':['id','date'], 'date_column':'date', 'start':'2026-01-01', 'end':'2026-01-02', 'expected_keys':[['a','2026-01-01'],['a','2026-01-02']]}
CSV = b'id,date,value\na,2026-01-01,0\na,2026-01-02,1\n'

class InputTests(unittest.TestCase):
    def test_valid(self):
        r=inspect(CSV,CONTRACT,'csv')
        self.assertEqual((r['status'],r['coverage'],r['sha256']),('ok','complete',hashlib.sha256(CSV).hexdigest()))
    def test_json(self):
        r=inspect(b'[{"id":"a","date":"2026-01-01","value":"0"},{"id":"a","date":"2026-01-02","value":"1"}]',CONTRACT,'json')
        self.assertEqual(r['status'],'ok')
    def test_schema_drift(self):
        for data in [CSV.replace(b'value',b'other'),CSV.replace(b'value',b'id'),CSV.replace(b'value',b'value,extra')]:
            self.assertEqual(inspect(data,CONTRACT,'csv')['status'],'invalid')
    def test_missing_and_blank_cells(self):
        for data in [CSV.replace(b',0',b''),CSV.replace(b',0',b', '),CSV+b'\n']:
            self.assertEqual(inspect(data,CONTRACT,'csv')['status'],'invalid')
    def test_duplicate(self):
        self.assertIn('duplicate_key',inspect(CSV+b'a,2026-01-01,2\n',CONTRACT,'csv')['findings'])
    def test_date(self):
        for value,code in [(b'20260101','invalid_date'),(b'2026-02-30','invalid_date'),(b'2025-12-31','outside_range')]:
            self.assertIn(code,inspect(CSV.replace(b'2026-01-01',value),CONTRACT,'csv')['findings'])
    def test_partial(self):
        r=inspect(CSV.splitlines(keepends=True)[0]+CSV.splitlines(keepends=True)[1],CONTRACT,'csv')
        self.assertEqual((r['status'],r['coverage'],r['findings']['missing_key']),('incomplete','incomplete',1))
    def test_unexpected_key(self):
        self.assertIn('unexpected_key',inspect(CSV.replace(b'a,2026-01-02',b'b,2026-01-02'),CONTRACT,'csv')['findings'])
    def test_bad_json(self):
        for data in [b'[{"id":"a","id":"b"}]',b'[{"id":NaN}]',b'{}',b'[{"id":"a","date":"2026-01-01","value":null}]']:
            self.assertEqual(inspect(data,CONTRACT,'json')['status'],'invalid')
    def test_no_coverage_contract(self):
        c={k:v for k,v in CONTRACT.items() if k!='expected_keys'}
        self.assertEqual(inspect(CSV,c,'csv')['status'],'incomplete')
    def test_empty_and_invalid_utf8(self):
        for data in [b'',b'id,date,value\n',b'\xff']:
            self.assertEqual(inspect(data,CONTRACT,'csv')['status'],'invalid')
    def test_contract_invalid(self):
        with self.assertRaises(ValueError): inspect(CSV,dict(CONTRACT,key=['missing']),'csv')
