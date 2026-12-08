"""Summarize Trivy evidence for the exact release commit."""
import json
import os
from pathlib import Path

items = []
for image in ('portfolio', 'feedback'):
    report = json.loads(Path(image + '-cves.json').read_text())
    for result in report.get('Results') or []:
        for vuln in result.get('Vulnerabilities') or []:
            items.append(dict(image=image, id=vuln.get('VulnerabilityID', ''),
                              severity=vuln.get('Severity', ''), package=vuln.get('PkgName', ''),
                              installed=vuln.get('InstalledVersion', ''), fixed=vuln.get('FixedVersion', '')))
rank = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
items.sort(key=lambda row: (rank.get(row['severity'], 4), row['id']))
Path('security-cves.json').write_text(json.dumps({'sha': os.environ['GITHUB_SHA'],
                                                'count': len(items), 'items': items[:250]}))
