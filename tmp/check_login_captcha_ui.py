"""Isolated browser fixtures: no real accounts or Turnstile provider requests."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

OUT = Path('E:/P-148/frontend/reports')
WIDGET = """window.turnstile={render(el,o){
const id='qa-'+Math.random(); const box=document.createElement('div');box.id=id;
box.style.cssText='border:1px solid #cbd5e1;border-radius:8px;padding:12px;max-width:100%;background:#f8fafc';
const b=document.createElement('button');b.type='button';b.textContent='Xác minh (kiểm thử)';b.onclick=()=>{b.textContent='Đã xác minh (kiểm thử)';o.callback('synthetic-proof')};
box.append(b);el.append(box);window.expireCaptcha=()=>{b.textContent='Xác minh (kiểm thử)';o['expired-callback']()};return id;
},remove(id){document.getElementById(id)?.remove()}};"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='C:/Users/pc/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe', headless=True)
    for width, label in [(1366,'desktop'),(390,'mobile')]:
        for role, path in [('customer','/login'),('staff','/staff/login'),('admin','/admin/login')]:
            context = browser.new_context(viewport={'width':width,'height':950})
            page = context.new_page()
            calls, scripts = [], []
            def widget(route):
                scripts.append(route.request.url)
                route.fulfill(status=200,content_type='application/javascript',body=WIDGET)
            def api(route):
                headers={'Access-Control-Allow-Origin':'http://localhost:3000','Access-Control-Allow-Headers':'*',
                         'Access-Control-Allow-Methods':'*','Access-Control-Expose-Headers':'X-Auth-Error, Retry-After'}
                if route.request.method=='OPTIONS':
                    route.fulfill(status=204,headers=headers);return
                if '/auth/' in route.request.url and route.request.method=='POST':
                    body=route.request.post_data_json;calls.append(body)
                    if len(calls)==1:
                        detail={'code':'captcha_required','message':'Hoàn tất xác minh để đăng nhập.',
                                'captcha':{'site_key':'fixture-site-key','action':'login','cdata':'a'*64}}
                        route.fulfill(status=403,headers={**headers,'X-Auth-Error':'captcha_required'},content_type='application/json',body=json.dumps({'detail':detail}))
                    elif len(calls)==2:
                        route.fulfill(status=401,headers=headers,content_type='application/json',body=json.dumps({'detail':'Email hoặc mật khẩu không chính xác.'}))
                    else:
                        route.fulfill(status=429,headers={**headers,'Retry-After':'600','X-Auth-Error':'account_locked'},content_type='application/json',body=json.dumps({'detail':'Tài khoản tạm khóa đăng nhập.'}))
                else:route.fulfill(status=200,headers=headers,content_type='application/json',body='{}')
            page.route('**/api/v1/**',api)
            page.route('https://challenges.cloudflare.com/turnstile/v0/api.js*',widget)
            page.goto('http://localhost:3000'+path,wait_until='networkidle')
            assert not scripts
            email=page.locator('form input[type=email]');password=page.locator('form input[type=password]');submit=page.locator('form button[type=submit]')
            email.fill('captcha-qa@example.test');password.fill('SyntheticPassword123!');submit.click()
            verify=page.get_by_role('button',name='Xác minh (kiểm thử)',exact=True)
            expect(verify).to_be_visible();expect(submit).to_be_disabled();assert len(calls)==1
            verify.click();expect(submit).to_be_enabled();assert len(calls)==1
            page.evaluate('window.expireCaptcha()');expect(submit).to_be_disabled()
            verify.click();expect(submit).to_be_enabled()
            page.screenshot(path=str(OUT/f'login-captcha-{role}-{label}.png'),full_page=True)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            submit.click();expect(submit).to_be_disabled()
            assert calls[1]['captcha_token']=='synthetic-proof'
            verify=page.get_by_role('button',name='Xác minh (kiểm thử)',exact=True)
            expect(verify).to_be_visible();verify.click();expect(submit).to_be_enabled();submit.click()
            expect(page.get_by_role('timer')).to_have_text('10:00')
            expect(password).to_be_disabled();expect(page.locator('.login-captcha')).to_have_count(0)
            email.fill('other-qa@example.test');expect(submit).to_be_enabled();expect(page.locator('.login-captcha')).to_have_count(0)
            print(role,label,'challenge / no auto-submit / expiry / one-attempt proof / account lock: passed')
            context.close()
    browser.close()
