"""Generate release evidence using the pinned shared Security Center module."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portfolio' / 'app'))
from security_center import summarize  # noqa: E402

if __name__ == '__main__':
    reports = {image: json.loads(Path(image + '-cves.json').read_text())
               for image in ('portfolio', 'feedback')}
    Path('security-cves.json').write_text(json.dumps(summarize(reports, os.environ['GITHUB_SHA'])))
