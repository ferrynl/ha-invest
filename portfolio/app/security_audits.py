"""Public CI evidence for the installed release, without credentials."""
import json
from datetime import datetime, timezone
from functools import lru_cache
import time
from urllib.request import Request, urlopen
import socket
import ssl
from version import APP_VERSION
from security_center import export_report

BASE = 'https://api.github.com/repos/ferrynl/ha-invest/'
WORKFLOWS = ('check.yml', 'codeql.yml', 'security-audit.yml', 'passkey-tests.yml')


def fetch(path):
    request = Request(BASE + path, headers={'User-Agent': 'Home-Invest-Security',
                                           'Accept': 'application/vnd.github+json'})
    with urlopen(request, timeout=3) as response:
        return json.loads(response.read(2_000_000))


def report():
    data = _report(int(time.monotonic() // 900))
    return {**data, 'shared_report': export_report(app='Home Invest', version=APP_VERSION, cves=data.get('cves'))}


@lru_cache(maxsize=2)
def _report(bucket):
    result = []
    try:
        release = fetch('git/ref/tags/v' + APP_VERSION)
        sha = release['object']['sha']
        if release['object']['type'] == 'tag':
            sha = fetch('git/tags/' + sha)['object']['sha']
    except (OSError, ValueError, KeyError, TypeError):
        return {'version': APP_VERSION, 'checks': [], 'cves': None, 'certificate': certificate(bucket)}
    for workflow in WORKFLOWS:
        try:
            runs = fetch('actions/workflows/' + workflow + '/runs?head_sha=' + sha + '&per_page=5')['workflow_runs']
            for run in runs:
                if run.get('head_sha') != sha:
                    continue
                stamp = datetime.fromisoformat(run['updated_at'].replace('Z', '+00:00'))
                conclusion = run.get('conclusion')
                status = 'error' if conclusion == 'failure' else 'ok' if conclusion == 'success' else 'unknown'
                result.append({'key': workflow, 'status': status, 'detail': stamp.isoformat(),
                               'run_id': str(int(run['id']))})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    try:
        cves = cve_details(sha)
    except (OSError, ValueError, KeyError, TypeError):
        cves = None
    return {'version': APP_VERSION, 'checks': result, 'cves': cves, 'certificate': certificate(bucket)}


@lru_cache(maxsize=2)
def certificate(bucket):
    # Fixed deployment hostname, never a request-supplied arbitrary network target.
    host = 'smart-home.lol'
    try:
        with socket.create_connection((host, 443), timeout=4) as connection:
            with ssl.create_default_context().wrap_socket(connection, server_hostname=host) as tls:
                expiry = ssl.cert_time_to_seconds(tls.getpeercert()['notAfter'])
                days = int((expiry - time.time()) // 86400)
                return {'key': 'security_external_https', 'status': 'warning' if days < 30 else 'ok',
                        'detail': host, 'tls': tls.version(), 'expires_at': datetime.fromtimestamp(expiry, timezone.utc).isoformat(), 'days': days}
    except ssl.SSLCertVerificationError:
        return {'key': 'security_external_https', 'status': 'error', 'detail': host}
    except (OSError, ValueError, KeyError):
        return {'key': 'security_external_https', 'status': 'unknown', 'detail': host}


def cve_details(sha):
    # Public release asset is produced by CI, not a private artifact requiring a token.
    release = fetch('releases/tags/v' + APP_VERSION)
    if release.get('tag_name') != 'v' + APP_VERSION:
        return None
    if not any(a.get('name') == 'security-cves.json' for a in release.get('assets', [])):
        return None
    url = 'https://github.com/ferrynl/ha-invest/releases/download/v' + APP_VERSION + '/security-cves.json'
    with urlopen(Request(url, headers={'User-Agent': 'Home-Invest-Security'}), timeout=4) as response:
        payload = json.loads(response.read(12_000_000))
    if payload.get('sha') != sha:
        return None
    return payload
