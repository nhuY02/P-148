"""BUG-09 Chromium regression: isolated contexts and intercepted calculation API."""
import json
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open('http://localhost:8000/api/v1/tools/cost/profiles', timeout=15) as response:
    profiles = json.load(response)

def estimate(body):
    distance = body['daily_distance_km'] * body['days_per_month']
    return {'monthly_distance_km':distance,'charging_mode':body['charging_mode'],
        'estimated_saving_per_month_vnd':distance,'electricity_cost_per_km_vnd':1,
        'gasoline_cost_per_km_vnd':2,'electricity_cost_per_month_vnd':distance,
        'gasoline_cost_per_month_vnd':distance*2,'warnings':[],'assumptions':[]}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe', headless=True)
    for width,label in [(1366,'desktop'),(390,'mobile')]:
        context = browser.new_context(viewport={'width':width,'height':950})
        page = context.new_page()
        page.set_default_timeout(15000)
        calls,held = [],[]
        mode = ['auto']
        headers = {'Access-Control-Allow-Origin':'http://localhost:3000','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'}
        def api(route):
            if route.request.method == 'OPTIONS':
                route.fulfill(status=204,headers=headers)
                return
            if '/tools/cost/estimate' in route.request.url:
                body = route.request.post_data_json
                calls.append(body)
                if mode[0] == 'hold': held.append((route,body))
                else: route.fulfill(status=200,headers=headers,content_type='application/json',body=json.dumps(estimate(body)))
            else:
                data = profiles if '/tools/cost/profiles' in route.request.url else {'items':[]}
                route.fulfill(status=200,headers=headers,content_type='application/json',body=json.dumps(data))
        page.route('**/api/v1/**',api)
        page.goto('http://localhost:3000/cost',wait_until='networkidle')
        button = page.get_by_role('button',name='Ước tính chi phí',exact=True)
        results = page.locator('.result-hero')
        error = page.locator('.cost-form [role=alert]')
        def choose(index):
            page.locator('#vehicle-profile').click()
            page.locator('#vehicle-profile-options [role=option]').nth(index).click()
        def calculate():
            button.click()
            expect(results).to_be_visible()
        def release(index,status=200):
            route,body = held.pop(index)
            route.fulfill(status=status,headers=headers,content_type='application/json',
                body=json.dumps(estimate(body) if status==200 else {'detail':'Lần tính cũ gặp lỗi.'}))
        choose(1)
        page.locator('#charging').select_option('home')
        page.locator('#daily-km').fill('30')
        calculate()
        expect(results).to_contain_text('900 km/tháng')
        page.locator('#daily-km').fill('-5')
        expect(results).to_have_count(0)
        button.click()
        expect(error).to_contain_text('Quãng đường')
        assert len(calls)==1
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=str(root/'reports'/f'bug009-cost-invalid-{label}.png'),full_page=True)
        page.locator('#daily-km').fill('30')
        expect(error).to_have_count(0)
        calculate()
        page.locator('#days').fill('15')
        expect(results).to_have_count(0)
        calculate()
        page.locator('#charging').select_option('public')
        expect(results).to_have_count(0)
        calculate()
        page.locator('#electricity').fill('5000')
        expect(results).to_have_count(0)
        calculate()
        choose(2)
        expect(results).to_have_count(0)
        calculate()
        choose(0)
        expect(results).to_have_count(0)
        before=len(calls)
        button.click()
        expect(error).to_contain_text('chọn mẫu xe')
        assert len(calls)==before
        choose(1)
        page.locator('#days').fill('30')
        mode[0]='hold'
        with page.expect_request('**/tools/cost/estimate'):
            button.click()
        page.locator('#daily-km').fill('-5')
        expect(button).to_be_enabled()
        button.click()
        expect(error).to_contain_text('Quãng đường')
        release(0)
        page.wait_for_load_state('networkidle')
        expect(results).to_have_count(0)
        expect(error).to_contain_text('Quãng đường')
        page.locator('#daily-km').fill('30')
        with page.expect_request('**/tools/cost/estimate'): button.click()
        page.locator('#daily-km').fill('60')
        with page.expect_request('**/tools/cost/estimate'): button.click()
        release(1)
        expect(results).to_contain_text('1.800 km/tháng')
        release(0,status=422)
        page.wait_for_load_state('networkidle')
        expect(results).to_contain_text('1.800 km/tháng')
        expect(error).to_have_count(0)
        expect(button).to_be_enabled()
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=str(root/'reports'/f'bug009-cost-latest-{label}.png'),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'PASS {label}: BUG-09, all inputs, invalid calls blocked, late success/error ignored',flush=True)
        context.close()
    browser.close()
