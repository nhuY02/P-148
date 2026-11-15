const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

const token = (sub, role, exp = Math.floor(Date.now()/1000)+3600) =>
  `x.${Buffer.from(JSON.stringify({sub,role,exp,jti:sub+'-'+role,idle_timeout_seconds:role==='customer'?1800:900})).toString('base64url')}.x`;

function browser(shared = new Map()) {
  const target = new EventTarget();
  const window = Object.assign(target, {localStorage:{
    getItem:key=>shared.get(key)??null, setItem:(key,value)=>shared.set(key,value), removeItem:key=>shared.delete(key),
  }});
  const context = vm.createContext({window, Event, atob, Date, setTimeout, clearTimeout, AbortController, URL,
    process:{env:{NEXT_PUBLIC_API_BASE_URL:'https://api.example.test'}}, fetch:async()=>{throw Error('network down');}});
  const modules = new Map();
  function load(name) {
    if (modules.has(name)) return modules.get(name);
    const source = fs.readFileSync(path.join(__dirname,'../src',name+'.ts'),'utf8');
    const code = ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
    const exports={}; modules.set(name,exports);
    vm.runInContext(`(function(exports,require){${code}\n})`,context)(exports, dependency=>load(dependency.replace(/^@\//,'')));
    return exports;
  }
  return {load,window,context,shared};
}

test('three roles coexist; login and logout affect only selected role, including across tabs',async()=>{
  const tab1=browser(),tab2=browser(tab1.shared);
  const auth=tab1.load('services/auth-api').authApi;
  const other=tab2.load('services/auth-api').authApi;
  const customer=token('c','customer'),staff=token('s','staff'),admin=token('a','admin');
  auth.saveSession('customer',customer);auth.saveSession('staff',staff);auth.saveSession('admin',admin);
  assert.equal(auth.token(),customer);assert.equal(auth.staffToken(),staff);assert.equal(auth.adminToken(),admin);
  assert.equal(other.adminToken(),admin); // New tab shares existing valid session.
  tab1.context.fetch=async()=>({ok:true,json:async()=>({status:'logged_out'})});
  await auth.logout('staff');
  assert.equal(other.staffToken(),undefined);assert.equal(other.adminToken(),admin);assert.equal(other.token(),customer);
  auth.saveSession('staff',token('staff2','staff'));
  await auth.logout('admin');
  assert.equal(other.adminToken(),undefined);assert.ok(other.staffToken());assert.equal(other.token(),customer);
});

test('session listeners observe same-tab changes and cross-tab storage events; unsubscribe works',()=>{
  const tab=browser();const {sessionStore}=tab.load('services/session-store');let calls=0;
  const stop=sessionStore.subscribe(()=>calls++);
  sessionStore.save('admin',token('a','admin'));assert.equal(calls,1);
  const event=new Event('storage');Object.assign(event,{storageArea:tab.window.localStorage,key:'xe-x-admin-access-token'});
  tab.window.dispatchEvent(event);assert.equal(calls,2);
  stop();sessionStore.clear('admin');assert.equal(calls,2);
});

test('late 401 for previous login cannot erase replacement or other roles; network and 403 preserve sessions',async()=>{
  const tab=browser();const auth=tab.load('services/auth-api').authApi;
  const api=tab.load('services/proposed-api');
  const previous=token('old','admin'),replacement=token('new','admin'),staff=token('staff','staff');
  auth.saveSession('admin',previous);auth.saveSession('staff',staff);
  let resolve;
  tab.context.fetch=()=>new Promise(r=>resolve=r);
  const pending=api.requestProposedApi('/auth/me',{token:previous});
  auth.saveSession('admin',replacement);
  resolve({ok:false,status:401,json:async()=>({detail:'expired'})});
  await assert.rejects(pending);assert.equal(auth.adminToken(),replacement);assert.equal(auth.staffToken(),staff);
  for(const status of [403,500]){
    tab.context.fetch=async()=>({ok:false,status,json:async()=>({detail:'unavailable'})});
    await assert.rejects(api.requestProposedApi('/auth/me',{token:replacement}));
    assert.equal(auth.adminToken(),replacement);
  }
  tab.context.fetch=async()=>{throw Error('offline');};
  await assert.rejects(auth.logout('admin'));assert.equal(auth.adminToken(),replacement);
  tab.context.fetch=async()=>({ok:false,status:401,json:async()=>({detail:'expired'})});
  await assert.rejects(api.requestProposedApi('/auth/me',{token:replacement}));
  assert.equal(auth.adminToken(),undefined);assert.equal(auth.staffToken(),staff);
});

test('expiration removes only expired/malformed sessions; portal routes use exact role boundaries',()=>{
  const tab=browser();const {sessionStore:store,pageSessionRole,sessionLoginPath}=tab.load('services/session-store');
  store.save('admin',token('a','admin',1));store.save('staff',token('s','staff'));store.save('customer','malformed');
  store.expire();assert.equal(store.token('admin'),undefined);assert.equal(store.token('customer'),undefined);assert.ok(store.token('staff'));
  assert.equal(pageSessionRole('/admin'),'admin');assert.equal(pageSessionRole('/staff'),'staff');
  assert.equal(pageSessionRole('/report-bug'),'staff');assert.equal(pageSessionRole('/account'),'customer');
  assert.equal(sessionLoginPath('/admin'),'/admin/login');assert.equal(sessionLoginPath('/staff'),'/staff/login');
  assert.equal(sessionLoginPath('/admin/login'),undefined);assert.equal(sessionLoginPath('/staff/login'),undefined);
  assert.equal(sessionLoginPath('/administrator'),undefined);
});
