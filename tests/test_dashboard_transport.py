import ast
import socket
import ssl
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


class DashboardTransportTests(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1] / 'dashboard/app.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'submit_captcha_solution')
        function.decorator_list = []
        self.http = types.ModuleType('requests')
        self.http.post = Mock()
        namespace = {'request': types.SimpleNamespace(get_json=lambda: {'account_id': 'test-local', 'token': 'synthetic-placeholder'}),
                     'get_bot': lambda account_id: types.SimpleNamespace(token='synthetic-placeholder'),
                     'jsonify': lambda data: data, 'state': types.SimpleNamespace(log_command=Mock())}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), namespace)
        self.submit = namespace['submit_captcha_solution']

    def test_request_uses_verified_https_without_replacing_dns(self):
        original_dns = socket.getaddrinfo
        seen_resolvers = []
        def post(*args, **kwargs):
            seen_resolvers.append(socket.getaddrinfo)
            return types.SimpleNamespace(status_code=400, text='synthetic rejection')
        self.http.post.side_effect = post
        try:
            with patch.dict(sys.modules, {'requests': self.http}):
                result = self.submit()
            self.assertIs(socket.getaddrinfo, original_dns)
        finally:
            socket.getaddrinfo = original_dns
        self.assertFalse(result['success'])
        self.assertEqual(seen_resolvers, [original_dns])
        self.http.post.assert_called_once()
        self.assertTrue(self.http.post.call_args.args[0].startswith('https://'))
        self.assertIs(self.http.post.call_args.kwargs.get('verify'), True)
        self.assertEqual(self.http.post.call_args.kwargs['timeout'], 10)

    def test_certificate_failure_does_not_retry_with_verification_disabled(self):
        self.http.post.side_effect = ssl.SSLCertVerificationError('synthetic certificate failure')
        original_dns = socket.getaddrinfo
        try:
            with patch.dict(sys.modules, {'requests': self.http}):
                result = self.submit()
            self.assertIs(socket.getaddrinfo, original_dns)
        finally:
            socket.getaddrinfo = original_dns
        self.assertFalse(result['success'])
        self.http.post.assert_called_once()
        self.assertIs(self.http.post.call_args.kwargs.get('verify'), True)


if __name__ == '__main__':
    unittest.main()
