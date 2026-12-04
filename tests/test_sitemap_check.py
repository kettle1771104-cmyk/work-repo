import unittest
from tools.sitemap_check import inspect_sitemap, inspect_robots

URL='https://example.com/docs/sitemap.xml'
NS='http://www.sitemaps.org/schemas/sitemap/0.9'
def xml(*urls):
    return (f'<urlset xmlns="{NS}">'+''.join(f'<url><loc>{u}</loc></url>' for u in urls)+'</urlset>').encode()

class SitemapTests(unittest.TestCase):
    def test_valid_xml(self):
        r=inspect_sitemap(xml('https://example.com/docs/a'),URL)
        self.assertEqual((r['status'],r['format'],r['entries']),('ok','xml',1))
    def test_text(self):
        r=inspect_sitemap(b'https://example.com/docs/a\nhttps://example.com/docs/b\n',URL,format='text')
        self.assertEqual((r['status'],r['entries']),('ok',2))
    def test_invalid_encoding_and_declaration(self):
        for body in [b'\xff',b'<?xml version="1.0" encoding="ISO-8859-1"?>'+xml('https://example.com/docs/a')]:
            with self.subTest(body=body): self.assertEqual(inspect_sitemap(body,URL)['status'],'invalid')
    def test_dtd_and_entity(self):
        body=b'<!DOCTYPE urlset [<!ENTITY secret SYSTEM "file:///etc/passwd">]>'+xml('&secret;')
        self.assertEqual(inspect_sitemap(body,URL)['status'],'invalid')
    def test_malformed_html_wrong_namespace(self):
        for body in [b'<urlset',b'<html>error</html>',b'<urlset><url><loc>https://example.com/docs/a</loc></url></urlset>']:
            with self.subTest(body=body): self.assertEqual(inspect_sitemap(body,URL)['status'],'invalid')
    def test_index_not_supported(self):
        body=f'<sitemapindex xmlns="{NS}"><sitemap><loc>https://example.com/docs/a.xml</loc></sitemap></sitemapindex>'.encode()
        self.assertEqual(inspect_sitemap(body,URL)['status'],'unsupported')
    def test_scope_and_url_validation(self):
        for u,code in [('/docs/a','invalid_url'),('https://other.example/docs/a','outside_origin'),('https://example.com/documents/a','outside_directory'),('https://example.com/docs/../a','invalid_url'),('https://example.com/docs/%2e%2e/a','invalid_url'),('https://example.com/docs/a#fragment','invalid_url')]:
            with self.subTest(u=u): self.assertIn(code,inspect_sitemap(xml(u),URL)['findings'])
    def test_duplicate(self):
        r=inspect_sitemap(xml('https://example.com/docs/a','https://example.com/docs/a'),URL)
        self.assertEqual(r['findings']['duplicate'],1); self.assertEqual(r['status'],'review')
    def test_limits(self):
        self.assertEqual(inspect_sitemap(xml('https://example.com/docs/a'),URL,max_bytes=10)['status'],'limit')
        self.assertEqual(inspect_sitemap(xml('https://example.com/docs/a','https://example.com/docs/b'),URL,max_entries=1)['status'],'limit')
    def test_missing_loc(self):
        r=inspect_sitemap(f'<urlset xmlns="{NS}"><url/></urlset>'.encode(),URL)
        self.assertIn('invalid_loc',r['findings'])
    def test_robots_declaration(self):
        r=inspect_robots(b'User-agent: *\nDisallow: /\nSitemap: https://example.com/docs/sitemap.xml\n',URL)
        self.assertEqual(r['declaration'],'present'); self.assertEqual(r['crawl_permission'],'not_checked')
    def test_robots_missing_and_html(self):
        self.assertEqual(inspect_robots(b'User-agent: *\nAllow: /\n',URL)['declaration'],'missing')
        self.assertEqual(inspect_robots(b'<html>error</html>',URL)['declaration'],'unknown')
    def test_invalid_port_and_percent_xml(self):
        for u in ['https://example.com:0/docs/a','https://example.com/docs/%ZZ','https://example.com/docs/a%','https://example.com/docs/a?q=%1']:
            with self.subTest(u=u):
                r=inspect_sitemap(xml(u),URL)
                self.assertEqual(r['status'],'invalid')
                self.assertEqual(r['findings'].get('invalid_url'),1)
    def test_invalid_port_and_percent_text(self):
        body=b'https://example.com:0/docs/a\nhttps://example.com/docs/%ZZ\nhttps://example.com/docs/a?q=%1\n'
        r=inspect_sitemap(body,URL,format='text')
        self.assertEqual(r['status'],'invalid')
        self.assertEqual(r['findings'].get('invalid_url'),3)
    def test_robots_invalid_port(self):
        self.assertEqual(inspect_robots(b'Sitemap: https://example.com:0/docs/sitemap.xml\n',URL)['declaration'],'missing')
    def test_robots_invalid_percent_target(self):
        with self.assertRaises(ValueError):
            inspect_robots(b'Sitemap: https://example.com/docs/%ZZ.xml\n','https://example.com/docs/%ZZ.xml')
    def test_default_port_and_valid_escape(self):
        r=inspect_sitemap(xml('https://example.com/docs/%E3%81%82?q=%20','https://example.com:443/docs/%E3%81%82?q=%20'),URL)
        self.assertEqual(r['findings'],{'duplicate':1})
        self.assertEqual(inspect_robots(b'Sitemap: https://example.com:443/docs/sitemap.xml\n',URL)['declaration'],'present')
    def test_empty_path_is_root(self):
        r=inspect_sitemap(xml('https://example.com','https://example.com/'),'https://example.com/sitemap.xml')
        self.assertEqual(r['findings'],{'duplicate':1})
