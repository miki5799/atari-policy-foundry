"""Local registration and token rotation with synthetic OAuth responses."""
import base64
import hashlib
import http.client
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from jaxatari_harness.backends.custom import siwc, transport


def grant(access='access-original', refresh='refresh-original', **extra):
    return {'access_token': access, 'refresh_token': refresh, 'scope': siwc.REQUEST_SCOPES,
            'id_token': 'synthetic-id-token', 'token_type': 'Bearer', 'expires_in': 3600, **extra}


class LocalAccount(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def sign_in(self, reply=None, subject='identity-from-verifier'):
        callback = {'client_id': 'oaiapp_fixture', 'code': 'synthetic-code'}
        exchange = self.enterContext(patch.object(siwc, '_exchange', return_value=reply or grant()))
        verify = self.enterContext(patch.object(siwc, '_verified_subject', return_value=subject))
        with patch.object(siwc, '_browser_callback', return_value=(callback, 'nonce', 'verifier', 'redirect')) as browser:
            siwc.sign_in(self.home)
        self.assertEqual(browser.call_args.args[0]['ext_agent_host_id'], siwc._read(self.home, 'host.json')['id'])
        self.assertEqual(exchange.call_args.args[0]['code_verifier'], 'verifier')
        self.assertEqual(verify.call_args.args[3], 'nonce')

    def test_verified_registration_and_permission_admission(self):
        self.sign_in()
        row = siwc.authorized_connection(self.home)
        self.assertEqual(row['client_id'], 'oaiapp_fixture')
        self.assertEqual(row['subject'], 'identity-from-verifier')
        self.assertEqual((self.home / 'connection.json').stat().st_mode & 0o777, 0o600)
        with self.assertRaisesRegex(siwc.AccountError, 'registration changed'):
            siwc.authorized_connection(self.home, '0' * 32)
        siwc._save(self.home, 'connection.json', {**row, 'scopes': ['openid']})
        with self.assertRaisesRegex(siwc.AccountError, 'lacks ChatGPT plan permission'):
            siwc.authorized_connection(self.home)

    def test_packaged_worker_starts_without_foundry_installation_context(self):
        package = self.home / 'package'
        harness = Path(siwc.__file__).resolve().parents[2]
        shutil.copytree(harness, package / 'src' / harness.name,
                        ignore=shutil.ignore_patterns('__pycache__'))
        (package / '.jaxatari-package.json').write_text('{}')
        worker = package / 'src' / harness.name / 'backends/custom/transport.py'
        request = json.dumps({'length': 2, 'response_bytes': 1024, 'timeout': 1}).encode() + b'\n{}'
        result = subprocess.run(
            [sys.executable, '-I', '-B', str(worker), str(self.home), '0' * 32, 'session-fixture',
             '127.0.0.1', '9', 'plain'],
            input=request, capture_output=True, timeout=5, check=True, env=transport.CLEAN_ENV,
        )
        self.assertEqual(json.loads(result.stdout), {
            'frame': 'result', 'outcome': 'account_access_unavailable', 'http_status': None, 'error_code': None,
            'length': 0,
        })

    def test_issued_client_survives_failed_exchange_without_granting_access(self):
        callback = {'client_id': 'oaiapp_fixture', 'code': 'synthetic-code'}
        with patch.object(siwc, '_browser_callback', return_value=(callback, 'nonce', 'verifier', 'redirect')), \
             patch.object(siwc, '_exchange', side_effect=siwc.InvalidIdentity('fixture expired code')):
            with self.assertRaises(siwc.InvalidIdentity):
                siwc.sign_in(self.home)
        with self.assertRaises(siwc.AccountError):
            siwc.authorized_connection(self.home)
        self.assertEqual(siwc._read(self.home, 'pending-registration.json')['client_id'], 'oaiapp_fixture')
        self.sign_in()
        self.assertFalse((self.home / 'pending-registration.json').exists())

    def test_browser_callback_binds_state_and_pkce_offline(self):
        attempts, browser_requests, threads = [], [], []

        def simulate_browser(url):
            authorize = urlsplit(url)
            self.assertEqual((authorize.scheme, authorize.netloc), ('https', 'auth.openai.com'))
            params = {key: values[0] for key, values in parse_qs(authorize.query).items()}
            browser_requests.append(params)
            callback = urlsplit(params['redirect_uri'])
            self.assertEqual((callback.hostname, callback.path), ('127.0.0.1', siwc.CALLBACK))

            def reply():
                for state in ('wrong-state', params['state']):
                    conn = http.client.HTTPConnection(callback.hostname, callback.port, timeout=2)
                    try:
                        query = urlencode({'code': 'fixture-code', 'state': state, 'client_id': 'oaiapp_fixture'})
                        conn.request('GET', callback.path + '?' + query)
                        result = conn.getresponse()
                        attempts.append(result.status)
                        result.read()
                    finally:
                        conn.close()

            thread = Thread(target=reply)
            threads.append(thread)
            thread.start()
            self.addCleanup(thread.join, 3)
            return True

        with patch.object(siwc.webbrowser, 'open', side_effect=simulate_browser):
            callback, nonce, verifier, redirect = siwc._browser_callback({'client_id': 'dynamic_agent_client'}, timeout=3)
        threads[0].join(3)
        params, = browser_requests
        self.assertEqual(attempts, [400, 200])
        self.assertEqual(callback['code'], 'fixture-code')
        self.assertEqual((params['nonce'], params['redirect_uri']), (nonce, redirect))
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        self.assertEqual((params['code_challenge_method'], params['code_challenge']), ('S256', challenge))

    def test_refresh_checkpoints_rotation_before_identity_lookup(self):
        self.sign_in()
        row = siwc.authorized_connection(self.home)
        siwc._save(self.home, 'connection.json', {**row, 'expires_at': int(time.time()) - 5})
        args = (self.home, row['registration'])
        with patch.object(siwc, '_exchange', return_value=grant('access-new', 'refresh-new')) as exchange:
            with patch.object(siwc, '_verified_subject', side_effect=siwc.AccountError('fixture signing keys unavailable')):
                with self.assertRaisesRegex(siwc.AccountError, 'signing keys unavailable'):
                    siwc.access_token(*args, timeout=1)
            pending = siwc.authorized_connection(self.home)
            self.assertEqual(pending['pending']['tokens']['refresh_token'], 'refresh-new')
            self.assertEqual(siwc.access_token(*args, timeout=1), 'access-new')
            exchange.assert_called_once()
        renewed = siwc.authorized_connection(self.home)
        self.assertEqual(renewed['refresh_token'], 'refresh-new')
        self.assertNotIn('pending', renewed)

    def test_revoke_then_admission_fails_without_new_account(self):
        self.sign_in()
        row = siwc.authorized_connection(self.home)
        with (
            patch.object(siwc, '_discovered_path', return_value='/revoke'),
            patch.object(siwc, '_fetch', return_value=(200, {})) as request,
        ):
            siwc.disconnect(self.home)
            self.assertEqual(request.call_args.args[2]['token_type_hint'], 'refresh_token')
        with self.assertRaisesRegex(siwc.AccountError, 'needs sign-in'):
            siwc.authorized_connection(self.home)
        saved = siwc._read(self.home, 'connection.json')
        self.assertEqual(saved['registration'], row['registration'])
        self.assertFalse({'access_token', 'refresh_token', 'scopes'} & saved.keys())


@unittest.skipUnless(importlib.util.find_spec('jwt') and importlib.util.find_spec('cryptography'),
                     'run signature check in isolated SIWC setup interpreter')
class SignedIdentity(unittest.TestCase):
    def test_real_signature_and_oidc_claim_checks_offline(self):
        import json
        import jwt
        from cryptography.hazmat.primitives.asymmetric import rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        public['kid'] = 'fixture'
        client = 'oaiapp_fixture'
        now = int(time.time())
        claims = {'aud': client, 'iss': siwc.ISSUER, 'sub': 'subject-synthetic',
                  'exp': now + 60, 'iat': now, 'nonce': 'valid-nonce'}
        with (
            patch.object(siwc, '_discovered_path', return_value='/keys'),
            patch.object(siwc, '_fetch', return_value=(200, {'keys': [public]})),
        ):
            token = jwt.encode(claims, key, algorithm='RS256', headers={'kid': 'fixture'})
            self.assertEqual(siwc._verified_subject(token, client, 1, 'valid-nonce'), claims['sub'])
            with self.assertRaises(siwc.InvalidIdentity):
                siwc._verified_subject(token, client, 1, 'wrong-nonce')
            with self.assertRaises(siwc.InvalidIdentity):
                siwc._verified_subject(token, 'wrong-client', 1)
            forged = jwt.encode(claims, rsa.generate_private_key(public_exponent=65537, key_size=2048),
                                algorithm='RS256', headers={'kid': 'fixture'})
            with self.assertRaises(siwc.InvalidIdentity):
                siwc._verified_subject(forged, client, 1)
