import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from 'file:///C:/Users/pc/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const dir='E:/P-148/.codex/slide-refresh';
await fs.mkdir(dir,{recursive:true});
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/pc/Downloads/Slide.pptx'));
for(let i=0;i<10;i++){const b=await p.slides.getItem(i).export({format:'png',scale:1});await fs.writeFile(`${dir}/source-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));}
const edits={
'sh/vmdcj2xw':'AI Agent tư vấn\nvà hỗ trợ mua xe máy điện',
'sh/83ulovat':'AI Agent kết nối nhu cầu người mua với dữ liệu xe có nguồn, đưa ra gợi ý kèm lý do và nêu rõ khi thiếu thông tin.',
'sh/w7ulsvqp':'Gợi ý xe từ catalog có nguồn, kèm lý do phù hợp với nhu cầu.',
'sh/hoja9w3q':'Gợi ý xe, màu và cấu hình có nguồn, kèm lý do phù hợp.',
'sh/xsfqxs36':'So sánh điện–xăng, tìm cửa hàng hoặc gửi yêu cầu để nhân viên xử lý.',
'sh/5ony1oj6':'③ Chi phí & hỗ trợ mua xe',
'sh/axcf29kj':'Ước tính chi phí, gửi yêu cầu trả góp/cọc',
'sh/atcjidg7':'Kiến trúc hệ thống DaiDaiDi',
'sh/5kn2hszu':'PostgreSQL / SQLite',
'sh/2l4zip8j':'PostgreSQL / SQLite',
'sh/e1sjatgz':'Lưu dữ liệu quan hệ; kết nối theo DATABASE_URL.',
'sh/43u587uh':'Native tools',
'sh/bqx0fe9g':'LLM chọn function tool; Python kiểm tra và thực thi. Câu trả lời qua kiểm chứng, repair hoặc fallback.',
'sh/t8n6lwvy':'Tìm điểm bán theo vị trí và dữ liệu có nguồn',
'sh/8f6hcj6t':'Catalog có cấu trúc: giá, màu, pin và cấu hình xe',
'sh/0r6h8z6x':'RAG Data v4: tra cứu từ khóa và metadata',
'sh/5436hcv2':'Lưu tài khoản, hội thoại, yêu cầu khách và thông báo',
'sh/ihw3mxg3':'API, xác thực và phân quyền khách/nhân viên/admin.',
'sh/4f2pgr2h':'AI cần dựa trên dữ liệu và biết giới hạn để đưa ra phản hồi',
'sh/va98j210':'FAQ trước, tool calling sau',
'sh/y94v2p0b':'LLM chọn phản hồi hoặc gọi tool',
'sh/ep0b6lg7':'Phản hồi trực tiếp',
'sh/fq9cfqxc':'Hoàn tất lượt',
'sh/1sbuh0fi':'Hỏi bổ sung thông tin',
'sh/ql0b21gv':'Hoàn tất lượt',
'sh/9gfeh4zy':'Gọi tool và lấy chứng cứ',
'sh/p4j6loby':'Soạn câu trả lời',
'sh/8f6x8jid':'',
'sh/7exwfehs':'Kiểm tra căn cứ',
'sh/mdof6907':'Hoàn tất lượt',
'sh/u907axkf':'“Chỉ trả lời từ chứng cứ; giữ đúng mẫu xe, số liệu và điều kiện.”',
'sh/netcjqxo':'LLM chọn function tool và tham số. Python kiểm tra schema, giới hạn và nguồn dữ liệu. Công cụ thực hiện phép tính.',
'sh/of2tcvy9':'Tra FAQ trước khi gọi LLM; chỉ trả khi alias, nguồn và ngữ cảnh đều khớp.',
'sh/hcrqlcj6':'Kiểm tra ID, nguồn và một số ràng buộc số liệu. Khi không đạt, sửa lại hoặc trả phản hồi giới hạn; chưa kiểm chứng đầy đủ ngữ nghĩa.',
'sh/wbipc72l':'Đánh giá: đúng nguồn · đúng mẫu/cấu hình · giữ ngữ cảnh · xử lý thiếu dữ liệu · fallback phù hợp.',
'sh/c7md0zi5':'Đã có smoke test và benchmark API thật. Cần đo lại chất lượng, độ trễ và chi phí trên phiên bản hiện tại.',
'sh/p8fih03e':'Điểm nổi bật kỹ thuật',
'sh/o761ov2t':'Dữ liệu có nguồn, công cụ tính toán và kiểm thử',
'sh/s3ml0v61':'1. RAG và dữ liệu có cấu trúc',
'sh/eh4jil4r':'Catalog Data v4 lưu giá, màu, pin và cấu hình xe. RAG tra tài liệu theo từ khóa và metadata, lọc theo mẫu xe và điều kiện áp dụng. Thông tin thiếu được giữ là chưa xác minh.',
'sh/d4f2t0nm':'2. Phản hồi dựa trên chứng cứ',
'sh/nyh4jupo':'LLM gọi công cụ để lấy dữ kiện và thực hiện phép tính bằng Python. Backend đối chiếu nguồn, ID mẫu xe và một số số liệu; phản hồi có thể được sửa lại hoặc giới hạn khi không đạt.',
'sh/e5o32lor':'3. Giới hạn và xác nhận',
'sh/q143ylov':'Giới hạn vòng gọi model, số bước tool và hạn mức theo tài khoản. Thao tác tạo yêu cầu cần khách xác nhận riêng; nhân viên tiếp nhận trả góp/cọc, AI không thu tiền hoặc duyệt tín dụng.',
'sh/f6xkvq5c':'4. Kiểm thử và đánh giá',
'sh/2x8nqp83':'Có pytest, bộ đánh giá offline và benchmark API thật. Kiểm tra FAQ, tính toán, ngữ cảnh, quyền phiên và dữ liệu cửa hàng. Chưa có số đo chất lượng live toàn diện cho phiên bản hiện tại.',
'sh/tkby9kzm':'Demo trực tiếp trong 2–3 phút',
'sh/qlcjipgn':'Khó khăn lớn nhất là giữ đúng mẫu xe, cấu hình pin và nhu cầu qua nhiều lượt trò chuyện.',
'sh/yxgbilcj':'Hoàn thiện trải nghiệm và vận hành',
'sh/1o3ahwvq':'Bổ sung mở lại hội thoại từ server; hoàn thiện giám sát và kiểm thử tích hợp theo phản hồi dùng thử.'
};
for(const [id,t] of Object.entries(edits))p.resolve(id).text=t;
p.resolve('sh/vmdcj2xw').text.style={fontSize:42,fontFamily:'Arial',bold:true,color:'#0F172A'};
p.resolve('sh/43u587uh').position={left:449,top:355.94,width:150,height:19};
p.resolve('sh/va98j210').position={left:98,top:151,width:260,height:18};
p.resolve('sh/tkby9kzm').position={left:64,top:40,width:1120,height:60};
// The supplied AI reference puts the evaluation paragraph in the lower right.
p.resolve('sh/c7md0zi5').text.style={fontFamily:'Arial',fontSize:14,color:'#475569'};
p.resolve('sh/wbipc72l').position={left:680,top:578,width:505,height:49};
p.resolve('sh/wbipc72l').text.style={fontFamily:'Arial',fontSize:15,color:'#009F95',bold:true};
p.resolve('sh/c7md0zi5').position={left:680,top:628,width:505,height:44};
p.resolve('sh/c7md0zi5').text.style={fontFamily:'Arial',fontSize:14,color:'#475569',bold:false};
const demo=p.slides.getItem(7);
for(const [top,title,body] of [
 [165,'01  Nhập nhu cầu','“Ngân sách khoảng 30 triệu, đi 25 km/ngày và sạc được tại nhà.”'],
 [280,'02  Xem gợi ý và so sánh xe','Làm rõ thông tin còn thiếu, xem cấu hình, giá và nguồn tham khảo.'],
 [395,'03  So sánh chi phí điện–xăng','Nhập dữ liệu sử dụng, xem ước tính kèm giả định và điều kiện áp dụng.'],
 [510,'04  Tìm cửa hàng, chuyển nhân viên','Khách xác nhận yêu cầu trả góp/cọc, nhân viên tiếp nhận để tư vấn tiếp.']
])for(const [y,t,size,color,bold] of [[top,title,28,'#0D9488',true],[top+43,body,23,'#475569',false]]){
 const s=demo.shapes.add({geometry:'textbox',position:{left:88,top:y,width:1110,height:55},fill:'none',line:{fill:'none',width:0}});s.text=t;s.text.style={fontFamily:'Arial',fontSize:size,color,bold};
}
const notes=[
'Phạm vi dịch vụ: tư vấn, tra cứu, ước tính và gửi yêu cầu liên hệ. Nguồn: frontend/src/features/legal/TermsView.tsx.',
'Nguồn bài toán: plan/PL_DE193.md và frontend/specs/product-vision.md. Không suy ra số liệu khảo sát thị trường.',
'Nguồn: app/agent/tool_calling/context.py, registry.py và evidence.py. Mô tả hướng xử lý, không bảo đảm mọi phản hồi đều đúng.',
'Nguồn: docs/native-installment.md, app/api/leads_routes.py, app/agent/tool_calling/registry.py. Chi phí điện–xăng là chi phí năng lượng trên cùng quãng đường. Yêu cầu trả góp/cọc là lead để nhân viên xử lý, chưa thu tiền hoặc phê duyệt tín dụng.',
'Nguồn: frontend/package.json; app/main.py; app/agent/tool_calling/runtime.py và registry.py; app/tools/rag.py; app/config.py; app/persistence.py. Sơ đồ mô tả nhánh native. LangGraph vẫn có ở nhánh legacy. RAG chính dùng lexical/metadata, PostgreSQL hoặc SQLite theo DATABASE_URL.',
'Nguồn: docs/native-tool-calling.md, docs/native-faq.md, app/agent/tool_calling/runtime.py, evidence.py và faq.py. FAQ chạy trước LLM khi đủ điều kiện. Sơ đồ ba hướng là mô tả khái quát. Verifier hiện chưa kiểm chứng đầy đủ ngữ nghĩa.',
'Nguồn: app/tools/rag.py; docs/native-tool-calling.md; docs/native-usage-and-sources.md; tests/test_native_faq.py; tests/test_native_finance_flow.py; tests/test_energy_comparison.py; tests/test_session_ownership.py; reports/native_route_benchmark/summary.json. Benchmark có sẵn không đại diện chất lượng live của revision hiện tại. .github/workflows/ci.yml có workflow pytest và Ruff, mục tiêu lint src/ chưa theo cấu trúc app/.',
'Kịch bản demo dự kiến 2–3 phút, không phải độ trễ đo được. Nguồn: registry.py, docs/native-installment.md, app/tools/store_locator.py.',
'Nguồn: docs/native-faq.md, docs/native-tool-calling.md và docs/native-usage-and-sources.md. Nội dung là bài học và tiêu chí, không khẳng định kiểm chứng tuyệt đối.',
'Nguồn: plan/PL_BACKLOG.md; frontend/src/features/history/HistoryView.tsx; frontend/src/features/consultation/consultation-session.ts; app/main.py và app/persistence.py. Lịch sử yêu cầu đã có, mở lại danh sách hội thoại từ server theo tài khoản còn là hướng hoàn thiện.'
];
for(let i=0;i<10;i++)p.slides.getItem(i).speakerNotes.text=notes[i];
await (await PresentationFile.exportPptx(p)).save(dir+'/raw.pptx');
console.log('Edited source deck: 10 slides');
