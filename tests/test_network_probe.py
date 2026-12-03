import hashlib
import http.server
import socket
import threading
import unittest
from unittest.mock import patch
from tools.network_probe import probe

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        code={'/ok':200,'/forbidden':403,'/missing':404,'/redirect':302,'/big':200}[self.path]
        data=b'x'*100 if self.path=='/big' else b'fixture'
        self.send_response(code)
        if code==302: self.send_header('Location','/ok')
        self.send_header('Content-Type','text/plain')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        try: self.wfile.write(data)
        except OSError: pass
    def log_message(self,*args): pass

class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.addCleanup(self.server.server_close); self.addCleanup(self.thread.join,2); self.addCleanup(self.server.shutdown)
    def local(self,path='/ok',**kw):
        return probe('127.0.0.1',self.server.server_port,path,local=True,https=False,**kw)
    def test_success(self):
        r=self.local(); a=r['attempts'][0]
        self.assertEqual(r['dns'],'ok'); self.assertEqual(a['tcp'],'ok'); self.assertEqual(a['tls'],'not_applicable'); self.assertEqual(a['http'],'ok'); self.assertEqual(a['status'],200); self.assertEqual(a['sha256'],hashlib.sha256(b'fixture').hexdigest())
    def test_http_status_not_connection_error(self):
        for path,status in [('/forbidden',403),('/missing',404)]:
            a=self.local(path)['attempts'][0]; self.assertEqual(a['http'],'ok'); self.assertEqual(a['status'],status)
    def test_redirect_not_followed(self):
        a=self.local('/redirect')['attempts'][0]; self.assertEqual(a['status'],302); self.assertTrue(a['redirect'])
    def test_body_limit(self):
        a=self.local('/big',max_bytes=8)['attempts'][0]; self.assertEqual(a['http'],'body_limit'); self.assertEqual(a['status'],200); self.assertIsNone(a['sha256'])
    def test_dns_failure(self):
        with patch('tools.network_probe.socket.getaddrinfo',side_effect=socket.gaierror(-2,'fixture')):
            r=probe('example.com',443,'/'); self.assertEqual(r['dns'],'error'); self.assertEqual(r['attempts'],[])
    def test_tcp_refused(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0)); a=probe('127.0.0.1',s.getsockname()[1],'/',local=True,https=False)['attempts'][0]
            self.assertEqual(a['tcp'],'error'); self.assertEqual(a['http'],'not_checked')
    def test_nonpublic_address_blocked(self):
        r=probe('127.0.0.1',443,'/'); self.assertEqual(r['attempts'][0]['tcp'],'blocked_address')
    def test_tls_failure(self):
        a=probe('127.0.0.1',self.server.server_port,'/ok',local=True,https=True,timeout=.5)['attempts'][0]
        self.assertEqual(a['tcp'],'ok'); self.assertEqual(a['tls'],'error'); self.assertEqual(a['http'],'not_checked')
if __name__=='__main__': unittest.main()
