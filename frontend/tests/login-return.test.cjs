const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function load(file, mock = require, context = {}) {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/', file), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX },
  }).outputText;
  const exports = {};
  new Function('exports', 'require', ...Object.keys(context), source)(exports, mock, ...Object.values(context));
  return exports;
}
const navigation = load('services/login-return.ts');
const { safeReturnTo, loginDestination, authPageHref } = navigation;
const token = sub => `x.${Buffer.from(JSON.stringify({ sub })).toString('base64url')}.x`;

test('customer defaults home; role destinations and mandatory password gate stay intact', () => {
  assert.equal(loginDestination('customer'), '/');
  assert.equal(loginDestination('staff'), '/staff');
  assert.equal(loginDestination('admin'), '/admin');
  assert.equal(loginDestination('staff', '/report-bug'), '/report-bug');
  assert.equal(loginDestination('admin', '/admin/account'), '/admin/account');
  assert.equal(loginDestination('staff', '/report-bug', true), '/staff/account');
  assert.equal(loginDestination('admin', '/admin', true), '/admin/account');
});

test('return preserves query/hash through login and registration', () => {
  const target = '/installment?vehicle=vinfast-amio&price=11600000&rate=0#estimate';
  for (const page of ['/login', '/register']) {
    const url = new URL(authPageHref(page, target), 'https://app.test');
    assert.equal(url.searchParams.get('returnTo'), target);
    assert.equal(loginDestination('customer', url.searchParams.get('returnTo')), target);
  }
  assert.equal(authPageHref('/login', '/history?tab=feedback'), '/login?returnTo=%2Fhistory%3Ftab%3Dfeedback');
});

test('external redirects, login loops, malformed paths and wrong roles are rejected', () => {
  for (const target of ['https://evil.test', '//evil.test', '/\\evil.test', '/%2f%2fevil.test',
    '/%252f%252fevil.test', '/advisor%0a', '/advisor%zz', '/login', '/register', '/api/v1/auth/login',
    '/admin', '/staff/account', '/vehicles/../../admin', '/vehicles/x/../../../login']) {
    assert.equal(safeReturnTo(target), undefined, target);
    assert.equal(loginDestination('customer', target), '/');
  }
  assert.equal(loginDestination('admin', '/staff'), '/admin');
  assert.equal(loginDestination('staff', '/admin'), '/staff');
  assert.equal(loginDestination('customer', '/vehicles/vinfast-amio'), '/vehicles/vinfast-amio');
});

function draftHarness(page = '/deposit?kind=deposit') {
  const storage = new Map();
  const window = { location: new URL(page, 'https://app.test'), sessionStorage: {
    getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v), removeItem: k => storage.delete(k),
  } };
  const nav = load('services/login-return.ts', require, { window });
  const listeners = new Map();
  const document = { addEventListener: (name, cb) => listeners.set(name, cb), removeEventListener: name => listeners.delete(name) };
  class Element { constructor(href) { this.href = href; } closest() { return this; } }
  return { storage, window, nav, listeners, Element,
    ...load('services/login-draft.ts', () => nav, { window, document, Element }) };
}

test('form draft is claimed by destination/account, restored once, and never puts PII in URL', () => {
  const h = draftHarness();
  const fields = { requestKind: 'deposit', name: 'QA buyer', phone: '0901234567', depositAmount: 1000000 };
  assert.equal(h.saveLoginDraft('deposit', fields), true);
  const href = authPageHref('/login', '/deposit?kind=deposit');
  assert.ok(!href.includes(fields.phone) && !href.includes(fields.name));
  h.claimLoginDrafts('/deposit?kind=deposit', token('buyer'), true);
  assert.deepEqual(h.takeLoginDraft('deposit', token('buyer')), fields);
  assert.equal(h.takeLoginDraft('deposit', token('buyer')), undefined);
  assert.equal(h.storage.size, 0);
});

test('draft never crosses account, role, destination or expiry boundaries', () => {
  for (const mode of ['other-account', 'internal', 'wrong-path', 'expired']) {
    const h = draftHarness(); h.saveLoginDraft('deposit', { name: 'QA' });
    if (mode === 'expired') {
      const key = [...h.storage.keys()][0], saved = JSON.parse(h.storage.get(key));
      saved.at -= 31 * 60 * 1000; h.storage.set(key, JSON.stringify(saved));
    }
    h.claimLoginDrafts(mode === 'wrong-path' ? '/' : '/deposit?kind=deposit', token('buyer'), mode !== 'internal');
    assert.equal(h.takeLoginDraft('deposit', token(mode === 'other-account' ? 'other' : 'buyer')), undefined, mode);
  }
  const h = draftHarness(); h.window.sessionStorage.setItem = () => { throw Error('blocked'); };
  assert.equal(h.saveLoginDraft('deposit', {}), false);
  assert.doesNotThrow(() => h.claimLoginDrafts('/', token('buyer'), true));
});

test('header login/register captures the form snapshot without submitting anything', () => {
  const h = draftHarness('/installment?rate=0');
  const stop = h.captureLoginDraft('installment', { price: 11600000, rate: 0 }, () => assert.fail('storage available'));
  h.listeners.get('click')({ target: new h.Element('https://app.test' + authPageHref('/register', '/installment?rate=0')) });
  h.claimLoginDrafts('/installment?rate=0', token('buyer'), true);
  assert.deepEqual(h.takeLoginDraft('installment', token('buyer')), { price: 11600000, rate: 0 });
  stop(); assert.equal(h.listeners.size, 0);
});

