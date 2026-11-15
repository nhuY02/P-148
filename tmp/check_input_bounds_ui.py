"""Chromium QA with intercepted APIs and synthetic auth; no real leads or model calls."""
import base64
import json
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(path):
    with opener.open('http://localhost:8000' + path, timeout=15) as response:
        return json.load(response)

print('Loading read-only catalog fixtures', flush=True)
vehicles = get('/api/v1/vehicles')
profiles = get('/api/v1/tools/cost/profiles')
row = next(r for r in vehicles['items'] if r['identity']['vehicle_id'] == 'vinfast-amio')
vehicles = {'items': [row]}
exp = time.time() + 7200
payload = {'sub': 'synthetic-ui-buyer', 'role': 'customer', 'jti': 'synthetic-bounds-session', 'exp': exp, 'idle_timeout_seconds': 3600}
token = 'x.' + base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=') + '.x'
reports = Path('E:/P-148/frontend/reports')

with sync_playwright() as p:
    print('Launching isolated Chromium', flush=True)
    browser = p.chromium.launch(executable_path='C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe', headless=True)
    for width, label in [(1366, 'desktop'), (390, 'mobile')]:
        context = browser.new_context(viewport={'width': width, 'height': 950})
        page = context.new_page()
        page.set_default_timeout(10000)
        print(f'Checking {label}', flush=True)
        writes = []
        costs = []
        def api(route):
            url = route.request.url
            headers = {'Access-Control-Allow-Origin': 'http://localhost:3000', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': '*'}
            if route.request.method == 'OPTIONS':
                route.fulfill(status=204, headers=headers)
                return
            data = {}
            if '/tools/cost/profiles' in url:
                data = profiles
            elif '/tools/cost/estimate' in url:
                body = route.request.post_data_json
                costs.append(body)
                data = {'monthly_distance_km': body['daily_distance_km'] * body['days_per_month'], 'charging_mode': 'home',
                    'estimated_saving_per_month_vnd': 1000, 'electricity_cost_per_km_vnd': 50,
                    'gasoline_cost_per_km_vnd': 100, 'electricity_cost_per_month_vnd': 1000,
                    'gasoline_cost_per_month_vnd': 2000, 'warnings': ['Ket qua QA gia lap'], 'assumptions': []}
            elif '/tools/installment/estimate' in url:
                data = {'principal_vnd': 8120000, 'monthly_payment_vnd': 800000, 'total_repayment_vnd': 13080000,
                        'total_interest_vnd': 1480000, 'assumptions': []}
            elif '/auth/session' in url or '/auth/activity' in url:
                data = {'idle_expires_at': time.time()+3600, 'expires_at': exp, 'server_time': time.time(), 'idle_timeout_seconds': 3600}
            elif '/auth/me' in url:
                data = {'id':'synthetic-ui-buyer', 'role':'customer', 'email':'qa@example.test', 'full_name':'Synthetic Buyer'}
            elif '/vehicles' in url:
                data = vehicles
            elif '/leads' in url and route.request.method == 'POST':
                writes.append(route.request.post_data_json)
                route.fulfill(status=422, headers=headers, content_type='application/json', body=json.dumps({'detail':'QA: no real write'}))
                return
            elif '/notifications' in url or '/stores' in url:
                data = {'items': [], 'unread_count': 0}
            route.fulfill(status=200, headers=headers, content_type='application/json', body=json.dumps(data))
        page.route('**/api/v1/**', api)
        page.goto('http://localhost:3000/cost', wait_until='networkidle')
        print('Cost page loaded', flush=True)
        page.locator('#vehicle-profile').click()
        page.locator('#vehicle-profile-options [role=option]').nth(1).click()
        page.locator('#charging').select_option('home')
        calculate = page.get_by_role('button', name='Ước tính chi phí', exact=True)
        for value in ['99999', '-1', '0', '1000.1']:
            page.locator('#daily-km').fill(value)
            calculate.click()
            expect(page.locator('.cost-form [role=alert]')).to_contain_text('không vượt')
            assert len(costs) == 0
        page.screenshot(path=str(reports / f'input-bounds-cost-error-{label}.png'), full_page=True)
        page.locator('#daily-km').fill('30')
        page.locator('#days').fill('1.5')
        calculate.click()
        expect(page.locator('.cost-form [role=alert]')).to_contain_text('Số ngày')
        assert len(costs) == 0
        page.locator('#days').fill('30')
        page.locator('#electricity').fill('100001')
        calculate.click()
        expect(page.locator('.cost-form [role=alert]')).to_contain_text('Giá điện')
        assert len(costs) == 0
        page.locator('#daily-km').fill('350.5')
        page.locator('#electricity').fill('20000')
        expect(page.locator('.cost-form')).to_contain_text('nhầm km/ngày')
        expect(page.locator('.cost-form')).to_contain_text('Giá điện khá cao')
        calculate.click()
        expect(page.locator('.result-hero')).to_be_visible()
        assert len(costs) == 1 and costs[0]['daily_distance_km'] == 350.5
        page.screenshot(path=str(reports / f'input-bounds-cost-warning-{label}.png'), full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')

        page.evaluate('''token => {localStorage.setItem('xe-x-access-token', token);
        localStorage.setItem('xe-x-access-token:idle', JSON.stringify({id:'synthetic-bounds-session', deadline: Date.now()+3600000, serverTime:0}));}''', token)
        page.goto('http://localhost:3000/deposit?kind=deposit', wait_until='networkidle')
        page.locator('#purchase-vehicle').click()
        page.locator('#purchase-vehicle-options [role=option]').nth(1).click()
        page.locator('#deposit-amount').fill('11600001')
        page.locator('#customer-name').fill('Synthetic Buyer')
        page.locator('#customer-phone').fill('0901234567')
        page.locator('form input[type=checkbox]').check()
        page.locator('form button[type=submit]').click()
        expect(page.locator('form [role=alert]')).to_contain_text('không được vượt giá xe')
        assert not writes
        page.screenshot(path=str(reports / f'input-bounds-deposit-error-{label}.png'), full_page=True)

        page.goto('http://localhost:3000/installment', wait_until='networkidle')
        price = page.locator('#vehicle-price')
        if not price.count():
            price = page.locator('#price')
        price.fill('1000000001')
        page.get_by_role('button', name='Ước tính trả góp', exact=True).click()
        expect(page.locator('.installment-form [role=alert]')).to_contain_text('Giá xe')
        page.locator('#finance-vehicle').click()
        page.locator('#finance-vehicle-options [role=option]').nth(1).click()
        page.locator('#months').fill('12')
        page.locator('#annual-rate').fill('12')
        page.get_by_role('button', name='Ước tính trả góp', exact=True).click()
        expect(page.locator('#installment-income')).to_be_visible()
        page.locator('#installment-income').fill('200000000')
        expect(page.locator('.installment-results')).to_contain_text('Thu nhập tự khai khá cao')
        page.screenshot(path=str(reports / f'input-bounds-income-warning-{label}.png'), full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(f'PASS {label}: invalid km/days/electricity/deposit/price blocked, warnings shown, decimal km accepted, no leads sent')
        context.close()
    browser.close()
