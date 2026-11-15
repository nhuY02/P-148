const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const {renderToStaticMarkup} = require('react-dom/server');

class ApiRequestError extends Error {}
function harness(request, role='staff') {
  const state=[], calls=[],saved=[],notices=new Map();let cursor=0,active='old-session';
  const react={useState(initial){const i=cursor++;if(!(i in state))state[i]=initial;return[state[i],v=>state[i]=typeof v==='function'?v(state[i]):v];},
    useRef(initial){const i=cursor++;if(!(i in state))state[i]={current:initial};return state[i];}};
  const code=ts.transpileModule(fs.readFileSync(path.join(__dirname,'../src/features/account/PasswordChangeForm.tsx'),'utf8'),
    {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX}}).outputText;
  const exports={};
  new Function('exports','require','window',code)(exports,name=>{
    if(name==='react')return react;
    if(name==='react/jsx-runtime')return require(name);
    if(name.includes('auth-api'))return {authApi:{changePassword:async(...args)=>{calls.push(args);return request(...args);},saveSession:(...args)=>saved.push(args)}};
    if(name.includes('session-store'))return {sessionStore:{token:r=>{assert.equal(r,role);return active;}}};
    return {ApiRequestError};
  },{sessionStorage:{setItem:(k,v)=>notices.set(k,v)}});
  function render(){cursor=0;return exports.PasswordChangeForm({role,required:true});}
  function find(node,predicate){if(!node||typeof node!=='object')return;if(Array.isArray(node)){for(const n of node){const result=find(n,predicate);if(result)return result;}return;}if(predicate(node))return node;return find(node.props?.children,predicate);}
  function fill(id,value){find(render(),n=>n.props?.id===id).props.onChange({target:{value}});}
  function valid(){fill('current-password','InitialStaff123!');fill('personal-password','PersonalStaff456!');fill('confirm-password','PersonalStaff456!');}
  function submit(){return find(render(),n=>n.type==='form').props.onSubmit({preventDefault(){}});}
  return {render,find,fill,valid,submit,calls,saved,notices,setActive:v=>active=v};
}

test('password confirmation and policy errors do not send a request',async()=>{
  const h=harness(()=>{});h.valid();h.fill('confirm-password','different');await h.submit();
  assert.equal(h.calls.length,0);assert.match(renderToStaticMarkup(h.render()),/chưa khớp/);
  h.fill('personal-password','weak');await h.submit();assert.equal(h.calls.length,0);
  assert.match(renderToStaticMarkup(h.render()),/8–128 ký tự/);
});

test('password change sends only own session and passwords once, clears fields and rotates correct role',async()=>{
  let resolve;const h=harness(()=>new Promise(r=>resolve=r),'admin');h.valid();const first=h.submit();await h.submit();
  assert.deepEqual(h.calls,[['old-session','InitialStaff123!','PersonalStaff456!']]);
  assert.equal(h.find(h.render(),n=>n.type==='fieldset').props.disabled,true);
  resolve({access_token:'fresh-admin',role:'admin'});await first;
  assert.deepEqual(h.saved,[['admin','fresh-admin']]);
  for(const id of ['current-password','personal-password','confirm-password'])assert.equal(h.find(h.render(),n=>n.props?.id===id).props.value,'');
  assert.equal(h.notices.get('internal-password-changed:admin'),'1');
});

test('late password response cannot replace a different logged in account',async()=>{
  let resolve;const h=harness(()=>new Promise(r=>resolve=r));h.valid();const pending=h.submit();h.setActive('another-account');
  resolve({access_token:'late-session'});await pending;assert.equal(h.saved.length,0);
});

test('wrong password and network failures stay editable and never retry automatically',async()=>{
  const h=harness(()=>{throw new ApiRequestError('Mật khẩu hiện tại không chính xác.');});h.valid();await h.submit();
  assert.match(renderToStaticMarkup(h.render()),/Mật khẩu hiện tại không chính xác/);assert.equal(h.saved.length,0);
  const offline=harness(()=>{throw Error('offline');});offline.valid();await offline.submit();
  assert.equal(offline.calls.length,1);assert.equal(offline.saved.length,0);
  assert.match(renderToStaticMarkup(offline.render()),/Chưa xác nhận được/);
});
