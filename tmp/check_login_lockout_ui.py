"""UI-only QA: intercept every API request, never touches real accounts."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path('E:/P-148/frontend/reports')
ROOT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe', headless=True)
    for width, label in [(1366, 'desktop'), (390, 'mobile')]:
        for role, path in [('customer', '/login'), ('staff', '/staff/login'), ('admin', '/admin/login')]:
            context = browser.new_context(viewport={'width': width, 'height': 900})
            page = context.new_page()
            calls = []
            scenario = ['account']

            def api(route):
                headers = {'Access-Control-Allow-Origin': 'http://localhost:3000',
                           'Access-Control-Allow-Headers': '*',
                           'Access-Control-Allow-Methods': 'POST,GET,OPTIONS',
                           'Access-Control-Expose-Headers': 'Retry-After, X-Auth-Error'}
                if route.request.method == 'OPTIONS':
                    route.fulfill(status=204, headers=headers)
                    return
                if '/auth/' in route.request.url and route.request.method == 'POST':
                    calls.append(route.request.url)
                    if scenario[0] == 'account':
                        headers.update({'Retry-After': '600', 'X-Auth-Error': 'account_locked'})
                    route.fulfill(status=429, headers=headers, content_type='application/json',
                                  body=json.dumps({'detail': 'Tài khoản tạm khóa.' if scenario[0] == 'account' else 'Quá nhiều yêu cầu. Vui lòng thử lại sau.'}))
                else:
                    route.fulfill(status=200, headers=headers, content_type='application/json', body='{}')

            page.route('**/api/v1/**', api)
            page.goto('http://localhost:3000' + path, wait_until='networkidle')
            page.clock.install()
            email = page.locator('form input[type=email]')
            password = page.locator('form input[type=password]')
            submit = page.locator('form button[type=submit]')
            email.fill('lock-qa@example.test')
            password.fill('SyntheticPassword123!')
            submit.click()
            expect(page.locator('[role=timer]')).to_have_text('10:00')
            expect(password).to_be_disabled()
            expect(password).to_have_value('')
            expect(submit).to_be_disabled()
            expect(email).to_be_enabled()
            page.screenshot(path=str(ROOT / f'login-lockout-{role}-{label}.png'), full_page=True)
            email.fill('other-qa@example.test')
            expect(password).to_be_enabled()
            expect(submit).to_be_enabled()
            expect(page.locator('[role=timer]')).to_have_count(0)
            email.fill('LOCK-QA@example.test')
            expect(password).to_be_disabled()
            page.clock.fast_forward(61_000)
            expect(page.locator('[role=timer]')).to_have_text('08:59')
            page.clock.fast_forward(540_000)
            expect(password).to_be_enabled()
            expect(submit).to_be_enabled()
            expect(page.locator('[role=timer]')).to_have_count(0)
            assert len(calls) == 1, 'Expiry must not send an automatic login'
            scenario[0] = 'ip'
            password.fill('SyntheticPassword123!')
            submit.click()
            expect(page.locator('form [role=alert]')).to_contain_text('Quá nhiều yêu cầu')
            expect(password).to_be_enabled()
            expect(submit).to_be_enabled()
            expect(page.locator('[role=timer]')).to_have_count(0)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
            assert len(calls) == 2
            print(f'PASS {role} {label}: lock, clear password, switch email, countdown, expiry, IP 429')
            context.close()
    # Registration must keep its usual inputs and submit action.
    context = browser.new_context(viewport={'width': 390, 'height': 900})
    page = context.new_page()
    page.route('**/api/v1/**', lambda route: route.fulfill(status=200, content_type='application/json', body='{}'))
    page.goto('http://localhost:3000/register', wait_until='networkidle')
    expect(page.locator('form input[type=password]')).to_be_enabled()
    expect(page.get_by_role('button', name='Tạo tài khoản')).to_be_enabled()
    print('PASS registration unaffected')
    context.close()
    browser.close()
