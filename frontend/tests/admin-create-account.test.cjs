const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const ts=require('typescript');
const {renderToStaticMarkup}=require('react-dom/server');

class ApiRequestError extends Error {constructor(status,message){super(message);this.status=status;}}
function harness(request){
  const state=[],created=[],calls=[];let cursor=0;
  const react={useState(initial){const i=cursor++;if(!(i in state))state[i]=initial;return[state[i],v=>state[i]=typeof v==='function'?v(state[i]):v];},
    useRef(initial){const i=cursor++;if(!(i in state))state[i]={current:initial};return state[i];}};
  const code=ts.transpileModule(fs.readFileSync(path.join(__dirname,'../src/features/admin/CreateAccountForm.tsx'),'utf8'),
    {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX}}).outputText;
  const exports={};
  new Function('exports','require',code)(exports,name=>name==='react'?react:name==='react/jsx-runtime'?require(name):{
    ApiRequestError,requestProposedApi:async(route,options)=>{calls.push({route,options});return request(route,options);}});
  function render(){cursor=0;return exports.CreateAccountForm({token:'admin-proof',onCreated:a=>created.push(a),onCancel:()=>{}});}
  function find(node,predicate){
    if(!node||typeof node!=='object')return;
    if(Array.isArray(node)){for(const child of node){const found=find(child,predicate);if(found)return found;}return;}
    if(predicate(node))return node;
    return find(node.props?.children,predicate);
  }
  function fill(id,value){const node=find(render(),n=>n.props?.id===id);assert.ok(node,id);node.props.onChange({target:{value}});}
  function submit(){return find(render(),n=>n.type==='form').props.onSubmit({preventDefault(){}});}
  function valid(){fill('new-account-name','  Nhân viên mới  ');fill('new-account-email',' STAFF@COMPANY.EXAMPLE ');
    fill('new-account-password','SecureStaff123!');fill('new-account-confirmation','SecureStaff123!');}
  return{render,fill,submit,valid,calls,created,find};
}

test('form defaults to staff with labelled password fields and existing validation policy',()=>{
  const h=harness(()=>{}),html=renderToStaticMarkup(h.render());
  assert.match(html,/<option value="staff" selected="">Nhân viên/);
  assert.equal((html.match(/type="password"/g)||[]).length,2);
  assert.equal((html.match(/autoComplete="new-password"/g)||[]).length,2);
  assert.match(html,/htmlFor="new-account-email"|for="new-account-email"/);
});

test('confirmation mismatch and weak passwords do not send account creation',async()=>{
  const h=harness(()=>{});h.valid();h.fill('new-account-confirmation','different');await h.submit();
  assert.equal(h.calls.length,0);assert.match(renderToStaticMarkup(h.render()),/chưa khớp/);
  h.fill('new-account-password','weak');await h.submit();assert.equal(h.calls.length,0);
  assert.match(renderToStaticMarkup(h.render()),/8–128 ký tự/);
});

test('creation sends normalized fields and admin token once, then clears password fields',async()=>{
  let resolve;const h=harness(()=>new Promise(r=>resolve=r));h.valid();
  const first=h.submit();await h.submit();assert.equal(h.calls.length,1);
  const call=h.calls[0];assert.equal(call.route,'/admin/accounts');assert.equal(call.options.token,'admin-proof');
  assert.deepEqual(call.options.body,{full_name:'Nhân viên mới',email:'staff@company.example',password:'SecureStaff123!',role:'staff'});
  assert.equal(h.find(h.render(),n=>n.type==='fieldset').props.disabled,true);
  resolve({id:'staff-new',email:'staff@company.example',role:'staff'});await first;
  assert.equal(h.created.length,1);
  for(const id of ['new-account-password','new-account-confirmation'])assert.equal(h.find(h.render(),n=>n.props?.id===id).props.value,'');
});

test('duplicate stays editable; network uncertainty does not automatically repeat creation',async()=>{
  const h=harness(()=>{throw new ApiRequestError(409,'Email đã được sử dụng.');});h.valid();await h.submit();
  assert.match(renderToStaticMarkup(h.render()),/Email đã được sử dụng/);assert.equal(h.created.length,0);
  const offline=harness(()=>{throw Error('offline');});offline.valid();await offline.submit();
  assert.equal(offline.calls.length,1);assert.equal(offline.created.length,0);
  assert.match(renderToStaticMarkup(offline.render()),/tải lại danh sách/);
});
