import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from claim import access
import server

ENV={'APP_PUBLIC_URL':'https://demo.example','APP_ACCESS_CODE':'fixture-only-access-code',
     'RENDER_EXTERNAL_URL':'','RENDER':'','GOOGLE_API_KEY':''}


class AccessTokenTests(unittest.TestCase):
    def test_local_defaults_and_cross_origin_block(self):
        with patch.dict(os.environ,{'APP_PUBLIC_URL':'','RENDER_EXTERNAL_URL':'','RENDER':''}):
            self.assertTrue(access.authorized(None))
            self.assertTrue(access.valid_request('127.0.0.1:4178','http://127.0.0.1:4178','POST'))
            self.assertFalse(access.valid_request('127.0.0.1:4178','https://evil.example','POST'))
            self.assertFalse(access.valid_request('127.0.0.1:4178',None,'POST'))

    def test_hosted_tokens_expire_and_detect_tampering(self):
        with patch.dict(os.environ,ENV),patch('claim.access.time.time',return_value=100000):
            token=access.issue_cookie()
            self.assertTrue(access.authorized(token))
            self.assertFalse(access.authorized(token+'0'))
            self.assertFalse(access.authorized('bad.cookie'))
            with patch('claim.access.time.time',return_value=100000+access.MAX_AGE+1):
                self.assertFalse(access.authorized(token))

    def test_rotation_and_short_code_fail_closed(self):
        with patch.dict(os.environ,ENV):
            token=access.issue_cookie()
            with patch.dict(os.environ,{'APP_ACCESS_CODE':'different-fixture-only-code'}):
                self.assertFalse(access.authorized(token))
            with patch.dict(os.environ,{'APP_ACCESS_CODE':'short'}):
                self.assertFalse(access.authorized(token))

    def test_remote_hosts_are_exact_and_https_only(self):
        with patch.dict(os.environ,ENV):
            self.assertTrue(access.valid_request('demo.example','https://demo.example','POST'))
            self.assertFalse(access.valid_request('demo.example.evil','https://demo.example','POST'))
            self.assertFalse(access.valid_request('demo.example','https://evil.example','POST'))
            with patch.dict(os.environ,{'APP_PUBLIC_URL':'http://demo.example'}):
                self.assertFalse(access.valid_request('demo.example',None,'GET'))


class HostedRoutesTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/'test-artifacts'
        root.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=root)
        self.patches=[patch.dict(os.environ,ENV),patch.object(server,'DATA',Path(self.tmp.name)),
                      patch.object(server,'sessions',{}),patch.object(server,'unlock_attempts',server.deque())]
        for p in self.patches:p.start()
        self.client=TestClient(server.app,base_url='https://demo.example')
        self.origin={'Origin':'https://demo.example'}

    def tearDown(self):
        self.client.close()
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()

    def unlock(self):
        return self.client.post('/api/unlock',json={'access_code':ENV['APP_ACCESS_CODE']},headers=self.origin)

    def test_anonymous_readiness_does_not_unlock_private_routes(self):
        response=self.client.get('/api/health')
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()['access_required'])
        self.assertEqual(self.client.post('/api/sweeps',json={},headers=self.origin).status_code,401)
        self.assertEqual(self.client.get('/api/sweeps/'+'a'*32+'/download').status_code,401)
        self.assertEqual(self.client.get('/docs/Architecture_Note.html').status_code,401)

    def test_correct_code_issues_secure_cookie_and_allows_capture(self):
        response=self.unlock()
        self.assertEqual(response.status_code,200)
        cookie=response.headers['set-cookie'].lower()
        for attribute in ('httponly','secure','samesite=strict'):self.assertIn(attribute,cookie)
        self.assertFalse(self.client.get('/api/health').json()['access_required'])
        capture=self.client.post('/api/sweeps',json={'country':'US','currency':'USD'},headers=self.origin)
        self.assertEqual(capture.status_code,200)
        sid=capture.json()['id']
        self.assertEqual(self.client.get('/api/sweeps/'+sid+'/download').status_code,200)
        self.assertNotIn('GOOGLE_API_KEY',str(capture.json()))

    def test_wrong_code_and_cross_origin_requests_are_rejected(self):
        self.assertEqual(self.client.post('/api/unlock',json={'access_code':'wrong'},headers=self.origin).status_code,401)
        self.unlock()
        self.assertEqual(self.client.post('/api/sweeps',json={},headers={'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/sweeps',json={}).status_code,403)

    def test_anonymous_websocket_is_rejected_before_provider_connection(self):
        with self.assertRaises(WebSocketDisconnect) as failure:
            with self.client.websocket_connect('wss://demo.example/ws/'+'a'*32,headers=self.origin):pass
        self.assertEqual(failure.exception.code,1008)

    def test_unlock_attempts_are_bounded(self):
        for _ in range(10):
            self.assertEqual(self.client.post('/api/unlock',json={'access_code':'wrong'},headers=self.origin).status_code,401)
        self.assertEqual(self.unlock().status_code,429)


if __name__=='__main__':unittest.main()
