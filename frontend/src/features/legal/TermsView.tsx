import Link from "next/link";

const terms = [
  {
    title: "1. Phạm vi dịch vụ",
    content: <>
      <p>DaiDaiDi cung cấp công cụ tra cứu danh mục xe máy điện, so sánh thông tin, tư vấn bằng trợ lý AI, ước tính chi phí/trả góp và gửi yêu cầu để nhân viên liên hệ.</p>
      <p>Website hiện không nhận thanh toán, tiền đặt cọc hoặc hoàn tất việc mua xe trực tuyến. Yêu cầu liên hệ chỉ là đề nghị được tư vấn; không phải đơn đặt hàng, hợp đồng mua bán hay cam kết giao xe.</p>
    </>,
  },
  {
    title: "2. Thông tin xe, giá và chính sách",
    content: <>
      <p>Thông số và thông tin chính sách được trình bày theo danh mục thông số và tài liệu nguồn được ghi trên website. Phạm vi áp dụng có thể phụ thuộc mẫu xe, phiên bản, cấu hình pin, thời điểm và điều kiện sử dụng.</p>
      <p>Giá hiển thị và kết quả ước tính có mục đích tham khảo. Giá bán, tình trạng hàng, khuyến mại, điều kiện bảo hành và chính sách tại thời điểm giao dịch cần được xác nhận với đại lý hoặc đơn vị cung cấp có thẩm quyền trước khi quyết định.</p>
      <p>Nếu dữ liệu chưa xác minh hoặc không đủ điều kiện áp dụng, website có thể ghi rõ trạng thái đó thay vì kết luận tính năng có hoặc không có.</p>
    </>,
  },
  {
    title: "3. Trợ lý AI và công cụ ước tính",
    content: <>
      <p>Trợ lý AI giúp giải thích và tìm thông tin trong phạm vi dữ liệu hiện có. Câu trả lời tự động có thể chưa bao quát mọi trường hợp và không thay cho xác nhận của đại lý, hãng xe, đơn vị tài chính hoặc chuyên gia phù hợp.</p>
      <p>Kết quả ước tính chi phí hoặc trả góp dựa trên thông tin đầu vào và giả định được hiển thị. Đây không phải báo giá chính thức, đề nghị cấp tín dụng hay quyết định chấp thuận khoản vay.</p>
    </>,
  },
  {
    title: "4. Yêu cầu nhân viên liên hệ",
    content: <>
      <p>Khi gửi biểu mẫu, bạn cần cung cấp thông tin liên hệ chính xác và chỉ gửi thông tin cần thiết để nhân viên tiếp nhận, phản hồi yêu cầu. Việc gửi biểu mẫu không bảo đảm thời gian phản hồi, tình trạng xe hoặc kết quả mua xe/trả góp.</p>
      <p>Không gửi số giấy tờ tùy thân, dữ liệu thanh toán hoặc thông tin nhạy cảm vào nội dung trò chuyện hay biểu mẫu tư vấn.</p>
    </>,
  },
  {
    title: "5. Tài khoản và cách sử dụng",
    content: <>
      <p>Bạn chịu trách nhiệm giữ an toàn thông tin đăng nhập và thông báo khi phát hiện tài khoản bị sử dụng trái phép. Không sử dụng website để vi phạm pháp luật, xâm nhập hệ thống, gây gián đoạn dịch vụ, gửi nội dung gây hại hoặc thu thập dữ liệu trái phép.</p>
      <p>Chúng tôi có thể giới hạn hoặc tạm dừng quyền truy cập khi cần bảo vệ người dùng, hệ thống hoặc xử lý hành vi lạm dụng.</p>
    </>,
  },
  {
    title: "6. Thương hiệu, nội dung và liên kết ngoài",
    content: <>
      <p>Tên, logo, hình ảnh và nhãn hiệu của DaiDaiDi, VinFast và các bên khác thuộc về chủ sở hữu tương ứng. Việc hiển thị thương hiệu hoặc liên kết tới trang bên ngoài nhằm nhận diện sản phẩm hay hỗ trợ tra cứu; tự nó không xác lập quan hệ đại lý, ủy quyền hoặc bảo trợ.</p>
      <p>Các liên kết ngoài có thể chịu điều khoản và chính sách riêng của đơn vị vận hành trang đích.</p>
    </>,
  },
  {
    title: "7. Khả năng cung cấp dịch vụ và cập nhật điều khoản",
    content: <>
      <p>Một số chức năng có thể tạm thời không khả dụng do bảo trì, lỗi kết nối hoặc dịch vụ của bên thứ ba. Chúng tôi có thể cập nhật nội dung và chức năng để phản ánh thay đổi của sản phẩm; phiên bản đang hiển thị trên trang này là phiên bản hiện hành của website.</p>
      <p>Điều khoản này không hạn chế các quyền của người tiêu dùng theo quy định pháp luật áp dụng.</p>
    </>,
  },
  {
    title: "8. Liên hệ",
    content: <>
      <p>Về chức năng kỹ thuật của nền tảng, bạn có thể liên hệ đội ngũ kỹ thuật DaiDaiDi qua số <a href="tel:+84899533812">+84 899 533 812</a>. Với thông tin chăm sóc khách hàng VinFast, gọi tổng đài <a href="tel:1900232389">1900 23 23 89</a>.</p>
    </>,
  },
];

export function TermsView() {
  return (
    <div className="page terms-page">
      <div className="container terms-container">
        <header className="terms-header">
          <span className="eyebrow">DaiDaiDi</span>
          <h1>Điều khoản sử dụng</h1>
          <p>Điều khoản này mô tả cách sử dụng nền tảng tra cứu và tư vấn xe máy điện.</p>
          <span className="terms-updated">Cập nhật: 14/10/2026</span>
        </header>

        <aside className="terms-summary" aria-label="Tóm tắt dịch vụ">
          <strong>Tóm tắt</strong>
          <p>DaiDaiDi hỗ trợ tra cứu và tư vấn. Website không nhận thanh toán hoặc đặt cọc trực tuyến; giá và ước tính cần được xác nhận trước khi giao dịch.</p>
        </aside>

        <div className="terms-content">
          {terms.map((section) => (
            <section className="terms-section" key={section.title}>
              <h2>{section.title}</h2>
              {section.content}
            </section>
          ))}
        </div>

        <aside className="terms-completion-note">
          <strong>Thông tin đơn vị vận hành cần xác nhận</strong>
          <p>DaiDaiDi hiện được xác nhận là thương hiệu; tên pháp nhân, địa chỉ trụ sở, email chính thức và tình trạng quan hệ với VinFast chưa có trong project. Cần bổ sung/xác nhận các thông tin này và rà soát pháp lý theo mô hình vận hành thực tế trước khi xem đây là bản điều khoản hoàn chỉnh để công khai.</p>
        </aside>

        <div className="terms-actions">
          <Link className="button button-secondary" href="/">Về trang chủ</Link>
          <Link className="button button-primary" href="/advisor">Hỏi trợ lý tư vấn</Link>
        </div>
      </div>
    </div>
  );
}
