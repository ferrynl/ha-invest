import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio/app"))
from storage import Store
from security import Auth
from health_center import snapshot


class HealthCenterTests(unittest.TestCase):
    def test_health_and_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            auth = Auth(store)
            def checks():
                return {item["key"]: item for item in snapshot(store, auth)["checks"]}
            self.assertEqual(checks()["database"]["status"], "ok")
            self.assertEqual(checks()["authentication"]["status"], "warning")
            self.assertEqual(checks()["backup"]["status"], "warning")
            auth.enable("healthowner", "Health-test-password-2026")
            self.assertEqual(checks()["authentication"]["status"], "ok")
            backup = store.backup()
            self.assertEqual(checks()["backup"]["status"], "ok")
            backup.write_bytes(b"not sqlite")
            self.assertEqual(checks()["backup"]["status"], "error")

    def test_invalid_trade_warning_is_read_only(self):
        from health_center import financial_checks
        state = {"positions": [], "dividends": [], "purchases": [
            {"id": 23, "account_id": 1, "symbol": "NN.AS", "exchange": "AMSTERDAM",
             "currency": "EUR", "purchased_on": "2025-03-01", "side": "BUY",
             "quantity": "NaN", "price": "10"},
            {"id": 24, "account_id": 1, "symbol": "NN.AS", "exchange": "AMSTERDAM",
             "currency": "EUR", "purchased_on": "2025-03-01", "side": "SPLIT",
             "quantity": "NaN", "price": "10"},
        ]}
        before = [dict(row) for row in state["purchases"]]
        findings = {row["key"]: row for row in financial_checks(state, set(), 0)}
        self.assertEqual(findings["invalid_trades"]["detail"], "1")
        self.assertIn("#23", findings["invalid_trades"]["examples"][0])
        self.assertEqual(state["purchases"], before)

    def test_financial_findings_do_not_modify_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            auth = Auth(store)
            trade = dict(symbol="ASML.AS", exchange="AMSTERDAM", currency="EUR",
                         name="ASML", quantity="1", price="100", purchased_on="2025-01-10")
            store.add(trade)
            store.add(trade)
            before = store.state()["purchases"]
            checks = {item["key"]: item for item in snapshot(store, auth)["checks"]}
            self.assertEqual(checks["missing_quotes"]["status"], "warning")
            self.assertEqual(checks["duplicate_trades"]["detail"], "1")
            self.assertEqual(checks["missing_fx"]["status"], "ok")
            self.assertEqual(store.state()["purchases"], before)

    def test_pence_uses_gbp_reference_and_preserves_return_warnings(self):
        from health_center import financial_checks
        symbols = ("MSFT.L", "AV.L", "LGEN.L", "TW.L", "HSBA.L", "III.L")
        state = {"positions": [
            dict(symbol=symbol, exchange="LONDON", currency="GBX", account_id=2,
                 quantity="1", cost="100", value="1000" if symbol == "MSFT.L" else "100")
            for symbol in symbols
        ], "purchases": [], "dividends": []}
        checks = {r["key"]: r for r in financial_checks(state, {"GBP"}, 1)}
        self.assertEqual(checks["missing_fx"]["detail"], "0")
        self.assertEqual(checks["unusual_returns"]["detail"], "1")
        self.assertIn("+900.00%", checks["unusual_returns"]["examples"][0])
        self.assertEqual(checks["pending_mappings"]["detail"], "1")
        checks = {r["key"]: r for r in financial_checks(state, set(), 1)}
        self.assertEqual(checks["missing_fx"]["detail"], "6")

    def test_security_checks_report_observed_state(self):
        import secrets
        with tempfile.TemporaryDirectory() as folder:
            store = Store(folder)
            auth = Auth(store)
            password = secrets.token_urlsafe(32)
            auth.enable("securityowner", password)
            auth.login("securityowner", password, "test-peer")
            with self.assertRaises(ValueError):
                auth.login("securityowner", "invalid", "test-peer")
            store.path.chmod(0o600)
            checks = {item["key"]: item for item in snapshot(store, auth)["checks"]}
            self.assertEqual(checks["security_admins"]["detail"], "1")
            self.assertEqual(checks["security_sessions"]["detail"], "1")
            self.assertEqual(checks["security_login_failures"]["detail"], "1")
            self.assertEqual(checks["security_database_permissions"]["status"], "ok")
            self.assertEqual(checks["security_external_https"]["status"], "unknown")
