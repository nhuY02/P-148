const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const code = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/services/trial-tracking.ts'), 'utf8'),
  {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;

function harness() {
  const calls=[]; let token='customer-a'; let blocked=false;
  const exports={};
  new Function('exports','require','process','window','fetch','crypto',code)(exports,
    ()=>({sessionStore:{token(){if(blocked)throw Error('storage blocked');return token;}}}),
    {env:{NEXT_PUBLIC_API_BASE_URL:'http://local.test'}},{},
    (...args)=>{calls.push(args);return Promise.reject(Error('offline'));}, {randomUUID:()=> '8f4b2fad-a371-4d09-91c0-141c7486c513'});
  return {...exports,calls,switchAccount:t=>token=t,blockStorage:()=>blocked=true};
}

test('trial tracking excludes unenrolled and stale accounts; failure never rejects main action',async()=>{
  const h=harness();
  h.trackTrial('home_view'); assert.equal(h.calls.length,0);
  h.setTrialTracking('customer-a'); h.trackTrial('home_view'); assert.equal(h.calls.length,1);
  h.switchAccount('customer-b'); h.trackTrial('home_view','customer-a'); h.trackTrial('home_view'); assert.equal(h.calls.length,1);
  h.setTrialTracking('customer-b'); h.trackTrial('vehicles_view'); assert.equal(h.calls.length,2);
  h.setTrialTracking(); h.trackTrial('cost_view'); assert.equal(h.calls.length,2);
  h.blockStorage(); assert.doesNotThrow(()=>h.trackTrial('home_view'));
  await Promise.resolve();
});

test('events contain only a random ID and allowed event name, and route mapper strips identifiers',()=>{
  const h=harness();h.setTrialTracking('customer-a');h.trackTrial('vehicle_view');
  const [url,options]=h.calls[0];
  assert.equal(url.pathname,'/api/v1/trial/events');
  assert.deepEqual(JSON.parse(options.body),{id:'8f4b2fad-a371-4d09-91c0-141c7486c513',name:'vehicle_view'});
  assert.equal(h.trialPageEvent('/vehicles/vinfast-amio'),'vehicle_view');
  for(const route of ['/admin','/login','/staff','/account','/vehicles/x/private'])assert.equal(h.trialPageEvent(route),undefined);
});

test('only calculator/chat operations emit completion or failure; payloads never enter events',async()=>{
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname,'../src/services/proposed-api.ts'),'utf8'),
    {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
  const api={};const events=[];let ok=true;
  new Function('exports','require','process','window','fetch','CustomEvent',source)(api,
    ()=>({sessionStore:{token:()=> 'account-a',reject:()=>{}}}),{env:{NEXT_PUBLIC_API_BASE_URL:'http://local.test'}},
    {dispatchEvent:event=>events.push(event.detail)}, async()=>({ok,status:ok?200:422,json:async()=>ok?{result:'private calculation'}:{detail:'Invalid input'}}),
    class {constructor(name,options){this.detail=options.detail;}});
  await api.requestProposedApi('/vehicles'); assert.equal(events.length,0);
  await api.requestProposedApi('/tools/cost/estimate',{method:'POST',body:{daily_distance_km:20}});
  assert.deepEqual(events,[{name:'cost_completed',token:'account-a'}]);
  ok=false;await assert.rejects(api.requestProposedApi('/tools/installment/estimate',{method:'POST'}));
  assert.deepEqual(events.at(-1),{name:'installment_failed',token:'account-a'});
  ok=true;await api.requestProposedApi('/chat',{method:'POST',body:{message:'private message'}});
  assert.deepEqual(events.at(-1),{name:'chat_completed',token:'account-a'});
  assert.ok(!JSON.stringify(events).includes('private'));
});
