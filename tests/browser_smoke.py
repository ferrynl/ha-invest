"""Real browser smoke test with an isolated, local portfolio."""
import sys
import tempfile
import threading
from datetime import date
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio/app"))
from storage import Store
from security import Auth
from cache import StateCache
from web import make_handler


def verify_core_views(page, origin):
    page.goto(origin + "/#transacties?datum=2025-04-07")
    search = page.locator("#transaction-search")
    transaction_type = page.locator("#transaction-type")
    account = page.locator("#account-filter")
    holding = page.locator("#transaction-list").get_by_text("Mobile test holding")
    expect(search).to_have_value("2025-04-07")
    expect(holding).to_be_visible()

    page.goto(origin + "/#transacties")
    expect(holding).to_be_visible()
    broker_id = account.locator("option").nth(1).get_attribute("value")
    assert broker_id and broker_id != "all"
    account.select_option(broker_id)
    expect(holding).to_be_visible()
    search.fill("2025-04-07")
    transaction_type.select_option("BUY")
    page.reload()
    expect(account).to_have_value(broker_id, timeout=15000)
    expect(search).to_have_value("2025-04-07")
    expect(transaction_type).to_have_value("BUY")
    expect(holding).to_be_visible()
    for width in (390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        page.locator("#transaction-list button").click()
        expect(page.locator("#transaction-editor")).to_be_visible()
        page.locator("#transaction-close").click()
        expect(page.locator("#transaction-editor")).to_be_hidden()

    page.goto(origin + "/#rapporten-months")
    year = page.locator("#report-year")
    alternate_year = str(date.today().year + 1)
    expect(year.locator(f'option[value="{alternate_year}"]')).to_have_count(1)
    year.select_option(alternate_year)
    page.reload()
    expect(year).to_have_value(alternate_year, timeout=15000)
    expect(account).to_have_value(broker_id)

    page.goto(origin + "/#rapporten")
    for width in (390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 900})
        expect(page.locator("#report-metrics")).to_be_visible(timeout=15000)
        overflow = page.evaluate("""() => {
            const root = document.documentElement;
            if (root.scrollWidth <= innerWidth) return null;
            const visible = [...document.querySelectorAll('main *')]
                .filter(element => {
                    const rect = element.getBoundingClientRect();
                    return rect.width > 0 && rect.right > innerWidth;
                })
                .slice(0, 12)
                .map(element => [element.tagName, element.id, String(element.className),
                    Math.round(element.getBoundingClientRect().right)]);
            const intrinsic = [...document.querySelectorAll('main, main *')]
                .filter(element => element.clientWidth > 0
                    && element.scrollWidth > element.clientWidth
                    && getComputedStyle(element).overflowX === 'visible')
                .slice(0, 15)
                .map(element => [element.tagName, element.id, String(element.className),
                    element.clientWidth, element.scrollWidth]);
            return {width: innerWidth, actual: root.scrollWidth, visible, intrinsic};
        }""")
        assert overflow is None, overflow
    account.select_option("all")
    expect(account).to_have_value("all")


