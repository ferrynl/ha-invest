"""Fail closed on dependency audits; one explicitly accepted, expiring risk (#96)."""
import argparse
import ast
import json
from datetime import datetime, timezone
from pathlib import Path

RELEASE = "0.70.63"
CVE = "CVE-2026-137940"
EXPIRY = datetime(2027, 1, 2, 23, 0, tzinfo=timezone.utc)  # Jan 3, 00:00 CET


def app_version():
    path = Path(__file__).resolve().parents[1] / "portfolio/app/version.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "APP_VERSION" for t in node.targets)
    )


def evaluate(component, status, report, version, now):
    if status not in (0, 1) or not isinstance(report, dict):
        raise ValueError("Dependency audit did not complete successfully")
    dependencies = report.get("dependencies")
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError("Missing or empty dependency audit evidence")
    findings = []
    for dependency in dependencies:
        if not isinstance(dependency, dict) or "skip_reason" in dependency:
            raise ValueError("Incomplete dependency audit evidence")
        name, installed, vulns = (
            dependency.get("name"), dependency.get("version"), dependency.get("vulns")
        )
        if not isinstance(name, str) or not isinstance(installed, str) or not isinstance(vulns, list):
            raise ValueError("Invalid dependency audit evidence")
        for vuln in vulns:
            if not isinstance(vuln, dict) or not isinstance(vuln.get("id"), str):
                raise ValueError("Invalid vulnerability evidence")
            findings.append((name.lower(), installed, vuln))
    if status == 0 and not findings:
        return False
    if (
        status == 1
        and version == RELEASE
        and component == "portfolio"
        and now < EXPIRY
        and len(findings) == 1
    ):
        name, installed, vuln = findings[0]
        if name == "pillow" and installed == "13.0.0" and vuln["id"] == CVE and vuln.get("fix_versions") == []:
            return True
    raise ValueError("Dependency gate failed: unresolved finding or expired/nonmatching exception")


def publication_guard(version, now):
    if version == RELEASE and now >= EXPIRY:
        raise ValueError("0.70.63 temporary risk acceptance expired; publish a patched release instead")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", nargs="?", choices=("portfolio", "feedback_service"))
    parser.add_argument("status", nargs="?", type=int)
    parser.add_argument("report", nargs="?", type=Path)
    parser.add_argument("--publication", action="store_true")
    args = parser.parse_args()
    version = app_version()
    now = datetime.now(timezone.utc)
    try:
        if args.publication:
            publication_guard(version, now)
            return
        if args.component is None or args.status is None or args.report is None:
            parser.error("component, status and report are required")
        report = json.loads(args.report.read_text(encoding="utf-8"))
        if evaluate(args.component, args.status, report, version, now):
            print(
                "::warning::Owner-approved temporary risk acceptance in 0.70.63: "
                "Pillow 13.0.0 CVE-2026-137940 (#96); expires 2027-01-03 00:00 CET. "
                "Full audit evidence retained; fix pending."
            )
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