function authHarness(result, page = '/login', mode = 'login', internalRole) {
  const window = { location: new URL(page, 'https://app.test') };
  const nav = load('services/login-return.ts', require, { window });
  const states = [], routes = [], saved = [], claims = [], loginCalls = []; let cursor = 0;
  const react = { useState(initial) { const index = cursor++; if (!(index in states)) states[index] = initial;
    return [states[index], v => states[index] = typeof v === 'function' ? v(states[index]) : v]; }, useEffect(callback) { callback(); } };
  const lockout = load('features/auth/use-login-lockout.ts', name => name === 'react' ? react : { ApiRequestError: class extends Error {} });
  const captcha = load('features/auth/use-login-captcha.ts', name => name === 'react' ? react :
    name === './use-login-lockout' ? lockout : { ApiRequestError: class extends Error {} });
  const exports = load(internalRole ? 'features/auth/StaffAccessView.tsx' : 'features/auth/AuthView.tsx', name => {
    if (name === 'react') return react;
    if (name === 'react/jsx-runtime') return require(name);
    if (name === 'next/navigation') return { useRouter: () => ({ replace: v => routes.push(v) }) };
    if (name === 'next/link') return { default: props => require('react').createElement('a', props) };
    if (name.endsWith('/auth-api')) return { authApi: { login: async (...args) => {loginCalls.push(args);return result;}, register: async () => ({}), saveSession: (...a) => saved.push(a) } };
    if (name.endsWith('/session-store')) return { sessionStore: { notice: () => undefined } };
    if (name.endsWith('/login-return')) return nav;
    if (name.endsWith('/login-draft')) return { claimLoginDrafts: (...a) => claims.push(a) };
    if (name.endsWith('/consultation-session')) return { claimGuestConsultation: () => {} };
    if (name === './use-login-lockout') return lockout;
    if (name === './LoginLockoutNotice') return { LoginLockoutNotice: () => null };
    if (name === './use-login-captcha') return captcha;
    if (name === './LoginCaptcha') return { LoginCaptcha: () => null };
    throw Error(name);
  });
  function render() { cursor = 0; return internalRole ? exports.StaffAccessView({ role: internalRole }) : exports.AuthView({ mode }); }
  function find(node, predicate) {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node)) { for (const child of node) { const match = find(child, predicate); if (match) return match; } return; }
    return predicate(node) ? node : find(node.props?.children, predicate);
  }
  function fill(id, value) { find(render(), n => n.props?.id === id).props.onChange({ target: { value } }); }
  async function submit() { await find(render(), n => n.type === 'form').props.onSubmit({ preventDefault() {} }); }
  return { render, find, fill, submit, routes, saved, claims, loginCalls };
}

test('actual customer login replaces login page with return target or home', async () => {
  for (const [page, expected] of [['/login', '/'], ['/login?returnTo=%2Fvehicles%2Fvinfast-amio', '/vehicles/vinfast-amio'],
    ['/login?returnTo=%2Fadmin', '/'], ['/login?returnTo=%2Fadvisor&returnTo=%2Fhistory', '/']]) {
    const h = authHarness({ role: 'customer', access_token: token('buyer') }, page);
    await h.submit(); assert.deepEqual(h.routes, [expected]); assert.equal(h.saved.length, 1);
  }
});

test('registration preserves return target and internal login preserves password gate/role checks', async () => {
  const h = authHarness({}, '/register?returnTo=%2Fdeposit', 'register');
  h.fill('auth-email', 'qabuyer@gmail.com'); h.fill('auth-password', 'StrongPassword123!'); h.fill('auth-name', 'QA');
  await h.submit(); assert.equal(h.routes[0], '/login?returnTo=%2Fdeposit&registered=1');
  for (const role of ['staff', 'admin']) {
    const h = authHarness({ role, access_token: 'token', must_change_password: true }, `/${role}/login?returnTo=%2F${role}`, 'login', role);
    await h.submit(); assert.deepEqual(h.routes, [`/${role}/account`]);
  }
  const wrongRole = authHarness({ role: 'customer' }, '/admin/login', 'login', 'admin');
  await wrongRole.submit(); assert.equal(wrongRole.saved.length, 0); assert.equal(wrongRole.routes.length, 0);
});

test('public login never saves staff/admin token even if the server responds with one', async () => {
  for (const role of ['staff', 'admin']) {
    const h = authHarness({role, access_token:'internal-token'}, '/login?returnTo=%2Fadvisor');
    await h.submit();
    assert.equal(h.loginCalls[0][2], 'customer');
    assert.equal(h.saved.length, 0);
    assert.equal(h.claims.length, 0);
    assert.equal(h.routes.length, 0);
  }
  for (const role of ['staff', 'admin']) {
    const h = authHarness({role, access_token:'internal-token'}, `/${role}/login`, 'login', role);
    await h.submit();
    assert.equal(h.loginCalls[0][2], role);
    assert.equal(h.saved.length, 1);
  }
});

test('auth transport selects fixed portal URLs, never relies on a client role body field', async () => {
  const requests=[];
  const api=load('services/auth-api.ts', name=>name.endsWith('/proposed-api')
    ? {requestProposedApi:async(...args)=>requests.push(args)} : {});
  await api.authApi.login('qa@example.test','password');
  await api.authApi.login('qa@example.test','password','staff');
  await api.authApi.login('qa@example.test','password','admin');
  assert.deepEqual(requests.map(r=>r[0]),['/auth/login','/auth/staff/login','/auth/admin/login']);
  for(const request of requests)assert.deepEqual(request[1],{method:'POST',body:{email:'qa@example.test',password:'password'}});
});
