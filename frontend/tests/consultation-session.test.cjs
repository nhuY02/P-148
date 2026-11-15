const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, '../src/features/consultation/consultation-session.ts'), 'utf8');
const code = ts.transpileModule(source, {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
const exportsMock = {};
new Function('exports', code)(exportsMock);
const {readConsultationSession, writeConsultationSession} = exportsMock;
const token = sub => `x.${Buffer.from(JSON.stringify({sub})).toString('base64url')}.x`;

test('same-tab navigation and reload restore transcript, credentials, input and draft action URL', () => {
  const storage = new Map();
  global.window = {sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
  const state = {messages:[{id:1,role:'assistant',text:'Chị chọn kỳ hạn?',suggestedActions:[{actionId:'finance-self',href:'/installment?requestKey=keep',actionType:'open_url',label:'Tự điền'}]}],
    draft:'12 tháng',nextId:2,conversation:{conversationId:'keep-conversation',sessionToken:'keep-guest-proof'}};
  writeConsultationSession(state, token('buyer'));
  assert.deepEqual(readConsultationSession(token('buyer')), state);
  assert.equal(readConsultationSession(token('other')), undefined);
  assert.equal(readConsultationSession(token('buyer')), undefined);
  delete global.window;
});

test('blocked or malformed storage does not break chat', () => {
  global.window = {sessionStorage:{getItem:()=>'{bad',setItem:()=>{throw Error('blocked')}}};
  assert.equal(readConsultationSession(),undefined);
  assert.doesNotThrow(()=>writeConsultationSession({messages:[],draft:'',conversation:{},nextId:2}));
  delete global.window;
});

test('explicit customer login retains guest transcript/proof but never adopts another account', () => {
  const storage = new Map();
  global.window = {sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
  const state={messages:[{id:1,role:'user',text:'QA'}],draft:'continue',nextId:2,conversation:{conversationId:'guest-id',sessionToken:'guest-proof'}};
  writeConsultationSession(state);
  exportsMock.claimGuestConsultation(token('buyer'));
  assert.deepEqual(readConsultationSession(token('buyer')),state);
  exportsMock.claimGuestConsultation(token('other'));
  assert.deepEqual(readConsultationSession(token('buyer')),state);
  delete global.window;
});
