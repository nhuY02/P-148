const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function load(file, require, context = {}) {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src', file), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  new Function('exports', 'require', ...Object.keys(context), source)(exports, require, ...Object.values(context));
  return exports;
}

const challenge = { siteKey: 'fixture-site-key', action: 'login', cData: 'a'.repeat(64) };

test('only a validated CAPTCHA challenge becomes actionable metadata', async () => {
  const detail = { code: 'captcha_required', captcha: { site_key: challenge.siteKey, action: 'login', cdata: challenge.cData } };
  const api = load('services/proposed-api.ts', () => ({ sessionStore: {} }), {
    process: { env: { NEXT_PUBLIC_API_BASE_URL: 'https://api.test' } },
    fetch: async () => ({ ok: false, status: 403, headers: new Headers(), json: async () => ({ detail }) }),
  });
  await assert.rejects(api.requestProposedApi('/auth/login'), error => {
    assert.deepEqual(error.captcha, challenge);
    assert.match(error.message, /xác minh/);
    return true;
  });
  for (const payload of [null, 'captcha_required', { code: 'account_locked' },
    { ...detail, captcha: { ...detail.captcha, site_key: 'https://attacker.test/script' } },
    { ...detail, captcha: { ...detail.captcha, cdata: '<script>' } },
    { ...detail, captcha: { ...detail.captcha, action: 'register' } }]) {
    assert.equal(api.loginCaptchaChallenge(403, payload), undefined);
  }
  assert.equal(api.loginCaptchaChallenge(429, detail), undefined);
});

test('proof is one-attempt state, bound to normalized email and cleared on identity change', () => {
  class ApiRequestError extends Error { constructor(captcha) { super('challenge'); this.captcha = captcha; } }
  const states = []; let cursor;
  const react = { useState(initial) {
    const i = cursor++; if (!(i in states)) states[i] = initial;
    return [states[i], next => states[i] = typeof next === 'function' ? next(states[i]) : next];
  } };
  const hook = load('features/auth/use-login-captcha.ts', name => name === 'react' ? react :
    name.includes('proposed-api') ? { ApiRequestError } : { normalizeLoginEmail: value => value.trim().toLowerCase() });
  function render(email = 'buyer@test.vn') { cursor = 0; return hook.useLoginCaptcha(email); }
  assert.equal(render().blocked, false);
  assert.equal(render().recordChallenge(new Error(), 'buyer@test.vn'), false);
  render().recordChallenge(new ApiRequestError(challenge), ' BUYER@test.vn ');
  assert.equal(render().blocked, true);
  render().setToken('proof');
  assert.equal(render().blocked, false);
  assert.equal(render().token, 'proof');
  render().invalidate();
  assert.equal(render().token, undefined);
  assert.equal(render().blocked, true);
  assert.equal(render('other@test.vn').challenge, undefined);
  render().clear();
  assert.equal(render().challenge, undefined);
});

test('only the selected role endpoint receives a proof and ordinary login remains compatible', async () => {
  const calls = [];
  const api = load('services/auth-api.ts', name => name.includes('proposed-api') ?
    { requestProposedApi: async (...args) => calls.push(args) } : { sessionStore: {} });
  await api.authApi.login('buyer@test.vn', 'password', 'customer');
  await api.authApi.login('staff@test.vn', 'password', 'staff', 'one-use-proof');
  assert.deepEqual(calls[0], ['/auth/login', { method: 'POST', body: { email: 'buyer@test.vn', password: 'password' } }]);
  assert.equal(calls[1][0], '/auth/staff/login');
  assert.equal(calls[1][1].body.captcha_token, 'one-use-proof');
});
