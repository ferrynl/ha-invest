"""HTTP acceptance against a disposable localhost-only CI container."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from html.parser import HTMLParser


class FormMethods(HTMLParser):
    def __init__(self):
        super().__init__()
        self.invalid = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'form' and (attributes.get('method') or '').lower() not in ('post', 'dialog'):
            self.invalid.append(attributes.get('id', '(unnamed)'))
        if (attributes.get('formmethod') or '').lower() == 'get':
            self.invalid.append(attributes.get('id', '(GET submit override)'))

BASE = 'http://127.0.0.1:18099'
HEADERS = {'Content-Type': 'application/json', 'X-Portfolio-Request': '1'}


def request(path, data=None, extra=None):
    headers = HEADERS | (extra or {})
    req = Request(BASE + path, data=json.dumps(data).encode() if data is not None else None,
                  headers=headers)
    try:
        with urlopen(req, timeout=15) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()


def main():
    status, headers, body = request('/')
    assert status == 200
    forms = FormMethods()
    forms.feed(body.decode('utf-8'))
    assert not forms.invalid, f'Forms that can submit data in the URL: {forms.invalid}'
    assert headers.get('X-Content-Type-Options') == 'nosniff'
    assert headers.get('Content-Security-Policy')
    assert headers.get('Referrer-Policy')
    assert headers.get('X-Frame-Options') == 'SAMEORIGIN'
    assert "frame-ancestors 'self'" in headers['Content-Security-Policy']
    assert 'camera=()' in headers['Permissions-Policy']
    assert headers.get('Server') == 'HomeInvest'
    import secrets
    password = secrets.token_urlsafe(32)
    status, _, _ = request('/api/auth/enable', {'username': 'securityadmin', 'password': password})
    assert status in (200, 201), status
    for path in ('/api/state', '/api/users', '/api/backup', '/api/export',
                 '/api/logs', '/api/health-center'):
        assert request(path)[0] == 401, path
    for path in ('/portfolio.sqlite3', '/data/portfolio.sqlite3', '/data/', '/backups/'):
        status, _, body = request(path)
        assert status in (401, 403, 404), path
        assert not body.startswith(b'SQLite format 3'), path
        assert b'index of /' not in body.lower(), path
    status, headers, _ = request('/api/auth/login', {'username': 'securityadmin', 'password': password},
                                 {'X-Forwarded-Proto': 'https'})
    assert status == 200, status
    cookie = headers['Set-Cookie']
    for flag in ('HttpOnly', 'SameSite=Strict', 'Secure'):
        assert flag in cookie, flag
    session_cookie = cookie.split(';', 1)[0]
    assert request('/api/settings', {}, {'Cookie': session_cookie})[0] == 403
    origin = 'https://another-origin.invalid'
    form = Request(BASE + '/api/settings', data=b'refresh_minutes=5', headers={
        'Cookie': session_cookie, 'Origin': origin,
        'Content-Type': 'application/x-www-form-urlencoded',
    })
    try:
        with urlopen(form, timeout=15):
            raise AssertionError('Cross-origin form was accepted')
    except HTTPError as error:
        assert error.code == 403
    preflight = Request(BASE + '/api/settings', method='OPTIONS', headers={
        'Origin': origin, 'Access-Control-Request-Method': 'POST',
        'Access-Control-Request-Headers': 'X-Portfolio-Request',
    })
    try:
        with urlopen(preflight, timeout=15) as result:
            assert not result.headers.get('Access-Control-Allow-Origin')
    except HTTPError as error:
        assert not error.headers.get('Access-Control-Allow-Origin')
    print('HTTP authentication, private files, CSRF, headers and cookies passed')


if __name__ == '__main__':
    main()
