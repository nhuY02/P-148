const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

const ids = ['vinfast-amio','vinfast-evo','vinfast-feliz-ii','vinfast-evo-grand','vinfast-viper','vinfast-kinet'];
const vehicles = [...ids,...Array.from({length:13},(_,i)=>`other-${i}`)].map(id=>({id,name:id,price:12000000,
  rangeKm:70,batteryKwh:1.5,batteryCount:1,chargeHours:4.5,sourceLabel:'Catalog',sourceUpdatedAt:'2026-10-03'}));

function harness(items=vehicles) {
  const state=[];let cursor=0;
  const react={useState(initial){const i=cursor++;if(!(i in state))state[i]=initial;return[state[i],v=>state[i]=typeof v==='function'?v(state[i]):v];},
    useRef(initial){const i=cursor++;if(!(i in state))state[i]={current:initial};return state[i];},useMemo:fn=>fn(),useEffect(){}};
  const code=ts.transpileModule(fs.readFileSync(path.join(__dirname,'../src/features/home/FeaturedCoverflow.tsx'),'utf8'),
    {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX}}).outputText;
  const exports={};
  new Function('exports','require',code)(exports,name=>name==='react'?react:name==='react/jsx-runtime'?require(name):name==='next/link'?{default:'a'}:
    name.endsWith('vehicle-images')?{getVehicleImages:()=>['/catalog-photo.webp']}:{formatVnd:v=>String(v)});
  function render(extra={}){cursor=0;return exports.FeaturedCoverflow({vehicles:items,isLoading:false,isError:false,onRetry(){},...extra});}
  function findAll(node,predicate){if(!node||typeof node!=='object')return[];if(Array.isArray(node))return node.flatMap(n=>findAll(n,predicate));
    return [...(predicate(node)?[node]:[]),...findAll(node.props?.children,predicate)];}
  const find=(node,predicate)=>findAll(node,predicate)[0];
  const active=()=>find(render(),n=>n.type==='article'&&n.props.className.includes('is-active')).props['data-vehicle-id'];
  return {render,find,findAll,active};
}

test('featured section selects six catalog models, preserves all-model link, and never fabricates missing models',()=>{
  const h=harness();const tree=h.render();
  assert.deepEqual(h.findAll(tree,n=>n.type==='article').map(n=>n.props['data-vehicle-id']),ids);
  const all=h.find(tree,n=>n.type==='a'&&n.props.href==='/vehicles');
  assert.ok(JSON.stringify(all.props.children).includes('19 mẫu xe'));
  assert.equal(h.findAll(tree,n=>n.props?.className==='featured-coverflow-link'&&n.props.tabIndex===0).length,1);
  const sparse=harness(vehicles.filter(v=>v.id===ids[0]||v.id==='other-1'));
  assert.equal(sparse.findAll(sparse.render(),n=>n.type==='article').length,1);
  assert.equal(h.findAll(h.render({isError:true}),n=>n.type==='article').length,0);
});

test('coverflow wraps both ways, supports keyboard and horizontal swipes, and ignores vertical scrolling',()=>{
  const h=harness();const arrow=name=>h.find(h.render(),n=>n.type==='button'&&n.props['aria-label']===name);
  assert.equal(h.active(),ids[0]);
  arrow('Mẫu nổi bật trước').props.onClick();assert.equal(h.active(),ids[5]);
  arrow('Mẫu nổi bật tiếp theo').props.onClick();assert.equal(h.active(),ids[0]);
  h.render().props.onKeyDown({key:'ArrowRight',preventDefault(){}});assert.equal(h.active(),ids[1]);
  const stage=()=>h.find(h.render(),n=>n.props?.className==='featured-coverflow-stage');
  stage().props.onTouchStart({touches:[{clientX:200,clientY:200}]});
  stage().props.onTouchEnd({changedTouches:[{clientX:180,clientY:20}]});assert.equal(h.active(),ids[1]);
  stage().props.onTouchStart({touches:[{clientX:200,clientY:200}]});
  stage().props.onTouchEnd({changedTouches:[{clientX:100,clientY:205}]});assert.equal(h.active(),ids[2]);
});
