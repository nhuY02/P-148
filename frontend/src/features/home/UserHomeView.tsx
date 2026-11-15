"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { catalogApi } from "@/services/proposed-api";
import { formatVnd } from "@/lib/format";
import type { Vehicle } from "@/lib/types";
import { FeaturedCoverflow } from "./FeaturedCoverflow";

import { getVehicleImages } from "@/lib/vehicle-images";

// ─── Warranty Section ─────────────────────────────────────────────────────────
function WarrantySection() {
  const warrantyItems = [
    {
      icon: "🛡️",
      title: "Bảo hành xe",
      value: "6 năm",
      sub: "Không giới hạn số km",
      desc: "Áp dụng cho xe máy điện VinFast sử dụng pin LFP xuất hóa đơn sau ngày 15/08/2025.",
    },
    {
      icon: "🔋",
      title: "Bảo hành pin LFP",
      value: "8 năm",
      sub: "Không giới hạn số km",
      desc: "Áp dụng cho khối pin LFP chính hãng mua kèm xe, từ ngày xuất hóa đơn.",
    },
    {
      icon: "✅",
      title: "Điều kiện bảo hành",
      value: "Chính hãng",
      sub: "Kích hoạt trên hệ thống VinFast",
      desc: "Xe phải được kích hoạt bảo hành và bảo dưỡng định kỳ tại xưởng dịch vụ / đại lý ủy quyền VinFast.",
    },
    {
      icon: "⚠️",
      title: "Ngoài phạm vi bảo hành",
      value: "Lưu ý",
      sub: "Một số trường hợp không áp dụng",
      desc: "Hư hỏng do tự ý sửa chữa, tai nạn, ngập nước vượt giới hạn, hoặc hao mòn tự nhiên (lốp, má phanh, bóng đèn...).",
    },
  ];

  return (
    <section className="hp-warranty" id="bao-hanh" aria-labelledby="warranty-heading">
      <div className="container">
        <div className="hp-warranty-header">
          <h2 id="warranty-heading" className="hp-section-title hp-warranty-title">Chính Sách Bảo Hành</h2>
        </div>
        <div className="hp-warranty-grid">
          {warrantyItems.map((item) => (
            <article key={item.title} className="hp-warranty-card">
              <div className="hp-warranty-card-top">
                <span className="hp-warranty-icon" aria-hidden="true">{item.icon}</span>
                <div>
                  <p className="hp-warranty-label">{item.title}</p>
                  <p className="hp-warranty-value">{item.value}</p>
                  <p className="hp-warranty-sub">{item.sub}</p>
                </div>
              </div>
              <p className="hp-warranty-desc">{item.desc}</p>
            </article>
          ))}
        </div>
        <p className="hp-warranty-note">
          Thông tin bảo hành dựa trên Sổ bảo hành xe máy điện pin LFP của VinFast (cập nhật 15/08/2025).
          Vui lòng liên hệ CSKH VinFast <strong>1900 23 23 89</strong> để biết thêm chi tiết.
        </p>
      </div>
    </section>
  );
}

function SupportSection() {
  return (
    <section className="hp-support" id="ho-tro" aria-labelledby="support-heading">
      <div className="container">
        <div className="hp-support-header">
          <p className="hp-support-eyebrow">Bạn cần giúp đỡ?</p>
          <h2 id="support-heading" className="hp-section-title">Chọn kênh hỗ trợ phù hợp</h2>
          <p className="hp-support-lead">Hỏi nhanh về xe với trợ lý AI, hoặc gửi yêu cầu để nhân viên liên hệ tư vấn trực tiếp.</p>
        </div>
        <div className="hp-support-grid">
          <article className="hp-support-card">
            <span className="hp-support-number" aria-hidden="true">01</span>
            <h3>Tư vấn cùng trợ lý AI</h3>
            <p>Hỏi về mẫu xe, thông số, tầm hoạt động, chi phí và chính sách từ dữ liệu hiện có.</p>
            <Link className="button button-primary" href="/advisor">Bắt đầu tư vấn</Link>
          </article>
          <article className="hp-support-card">
            <span className="hp-support-number" aria-hidden="true">02</span>
            <h3>Nhờ nhân viên liên hệ</h3>
            <p>Để lại thông tin và chọn điểm bán mong muốn để nhân viên tư vấn mua xe.</p>
            <Link className="button button-primary" href="/deposit">Yêu cầu liên hệ</Link>
          </article>
          <article className="hp-support-card hp-support-card--contact">
            <span className="hp-support-number" aria-hidden="true">03</span>
            <h3>Liên hệ CSKH VinFast</h3>
            <p>Gọi tổng đài chăm sóc khách hàng nếu bạn cần hỗ trợ trực tiếp từ VinFast.</p>
            <a className="button button-primary" href="tel:1900232389">1900 23 23 89</a>
          </article>
        </div>
      </div>
    </section>
  );
}

