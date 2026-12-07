"""Public CI evidence for the installed release, without credentials."""
import json
from datetime import datetime, timezone
from functools import lru_cache
import time
from urllib.request import Request, urlopen
from version import APP_VERSION

BASE = 'https://api.github.com/repos/ferrynl/ha-invest/'
WORKFLOWS = ('check.yml', 'codeql.yml', 'security-audit.yml', 'passkey-tests.yml')


def fetch(path):
    request = Request(BASE + path, headers={'User-Agent': 'Home-Invest-Security',
                                           'Accept': 'application/vnd.github+json'})
    with urlopen(request, timeout=3) as response:
        return json.loads(response.read(2_000_000))


def report():
    return _report(int(time.monotonic() // 900))


@lru_cache(maxsize=2)
def _report(bucket):
    result = []
    try:
        release = fetch('git/ref/tags/v' + APP_VERSION)
        sha = release['object']['sha']
        if release['object']['type'] == 'tag':
            sha = fetch('git/tags/' + sha)['object']['sha']
    except (OSError, ValueError, KeyError, TypeError):
        return {'version': APP_VERSION, 'checks': []}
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
    return {'version': APP_VERSION, 'checks': result}
