"""Render the actual synthetic runtime result in isolated desktop/mobile browsers."""
import json
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
payload = json.loads((ROOT / "tmp/advisor-cards-payload.json").read_text(encoding="utf-8"))
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open("http://localhost:8000/api/v1/vehicles", timeout=15) as response:
    vehicles = json.load(response)
(ROOT / "reports/advisor-card-alignment").mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe", headless=True)
    for width, label in [(1366, "desktop"), (390, "mobile")]:
        context = browser.new_context(viewport={"width": width, "height": 1000})
        page = context.new_page()
        def api(route):
            headers = {"Access-Control-Allow-Origin": "http://localhost:3000", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
            if route.request.method == "OPTIONS":
                route.fulfill(status=204, headers=headers)
            elif "/chat/stream" in route.request.url:
                route.fulfill(status=200, headers=headers, content_type="text/event-stream",
                    body="data: " + json.dumps({"type": "complete", "data": payload}) + "\n\n")
            else:
                route.fulfill(status=200, headers=headers, content_type="application/json",
                    body=json.dumps(vehicles if "/vehicles" in route.request.url else {"items": []}))
        page.route("**/api/v1/**", api)
        page.goto("http://localhost:3000/advisor", wait_until="networkidle")
        page.locator('textarea, input[placeholder*="Hỏi"]').first.fill("Chiếc xe rẻ nhất bên mình là chiếc nào?")
        page.get_by_role("button", name="Gửi", exact=True).click()
        expect(page.locator(".vehicle-card")).to_have_count(2)
        assert page.locator(".vehicle-card h3").all_text_contents() == ["VinFast Amio", "VinFast Amio S"]
        page.locator(".vehicle-card").first.scroll_into_view_if_needed()
        page.screenshot(path=str(ROOT / f"reports/advisor-card-alignment/{label}.png"), full_page=True)
        print(label + ": exactly Amio and Amio S; passed")
        context.close()
    browser.close()
