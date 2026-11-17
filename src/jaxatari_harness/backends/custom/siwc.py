"""One local Sign in with ChatGPT registration, outside experiment storage."""
from contextlib import contextmanager
from datetime import datetime
import base64
import fcntl
import hashlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.metadata
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import time
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4
import webbrowser


ISSUER = 'https://auth.openai.com'
RESOURCE = 'https://api.openai.com/v1'
GRANT = 'chatgpt.tokens.use.direct'
REQUEST_SCOPES = f'openid profile email offline_access resource.invoke {GRANT}'
HOME_ENV = 'FOUNDRY_SIWC_HOME'
SETUP_REQUIREMENTS = dict(line.split('==') for line in
                          Path(__file__).with_name('siwc-requirements.txt').read_text().splitlines())
CALLBACK = '/auth/callback'
FILE_BYTES = 128 * 1024


class AccountError(ValueError):
    """The message contains only a fixed, credential-free reason."""


class InvalidIdentity(AccountError):
    pass


def account_home():
    path = Path(os.environ.get(HOME_ENV, str(Path.home() / '.config/atari-policy-foundry/siwc')))
    if not path.is_absolute() or path.resolve() != path:
        raise AccountError('SIWC needs a canonical absolute account directory')
    return path


def _require_private(home):
    try:
        info = home.lstat()
    except FileNotFoundError:
        raise AccountError('Run the local Sign in with ChatGPT setup first') from None
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise AccountError('SIWC account directory must be owner-only')


