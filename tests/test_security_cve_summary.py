import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from security_cve_summary import summarize


class SecurityCveTests(unittest.TestCase):
    def test_duplicates_and_all_findings(self):
        findings = [dict(VulnerabilityID='CVE-'+str(i), Severity='HIGH', PkgName='pkg',
                         InstalledVersion='1', FixedVersion='2') for i in range(300)]
        result = dict(Type='deb', Vulnerabilities=findings)
        reports = {'portfolio': {'Results': [result, result]}, 'feedback': {'Results': [result]}}
        data = summarize(reports, 'test')
        self.assertEqual(data['raw_count'], 900)
        self.assertEqual(data['count'], 600)
        self.assertEqual(len(data['items']), 600)
        self.assertEqual(data['fixable'], 600)
        self.assertEqual(data['containers'], {'portfolio': 300, 'feedback': 300})
