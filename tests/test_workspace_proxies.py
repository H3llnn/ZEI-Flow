import asyncio
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

from dashboard.account_store import AccountStore, ConflictError, revision
from dashboard.proxies import ProxyStore


class ProxyStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / 'config'
        self.config.mkdir()
        self.store = AccountStore(self.config)
        self.service = ProxyStore(self.store)
        self.original = {'metadata': {'keep': True}, 'proxies': [{'id':'px_test','host':'proxy.example.test','port':8080,'type':'http',
                         'username':'test-user','password':'synthetic-password','label':'Old','enabled':True,'status':'ok','custom':{'keep':42}}]}
        (self.config / 'proxies.json').write_text(json.dumps(self.original),encoding='utf-8')
        (self.config / 'accounts.json').write_text('{"accounts":[]}',encoding='utf-8')
        (self.config / 'settings.json').write_bytes(b'{"keep":false}')

    def payload(self, **updates):
        result={'id':'px_test','revision':revision(self.service.document()),'host':'proxy.example.test','port':8080,'type':'http',
                'username':'test-user','password':'','label':'Renamed','enabled':True}
        result.update(updates)
        return result

    def test_read_masks_password_and_does_not_change_files(self):
        before={p.name:p.read_bytes() for p in self.config.iterdir()}
        data=self.service.snapshot()
        self.assertNotIn('synthetic-password',json.dumps(data))
        self.assertTrue(data['proxies'][0]['has_password'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.config.iterdir()})

    def test_edit_keeps_blank_password_metadata_and_backups(self):
        before=(self.config / 'proxies.json').read_bytes()
        accounts=(self.config / 'accounts.json').read_bytes()
        self.service.save(self.payload())
        doc=self.service.document()
        self.assertEqual(doc['metadata'],{'keep':True})
        self.assertEqual(doc['proxies'][0]['custom'],{'keep':42})
        self.assertEqual(doc['proxies'][0]['password'],'synthetic-password')
        self.assertEqual(doc['proxies'][0]['status'],'ok')
        self.assertEqual((self.config / 'accounts.json').read_bytes(),accounts)
        self.assertEqual(next((self.config.parent / 'backups/config-writes').glob('proxies-*.bak')).read_bytes(),before)

    def test_explicit_password_clear_and_endpoint_change_reset_test(self):
        self.service.save(self.payload(clear_password=True,host='new.example.test'))
        proxy=self.service.find('px_test')
        self.assertEqual(proxy['password'],'')
        self.assertEqual(proxy['status'],'unknown')
        self.assertIsNone(proxy['last_check'])

    def test_invalid_inputs_and_revision_preserve_original(self):
        before=(self.config / 'proxies.json').read_bytes()
        for values in [{'revision':'old'},{'host':'http://bad'},{'port':0},{'port':True},{'type':'invalid'}]:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):self.service.save(self.payload(**values))
        self.assertEqual((self.config / 'proxies.json').read_bytes(),before)

    def test_assigned_proxy_cannot_be_deleted_or_unassign_accounts(self):
        original=b'{"accounts":[{"name":"Test","token":"synthetic","proxy_id":"px_test"}]}'
        (self.config / 'accounts.json').write_bytes(original)
        with self.assertRaises(ValueError):self.service.delete('px_test',revision(self.service.document()))
        self.assertEqual((self.config / 'accounts.json').read_bytes(),original)
        self.assertEqual(self.service.snapshot()['proxies'][0]['accounts'][0]['name'],'Test')

    def test_unassigned_delete_retains_other_metadata(self):
        self.service.delete('px_test',revision(self.service.document()))
        self.assertEqual(self.service.document(),{'metadata':{'keep':True},'proxies':[]})

    def test_connection_test_updates_only_result_fields(self):
        with patch('utils.proxy_manager._request_through_proxy',new=AsyncMock(return_value=True)) as network:
            result=asyncio.run(self.service.test('px_test',revision(self.service.document())))
        self.assertTrue(result['ok'])
        network.assert_awaited_once()
        proxy=self.service.find('px_test')
        self.assertEqual(proxy['password'],'synthetic-password')
        self.assertEqual(proxy['custom'],{'keep':42})
        self.assertIsNotNone(proxy['last_check'])

    def test_stale_network_result_does_not_replace_new_proxy(self):
        async def mutate(*args,**kwargs):
            self.service.save(self.payload(host='changed.example.test'))
            return True
        with patch('utils.proxy_manager._request_through_proxy',new=mutate):
            with self.assertRaises(ConflictError):asyncio.run(self.service.test('px_test',revision(self.service.document())))
        self.assertEqual(self.service.find('px_test')['host'],'changed.example.test')
        self.assertEqual(self.service.find('px_test')['status'],'unknown')


class ConnectionTests(unittest.TestCase):
    def test_socks_auth_is_encoded_and_http_407_is_failure(self):
        import utils.proxy_manager as manager
        class Context:
            def __init__(self,value):self.value=value
            async def __aenter__(self):return self.value
            async def __aexit__(self,*args):return False
        response=types.SimpleNamespace(status=200)
        session=types.SimpleNamespace(get=Mock(side_effect=lambda *args,**kwargs:Context(response)))
        fake_http=types.SimpleNamespace(ClientTimeout=lambda **kwargs:kwargs, BasicAuth=lambda u,p:(u,p),ClientSession=lambda **kwargs:Context(session))
        connector=Mock()
        fake_socks=types.SimpleNamespace(ProxyConnector=types.SimpleNamespace(from_url=connector))
        proxy={'type':'socks5','host':'proxy.example.test','port':1080,'username':'user@name','password':'p:a/ss'}
        with patch.object(manager,'aiohttp',fake_http),patch.dict(sys.modules,{'aiohttp_socks':fake_socks}):
            self.assertTrue(asyncio.run(manager._request_through_proxy(proxy)))
            self.assertEqual(connector.call_args.args[0],'socks5://user%40name:p%3Aa%2Fss@proxy.example.test:1080')
            response.status=407
            proxy['type']='http'
            self.assertFalse(asyncio.run(manager._request_through_proxy(proxy)))


if __name__=='__main__':unittest.main()
