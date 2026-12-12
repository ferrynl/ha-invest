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
            matching = [run for run in runs if run.get('head_sha') == sha]
            run = next((run for run in matching if run.get('event') == 'push'), None)
            if run is None:
                run = next(iter(matching), None)
            if run is None:
                continue
            stamp = datetime.fromisoformat(run['updated_at'].replace('Z', '+00:00'))
            item = {'key': workflow, 'detail': stamp.isoformat(), 'run_id': str(int(run['id']))}
            item.update(workflow_status(run))
            result.append(item)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    try:
        cves = cve_details(sha)
    except (OSError, ValueError, KeyError, TypeError):
        cves = None
    return {'version': APP_VERSION, 'checks': result, 'cves': cves, 'certificate': certificate(bucket)}


def workflow_status(run):
    conclusion = run.get('conclusion')
    if conclusion in {'failure', 'timed_out', 'action_required', 'startup_failure'}:
        return {'status': 'error'}
    if conclusion != 'success':
        return {'status': 'unknown'}

    try:
        suite_id = int(run['check_suite_id'])
        suite = fetch(f'check-suites/{suite_id}/check-runs?per_page=100')
        jobs = suite['check_runs']
        if not jobs or len(jobs) < suite['total_count']:
            return {'status': 'unknown'}

        status = 'ok'
        messages = []
        complete = True
        for job in jobs:
            try:
                count = job['output']['annotations_count']
                if not count:
                    continue
                job_id = int(job['id'])
                annotations = fetch(f'check-runs/{job_id}/annotations?per_page=100')
                complete = complete and len(annotations) >= count
                for annotation in annotations:
                    level = annotation['annotation_level']
                    if level == 'failure':
                        status = 'error'
                    elif level == 'warning' and status == 'ok':
                        status = 'warning'
                    if level in {'failure', 'warning'}:
                        message = ' '.join(annotation['message'].split())[:500]
                        if message and message not in messages and len(messages) < 10:
                            messages.append(message)
            except (OSError, ValueError, KeyError, TypeError):
                complete = False
        return {'status': 'unknown' if status == 'ok' and not complete else status,
                'examples': messages}
    except (OSError, ValueError, KeyError, TypeError):
        return {'status': 'unknown'}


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