def _read(home, name, *, missing=False):
    _require_private(home)
    try:
        descriptor = os.open(home / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        if missing:
            return None
        raise AccountError('Run the local Sign in with ChatGPT setup first') from None
    with os.fdopen(descriptor, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise AccountError('SIWC state files must be owner-only regular files')
        payload = stream.read(FILE_BYTES + 1)
    try:
        if len(payload) <= FILE_BYTES:
            value = json.loads(payload)
            if isinstance(value, dict):
                return value
    except (ValueError, RecursionError):
        pass
    raise AccountError('Invalid SIWC state file')


def _save(home, name, record):
    descriptor, tmp = tempfile.mkstemp(prefix='.siwc-', dir=home)
    try:
        with os.fdopen(descriptor, 'w') as stream:
            json.dump(record, stream, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, home / name)
        fd = os.open(home, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        Path(tmp).unlink(missing_ok=True)


@contextmanager
def _locked(home, timeout=10):
    _require_private(home)
    descriptor = os.open(home / 'account.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise AccountError('Unsafe SIWC account lock')
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise AccountError('Another process is updating the SIWC registration') from None
                time.sleep(.05)
        yield
    finally:
        os.close(descriptor)


def _token_string(value):
    return (isinstance(value, str) and 0 < len(value) <= 16384 and not value.startswith('sk-')
            and all(33 <= ord(c) <= 126 for c in value))


def _connection(home, *, missing=False):
    row = _read(home, 'connection.json', missing=missing)
    if row is None:
        return None
    if (row.get('schema') != 1 or not isinstance(row.get('registration'), str)
            or re.fullmatch(r'[0-9a-f]{32}', row['registration']) is None
            or not _client_id(row.get('client_id'))
            or not isinstance(row.get('subject'), str) or not row['subject']):
        raise AccountError('Invalid local SIWC registration')
    return row


def authorized_connection(home, registration=None):
    row = _connection(home)
    if registration is not None and row['registration'] != registration:
        raise AccountError('Reserved SIWC registration changed')
    scopes = row.get('scopes')
    if (not isinstance(scopes, list) or GRANT not in scopes
            or not _token_string(row.get('access_token')) or not _token_string(row.get('refresh_token'))
            or type(row.get('expires_at')) is not int or type(row.get('refresh_at')) is not int):
        raise AccountError('SIWC registration lacks ChatGPT plan permission or needs sign-in')
    if 'pending' not in row and row['expires_at'] <= time.time() < row['refresh_at']:
        raise AccountError('SIWC refresh is unavailable until the permitted time')
    return row


def _client_id(value):
    return (isinstance(value, str) and value != 'dynamic_agent_client'
            and re.fullmatch(r'[A-Za-z0-9_-]{1,256}', value) is not None)


def _fetch(path, timeout, form=None):
    """Origin-pinned OAuth, discovery and JWKS requests. No redirect/retry."""
    connection = http.client.HTTPSConnection('auth.openai.com', timeout=timeout)
    try:
        if form is None:
            connection.request('GET', path)
        else:
            connection.request('POST', path, body=urlencode(form),
                               headers={'Content-Type': 'application/x-www-form-urlencoded'})
        response = connection.getresponse()
        body = response.read(FILE_BYTES + 1)
        if len(body) <= FILE_BYTES:
            return response.status, json.loads(body) if body else {}
    except (OSError, ValueError, http.client.HTTPException):
        pass
    finally:
        connection.close()
    raise AccountError('SIWC service unavailable or response invalid')


def _discovered_path(field, timeout):
    status, value = _fetch('/.well-known/openid-configuration', timeout)
    if status == 200 and isinstance(value, dict) and value.get('issuer') == ISSUER:
        location = value.get(field)
        if isinstance(location, str):
            url = urlsplit(location)
            if (url.scheme == 'https' and url.netloc == 'auth.openai.com' and url.path.startswith('/')
                    and not url.fragment and not url.query):
                return url.path
    raise AccountError('SIWC service discovery failed')


def _verified_subject(id_token, client, timeout, nonce=None):
    import jwt

    if importlib.metadata.version('PyJWT') != SETUP_REQUIREMENTS['PyJWT']:
        raise AccountError('SIWC setup needs the pinned PyJWT version')
    status, keys = _fetch(_discovered_path('jwks_uri', timeout), timeout)
    if status != 200 or not isinstance(keys, dict):
        raise AccountError('SIWC signing keys unavailable')
    try:
        header = jwt.get_unverified_header(id_token)
        kid = header['kid']
        key = jwt.PyJWKSet.from_dict(keys)[kid]
        claims = jwt.decode(id_token, key.key, algorithms=['RS256'], audience=client, issuer=ISSUER,
                            options={'require': ['iss', 'aud', 'exp', 'iat', 'sub']}, leeway=5)
        if (nonce is not None and claims.get('nonce') != nonce
                or isinstance(claims['aud'], list) and len(claims['aud']) > 1 and claims.get('azp') != client
                or not claims['sub']):
            raise InvalidIdentity('SIWC ID token did not verify')
        return claims['sub']
    except (jwt.PyJWTError, KeyError, TypeError):
        raise InvalidIdentity('SIWC ID token did not verify') from None


def _exchange(form, timeout):
    status, data = _fetch('/api/accounts/oauth/token', timeout, {**form, 'resource': RESOURCE})
    if status != 200 or not isinstance(data, dict):
        if isinstance(data, dict) and data.get('error') == 'invalid_grant':
            raise InvalidIdentity('SIWC grant refused. Sign in again to the same registration')
        raise AccountError('SIWC token exchange failed')
    return data


def _token_update(data, previous=None):
    now = int(time.time())
    supplied_scopes = data.get('scope')
    scopes = (previous or {}).get('scopes', []) if supplied_scopes is None else (
        supplied_scopes.split() if isinstance(supplied_scopes, str) else [])
    lifetime = data.get('expires_in')
    earliest = data.get('earliest_refresh_at', now)
    if isinstance(earliest, str):
        try:
            earliest = int(datetime.fromisoformat(earliest).timestamp())
        except ValueError:
            raise InvalidIdentity('Invalid SIWC refresh time') from None
    if (GRANT not in scopes or str(data.get('token_type')).lower() != 'bearer'
            or not _token_string(data.get('access_token')) or not _token_string(data.get('refresh_token'))
            or type(lifetime) is not int or not 0 < lifetime <= 86_400 or type(earliest) is not int):
        raise InvalidIdentity('SIWC response lacks valid plan credentials')
    return {'scopes': scopes, 'access_token': data['access_token'], 'refresh_token': data['refresh_token'],
            'expires_at': now + lifetime, 'refresh_at': earliest}


def _browser_callback(base, *, timeout=180):
    state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
    received = []

    class Callback(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(1)
            super().setup()

        def log_message(self, *_):
            pass

        def do_GET(self):
            url = urlsplit(self.path)
            try:
                query = parse_qs(url.query, max_num_fields=12, strict_parsing=True)
            except ValueError:
                query = {}
            states = query.get('state', [])
            accepted = (url.path == CALLBACK and len(states) == 1
                        and hmac.compare_digest(states[0].encode(), state.encode())
                        and all(len(values) == 1 for values in query.values()))
            if accepted:
                received.append({key: values[0] for key, values in query.items()})
            body = b'Return to Atari Policy Foundry.' if accepted else b'Invalid callback.'
            self.send_response(200 if accepted else 400)
            self.send_header('Content-Type', 'text/plain')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(('127.0.0.1', 0), Callback) as server:
        server.timeout = .25
        redirect = f'http://127.0.0.1:{server.server_port}{CALLBACK}'
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
        params = {**base, 'response_type': 'code', 'redirect_uri': redirect, 'scope': REQUEST_SCOPES,
                  'resource': RESOURCE, 'state': state, 'nonce': nonce,
                  'code_challenge_method': 'S256', 'code_challenge': challenge}
        if not webbrowser.open(ISSUER + '/api/accounts/authorize?' + urlencode(params)):
            raise AccountError('Could not open the browser for Sign in with ChatGPT')
        deadline = time.monotonic() + timeout
        while not received and time.monotonic() < deadline:
            server.handle_request()
    if not received:
        raise AccountError('Sign in with ChatGPT callback timed out')
    if 'error' in received[0] or 'code' not in received[0]:
        raise AccountError('Sign in with ChatGPT was declined')
    return received[0], nonce, verifier, redirect


def sign_in(home):
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with _locked(home):
        host = _read(home, 'host.json', missing=True)
        if host is None:
            host = {'id': uuid4().urn}
            _save(home, 'host.json', host)
        if (not isinstance(host.get('id'), str)
                or re.fullmatch(r'urn:uuid:[0-9a-f-]{36}', host['id']) is None):
            raise AccountError('Invalid SIWC host ID')
        previous = _connection(home, missing=True)
        pending = _read(home, 'pending-registration.json', missing=True)
        if pending is not None and not _client_id(pending.get('client_id')):
            raise AccountError('Invalid pending SIWC registration')
        saved = previous or pending
        client = saved['client_id'] if saved is not None else 'dynamic_agent_client'
        params = {'client_id': client, 'ext_agent_host_id': host['id']}
        if saved is None:
            params['agent_name_hint'] = 'Atari Policy Foundry'
        callback, nonce, verifier, redirect = _browser_callback(params)
        issued = callback.get('client_id', client)
        if not _client_id(issued) or (saved is not None and issued != client):
            raise AccountError('SIWC callback lacks the selected client registration')
        if saved is None:
            _save(home, 'pending-registration.json', {'client_id': issued})
        data = _exchange({'grant_type': 'authorization_code', 'code': callback['code'],
                          'client_id': issued, 'code_verifier': verifier, 'redirect_uri': redirect}, 10)
        if not _token_string(data.get('id_token')):
            raise InvalidIdentity('SIWC authorization supplied no ID token')
        subject = _verified_subject(data['id_token'], issued, 10, nonce)
        if previous is not None and subject != previous['subject']:
            raise InvalidIdentity('SIWC account differs from the saved registration')
        registration = uuid4().hex if previous is None else previous['registration']
        _save(home, 'connection.json', {'schema': 1, 'registration': registration,
              'client_id': issued, 'subject': subject, **_token_update(data)})
        (home / 'pending-registration.json').unlink(missing_ok=True)


def access_token(home, registration, *, timeout, rejected=None):
    """The current access token, renewed when it is about to expire. With `rejected` (a token the
    provider answered with 401) the stored token counts as expired: another process's newer token
    is returned, else the token is refreshed, which SIWC permits only from `refresh_at`
    (the `earliest_refresh_at` of the last token response), before which this raises."""
    row = authorized_connection(home, registration)
    now = int(time.time())
    if 'pending' not in row and row['expires_at'] > now and (
            row['expires_at'] > now + 60 or row['refresh_at'] > now) and row['access_token'] != rejected:
        return row['access_token']
    timeout = min(10, timeout)
    with _locked(home, timeout):
        row = authorized_connection(home, registration)
        now = int(time.time())
        pending = row.get('pending')
        if pending is None:
            stale = row['access_token'] == rejected
            if row['expires_at'] > now + 60 and not stale:
                return row['access_token']
            if row['refresh_at'] > now:
                if row['expires_at'] > now and not stale:
                    return row['access_token']
                raise AccountError('SIWC refresh is unavailable until the permitted time')
            try:
                data = _exchange({'grant_type': 'refresh_token', 'client_id': row['client_id'],
                                  'refresh_token': row['refresh_token']}, timeout)
                renewed = _token_update(data, row)
                if 'id_token' in data:
                    if not _token_string(data['id_token']):
                        raise InvalidIdentity('SIWC supplied an invalid refreshed ID token')
                    # A successful refresh consumes the old grant. Checkpoint the
                    # replacement before fetching signing keys or resuming inference.
                    pending = {'tokens': renewed, 'id_token': data['id_token']}
                    _save(home, 'connection.json', {**row, 'pending': pending})
            except InvalidIdentity:
                _disconnect_local(home, row)
                raise
        if pending is not None:
            try:
                subject = _verified_subject(pending['id_token'], row['client_id'], timeout)
                if subject != row['subject']:
                    raise InvalidIdentity('SIWC refreshed identity does not match the saved account')
                renewed = pending['tokens']
            except InvalidIdentity:
                _disconnect_local(home, row)
                raise
        row.pop('pending', None)
        _save(home, 'connection.json', {**row, **renewed})
        if renewed['expires_at'] <= time.time():
            raise AccountError('SIWC refreshed credential expired before inference')
        return renewed['access_token']


def _disconnect_local(home, row):
    _save(home, 'connection.json', {key: row[key] for key in ('schema', 'registration', 'client_id', 'subject')})


def disconnect(home):
    with _locked(home):
        row = authorized_connection(home)
        candidate = row.get('pending', {}).get('tokens', row)
        form = {'token': candidate['refresh_token'], 'token_type_hint': 'refresh_token',
                'client_id': row['client_id']}
        status, _ = _fetch(_discovered_path('revocation_endpoint', 10), 10, form)
        if status != 200:
            raise AccountError('Could not confirm revocation. Review connected apps in ChatGPT settings')
        _disconnect_local(home, row)
