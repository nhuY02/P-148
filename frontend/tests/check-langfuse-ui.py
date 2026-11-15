"""Isolated admin layout checks: no real login, tracking or provider requests."""
import base64
import json
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
encode = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
token = encode({"alg": "none"}) + "." + encode({
    "sub": "layout-fixture", "exp": int(time.time()) + 3600, "jti": "ai-layout-fixture", "role": "admin",
}) + ".fixture"

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe")
    for width in [1366, 390]:
        context = browser.new_context(viewport={"width": width, "height": 950})
        context.add_init_script('localStorage.setItem("xe-x-admin-access-token",' + json.dumps(token) + ');'
            'localStorage.setItem("xe-x-admin-access-token:idle",JSON.stringify({id:"ai-layout-fixture",deadline:Date.now()+1800000,serverTime:0}));')
        mode = ["disabled"]
        def intercept(route):
            headers = {"Access-Control-Allow-Origin": "http://localhost:3000", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=headers)
                return
            url = route.request.url
            if "/admin/ai-monitoring" in url:
                data = {"enabled": mode[0] != "disabled", "configured": mode[0] not in {"disabled", "not_configured"},
                    "state": "connected" if mode[0] == "empty" else mode[0], "environment": "test",
                    "window_hours": 24, "limit": 50, "has_more": True, "items": []}
                if mode[0] == "connected":
                    data["items"] = [{"id": f"fixture-{index}", "started_at": "2026-10-20T02:00:00Z",
                        "duration_ms": 1200 + index * 900, "level": level, "tokens": None if index == 1 else 25,
                        "cost_usd": None if index == 1 else 0.0012}
                        for index, level in enumerate(["DEFAULT", "WARNING", "ERROR"])]
            elif "/auth/session" in url or "/auth/activity" in url:
                data = {"server_time": time.time(), "idle_expires_at": time.time() + 1800,
                        "expires_at": time.time() + 3600, "idle_timeout_seconds": 1800}
            elif "/auth/me" in url:
                data = {"id": "fixture", "role": "admin", "full_name": "Kiểm tra giao diện",
                        "email": "layout@example.invalid", "must_change_password": False}
            else:
                data = {"items": []}
            route.fulfill(status=200, headers=headers, json=data)
        context.route("**/api/v1/**", intercept)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://localhost:3000/admin", wait_until="domcontentloaded")
        page.get_by_role("button", name="Theo dõi AI", exact=True).click()
        monitor = page.locator(".ai-monitor")
        expect(monitor.get_by_text("Chưa bật theo dõi AI.", exact=False)).to_be_visible()
        for state in ["empty", "connected", "unavailable", "not_configured", "invalid_credentials"]:
            mode[0] = state
            page.get_by_role("button", name="Tải lại dữ liệu AI", exact=True).click()
            expect(monitor).to_have_attribute("aria-busy", "false")
            if state == "connected":
                expect(monitor.locator("tbody tr")).to_have_count(3)
                expect(monitor).to_contain_text("Chưa có")
                page.evaluate('''() => { const p=document.createElement('p'); p.textContent='Dữ liệu kiểm thử giao diện — không phải dữ liệu thật'; document.querySelector('.ai-monitor').prepend(p); }''')
                page.screenshot(path=str(root / "reports" / f"langfuse-admin-{width}.png"), full_page=True)
            elif state == "empty":
                expect(monitor).to_contain_text("Chưa có lượt xử lý AI")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        print(f"PASS {width}: configuration, empty, connected, provider errors; no overflow or JS errors")
        context.close()
    browser.close()
