const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const limits = require('../../app/input_limits.json');
function load(file, mock = require) {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src', file), 'utf8'), {
    compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022},
  }).outputText;
  const exports = {};
  new Function('exports', 'require', source)(exports, mock);
  return exports;
}
const bounds = load('lib/input-bounds.ts', () => ({default: limits}));

test('supported limits reject invalid values without clamping; decimal distance remains valid', () => {
  for (const value of ['', -1, 0, Infinity, NaN, limits.daily_km_max + 1]) {
    assert.ok(bounds.boundedInputError('km', value, limits.daily_km_max));
  }
  for (const value of [0.5, 30, limits.daily_km_max]) {
    assert.equal(bounds.boundedInputError('km', value, limits.daily_km_max), undefined);
  }
  assert.equal(bounds.boundedInputError('down', 0, limits.vehicle_price_max, true), undefined);
});

test('deposit is positive and bounded by known catalog price, including the equality boundary', () => {
  for (const [amount, price] of [[0, 10], [-1, 10], [11, 10], [1, null], [1, NaN], [Infinity, 10]]) {
    assert.ok(bounds.depositInputError(amount, price));
  }
  assert.equal(bounds.depositInputError(10, 10), undefined);
});

test('finance deep links cannot inject numbers above the supported maxima', () => {
  const {financePrefill} = load('lib/finance-prefill.ts', () => bounds);
  const result = financePrefill({price: String(limits.vehicle_price_max + 1), down: '1e100', deposit: '1e100'});
  assert.equal(result.initialPrice, undefined);
  assert.equal(result.initialDown, undefined);
  assert.equal(result.initialDeposit, undefined);
});

test('currency parser preserves grouped VND but never turns negative/exponent text into positive money', () => {
  const {parseVndInput} = load('lib/format.ts');
  assert.equal(parseVndInput('12.000.000'), 12000000);
  for (const value of ['-100', '+100', '1e9', 'Infinity', 'abc100']) assert.equal(parseVndInput(value), '');
});
