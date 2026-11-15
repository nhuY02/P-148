import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from 'file:///C:/Users/pc/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const dir='E:/P-148/.codex/slide-review-build';
try {
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/pc/Downloads/Slide.pptx'));
const edits={
'sh/vmdcj2xw':'AI Agent Tư vấn & Hỗ trợ Mua Xe Máy Điện',
'sh/atcjidg7':'Kiến trúc hệ thống DaiDaiDi',
'sh/5kn2hszu':'PostgreSQL / SQLite',
'sh/2l4zip8j':'PostgreSQL / SQLite',
'sh/e1sjatgz':'Lưu dữ liệu quan hệ; kết nối theo DATABASE_URL.',
'sh/43u587uh':'Native tools',
'sh/bqx0fe9g':'LLM chọn function tool; Python kiểm tra và thực thi. Câu trả lời qua kiểm chứng, repair hoặc fallback.',
'sh/t8n6lwvy':'Tìm điểm bán theo vị trí và dữ liệu có nguồn',
'sh/va98j210':'FAQ trước, tool calling sau',
'sh/y94v2p0b':'LLM chọn phản hồi hoặc gọi tool',
'sh/9gfeh4zy':'Gọi tool và lấy chứng cứ',
'sh/p4j6loby':'Soạn câu trả lời',
'sh/8f6x8jid':'',
'sh/netcjqxo':'LLM chọn function tool và tham số. Python kiểm tra schema, giới hạn và nguồn dữ liệu. Công cụ thực hiện phép tính.',
'sh/hcrqlcj6':'Kiểm tra ID, nguồn và một số ràng buộc số liệu. Khi không đạt, sửa lại hoặc trả phản hồi giới hạn; chưa kiểm chứng đầy đủ ngữ nghĩa.',
'sh/7698f214':'Đã có smoke test và benchmark API thật. Cần đo lại chất lượng, độ trễ và chi phí trên phiên bản hiện tại.',
'sh/f2d0b6lc':'GitHub Actions, Ruff và pytest',
'sh/eh4jil4r':'Workflow chạy khi push main/develop hoặc PR vào main. Ruff hiện nhắm src/ và tests/, cần cập nhật sang app/. Chưa có bước tự động triển khai.',
'sh/id4ju1oz':'Lab: 552 unit và 62 acceptance tests đạt',
'sh/4fm1wb6p':'Mốc kiểm thử offline trong nhật ký chat_cli_lab. Chỉ phản ánh module lab, không phải kết quả kiểm thử toàn bộ ứng dụng web.',
'sh/50v2pgna':'Benchmark API thật: 164 ca',
'sh/q143ylov':'Báo cáo 15/10: 142/164 ca đạt kiểm tra route; 106/164 ca hoàn tất phản hồi. Đây là số đo lịch sử, không phải độ chính xác AI của bản hiện tại.',
'sh/e5o32lor':'3. BENCHMARK LIVE',
'sh/r2dkrq5g':'Prompt ràng buộc dữ kiện. Code kiểm tra ID, nguồn và một số số liệu; repair hoặc fallback nếu không đạt. Chưa bao phủ mọi sai lệch ngữ nghĩa.',
'sh/tkby9kzm':'Demo trực tiếp trong 2–3 phút',
'sh/1o3ahwvq':'Hoàn thiện giao diện lịch sử và mở lại phiên theo tài khoản; kiểm thử xuyên suốt frontend–backend.'
};

Object.assign(edits, {
'sh/vmdcj2xw':'AI Agent tư vấn\nvà hỗ trợ mua xe máy điện',
'sh/of2tcvy9':'Tra FAQ trước khi gọi LLM; chỉ trả khi alias, nguồn và ngữ cảnh đều khớp.',
'sh/8f6hcj6t':'Catalog có cấu trúc: giá, màu, pin và cấu hình xe',
'sh/0r6h8z6x':'RAG Data v4: tra cứu từ khóa và metadata',
'sh/5436hcv2':'Lưu tài khoản, hội thoại, yêu cầu khách và thông báo',
'sh/ihw3mxg3':'API, xác thực và phân quyền khách/nhân viên/admin.',
'sh/id4ju1oz':'148 tests offline đạt trong lần rà soát',
'sh/4fm1wb6p':'Ngày 18/10: FAQ native, yêu cầu tài chính, điện–xăng, quyền phiên và dữ liệu cửa hàng. Không gọi provider; chưa phải kiểm thử toàn hệ thống.',
'sh/q143ylov':'Mốc 15/10: 142/164 ca đạt kiểm tra route; 106/164 ca hoàn tất phản hồi. Cần đánh giá lại bản hiện tại và chấm đúng nội dung câu trả lời.',
'sh/d4f2t0nm':'2. KIỂM THỬ OFFLINE',
'sh/e9gb61k7':'Nguyễn Minh Hiển — Frontend: web mobile, chat, bản đồ và UI khách/nhân viên/admin.',
'sh/fapcz6ls':'Hoàng Văn Tài — Backend: API, xác thực, phân quyền, DB, thông báo và triển khai.',
'sh/ozitcv29':'Hà Trung Dũng — AI Agent: tool calling, ngữ cảnh, prompt, guardrail và bàn giao.',
'sh/p0ru503u':'Trần Thị Như Ý — Dữ liệu/RAG, công cụ chi phí–trả góp và bộ đánh giá.',
'sh/d87uxg3m':'Phân công theo các lớp kiến trúc và hướng hoàn thiện',
'sh/yxgbilcj':'Hoàn thiện trải nghiệm và vận hành',
'sh/1o3ahwvq':'Bổ sung mở lại hội thoại từ server; hoàn thiện giám sát, cấu hình production và kiểm thử tích hợp.'
});
// Keep slide 4 aligned with the full business brief.
const more=await p.inspect({kind:'textbox',maxChars:100000});
for(const rec of more.records){
 if(rec.slideIndex===3 && rec.kind==='textbox'){
  const replacements={
   'Người dùng nhận gợi ý xe kèm lý do phù hợp.':'Gợi ý xe, màu và cấu hình có nguồn.',
   'Người dùng xem thông tin xe hoặc ước tính chi phí năng lượng.':'So sánh điện–xăng, tìm cửa hàng hoặc gửi yêu cầu để nhân viên xử lý.',
   '③ Ước tính chi phí':'③ Chi phí & nhân viên',
   'Điều chỉnh giá điện, xăng, quãng đường':'Ước tính chi phí; yêu cầu trả góp/cọc sau xác nhận'
  };if(replacements[rec.text])p.resolve(rec.id).text=replacements[rec.text];
 }
}

for(const [id,text] of Object.entries(edits)){const shape=p.resolve(id);shape.text=text;}
// Keep the cover heading within its original frame.
p.resolve('sh/vmdcj2xw').text.style={fontSize:42,fontFamily:'Arial',bold:true,color:'#0F172A'};
p.resolve('sh/43u587uh').position={left:449,top:355.94,width:150,height:19};
p.resolve('sh/va98j210').position={left:98,top:151,width:260,height:18};
p.resolve('sh/tkby9kzm').position={left:80,top:64,width:1120,height:54};
const demo=p.slides.getItem(7);
const rows=[
[170,'01  Nhập nhu cầu','“Ngân sách khoảng 30 triệu, đi 25 km/ngày và sạc được tại nhà.”'],
[280,'02  Xem gợi ý và đối chiếu','Làm rõ thông tin còn thiếu, xem mẫu xe và lý do phù hợp.'],
[390,'03  So sánh chi phí điện–xăng','Nhập dữ liệu sử dụng; xem ước tính và giả định.'],
[500,'04  Tìm cửa hàng, chuyển nhân viên','Xác nhận yêu cầu trả góp/cọc; nhân viên tiếp nhận, AI không thu tiền.']
];
for(const [top,title,body] of rows){
 for(const [y,text,size,color,bold] of [[top,title,28,'#0D9488',true],[top+43,body,24,'#475569',false]]){
 const s=demo.shapes.add({geometry:'textbox',position:{left:100,top:y,width:1080,height:60},fill:'none',line:{fill:'none',width:0}});s.text=text;s.text.style={fontFamily:'Arial',fontSize:size,color,bold};
 }
}
const noteTeam='Phân công thể hiện trách nhiệm theo kiến trúc, căn cứ plan/PL_BACKLOG.md: Hiển frontend T-007/013/020/024/029; Tài backend T-006/010/017/018/022/027; Dũng Agent T-009/012/016/019/023/025; Như Ý tools, dữ liệu và eval T-011/014/015/021/026. Trạng thái backlog cũ không dùng làm chứng minh hoàn thành. Đề bài chuẩn: plan/PL_DE193.md. Stack trong đề bài là gợi ý, không phải bằng chứng hệ thống đã dùng vector DB, Render hay model routing.';
const notes={
0:'Phạm vi: hỗ trợ tra cứu, tư vấn, ước tính và gửi yêu cầu liên hệ. Không nhận thanh toán/đặt cọc trực tuyến. Nguồn: frontend/src/features/legal/TermsView.tsx.',
4:'Nguồn: docs/native-tool-calling.md; app/agent/tool_calling/runtime.py; app/config.py; frontend/package.json. Cấu hình local được đối chiếu ngày 18/10/2026: AGENT_RUNTIME=native. Giá trị mặc định trong config/.env.example vẫn là legacy. LangGraph thuộc nhánh legacy app/graph.py. PostgreSQL cấu hình qua DATABASE_URL; không khẳng định nhà cung cấp hosting.',
5:'Nguồn: docs/native-tool-calling.md; app/agent/tool_calling/runtime.py; app/agent/tool_calling/evidence.py. Sơ đồ mô tả các hướng xử lý, không phải graph thực thi LangGraph. Native có vòng lặp tool bị giới hạn. Verifier không kiểm chứng đầy đủ mọi khẳng định ngữ nghĩa.',
6:'Nguồn: .github/workflows/ci.yml; chat_cli_lab/description/17_natural_writer.md (mốc 552/552 unit, 62/62 acceptance); reports/native_route_benchmark/summary.json và metadata.json. Benchmark ghi nhận 15/10/2026, 164 ca, 142 route pass, 17 fail, 5 review; response_completed=106. Đây không phải accuracy ngữ nghĩa và không phải benchmark lại revision hiện tại. Chưa cấu hình giá trong báo cáo nên không suy ra USD. Số test lấy từ artifacts có sẵn, không chạy lại trong lần sửa slide.',
7:'Kịch bản demo dự kiến. Nếu chưa có đủ dữ liệu thì tiếp tục hỏi; không ép hệ thống phải đưa ra gợi ý. Chỉ diễn giải kết quả chi phí theo đầu vào và giả định hiển thị.',
9:'Nguồn: app/main.py, app/persistence.py; frontend/tasks/US-019-resume-chat.md; frontend/tasks/US-020-history.md. Backend đã lưu hội thoại và hỗ trợ đọc phiên; mục tiếp theo là hoàn thiện trải nghiệm lịch sử/mở lại theo tài khoản và xác nhận tích hợp end-to-end.'
};
notes[1]='Nguồn bài toán: plan/PL_DE193.md; frontend/specs/product-vision.md. Mô tả vấn đề người dùng, không tuyên bố số liệu khảo sát.'; notes[2]='Nguồn: app/agent/tool_calling/context.py, registry.py, evidence.py; mô tả nguyên tắc tư vấn, không phải bảo đảm mọi phản hồi đều đúng.'; notes[3]='Nguồn: plan/PL_DE193.md; app/main.py; app/agent/tool_calling/registry.py; docs/native-installment.md; app/api/leads_routes.py; frontend/src/features/stores. Gửi yêu cầu sau xác nhận, nhân viên tiếp nhận; không thực hiện thanh toán hoặc phê duyệt tín dụng. Ảnh giao diện giữ nguyên từ slide nguồn, chưa xác nhận là ảnh deployment hiện tại.'; notes[8]='Nguồn: docs/native-tool-calling.md, docs/native-usage-and-sources.md, docs/native-faq.md. Kiểm tra ngữ nghĩa là bài học/tiêu chí đánh giá, không khẳng định verifier bao phủ mọi mệnh đề.'; notes[9] += '\n'+noteTeam; notes[6]='Rà soát 18/10/2026: pytest 5 module tests/test_native_faq.py, tests/test_native_finance_flow.py, tests/test_energy_comparison.py, tests/test_session_ownership.py, tests/test_tools/test_store_locator_dataset.py: 148 passed và 4 subtests passed; external_provider_attempts=0. Đây không phải toàn bộ test suite. Benchmark lịch sử: reports/native_route_benchmark/summary.json và metadata.json, ngày 15/10, 164 ca, 142 route pass, 106 response_completed; không phải accuracy ngữ nghĩa.';
for(const [i,text] of Object.entries(notes)){const s=p.slides.getItem(Number(i));s.speakerNotes.text=[s.speakerNotes.text||'',text].filter(Boolean).join('\n\n');}
await (await PresentationFile.exportPptx(p)).save(dir+'/candidate-v2-raw.pptx');
for(let i=0;i<10;i++){
 const b=await p.slides.getItem(i).export({format:'png',scale:1});await fs.writeFile(dir+`/after-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));
}
const b=await p.export({format:'png',montage:true,scale:0.5});await fs.writeFile(dir+'/after.png',new Uint8Array(await b.arrayBuffer()));
console.log('Exported and rendered 10 slides');
}catch(e){console.log(e.stack?.split('\n').slice(0,7).join('\n'));process.exitCode=1;}



