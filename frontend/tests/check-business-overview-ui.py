"""Read-only browser fixtures: charts, filters, failures and late responses."""
import base64
import json
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
encode = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
token = encode({"alg": "none"}) + "." + encode({"exp": int(time.time()) + 3600, "jti": "business-ui", "role": "admin"}) + ".fixture"


def report(url):
    query = parse_qs(urlsplit(url).query)
    end = date.fromisoformat(query.get("end_date", ["2026-10-20"])[0])
    start = date.fromisoformat(query["start_date"][0]) if "start_date" in query else end - timedelta(days=int(query.get("days", [30])[0]) - 1)
    days = (end - start).days + 1
    total = 3 if days == 7 else 8
    daily = [{"date": (start + timedelta(days=i)).isoformat(), "deposit": 0, "installment": 0,
              "purchase_advice": 0, "other": 0, "total": 0} for i in range(days)]
    daily[-1].update(deposit=total - 2, installment=1, purchase_advice=1, total=total)
    return {"start_date": start.isoformat(), "end_date": end.isoformat(), "timezone": "Asia/Ho_Chi_Minh",
        "generated_at": "2026-10-20T02:00:00Z", "summary": {"requests": total, "customers": 2,
        "deposit": total - 2, "installment": 1, "purchase_advice": 1, "other": 0}, "daily": daily,
        "statuses": [{"status": status, "count": amount} for status, amount in
                     [("pending_review", total - 2), ("needs_info", 0), ("confirmed", 1), ("approved", 1), ("rejected", 0)]],
        "vehicles": [{"vehicle_id": "vinfast-amio", "name": "VinFast Amio", "count": total - 1},
                     {"vehicle_id": "vinfast-evo", "name": "VinFast Evo", "count": 1}], "other_vehicle_requests": 0}


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe")
    for width in [1366, 390]:
        context = browser.new_context(viewport={"width": width, "height": 950})
        context.add_init_script('localStorage.setItem("xe-x-admin-access-token",' + json.dumps(token) + ');'
            'localStorage.setItem("xe-x-admin-access-token:idle",JSON.stringify({id:"business-ui",deadline:Date.now()+1800000,serverTime:0}));')
        mode, held, calls = ["auto"], [], []
        headers = {"Access-Control-Allow-Origin": "http://localhost:3000", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
        def respond(route):
            route.fulfill(status=200, headers=headers, json=report(route.request.url))
        def intercept(route):
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=headers)
                return
            url = route.request.url
            if "/admin/business-overview" in url:
                calls.append(url)
                if mode[0] == "hold":
                    held.append(route)
                elif mode[0] == "fail":
                    route.fulfill(status=503, headers=headers, json={"detail": "Chưa tải được thống kê."})
                else:
                    respond(route)
                return
            if "/auth/me" in url:
                data = {"id": "fixture", "role": "admin", "must_change_password": False}
            elif "/auth/session" in url or "/auth/activity" in url:
                data = {"server_time": time.time(), "expires_at": time.time() + 3600,
                        "idle_expires_at": time.time() + 1800, "idle_timeout_seconds": 1800}
            elif "/admin/overview" in url:
                data = {"users": 22, "staff": 3, "admins": 1, "leads_waiting": 8, "bug_reports_open": 2}
            else:
                data = {"items": []}
            route.fulfill(status=200, headers=headers, json=data)
        context.route("**/api/v1/**", intercept)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://localhost:3000/admin", wait_until="domcontentloaded")
        stats = page.locator(".business-stats article strong")
        expect(stats.first).to_have_text("8")
        expect(page.locator(".business-chart-card")).to_have_count(3)
        page.get_by_text("Xem số liệu theo ngày", exact=True).focus()
        page.keyboard.press("Enter")
        expect(page.locator(".business-data-details tbody tr")).to_have_count(30)
        page.get_by_text("Xem số liệu theo ngày", exact=True).click()
        page.locator(".business-overview").evaluate("e=>{const p=document.createElement('p');p.textContent='Dữ liệu kiểm thử giao diện, không phải số liệu thực tế';e.prepend(p)}")
        page.screenshot(path=str(root / "reports" / f"business-overview-{width}.png"), full_page=True)
        period = page.get_by_label("Khoảng thời gian", exact=True)
        submit = page.get_by_role("button", name="Xem thống kê", exact=True)
        period.select_option("7")
        submit.click()
        expect(stats.first).to_have_text("3")
        period.select_option("custom")
        page.get_by_label("Từ ngày", exact=True).fill("2026-10-20")
        page.get_by_label("Đến ngày", exact=True).fill("2026-10-01")
        before = len(calls)
        submit.click()
        expect(page.locator(".business-overview [role=alert]")).to_contain_text("chưa được áp dụng")
        assert len(calls) == before
        page.get_by_label("Từ ngày", exact=True).fill("2026-10-01")
        page.get_by_label("Đến ngày", exact=True).fill("2026-10-02")
        submit.click()
        expect(page.locator(".business-range")).to_contain_text("01/10/2026 – 02/10/2026")
        mode[0] = "fail"
        submit.click()
        expect(page.get_by_role("button", name="Thử lại thống kê", exact=True)).to_be_visible()
        expect(page.locator(".business-report")).to_have_count(0)
        mode[0] = "auto"
        page.get_by_role("button", name="Thử lại thống kê", exact=True).click()
        expect(stats.first).to_have_text("8")
        mode[0] = "hold"
        period.select_option("7")
        with page.expect_request("**/admin/business-overview?days=7"):
            submit.click()
        mode[0] = "auto"
        period.select_option("30")
        submit.click()
        expect(stats.first).to_have_text("8")
        respond(held.pop())
        page.wait_for_load_state("networkidle")
        expect(stats.first).to_have_text("8")
        assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
        assert not errors, errors
        print(f"PASS {width}: charts, accessible data, 7/30/custom filters, invalid dates, retry and stale response")
        context.close()
    browser.close()
