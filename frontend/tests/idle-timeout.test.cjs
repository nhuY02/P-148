const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

const token = (id,role='admin',timeout=900) => `x.${Buffer.from(JSON.stringify({
  sub:id,jti:id,role,idle_timeout_seconds:timeout,exp:2000000000,
})).toString('base64url')}.x`;
class Target {
  listeners=new Map();
  addEventListener(name,fn){if(!this.listeners.has(name))this.listeners.set(name,new Set());this.listeners.get(name).add(fn);}
  removeEventListener(name,fn){this.listeners.get(name)?.delete(fn);}
  dispatchEvent(event){for(const fn of [...(this.listeners.get(event.type)??[])])fn(event);return true;}
  emit(type,values={}){this.dispatchEvent({type,isTrusted:true,...values});}
}
async function settled(){for(let i=0;i<12;i++)await Promise.resolve();}
function browser(shared=new Map()){
  let now=1800000000000,next=1;
  const timers=new Map(),requests=[];
  const window=Object.assign(new Target(),{localStorage:{getItem:k=>shared.get(k)??null,setItem:(k,v)=>shared.set(k,v),removeItem:k=>shared.delete(k)}});
  const document=Object.assign(new Target(),{visibilityState:'visible'});
  class Clock extends Date {static now(){return now;}}
  const schedule=(fn,ms,repeat=0)=>{const id=next++;timers.set(id,{fn,at:now+ms,repeat});return id;};
  const context=vm.createContext({window,document,Date:Clock,Event,atob,URL,AbortController,
    setTimeout:(fn,ms)=>schedule(fn,ms),clearTimeout:id=>timers.delete(id),
    setInterval:(fn,ms)=>schedule(fn,ms,ms),clearInterval:id=>timers.delete(id),
    process:{env:{NEXT_PUBLIC_API_BASE_URL:'https://api.example.test'}}});
  const modules=new Map();
  function load(name){
    if(modules.has(name))return modules.get(name);
    const source=fs.readFileSync(path.join(__dirname,'../src',name+'.ts'),'utf8');
    const code=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
    const exports={};modules.set(name,exports);
    vm.runInContext(`(function(exports,require){${code}\n})`,context)(exports,n=>load(n.replace(/^@\//,'')));
    return exports;
  }
  let deadline=now/1000+900,offline=false;
  context.fetch=async(url,options)=>{
    const activity=String(url).endsWith('/auth/activity');requests.push({activity,at:now});
    if(offline)throw Error('offline');
    if(now/1000>=deadline)return{ok:false,status:401,headers:{get:()=> 'idle'},json:async()=>({detail:'idle'})};
    if(activity)deadline=now/1000+900;
    return{ok:true,json:async()=>({server_time:now/1000,idle_expires_at:deadline,idle_timeout_seconds:900,expires_at:2000000000})};
  };
  async function advance(ms){
    const end=now+ms;
    while(true){
      const due=[...timers].filter(([,t])=>t.at<=end).sort((a,b)=>a[1].at-b[1].at)[0];
      if(!due)break;
      now=due[1].at;timers.delete(due[0]);
      if(due[1].repeat)timers.set(due[0],{...due[1],at:now+due[1].repeat});
      due[1].fn();await settled();
    }
    now=end;await settled();
  }
  return {load,window,document,requests,context,shared,advance,now:()=>now,jump:ms=>{now+=ms;},offline:()=>{offline=true;},
    store:load('services/session-store').sessionStore,watch:load('services/idle-session').watchIdleSession};
}

test('only trusted visible user input renews; focus, reload checks and idle ticks never renew',async()=>{
  const b=browser(),t=token('admin');b.store.save('admin',t);
  const stop=b.watch('admin',t);await settled();
  await b.advance(30000);b.window.emit('focus');await settled();
  b.window.emit('mousemove');b.window.emit('keydown',{isTrusted:false});
  b.document.visibilityState='hidden';b.window.emit('pointerdown');await settled();
  assert.equal(b.requests.filter(x=>x.activity).length,0);
  b.document.visibilityState='visible';b.window.emit('pointerdown');await settled();
  assert.equal(b.requests.filter(x=>x.activity).length,1);
  const renewed=b.store.idle('admin',t).deadline;
  assert.equal(renewed,b.now()+900000);
  for(let i=0;i<20;i++)b.window.emit('keydown');await settled();
  assert.equal(b.requests.filter(x=>x.activity).length,1);
  await b.advance(15000);
  assert.equal(b.requests.filter(x=>x.activity).length,2);
  stop();const count=b.requests.length;b.window.emit('wheel');await b.advance(16000);assert.equal(b.requests.length,count);
});

test('idle expires exact role, preserves customer, and input cannot restore expired token',async()=>{
  const b=browser(),admin=token('admin'),customer=token('customer','customer',1800);
  b.store.save('admin',admin);b.store.save('customer',customer);
  const stop=b.watch('admin',admin);await settled();await b.advance(900000);
  assert.equal(b.store.token('admin'),undefined);assert.equal(b.store.token('customer'),customer);
  assert.match(b.store.notice('admin'),/không hoạt động/);
  const before=b.requests.length;b.window.emit('pointerdown');await settled();assert.equal(b.requests.length,before);
  stop();
});

test('closed/suspended browser still expires on resume before input; offline cannot extend deadline',async()=>{
  const b=browser(),t=token('admin');b.store.save('admin',t);
  const stop=b.watch('admin',t);await settled();b.offline();
  b.jump(600000);b.window.emit('keydown');await settled();
  assert.equal(b.store.idle('admin',t).deadline,1800000900000);
  b.jump(300001);b.window.emit('focus');b.window.emit('keydown');await settled();
  assert.equal(b.store.token('admin'),undefined);stop();
});

test('deadline shared across tabs; stale server responses and previous account cannot replace newer state',()=>{
  const a=browser(),b=browser(a.shared),first=token('first'),second=token('second');
  a.store.save('admin',first);
  const status={idle_expires_at:1800001000,idle_timeout_seconds:900,expires_at:2000000000,server_time:1800000100};
  a.store.sync('admin',first,status);
  assert.equal(b.store.idle('admin',first).deadline,a.store.idle('admin',first).deadline);
  a.store.sync('admin',first,{...status,server_time:1800000000,idle_expires_at:1800000900});
  assert.equal(a.store.idle('admin',first).serverTime,1800000100);
  a.store.save('admin',second);
  b.store.sync('admin',first,status);b.store.reject(first,'idle');
  assert.equal(a.store.token('admin'),second);assert.equal(a.store.idle('admin',second).id,'second');
});

test('legacy token without durable idle metadata is rejected on returning to app',()=>{
  const b=browser(),t=token('legacy');b.shared.set('xe-x-admin-access-token',t);
  b.store.expire();assert.equal(b.store.token('admin'),undefined);assert.match(b.store.notice('admin'),/không hoạt động/);
});