function FrequentlyAskedQuestions() {
  const questions = [
    {
      question: "Xe đi được bao xa sau mỗi lần sạc?",
      answer: <>Tầm hoạt động khác nhau theo mẫu xe và cấu hình pin. Bạn có thể xem số liệu cùng nguồn và điều kiện áp dụng trong <Link href="/vehicles">danh mục xe</Link>; quãng đường thực tế còn phụ thuộc cách sử dụng.</>,
    },
    {
      question: "Giá xe máy điện VinFast là bao nhiêu?",
      answer: <>Giá thay đổi theo mẫu, phiên bản và cấu hình pin. Xem giá đang có trong <Link href="/vehicles">danh mục xe</Link>; để xác nhận giá bán và chương trình hiện hành, hãy <Link href="/deposit">gửi yêu cầu nhân viên liên hệ</Link>.</>,
    },
    {
      question: "Sạc đầy pin xe mất bao lâu?",
      answer: <>Thời gian sạc phụ thuộc vào mẫu xe, loại pin và bộ sạc. Mở trang chi tiết xe trong <Link href="/vehicles">danh mục xe</Link> để xem thời gian sạc tiêu chuẩn của cấu hình tương ứng.</>,
    },
    {
      question: "Xe nào hỗ trợ thuê pin hoặc đổi pin tại trạm?",
      answer: <>Điều kiện thuê pin và khả năng đổi pin được xác định riêng theo mẫu xe. Pin tháo rời không tự động có nghĩa là xe dùng được tủ đổi pin; hãy hỏi <Link href="/advisor">trợ lý tư vấn</Link> theo đúng mẫu xe bạn quan tâm.</>,
    },
    {
      question: "Chính sách bảo hành xe và pin như thế nào?",
      answer: <>Thời hạn và điều kiện áp dụng phụ thuộc loại xe, loại pin và thời điểm xuất hóa đơn. Xem các thông tin hiện có tại mục <Link href="/#bao-hanh">Chính sách bảo hành</Link> hoặc gọi CSKH VinFast <a href="tel:1900232389">1900 23 23 89</a>.</>,
    },
  ];

  return (
    <section className="hp-faq" id="cau-hoi-thuong-gap" aria-labelledby="faq-heading">
      <div className="container hp-faq-inner">
        <div className="hp-faq-header">
          <p className="hp-support-eyebrow">Giải đáp nhanh</p>
          <h2 id="faq-heading" className="hp-section-title">Câu hỏi thường gặp</h2>
          <p>Các chủ đề được tổng hợp từ FAQ tư vấn hiện có. Thông tin cụ thể có thể khác theo mẫu xe và cấu hình.</p>
        </div>
        <div className="hp-faq-list">
          {questions.map((item) => (
            <details className="hp-faq-item" key={item.question}>
              <summary>{item.question}</summary>
              <div className="hp-faq-answer"><p>{item.answer}</p></div>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

// Full-width hero: catalog imagery shares the banner background with the copy.
function HeroCarousel({ vehicles, isLoading, onRetry }: {
  vehicles: Vehicle[]; isLoading: boolean; onRetry: () => void;
}) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(true);
  const [pageHidden, setPageHidden] = useState(false);
  const list = vehicles.filter(v => getVehicleImages(v.id).length > 0);
  const count = list.length;
  const index = count ? currentIndex % count : 0;
  const vehicle = list[index];

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updateMotion = () => setReducedMotion(media.matches);
    const updateVisibility = () => setPageHidden(document.hidden);
    updateMotion();
    updateVisibility();
    media.addEventListener("change", updateMotion);
    document.addEventListener("visibilitychange", updateVisibility);
    return () => {
      media.removeEventListener("change", updateMotion);
      document.removeEventListener("visibilitychange", updateVisibility);
    };
  }, []);

  useEffect(() => {
    if (count < 2 || hovered || focused || reducedMotion || pageHidden) return;
    const timer = window.setInterval(() => setCurrentIndex(i => (i + 1) % count), 2700);
    return () => window.clearInterval(timer);
  }, [count, hovered, focused, reducedMotion, pageHidden, currentIndex]);

  return (
    <section className="hp-hero hp-hero--slider" aria-label="Khám phá xe máy điện"
      aria-roledescription="trình chiếu"
      onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
      onFocusCapture={() => setFocused(true)}
      onBlurCapture={e => { if (!e.currentTarget.contains(e.relatedTarget)) setFocused(false); }}>
      <div className="hp-banner-glow" aria-hidden="true" />
      <div className="container hp-banner-inner">
        <div className="hp-hero-copy">
          <div className="hp-hero-badge">
            <span className="hp-hero-badge-dot" />
            <span>Dữ liệu xác thực · Tư vấn xe điện thông minh</span>
          </div>
          <h1>Chọn xe dựa trên<br /><span className="hp-hero-highlight">nhu cầu và dữ liệu</span><br />có nguồn</h1>
          <p className="hp-hero-sub">Hiểu xe nhanh hơn — Chọn xe dễ hơn.<br />DaiDaiDi — Đồng hành cùng mọi hành trình mua xe.</p>
          <div className="hp-hero-actions">
            <Link className="button button-primary" href="/advisor">Tư vấn AI <span aria-hidden="true">↗</span></Link>
            <Link className="button button-secondary" href="/vehicles">Xem mẫu xe</Link>
            <div className="hp-hero-store-row"><Link className="button button-ghost" href="/stores">Đến ngay cửa hàng gần nhất <span aria-hidden="true">→</span></Link></div>
          </div>
        </div>
        <div className="hp-banner-showcase">
          {vehicle ? <>
            <div className="hp-banner-art" aria-live="off">
              {list.map((v, i) => (
                <div className={`hp-banner-slide${i === index ? " is-active" : ""}`} key={v.id} aria-hidden={i !== index}>
                  <img src={getVehicleImages(v.id)[0]} alt={v.name} loading={i === 0 ? "eager" : "lazy"} />
                </div>
              ))}
            </div>
            <div className="hp-banner-model" aria-live={focused ? "polite" : "off"} aria-atomic="true">
              <span className="hp-banner-eyebrow">VINFAST ELECTRIC</span>
              <Link href={`/vehicles/${vehicle.id}`}>{vehicle.name} <span aria-hidden="true">↗</span></Link>
              <dl className="hp-banner-specs">
                <div><dt>Giá niêm yết</dt><dd>{vehicle.price ? formatVnd(vehicle.price) : "Liên hệ"}</dd></div>
                {vehicle.rangeKm ? <div><dt>Tầm hoạt động</dt><dd>{vehicle.rangeKm} km</dd></div> : null}
                {vehicle.batteryKwh ? <div><dt>Dung lượng pin</dt><dd>{vehicle.batteryKwh} kWh</dd></div> : null}
              </dl>
            </div>
          </> : <div className="hp-banner-empty" role="status">
            <p>{isLoading ? "Đang tải thông tin mẫu xe…" : "Chưa tải được hình xe. Bạn có thể thử lại hoặc xem danh mục xe."}</p>
            {!isLoading && <button type="button" className="button button-secondary" onClick={onRetry}>Thử lại</button>}
          </div>}
        </div>
      </div>
    </section>
  );
}

// ─── Main Home View ───────────────────────────────────────────────────────────
export function UserHomeView() {
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isError, setIsError] = useState(false);

  const loadCatalog = useCallback(() => {
    setIsLoading(true);
    setIsError(false);
    catalogApi.vehicles()
      .then(items => {
        if (items && items.length > 0) {
          setVehicles(items);
          setIsError(false);
        } else {
          setVehicles([]);
          setIsError(true);
        }
      })
      .catch(() => {
        setVehicles([]);
        setIsError(true);
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, []);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  return (
    <>
      {/* ── Hero ── */}
      <HeroCarousel vehicles={vehicles} isLoading={isLoading} onRetry={loadCatalog} />

      {/* ── Ba Bước Chính ── */}
      <section className="hp-steps">
        <div className="container">
          <h2 className="hp-section-title">Ba Bước Chính</h2>
          <div className="hp-steps-grid">
            <article className="hp-step-card">
              <span className="hp-step-num">01</span>
              <h3>Trò chuyện về nhu cầu</h3>
              <p>Nêu mục đích, ngân sách, quãng đường mỗi ngày và điều kiện sạc trong câu hỏi.</p>
            </article>
            <article className="hp-step-card">
              <span className="hp-step-num">02</span>
              <h3>Xem danh mục xe có nguồn</h3>
              <p>Kiểm tra thông số, nguồn và ngày xác minh.</p>
            </article>
            <article className="hp-step-card">
              <span className="hp-step-num">03</span>
              <h3>Ước tính chi phí</h3>
              <p>Điều chỉnh giả định điện, xăng và quãng đường.</p>
            </article>
          </div>
        </div>
      </section>

      {/* ── Featured Vehicles Carousel ── */}
      <section className="hp-featured" aria-labelledby="featured-vehicles-heading">
        <div className="container">
          <h2 id="featured-vehicles-heading" className="hp-section-title">Một số mẫu xe nổi bật</h2>
          <FeaturedCoverflow
            vehicles={vehicles}
            isLoading={isLoading}
            isError={isError}
            onRetry={loadCatalog}
          />
        </div>
      </section>

      {/* ── Bảo hành ── */}
      <WarrantySection />

      {/* ── Hỗ trợ ── */}
      <SupportSection />

      {/* ── Câu hỏi thường gặp ── */}
      <FrequentlyAskedQuestions />
    </>
  );
}
