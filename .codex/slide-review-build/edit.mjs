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
'sh/va98j210':'Runtime: native tool calling',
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
for(const [id,text] of Object.entries(edits)){const shape=p.resolve(id);shape.text=text;}
// Keep the cover heading within its original frame.
p.resolve('sh/vmdcj2xw').text.style={fontSize:44,fontFamily:'Inter',bold:true,color:'#0F172A'};
p.resolve('sh/43u587uh').position={left:449,top:355.94,width:150,height:19};
p.resolve('sh/va98j210').position={left:98,top:151,width:260,height:18};
p.resolve('sh/tkby9kzm').position={left:80,top:64,width:1120,height:54};
const demo=p.slides.getItem(7);
const rows=[
[170,'01  Nhập nhu cầu','“Ngân sách khoảng 30 triệu, đi 25 km/ngày và sạc được tại nhà.”'],
[290,'02  Xem gợi ý và đối chiếu','Làm rõ thông tin còn thiếu, xem mẫu xe và lý do phù hợp.'],
[410,'03  Ước tính chi phí năng lượng','Nhập giá điện và quãng đường; xem kết quả cùng giả định.']
];
for(const [top,title,body] of rows){
 for(const [y,text,size,color,bold] of [[top,title,28,'#0D9488',true],[top+43,body,24,'#475569',false]]){
 const s=demo.shapes.add({geometry:'textbox',position:{left:100,top:y,width:1080,height:60},fill:'none',line:{fill:'none',width:0}});s.text=text;s.text.style={fontFamily:'Inter',fontSize:size,color,bold};
 }
}
const notes={
0:'Phạm vi: hỗ trợ tra cứu, tư vấn, ước tính và gửi yêu cầu liên hệ. Không nhận thanh toán/đặt cọc trực tuyến. Nguồn: frontend/src/features/legal/TermsView.tsx.',
4:'Nguồn: docs/native-tool-calling.md; app/agent/tool_calling/runtime.py; app/config.py; frontend/package.json. Cấu hình local được đối chiếu ngày 18/10/2026: AGENT_RUNTIME=native. Giá trị mặc định trong config/.env.example vẫn là legacy. LangGraph thuộc nhánh legacy app/graph.py. PostgreSQL cấu hình qua DATABASE_URL; không khẳng định nhà cung cấp hosting.',
5:'Nguồn: docs/native-tool-calling.md; app/agent/tool_calling/runtime.py; app/agent/tool_calling/evidence.py. Sơ đồ mô tả các hướng xử lý, không phải graph thực thi LangGraph. Native có vòng lặp tool bị giới hạn. Verifier không kiểm chứng đầy đủ mọi khẳng định ngữ nghĩa.',
6:'Nguồn: .github/workflows/ci.yml; chat_cli_lab/description/17_natural_writer.md (mốc 552/552 unit, 62/62 acceptance); reports/native_route_benchmark/summary.json và metadata.json. Benchmark ghi nhận 15/10/2026, 164 ca, 142 route pass, 17 fail, 5 review; response_completed=106. Đây không phải accuracy ngữ nghĩa và không phải benchmark lại revision hiện tại. Chưa cấu hình giá trong báo cáo nên không suy ra USD. Số test lấy từ artifacts có sẵn, không chạy lại trong lần sửa slide.',
7:'Kịch bản demo dự kiến. Nếu chưa có đủ dữ liệu thì tiếp tục hỏi; không ép hệ thống phải đưa ra gợi ý. Chỉ diễn giải kết quả chi phí theo đầu vào và giả định hiển thị.',
9:'Nguồn: app/main.py, app/persistence.py; frontend/tasks/US-019-resume-chat.md; frontend/tasks/US-020-history.md. Backend đã lưu hội thoại và hỗ trợ đọc phiên; mục tiếp theo là hoàn thiện trải nghiệm lịch sử/mở lại theo tài khoản và xác nhận tích hợp end-to-end.'
};
for(const [i,text] of Object.entries(notes)){const s=p.slides.getItem(Number(i));s.speakerNotes.text=[s.speakerNotes.text||'',text].filter(Boolean).join('\n\n');}
await (await PresentationFile.exportPptx(p)).save(dir+'/candidate.pptx');
for(let i=0;i<10;i++){
 const b=await p.slides.getItem(i).export({format:'png',scale:1});await fs.writeFile(dir+`/after-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));
}
const b=await p.export({format:'png',montage:true,scale:0.5});await fs.writeFile(dir+'/after.png',new Uint8Array(await b.arrayBuffer()));
console.log('Exported and rendered 10 slides');
}catch(e){console.log(e.stack?.split('\n').slice(0,7).join('\n'));process.exitCode=1;}