def main():
    with tempfile.TemporaryDirectory() as folder:
        store = Store(folder)
        store.add({"symbol": "MOB.AS", "exchange": "AMSTERDAM", "currency": "EUR",
                   "name": "Mobile test holding", "quantity": 2, "price": 10,
                   "purchased_on": "2025-04-07"})
        auth = Auth(store)
        auth.enable("browseradmin", "Browser-test-password-2026")
        handler = make_handler(store, auth, StateCache(), {}, 900,
                               threading.Lock(), threading.Event(), enable_demo=False)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.set_default_timeout(10000)
                page.set_default_navigation_timeout(12000)
                page.route("**/*", lambda route: route.continue_() if
                           route.request.url.startswith(origin + "/") else route.abort())
                page.goto(origin)
                onboarding = page.get_by_role('dialog', name='Kies je taal / Choose your language / Elige tu idioma')
                expect(onboarding).to_be_visible(timeout=15000)
                onboarding.get_by_role('button', name='Opslaan / Save / Guardar').click()
                expect(onboarding).to_be_hidden(timeout=15000)
                expect(page.locator("#login-panel")).to_be_visible(timeout=15000)
                page.locator("#login-form [name=username]").fill("browseradmin")
                page.locator("#login-form [name=password]").fill("Browser-test-password-2026")
                page.locator("#login-form button[type=submit]").click()
                expect(page.locator("#login-panel")).to_be_hidden(timeout=15000)
                expect(page.locator("#account-open")).to_be_visible(timeout=15000)
                expect(page.locator('[data-page="home"]')).to_be_visible()
                page.set_viewport_size({"width": 390, "height": 844})
                menu = page.locator("#menu-toggle")
                menu.click()
                expect(menu).to_have_attribute("aria-expanded", "true")
                expect(page.locator('#sidebar a[data-route="home"]')).to_be_focused()
                page.keyboard.press("Escape")
                expect(menu).to_have_attribute("aria-expanded", "false")
                expect(menu).to_be_focused()
                menu.click()
                page.locator('#sidebar a[data-route="dividend"]').click()
                expect(page).to_have_url(origin + "/#dividend")
                expect(menu).to_have_attribute("aria-expanded", "false")
                expect(page.locator("#main-content")).to_be_focused()
                page.set_viewport_size({"width": 1280, "height": 900})
                page.locator('a[data-route="dividend"]').click()
                expect(page).to_have_url(origin + "/#dividend")
                expect(page.locator('[data-page="dividend"]').first).to_be_visible()
                page.locator('a[data-route="transacties"]').click()
                expect(page).to_have_url(origin + "/#transacties")
                expect(page.locator('[data-page="transacties"]').first).to_be_visible()
                verify_core_views(page, origin)
                # Health Center: admin access, real health response and mobile layout.
                print('Health Center browser: open dashboard', flush=True)
                page.locator('a[data-route="health-center"]').click()
                expect(page).to_have_url(origin + "/#health-center")
                expect(page.locator('[data-page="health-center"]')).to_be_visible()
                expect(page.locator("#health-technical .health-check-item")).to_have_count(5)
                expect(page.locator("#health-financial .health-check-item")).to_have_count(9)
                expect(page.locator('a[data-route="health-center"] svg.nav-icon')).to_have_count(1)
                expect(page.locator("#health-summary")).not_to_have_text("Controles laden…")
                print('Health Center browser: desktop checks passed; resize mobile', flush=True)
                page.set_viewport_size({"width": 390, "height": 844})
                expect(page.locator("#health-technical .health-check-item")).to_have_count(5)
                shell = page.locator('[data-page="health-center"] .health-shell').bounding_box()
                assert shell and shell["x"] >= 0 and shell["x"] + shell["width"] <= 391, shell
                refresh = page.locator("#health-refresh").bounding_box()
                assert refresh and 38 <= refresh["height"] <= 52, refresh
                action = page.locator("#health-quotes").bounding_box()
                assert action and action["height"] <= 55, action
                page.evaluate("location.hash = '#security-center'")
                expect(page.locator('[data-page="security-center"]')).to_be_visible()
                expect(page.locator('[data-page="health-center"]')).not_to_be_visible()
                security_shell = page.locator('[data-page="security-center"] .health-shell').bounding_box()
                assert security_shell and security_shell["x"] >= 0 and security_shell["x"] + security_shell["width"] <= 391, security_shell
                expect(page.locator("#health-security .health-check-item")).to_have_count(4)
                expect(page.locator('a[data-route="security-center"] svg.nav-icon')).to_have_count(1)
                page.locator('#security-refresh').click()
                expect(page.locator('#security-refresh')).to_be_enabled()
                page.route("**/api/security-audits", lambda route: route.fulfill(json={"version": "test", "checks": [], "certificate": {"status": "ok", "detail": "private-host"}, "cves": {"count": 1, "items": [{"id": "CVE-test", "image": "portfolio", "package": "pkg", "severity": "HIGH", "installed": "1", "fixed": "2"}]}}))
                with page.expect_download() as download:
                    page.locator('#security-export').click()
                import json
                report = json.loads(download.value.path().read_text())
                assert report["cves"]["items"][0]["id"] == "CVE-test"
                assert report["app_version"] == "test"
                assert "private-host" not in str(report)
                assert "financial_checks" not in report
                assert all(item["key"].startswith("security_") for item in report["local_checks"])
                page.unroute("**/api/security-audits")
                print('Health Center browser: mobile measurements passed', flush=True)
                page.set_viewport_size({"width": 1280, "height": 900})
                year = date.today().year - 1
                store.add({"symbol": "HEAT.AS", "exchange": "AMSTERDAM", "currency": "EUR",
                           "name": "Heatmap fixture", "quantity": 1, "price": 110,
                           "purchased_on": f"{year}-01-20"})
                prices = [
                    {"day": f"{year - 1}-12-01", "price": "100"},
                    {"day": f"{year}-01-01", "price": "110"},
                    {"day": f"{year}-02-01", "price": "99"},
                    {"day": f"{year}-04-01", "price": "110"},
                    {"day": f"{year}-12-01", "price": "125"},
                    {"day": f"{year + 1}-01-01", "price": "150"},
                ]
                page.route("**/api/instrument/company?*", lambda route: route.fulfill(json={}))
                with patch("provider.fetch_monthly_prices", return_value=prices) as monthly:
                    page.evaluate("location.hash = '#aandeel?symbol=HEAT.AS&exchange=AMSTERDAM&currency=EUR'")
                    heatmap = page.locator("#stock-monthly-table")
                    expect(heatmap).to_be_visible()
                    expect(heatmap.locator("tbody tr")).to_have_count(6)
                    expect(heatmap.get_by_role("columnheader").nth(1)).to_have_text("Jaarresultaat")
                    rows = heatmap.locator("tbody tr")
                    expect(rows.nth(0).locator("td").first).to_have_text("+20,0%")
                    cells = rows.nth(1).locator("td")
                    expect(cells.nth(0)).to_have_text("+25,0%")
                    expect(cells.nth(1)).to_have_text("+10,0%")
                    expect(cells.nth(2)).to_have_text("-10,0%")
                    expect(cells.nth(4)).to_have_text("—")
                    expect(rows.nth(2).locator("td").first).to_have_text("—")
                    monthly.assert_called_once_with("HEAT.AS", "AMSTERDAM", "EUR", store)
                scroll = page.locator("#stock-monthly-grid .scroll")
                for width in (390, 768, 1280):
                    page.set_viewport_size({"width": width, "height": 900})
                    assert page.evaluate("document.documentElement.scrollWidth") <= width
                page.set_viewport_size({"width": 390, "height": 844})
                assert scroll.evaluate("(element) => element.scrollWidth > element.clientWidth")
                page.set_viewport_size({"width": 1280, "height": 900})
                print('Health Center browser: open account and logout', flush=True)
                page.locator('a[data-route="account"]').click()
                expect(page.locator("#logout")).to_be_visible()
                page.locator("#logout").click()
                expect(page.locator("#login-panel")).to_be_visible(timeout=15000)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join()


if __name__ == "__main__":
    main()
