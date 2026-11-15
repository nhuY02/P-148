const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');

function moduleFrom(file, requireMock = require) {
  const source = fs.readFileSync(path.join(__dirname, '../src/', file), 'utf8');
  const code = ts.transpileModule(source, {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX}}).outputText;
  const exports = {};
  new Function('exports','require',code)(exports,requireMock);
  return exports;
}
const bounds = moduleFrom('lib/input-bounds.ts', () => ({default: require('../../app/input_limits.json')}));
const {financePrefill} = moduleFrom('lib/finance-prefill.ts', () => bounds);
const {InstallmentView} = moduleFrom('features/purchase/InstallmentView.tsx', name => {
  if (name.startsWith('react')) return require(name);
  if (name === 'next/link') return {default: ({children, ...props}) => React.createElement('a', props, children)};
  if (name.endsWith('/format')) return {formatVnd:String,formatVndInput:String,parseVndInput:Number};
  if (name.endsWith('/input-bounds')) return bounds;
  if (name.endsWith('/auth-api')) return {authApi:{token:()=>undefined},leadApi:{}};
  if (name.endsWith('/ReturnToLink')) return {ReturnToLink:({children,...props})=>React.createElement('a',{...props,href:'/login'},children)};
  return {};
});

test('cash, term and zero-rate assumptions survive link -> form render', () => {
  const props = financePrefill({vehicle:'vinfast-amio',price:'11600000',down:'8000000',months:'12',rate:'0',requestKey:'draft-test'});
  const html=renderToStaticMarkup(React.createElement(InstallmentView,props));
  assert.match(html,/id="down-payment"[^>]*value="8000000"/);
  assert.match(html,/id="months"[^>]*value="12"/);
  assert.match(html,/id="annual-rate"[^>]*value="0"/);
});

test('missing chat assumptions stay blank instead of becoming defaults',()=>{
  const html=renderToStaticMarkup(React.createElement(InstallmentView,financePrefill({price:'11600000',requestKey:'draft-test'})));
  for(const id of ['down-payment','months','annual-rate']) assert.match(html,new RegExp(`id="${id}"[^>]*value=""`));
});

test('deposit links select deposit flow and preserve proposed amount',()=>{
  const props=financePrefill({kind:'deposit',deposit:'1000000',vehicle:'vinfast-amio'});
  assert.equal(props.initialKind,'deposit');
  assert.equal(props.initialDeposit,1000000);
  const html=renderToStaticMarkup(React.createElement(InstallmentView,props));
  assert.match(html,/<option value="deposit" selected="">/);
  assert.doesNotMatch(html,/id="annual-rate"/);
});

test('invalid and repeated query values cannot populate finance fields',()=>{
  const props=financePrefill({price:'Infinity',down:'-5',months:'12.5',rate:'-1',deposit:'NaN',requestKey:'javascript:evil',vehicle:['x','y']});
  assert.equal(props.initialPrice,undefined);
  assert.equal(props.initialDown,undefined);
  assert.equal(props.initialMonths,undefined);
  assert.equal(props.initialRate,undefined);
  assert.equal(props.initialDeposit,undefined);
  assert.equal(props.initialRequestKey,undefined);
  assert.equal(props.initialVehicleId,'');
  assert.equal(financePrefill({price:'10',down:'10'}).initialDown,undefined);
});
