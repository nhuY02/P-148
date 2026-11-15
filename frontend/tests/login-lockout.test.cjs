const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function load(file, mock, context = {}) {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/', file), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  new Function('exports', 'require', ...Object.keys(context), source)(exports, mock, ...Object.values(context));
  return exports;
}

test('transport preserves explicit lock metadata; invalid Retry-After cannot disable the form forever', async () => {
  for (const value of ['600', '', 'invalid', '-1', 'Infinity']) {
    const api = load('services/proposed-api.ts', () => ({ sessionStore: {} }), {
      process: { env: { NEXT_PUBLIC_API_BASE_URL: 'https://api.test' } },
      fetch: async () => ({ ok: false, status: 429,
        headers: new Headers({ 'Retry-After': value, 'X-Auth-Error': 'account_locked' }),
        json: async () => ({ detail: 'Tài khoản tạm khóa đăng nhập.' }),
      }),
    });
    await assert.rejects(api.requestProposedApi('/auth/login'), error => {
      assert.ok(error instanceof api.ApiRequestError);
      assert.equal(error.message, 'Tài khoản tạm khóa đăng nhập.');
      assert.equal(error.retry?.afterSeconds, value === '600' ? 600 : undefined);
      return true;
    });
  }
});

test('only account_locked 429 starts a per-normalized-email countdown', () => {
  class ApiRequestError extends Error {
    constructor(status, retry) { super('failure'); this.status = status; this.retry = retry; }
  }
  const states = []; let cursor = 0;
  const react = { useState(initial) {
    const index = cursor++; if (!(index in states)) states[index] = initial;
    return [states[index], value => states[index] = typeof value === 'function' ? value(states[index]) : value];
  }, useEffect() {} };
  const module = load('features/auth/use-login-lockout.ts', name => name === 'react' ? react : { ApiRequestError });
  function render(email) { cursor = 0; return module.useLoginLockout(email); }
  assert.equal(render('one@test.vn').recordLock(new ApiRequestError(429, { code: null, afterSeconds: 60 }), 'one@test.vn'), false);
  assert.equal(render('one@test.vn').locked, false);
  assert.equal(render('one@test.vn').recordLock(new ApiRequestError(429, { code: 'account_locked', afterSeconds: 600 }), ' ONE@test.vn '), true);
  assert.equal(render('one@test.vn').remaining, 600);
  assert.equal(render('other@test.vn').locked, false);
  assert.equal(render('ONE@test.vn').locked, true);
  assert.equal(module.formatLoginWait(600), '10:00');
  assert.equal(module.formatLoginWait(59), '00:59');
});
