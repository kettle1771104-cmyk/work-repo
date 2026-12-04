import unittest
from tools.network_permission import compare

FIXTURE = 'example-https-v1'

def attempt(family='ipv4', tcp='ok', error=None, tls='ok', http='ok', status=200):
    return dict(family=family, tcp=tcp, error=error, tls=tls, http=http, status=status)

def receipt(*attempts, dns='ok', fixture=FIXTURE):
    return dict(schema_version=1, route='direct', fixture=fixture, dns=dns, attempts=list(attempts))

def failed(family='ipv4', error='PermissionError'):
    return attempt(family, 'error', error, 'not_checked', 'not_checked', None)

class NetworkPermissionTests(unittest.TestCase):
    def test_controlled_explicit_denial(self):
        r=compare(receipt(attempt()),receipt(failed()),expected='denied')
        self.assertEqual(r['families']['ipv4']['check'],'pass')
        self.assertEqual(r['families']['ipv4']['observed'],'denied')
        self.assertEqual(r['scope'],'direct_tcp_observed_families_only')
    def test_http_403_still_connected(self):
        r=compare(receipt(attempt()),receipt(attempt(status=403)),expected='denied')
        self.assertEqual(r['families']['ipv4']['check'],'fail')
    def test_tls_failure_still_connected(self):
        r=compare(receipt(attempt()),receipt(attempt(error='SSLError',tls='error',http='not_checked',status=None)),expected='denied')
        self.assertEqual(r['families']['ipv4']['check'],'fail')
    def test_timeout_and_refusal_not_denial(self):
        for error in ('TimeoutError','ConnectionRefusedError','OSError'):
            with self.subTest(error=error):
                r=compare(receipt(attempt()),receipt(failed(error=error)),expected='denied')
                self.assertEqual(r['families']['ipv4']['check'],'not_checked')
    def test_dns_failure_unknown(self):
        r=compare(receipt(attempt()),receipt(dns='error'),expected='denied')
        self.assertEqual(r['families']['ipv4']['check'],'not_checked')
    def test_missing_baseline_not_pass(self):
        r=compare(receipt(failed(error='OSError')),receipt(failed()),expected='denied')
        self.assertEqual(r['families']['ipv4']['check'],'not_checked')
    def test_new_connected_family_fails_denied_expectation(self):
        r=compare(receipt(attempt()),receipt(failed(),attempt('ipv6')),expected='denied')
        self.assertEqual(r['families']['ipv6']['check'],'fail')
        self.assertEqual(r['status'],'fail')
    def test_allowed_expected(self):
        self.assertEqual(compare(receipt(attempt()),receipt(attempt()),expected='allowed')['families']['ipv4']['check'],'pass')
    def test_incompatible_receipts_rejected(self):
        for bad in (receipt(attempt(),fixture='different'),receipt(attempt(),attempt()),receipt(attempt(),dns='error'),dict(receipt(attempt()),route='proxy'),receipt(attempt(tcp='error'))):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError): compare(receipt(attempt()),bad,expected='denied')
    def test_no_evidence_is_incomplete(self):
        self.assertEqual(compare(receipt(dns='error'),receipt(dns='error'),expected='denied')['status'],'incomplete')
    def test_both_families_required_for_pass(self):
        base=receipt(attempt(),attempt('ipv6'))
        self.assertEqual(compare(base,receipt(failed()),expected='denied')['status'],'incomplete')
        self.assertEqual(compare(base,receipt(failed(),failed('ipv6')),expected='denied')['status'],'pass')
    def test_duplicate_keys_and_size_limit(self):
        import tempfile
        from pathlib import Path
        from tools.network_permission import load
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'receipt.json'
            for data in (b'{"route":"proxy","route":"direct"}', b' '*65537):
                p.write_bytes(data)
                with self.assertRaises(ValueError): load(p)
