const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function load(payload) {
  const source = fs.readFileSync(path.join(__dirname, '../src/services/backend-chat-service.ts'), 'utf8');
  const code = ts.transpileModule(source, {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
  const exports = {};
  const requireMock = name => name.endsWith('auth-api') ? {authApi:{token:()=>undefined}} : {
    requestProposedApi:async()=>payload, catalogApi:{vehicles:async()=>[]},
  };
  new Function('exports','require',code)(exports,requireMock);
  return exports.backendChatService;
}

test('chat preserves sourced numbers/links and presents only safe evidence URLs', async()=>{
  const response='Các lựa chọn:\n- Kyo: 35,300,000 VND, 80 km.\n- Chi tiết: https://vinfastauto.com/xe-may-dien-vinfast-kyo';
  const service=load({response,conversation_id:'existing',sources:[
    {source_id:'official',title:'Trang sản phẩm Kyo',url:'https://vinfastauto.com/xe-may-dien-vinfast-kyo'},
    {source_id:'unsafe',title:'Nội bộ',url:'javascript:alert(1)'},
  ]});
  const result=await service.sendMessage({message:'Giá Kyo?',profile:{},vehicles:[]});
  assert.equal(result.replies[0].text,response);
  assert.equal(result.replies[0].sources[0].url,'https://vinfastauto.com/xe-may-dien-vinfast-kyo');
  assert.equal(result.replies[0].sources[1].url,undefined);
  assert.equal(result.conversationId,'existing');
});

test('quota notice preserves current conversation and explicit staff action',async()=>{
  const service=load({response:'Tiếp tục sau 15:00, không cần reset.',conversation_id:'keep-this',sources:[],
    suggested_actions:[{action_id:'quota-handoff',label:'Nhờ nhân viên hỗ trợ',prompt:'Tôi muốn nhân viên hỗ trợ tiếp',action_type:'send_message'}]});
  const result=await service.sendMessage({message:'Trả góp?',profile:{},vehicles:[]});
  assert.equal(result.conversationId,'keep-this');
  assert.equal(result.replies[0].suggestedActions[0].prompt,'Tôi muốn nhân viên hỗ trợ tiếp');
});

test('finance actions preserve local form links and reject external navigation',async()=>{
  const href='/installment?vehicle=vinfast-amio&down=8000000&months=12';
  const service=load({response:'Chọn cách thực hiện',sources:[],suggested_actions:[
    {action_id:'self',label:'Tự điền',action_type:'open_url',href},
    {action_id:'ai',label:'Nhờ AI',action_type:'send_message',prompt:'Nhờ AI lập yêu cầu'},
    {action_id:'unsafe',label:'Ngoài site',action_type:'open_url',href:'//evil.test'},
    {action_id:'unsafe2',label:'Script',action_type:'open_url',href:'javascript:alert(1)'},
  ]});
  const result=await service.sendMessage({message:'Ước tính trả góp',profile:{},vehicles:[]});
  assert.deepEqual(result.replies[0].suggestedActions,[
    {actionId:'self',label:'Tự điền',actionType:'open_url',href},
    {actionId:'ai',label:'Nhờ AI',actionType:'send_message',prompt:'Nhờ AI lập yêu cầu'},
  ]);
});
