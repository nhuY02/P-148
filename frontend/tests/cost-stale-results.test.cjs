const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
function load(file, mock) {
  const code = ts.transpileModule(fs.readFileSync(path.join(__dirname,'../src',file),'utf8'), {
    compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX},
  }).outputText;
  const exports = {};
  new Function('exports','require',code)(exports,mock);
  return exports;
}
const bounds = load('lib/input-bounds.ts',()=>({default:require('../../app/input_limits.json')}));
const profiles = ['one_battery','two_batteries'].map(configuration_id=>({vehicle_id:'vinfast-amio',configuration_id}));
const result = km => ({monthly_distance_km:km*30, charging_mode:'home',estimated_saving_per_month_vnd:km,
  electricity_cost_per_km_vnd:1,gasoline_cost_per_km_vnd:2,electricity_cost_per_month_vnd:km,
  gasoline_cost_per_month_vnd:km*2,warnings:[],assumptions:[]});

function harness() {
  const cells=[], calls=[], effects=[]; let cursor=0;
  const react={useState(initial){const i=cursor++;if(!(i in cells))cells[i]=i===0?profiles:initial;
    return [cells[i],v=>cells[i]=typeof v==='function'?v(cells[i]):v];},
    useRef(initial){const i=cursor++;if(!(i in cells))cells[i]={current:initial};return cells[i];},
    useEffect(callback){effects.push(callback);}};
  const module=load('features/finance/CostCalculator.tsx',name=>{
    if(name==='react')return react;
    if(name==='react/jsx-runtime')return require(name);
    if(name.endsWith('/format'))return {formatNumber:String,formatVnd:String,formatVndInput:String,parseVndInput:Number};
    if(name.endsWith('/input-bounds'))return bounds;
    if(name.endsWith('/proposed-api'))return {calculatorApi:{costEstimate:body=>new Promise((resolve,reject)=>calls.push({body,resolve,reject}))}};
    throw Error(name);
  });
  function render(){cursor=0;return module.CostCalculator();}
  function find(node,predicate){if(!node||typeof node!=='object')return;
    if(Array.isArray(node)){for(const child of node){const found=find(child,predicate);if(found)return found;}return;}
    return predicate(node)?node:find(node.props?.children,predicate);
  }
  const byId=id=>find(render(),n=>n.props?.id===id);
  const change=(id,value)=>byId(id).props.onChange({target:{value:String(value)}});
  const button=()=>find(render(),n=>n.type==='button'&&n.props.className==='button button-primary');
  function choose(pin='1 pin'){byId('vehicle-profile').props.onClick();
    find(render(),n=>n.props?.role==='option'&&String(n.props.children).includes(pin)).props.onClick();}
  function ready(){choose();change('charging','home');change('daily-km',30);}
  return {calls,effects,ready,choose,change,button,calculate:()=>button().props.onClick(),
    hasResult:()=>!!find(render(),n=>n.props?.className==='result-hero'),
    error:()=>find(render(),n=>n.props?.role==='alert')?.props.children,
    resultText:()=>JSON.stringify(find(render(),n=>n.props?.className==='result-hero'))};
}

test('BUG-09: valid result disappears when km becomes -5; invalid calculation never calls API',async()=>{
  const h=harness();h.ready();const pending=h.calculate();h.calls[0].resolve(result(30));await pending;
  assert.equal(h.hasResult(),true);
  h.change('daily-km',-5);assert.equal(h.hasResult(),false);
  await h.calculate();assert.equal(h.hasResult(),false);assert.match(h.error(),/Quãng đường/);
  assert.equal(h.calls.length,1);
  h.change('daily-km',60);assert.equal(h.error(),undefined);
});

test('every estimate input invalidates the previous result',async()=>{
  for(const edit of [h=>h.choose('2 pin'),h=>h.change('charging','public'),h=>h.change('days',15),
    h=>h.change('electricity',5000),h=>h.change('daily-km',60)]){
    const h=harness();h.ready();const pending=h.calculate();h.calls[0].resolve(result(30));await pending;
    assert.equal(h.hasResult(),true);edit(h);assert.equal(h.hasResult(),false);assert.equal(h.error(),undefined);
  }
});

test('late success cannot undo a new validation error',async()=>{
  const h=harness();h.ready();const old=h.calculate();
  h.change('daily-km',-5);assert.equal(h.button().props.disabled,false);await h.calculate();
  h.calls[0].resolve(result(30));await old;
  assert.equal(h.hasResult(),false);assert.match(h.error(),/Quãng đường/);
});

test('old success cannot replace the newer request or end its loading state',async()=>{
  const h=harness();h.ready();const old=h.calculate();h.change('daily-km',60);const latest=h.calculate();
  h.calls[0].resolve(result(30));await old;
  assert.equal(h.hasResult(),false);assert.equal(h.button().props.disabled,true);
  h.calls[1].resolve(result(60));await latest;
  assert.equal(h.hasResult(),true);assert.match(h.resultText(),/1800/);assert.equal(h.button().props.disabled,false);
});

test('old error cannot remove a newer successful estimate',async()=>{
  const h=harness();h.ready();const old=h.calculate();h.change('daily-km',60);const latest=h.calculate();
  h.calls[1].resolve(result(60));await latest;h.calls[0].reject(Error('Old request failed'));await old;
  assert.equal(h.hasResult(),true);assert.match(h.resultText(),/1800/);assert.equal(h.error(),undefined);
});

test('latest request failure leaves no result; unmount invalidates a pending response',async()=>{
  const h=harness();h.ready();const pending=h.calculate();h.calls[0].reject(Error('Chưa tính được chi phí'));await pending;
  assert.equal(h.hasResult(),false);assert.equal(h.error(),'Chưa tính được chi phí');
  const leaving=h.calculate();const cleanup=h.effects[0]();cleanup();h.calls[1].resolve(result(30));await leaving;
  assert.equal(h.hasResult(),false);
});
