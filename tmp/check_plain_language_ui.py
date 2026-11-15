"""Plain language visual QA using read-only calculations and intercepted chat."""
import json
import re
import subprocess
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(path, payload=None):
    req = urllib.request.Request('http://localhost:8000' + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Content-Type':'application/json'} if payload is not None else {})
    with opener.open(req, timeout=15) as response:
        return json.load(response)
vehicles = request('/api/v1/vehicles')
profiles = request('/api/v1/tools/cost/profiles')
profile = profiles['profiles'][0]
cost = request('/api/v1/tools/cost/estimate', {'vehicle_id':profile['vehicle_id'], 'configuration_id':profile['configuration_id'], 'daily_distance_km':30, 'charging_mode':'home'})
rendered = subprocess.run(['docker','compose','exec','-T','backend','python','-c',
    "from app.agent.tool_calling.vehicle_facts import lookup, render; print(render(lookup('Amio',['price','charge_time'])))"],
    capture_output=True, text=True, encoding='utf-8', check=True).stdout.strip()
assert 'catalog' not in rendered.lower()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe', headless=True)
    for width, label in [(1366,'desktop'),(390,'mobile')]:
        context = browser.new_context(viewport={'width':width,'height':950})
        page = context.new_page()
        page.set_default_timeout(15000)
        def api(route):
            path = route.request.url.split('/api/v1',1)[1]
            headers = {'Access-Control-Allow-Origin':'http://localhost:3000', 'Access-Control-Allow-Headers':'*', 'Access-Control-Allow-Methods':'*'}
            if route.request.method == 'OPTIONS':
                route.fulfill(status=204,headers=headers)
                return
            if path.startswith('/chat/stream'):
                result = {'response':rendered, 'conversation_id':'plain-copy-qa',
                          'recommendations':[{'vehicle_id':'vinfast-amio','reasons':[]}], 'sources':[], 'suggested_actions':[]}
                route.fulfill(status=200,headers=headers,content_type='text/event-stream',
                    body='data: '+json.dumps({'type':'complete','data':result})+'\n\n')
                return
            data = cost if path.startswith('/tools/cost/estimate') else profiles if path.startswith('/tools/cost/profiles') else vehicles if path.startswith('/vehicles') else {'items':[]}
            route.fulfill(status=200,headers=headers,content_type='application/json',body=json.dumps(data))
        page.route('**/api/v1/**',api)
        page.goto('http://localhost:3000/cost',wait_until='networkidle')
        expect(page.locator('#vehicle-profile')).to_contain_text('Chọn mẫu xe và số lượng pin')
        page.locator('#vehicle-profile').click()
        page.locator('#vehicle-profile-options [role=option]').nth(1).click()
        expect(page.locator('#vehicle-profile')).to_contain_text('1 pin')
        page.locator('#charging').select_option('home')
        page.locator('#daily-km').fill('30')
        page.get_by_role('button',name='Ước tính chi phí',exact=True).click()
        page.get_by_text('Thông tin dùng để tính',exact=True).click()
        details = page.locator('.cost-results details')
        expect(details).to_contain_text('Giá điện/sạc (đồng/kWh)')
        expect(details).to_contain_text('Điện tiêu thụ ước tính khi sạc')
        assert not re.search(r'catalog|snapshot|Derived planning|Derived from battery|electricity_price|gas_consumption|ev_energy_profile|project_reference', page.locator('.cost-page').inner_text(),re.I)
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=f'E:/P-148/frontend/reports/plain-language-cost-{label}.png',full_page=True)
        page.goto('http://localhost:3000/advisor',wait_until='networkidle')
        page.locator('textarea, input[placeholder*="Hỏi"]').first.fill('Giá và thời gian sạc của Amio?')
        page.get_by_role('button',name='Gửi',exact=True).click()
        expect(page.locator('.chat-message').last).to_contain_text('Giá tham khảo trong danh mục xe')
        expect(page.locator('.vehicle-card').first).to_contain_text('Đi học, đi lại trong phố')
        assert not re.search(r'catalog|\bbackend\b|SCHOOL_URBAN|one_battery', page.locator('.chat-message').last.inner_text(),re.I)
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=f'E:/P-148/frontend/reports/plain-language-advisor-{label}.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(f'PASS {label}: cost assumptions, battery choice, sourced fact reply and vehicle labels are understandable',flush=True)
        context.close()
    browser.close()
