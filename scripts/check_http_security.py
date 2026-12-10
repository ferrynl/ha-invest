"""HTTP acceptance against a disposable localhost-only CI container."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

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
    status, headers, _ = request('/')
    assert status == 200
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
    for path in ('/portfolio.sqlite3', '/data/portfolio.sqlite3', '/backups/'):
        status, _, body = request(path)
        assert status in (401, 403, 404) and not body.startswith(b'SQLite format 3'), path
    status, headers, _ = request('/api/auth/login', {'username': 'securityadmin', 'password': password},
                                 {'X-Forwarded-Proto': 'https'})
    assert status == 200, status
    cookie = headers['Set-Cookie']
    for flag in ('HttpOnly', 'SameSite=Strict', 'Secure'):
        assert flag in cookie, flag
    assert request('/api/settings', {}, {'Cookie': cookie.split(';', 1)[0]})[0] == 403
    print('HTTP authentication, private files, CSRF, headers and cookies passed')


if __name__ == '__main__':
    main()
