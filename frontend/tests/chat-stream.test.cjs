const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, '../src/services/backend-chat-service.ts'), 'utf8');
const code = ts.transpileModule(source, {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
const apiCode = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/services/proposed-api.ts'), 'utf8'), {
  compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022},
}).outputText;
const apiExports = {};
new Function('exports','require',apiCode)(apiExports, () => ({}));
const input = {message:'30 củ nhé',profile:{},vehicles:[],conversationId:'keep-id',sessionToken:'guest-proof'};
const payload = {response:'Anh/chị kiểm tra bản tóm tắt trước khi gửi.',conversation_id:'keep-id',sources:[],suggested_actions:[]};
const encoder = new TextEncoder();
const frame = ending => encoder.encode(`data: ${JSON.stringify({type:'complete',data:payload})}${ending}`);

async function runWith(fetchMock, action) {
  const oldFetch=global.fetch;
  global.fetch=fetchMock;
  const exports={};
  new Function('exports','require','process',code)(exports, name=>name.endsWith('auth-api') ? {authApi:{token:()=>undefined}} :
    {catalogApi:{vehicles:async()=>[]},publicErrorMessage:apiExports.publicErrorMessage}, {env:{NEXT_PUBLIC_API_BASE_URL:'http://local.test'}});
  try { return await action(exports.backendChatService); } finally {global.fetch=oldFetch;}
}
async function collect(service) {
  const events=[];
  for await(const event of service.streamMessage(input,new AbortController().signal)) events.push(event);
  return events;
}

test('complete is terminal even if connection would fail on next read; no second POST', {timeout:2000}, async()=>{
  let reads=0,cancelled=false,posts=0;
  const body=new ReadableStream({pull(controller){reads++;if(reads===1) controller.enqueue(frame('\n\n'));else controller.error(Error('late disconnect'));},
    cancel(){cancelled=true;}},{highWaterMark:0});
  const events=await runWith(async()=>{posts++;return {ok:true,body};},collect);
  assert.equal(events.at(-1).type,'complete');
  assert.equal(events.at(-1).result.conversationId,'keep-id');
  assert.equal(events.at(-1).result.sessionToken,'guest-proof');
  assert.equal(reads,1);assert.equal(posts,1);assert.equal(cancelled,true);
});

test('CRLF SSE split across byte chunks preserves Unicode and final reply',async()=>{
  const bytes=frame('\r\n\r\n');let offset=0;
  const body=new ReadableStream({pull(controller){if(offset<bytes.length){controller.enqueue(bytes.slice(offset,offset+3));offset+=3;}else controller.close();}});
  const events=await runWith(async()=>({ok:true,body}),collect);
  assert.equal(events.at(-1).result.replies[0].text,payload.response);
});

test('EOF without complete reports incomplete stream and does not resend',async()=>{
  let posts=0;
  const body=new ReadableStream({start(controller){controller.enqueue(encoder.encode(': heartbeat\n\n'));controller.close();}});
  await assert.rejects(runWith(async()=>{posts++;return {ok:true,body};},collect), {name:'ChatStreamIncompleteError'});
  assert.equal(posts,1);
});

test('malformed SSE and network loss have distinct safe errors',async()=>{
  const bad=new ReadableStream({start(c){c.enqueue(encoder.encode('data: {bad}\n\n'));c.close();}});
  await assert.rejects(runWith(async()=>({ok:true,body:bad}),collect),{name:'ChatStreamParseError'});
  const lost=new ReadableStream({pull(c){c.error(Error('sensitive raw diagnostic'));}});
  await assert.rejects(runWith(async()=>({ok:true,body:lost}),collect),error=>error.name==='ChatStreamConnectionError' && !error.message.includes('sensitive'));
});

test('explicit server errors retain the actionable public message',async()=>{
  const body=new ReadableStream({start(c){c.enqueue(encoder.encode('data: {"type":"error","message":"Đăng nhập lại để tiếp tục."}\n\n'));c.close();}});
  await assert.rejects(runWith(async()=>({ok:true,body}),collect),{name:'ChatStreamServiceError',message:'Đăng nhập lại để tiếp tục.'});
});
