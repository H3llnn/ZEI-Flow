import importlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from dashboard.auth import auth_version, change_dashboard_auth, load_auth, save_auth, verify_password


class SessionManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config=Path(self.temp.name)/'config'
        self.config.mkdir()
        self.path=self.config/'auth.json'
        cfg=save_auth(self.path,'admin','original-test-passphrase')
        self.web=importlib.import_module('dashboard.app')
        self.auth_patch=patch.object(self.web,'AUTH_FILE',str(self.path))
        self.auth_patch.start();self.addCleanup(self.auth_patch.stop)
        self.secret_patch=patch.dict(self.web.app.config,{'SECRET_KEY':cfg['secret_key'],'TESTING':True})
        self.secret_patch.start();self.addCleanup(self.secret_patch.stop)
        self.web.LOGIN_ATTEMPTS.clear()
        self.first=self.web.app.test_client()
        self.second=self.web.app.test_client()

    def login(self,client,remember=False,password='original-test-passphrase'):
        response=client.post('/login',json={'username':'admin','password':password,'remember':remember})
        self.assertTrue(response.json['success'])
        # Read the response cookie in an ordinary request context; avoid the
        # Flask 2.3/Werkzeug session_transaction compatibility pitfall.
        with client:
            client.get('/api/accounts/list')
            from flask import session
            csrf=session['workspace_csrf']
        return response,csrf

    def test_remember_cookie_is_explicit_and_legacy_auth_is_not_rewritten(self):
        before=self.path.read_bytes()
        response,_=self.login(self.first)
        self.assertNotIn('Expires=',response.headers['Set-Cookie'])
        response,_=self.login(self.second,True)
        self.assertIn('Expires=',response.headers['Set-Cookie'])
        self.assertEqual(self.path.read_bytes(),before)
        self.assertNotIn('session_version',load_auth(self.path))

    def test_logout_all_revokes_both_clients_without_touching_other_files(self):
        unrelated={'accounts.json':b'{"accounts":[{"token":"synthetic-discord-token"}]}','settings.json':b'{"keep":false}','proxies.json':b'{"proxies":[]}'}
        for name,data in unrelated.items():(self.config/name).write_bytes(data)
        _,csrf=self.login(self.first,True)
        self.login(self.second,True)
        before=self.path.read_bytes()
        response=self.first.post('/api/workspace/auth',json={'action':'logout_all','current_password':'original-test-passphrase'},headers={'X-ZeiFlow-CSRF':csrf})
        self.assertEqual(response.status_code,200)
        for client in (self.first,self.second):self.assertEqual(client.get('/api/accounts/list').status_code,302)
        for name,data in unrelated.items():self.assertEqual((self.config/name).read_bytes(),data)
        self.assertTrue(verify_password('original-test-passphrase',load_auth(self.path)['password_hash']))
        self.assertEqual(next((self.config.parent/'backups/auth').glob('*.bak')).read_bytes(),before)
        self.login(self.first)

    def test_password_change_revokes_sessions_and_retains_unknown_fields(self):
        cfg=load_auth(self.path);cfg['custom']={'keep':42};self.path.write_text(json.dumps(cfg))
        _,csrf=self.login(self.first)
        self.login(self.second)
        response=self.first.post('/api/workspace/auth',json={'action':'password','current_password':'original-test-passphrase','new_password':'new-test-passphrase','confirmation':'new-test-passphrase'},headers={'X-ZeiFlow-CSRF':csrf})
        self.assertEqual(response.status_code,200)
        saved=load_auth(self.path)
        self.assertEqual(saved['custom'],{'keep':42})
        self.assertEqual(saved['secret_key'],cfg['secret_key'])
        self.assertNotIn('new-test-passphrase',self.path.read_text())
        self.assertFalse(verify_password('original-test-passphrase',saved['password_hash']))
        self.assertTrue(verify_password('new-test-passphrase',saved['password_hash']))
        self.assertEqual(self.second.get('/api/accounts/list').status_code,302)
        self.login(self.first,password='new-test-passphrase')

    def test_wrong_password_csrf_and_short_password_keep_original_auth(self):
        _,csrf=self.login(self.first)
        before=self.path.read_bytes()
        payload={'action':'password','current_password':'original-test-passphrase','new_password':'short','confirmation':'short'}
        self.assertEqual(self.first.post('/api/workspace/auth',json=payload).status_code,403)
        self.assertEqual(self.first.post('/api/workspace/auth',json=payload,headers={'X-ZeiFlow-CSRF':csrf}).status_code,400)
        payload['current_password']='wrong'
        self.assertEqual(self.first.post('/api/workspace/auth',json=payload,headers={'X-ZeiFlow-CSRF':csrf}).status_code,403)
        self.assertEqual(self.path.read_bytes(),before)

    def test_expired_and_pre_version_sessions_are_rejected(self):
        _,csrf=self.login(self.first)
        with patch('dashboard.app.time.time',return_value=time.time()+8*3600+1):
            self.assertEqual(self.first.get('/api/accounts/list').status_code,302)
        with self.web.app.test_request_context():
            from flask import session
            session['logged_in']=True
            cookie=self.web.app.session_interface.get_signing_serializer(self.web.app).dumps(dict(session))
        client=self.web.app.test_client(use_cookies=False)
        self.assertEqual(client.get('/api/accounts/list',headers={'Cookie':'session='+cookie}).status_code,302)

    def test_failed_replace_preserves_auth_and_stale_version_is_rejected(self):
        original=self.path.read_bytes();cfg=load_auth(self.path)
        with patch('dashboard.auth.os.replace',side_effect=OSError('synthetic failure')):
            with self.assertRaises(OSError):change_dashboard_auth(self.path,'original-test-passphrase',auth_version(cfg),'new-test-passphrase')
        self.assertEqual(self.path.read_bytes(),original)
        with self.assertRaises(ValueError):change_dashboard_auth(self.path,'original-test-passphrase','stale')


if __name__=='__main__':unittest.main()
