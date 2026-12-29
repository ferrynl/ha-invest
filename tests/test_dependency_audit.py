"""Regression coverage for the narrow, temporary dependency-risk acceptance."""
import copy
import unittest
from datetime import timedelta

from scripts.check_dependency_audit import CVE, EXPIRY, RELEASE, evaluate, publication_guard


class DependencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.report = {"dependencies": [
            {"name": "Pillow", "version": "13.0.0", "vulns": [{"id": CVE, "fix_versions": []}]},
            {"name": "other", "version": "1.0", "vulns": []},
        ]}
        self.now = EXPIRY - timedelta(seconds=1)

    def evaluate(self, report=None, **changes):
        args = dict(component="portfolio", status=1, report=self.report if report is None else report,
                    version=RELEASE, now=self.now)
        args.update(changes)
        return evaluate(**args)

    def test_exact_exception_before_expiry(self):
        original = copy.deepcopy(self.report)
        self.assertTrue(self.evaluate())
        self.assertEqual(self.report, original)

    def test_clean_report(self):
        self.report["dependencies"][0]["vulns"] = []
        self.assertFalse(self.evaluate(status=0, version="0.70.64", now=EXPIRY))

    def test_other_scope_or_expired(self):
        for changes in ({"component": "feedback_service"}, {"version": "0.70.64"},
                        {"now": EXPIRY}, {"status": 2}, {"status": 0}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.evaluate(**changes)

    def test_other_findings_and_available_fix(self):
        for key, value in (("id", "CVE-other"), ("fix_versions", ["13.1.0"])):
            report = copy.deepcopy(self.report)
            report["dependencies"][0]["vulns"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.evaluate(report)
        for key, value in (("name", "other"), ("version", "12.0.0")):
            report = copy.deepcopy(self.report)
            report["dependencies"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.evaluate(report)
        self.report["dependencies"][1]["vulns"] = [{"id": "CVE-other", "fix_versions": []}]
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_missing_or_incomplete_report(self):
        for report in ({}, {"dependencies": []}, {"dependencies": [{"skip_reason": "error"}]},
                       {"dependencies": [{"name": "Pillow", "version": "13.0.0", "vulns": "bad"}]}):
            with self.subTest(report=report), self.assertRaises(ValueError):
                self.evaluate(report)
        self.report["dependencies"][0]["vulns"] = []
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_publication_expiry(self):
        publication_guard(RELEASE, self.now)
        publication_guard("0.70.64", EXPIRY)
        with self.assertRaises(ValueError):
            publication_guard(RELEASE, EXPIRY)
