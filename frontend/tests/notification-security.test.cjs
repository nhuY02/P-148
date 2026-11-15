const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function harness() {
  const sockets = [], intervals = [], timeouts = [];
  class Socket {
    static OPEN = 1;
    constructor(url) { this.url = url; this.sent = []; this.readyState = 1; sockets.push(this); }
    send(value) { this.sent.push(value); }
    close() { this.readyState = 3; this.onclose?.({ code: 1000 }); }
  }
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname,
    '../src/services/notification-api.ts'), 'utf8'), {
      compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
    }).outputText;
  const exports = {};
  new Function('exports', 'require', 'process', 'window', 'WebSocket', 'setInterval',
    'clearInterval', 'setTimeout', 'clearTimeout', source)(exports, () => ({}),
    { env: { NEXT_PUBLIC_API_BASE_URL: 'https://api.example.test/' } }, {}, Socket,
    callback => (intervals.push(callback), intervals.length), () => {},
    callback => (timeouts.push(callback), timeouts.length), () => {});
  return { ...exports, sockets, intervals, timeouts };
}

test('JWT stays out of URL; auth frame precedes connected/heartbeat; push still works', () => {
  const h = harness(), received = [];
  const cleanup = h.connectNotificationsWs('private-jwt', (...args) => received.push(args));
  const socket = h.sockets[0];
  assert.equal(socket.url, 'wss://api.example.test/api/v1/notifications/ws');
  assert.ok(!socket.url.includes('private-jwt'));
  socket.onopen();
  assert.deepEqual(JSON.parse(socket.sent[0]), { type: 'authenticate', token: 'private-jwt' });
  assert.equal(h.intervals.length, 0);
  socket.onmessage({ data: JSON.stringify({ type: 'connected', unread_count: 2 }) });
  assert.equal(h.intervals.length, 1);
  h.intervals[0]();
  assert.equal(socket.sent[1], 'ping');
  socket.onmessage({ data: JSON.stringify({ type: 'notification', data: { id: 'n1' }, unread_count: 3 }) });
  assert.deepEqual(received, [[{ id: 'n1' }, 3]]);
  cleanup();
  assert.equal(h.timeouts.length, 0);
});

test('policy/auth rejection stops reconnect; transient transport failure retries', () => {
  const h = harness();
  h.connectNotificationsWs('private-jwt', () => {});
  h.sockets[0].onclose({ code: 1008 });
  assert.equal(h.timeouts.length, 0);
  h.sockets[0].onclose({ code: 1006 });
  assert.equal(h.timeouts.length, 1);
  h.timeouts[0]();
  assert.equal(h.sockets.length, 2);
  assert.ok(!h.sockets[1].url.includes('private-jwt'));
});

test('frontend headers protect production pages and keep same-origin geolocation', async () => {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../next.config.ts'), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  new Function('exports', 'require', source)(exports, () => ({ PHASE_DEVELOPMENT_SERVER: 'dev' }));
  const config = exports.default('production-server');
  const rules = await config.headers();
  const headers = Object.fromEntries(rules[0].headers.map(h => [h.key, h.value]));
  assert.equal(rules[0].source, '/:path*');
  assert.equal(config.poweredByHeader, false);
  assert.equal(headers['X-Content-Type-Options'], 'nosniff');
  assert.equal(headers['X-Frame-Options'], 'DENY');
  assert.equal(headers['Strict-Transport-Security'], 'max-age=31536000');
  assert.match(headers['Permissions-Policy'], /geolocation=\(self\)/);
  // A fixed CSP here would conflict with the per-document nonce middleware.
  assert.equal(headers['Content-Security-Policy'], undefined);
  const development = await exports.default('dev').headers();
  assert.ok(!development[0].headers.some(h => h.key === 'Strict-Transport-Security'));
});
