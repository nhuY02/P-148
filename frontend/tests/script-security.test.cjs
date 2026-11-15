const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const { webcrypto } = require('node:crypto');

function compile(file, requireModule, extra = {}) {
  const source = fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
  const js = ts.transpileModule(source, { compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
    jsx: ts.JsxEmit.ReactJSX,
  } }).outputText;
  const exports = {};
  const names = Object.keys(extra);
  new Function('exports', 'require', ...names, js)(exports, requireModule, ...Object.values(extra));
  return exports;
}

const policy = compile('src/lib/content-security-policy.ts', () => { throw Error('unexpected import'); });

test('production script policy requires nonce trust and forbids inline handlers/eval', () => {
  const csp = policy.contentSecurityPolicy('randomNonce', false);
  assert.match(csp, /script-src 'self' 'nonce-randomNonce' 'strict-dynamic'/);
  assert.match(csp, /script-src-attr 'none'/);
  assert.match(csp, /frame-ancestors 'none'/);
  assert.doesNotMatch(csp, /unsafe-inline|unsafe-eval|https:|\*/);
  assert.match(policy.contentSecurityPolicy('nonce', true), /'unsafe-eval'/);
  assert.doesNotMatch(policy.contentSecurityPolicy('nonce', true), /unsafe-inline/);
});

test('middleware overwrites attacker headers and gives each uncached response its own nonce', () => {
  const { middleware } = compile('src/middleware.ts', name => {
    if (name === './lib/content-security-policy') return policy;
    if (name === 'next/server') return { NextResponse: { next: options => ({
      requestHeaders: options.request.headers, headers: new Headers(),
    }) } };
    throw Error('unexpected import: ' + name);
  }, { crypto: webcrypto, process: { env: { NODE_ENV: 'production' } } });
  const input = { headers: new Headers({ 'x-nonce': 'attacker', 'Content-Security-Policy': "script-src * 'unsafe-inline'" }) };
  const first = middleware(input), second = middleware(input);
  const nonce = first.requestHeaders.get('x-nonce');
  assert.equal(Buffer.from(nonce, 'base64').length, 16);
  assert.notEqual(nonce, second.requestHeaders.get('x-nonce'));
  assert.match(first.headers.get('Content-Security-Policy'), new RegExp('nonce-' + nonce.replace(/[+]/g, '\\+')));
  assert.equal(first.headers.get('Content-Security-Policy'), first.requestHeaders.get('Content-Security-Policy'));
  assert.equal(first.headers.get('Cache-Control'), 'private, no-store');
  assert.doesNotMatch(first.headers.get('Content-Security-Policy'), /attacker|unsafe-inline/);
});

test('Console warning appears once across strict-mode effects and remounts, without blocking UI', () => {
  const warnings = [], effects = [];
  const { ConsoleSafetyNotice } = compile('src/shared/ui/ConsoleSafetyNotice.tsx', name => {
    if (name === 'react') return { useEffect: effect => effects.push(effect) };
    throw Error('unexpected import: ' + name);
  }, { console: { warn: value => warnings.push(value) } });
  assert.equal(ConsoleSafetyNotice(), null);
  effects[0](); effects[0]();
  ConsoleSafetyNotice(); effects[1]();
  assert.equal(warnings.length, 1);
  assert.match(warnings[0], /Không dán hoặc chạy mã lạ/);
  assert.doesNotMatch(warnings[0], /allow pasting/);
});
