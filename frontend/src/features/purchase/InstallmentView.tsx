"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { formatVnd, formatVndInput, parseVndInput } from "@/lib/format";
import { calculatorApi, catalogApi, type InstallmentEstimate } from "@/services/proposed-api";
import { authApi, leadApi, type LeadRecord } from "@/services/auth-api";
import { invalidateAccountData } from "@/features/history/account-data-cache";
import type { Vehicle } from "@/lib/types";
import { ReturnToLink } from "@/shared/ui/ReturnToLink";
import { captureLoginDraft, saveLoginDraft, takeLoginDraft } from "@/services/login-draft";
import { INPUT_LIMITS, boundedInputError, depositInputError, INCOME_WARNING } from "@/lib/input-bounds";

function formatVariant(variant: string) {
  return variant
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map(part => part[0].toLocaleUpperCase() + part.slice(1))
    .join(" ");
}

type InstallmentPrefill = {
  initialPrice?: number; initialVehicleId?: string; initialDown?: number; initialMonths?: number;
  initialRate?: number; initialKind?: "installment" | "deposit"; initialDeposit?: number; initialRequestKey?: string;
};

export function InstallmentView({ initialPrice = 0, initialVehicleId = "", initialDown, initialMonths,
  initialRate, initialKind = "installment", initialDeposit, initialRequestKey }: InstallmentPrefill) {
  const [price, setPrice] = useState<number | "">(initialPrice || "");
  const [down, setDown] = useState<number | "">(initialDown ?? (!initialRequestKey && initialPrice ? Math.round(initialPrice * 0.3) : ""));
  const [months, setMonths] = useState<number | "">(initialMonths ?? (initialRequestKey ? "" : 24));
  const [rate, setRate] = useState<number | "">(initialRate ?? "");
  const [estimate, setEstimate] = useState<InstallmentEstimate | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [occupation, setOccupation] = useState("");
  const [monthlyIncome, setMonthlyIncome] = useState<number | "">("");
  const [consented, setConsented] = useState(false);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState(initialVehicleId);
  const [vehicleMenuOpen, setVehicleMenuOpen] = useState(false);
  const [requestKind, setRequestKind] = useState<"installment" | "deposit">(initialKind);
  const [depositAmount, setDepositAmount] = useState<number | "">(initialDeposit ?? (!initialRequestKey && initialPrice ? Math.round(initialPrice * 0.1) : ""));
  const [lead, setLead] = useState<LeadRecord | null>(null);
  const [leadError, setLeadError] = useState("");
  const calculationVersion = useRef(0);
  const requestKey = useRef(initialRequestKey ?? "");
  const submitting = useRef(false);
  const [submittingRequest, setSubmittingRequest] = useState(false);
  const [signedIn, setSignedIn] = useState(false);
  const restoredLoginDraft = useRef<ReturnType<typeof takeLoginDraft>>(undefined);
  useEffect(() => captureLoginDraft("installment", { price, down, months, rate, name, phone, occupation,
    monthlyIncome, selectedVehicleId, requestKind, depositAmount, requestKey: requestKey.current, estimated: Boolean(estimate) },
    () => setLeadError("Không lưu được bản nháp. Hãy cho phép bộ nhớ phiên hoặc mở đăng nhập ở tab khác để giữ form hiện tại.")),
  [price, down, months, rate, name, phone, occupation, monthlyIncome, selectedVehicleId, requestKind, depositAmount, estimate]);
  useEffect(() => {
    const draft = restoredLoginDraft.current ?? takeLoginDraft("installment", authApi.token());
    if (!draft) return;
    restoredLoginDraft.current = draft;
    const number = (key: string): number | "" => typeof draft[key] === "number" && draft[key] >= 0 ? draft[key] : "";
    const text = (key: string): string => typeof draft[key] === "string" ? draft[key] : "";
    setPrice(number("price")); setDown(number("down")); setMonths(number("months")); setRate(number("rate"));
    setName(text("name")); setPhone(text("phone")); setOccupation(text("occupation"));
    setMonthlyIncome(number("monthlyIncome")); setSelectedVehicleId(text("selectedVehicleId"));
    setRequestKind(draft.requestKind === "deposit" ? "deposit" : "installment");
    setDepositAmount(number("depositAmount")); requestKey.current = text("requestKey");
    // Recalculate read-only estimates; never replay a submitted lead or consent.
    const p = number("price"), d = number("down"), m = number("months"), r = number("rate");
    if (!draft.estimated || p === "" || d === "" || m === "" || r === "" || p <= 0 || d >= p || !Number.isInteger(m) || m < 6 || m > 60 || r > 40) return;
    let cancelled = false;
    const version = ++calculationVersion.current;
    setLoading(true);
    void calculatorApi.installmentEstimate({ vehicle_price_vnd: p, down_payment_vnd: d, months: m, annual_interest_rate_percent: r })
      .then(result => { if (!cancelled && version === calculationVersion.current) setEstimate(result); })
      .catch(() => { if (!cancelled && version === calculationVersion.current) setError("Bản nháp đã khôi phục. Vui lòng bấm tính lại khoản trả góp."); })
      .finally(() => { if (!cancelled && version === calculationVersion.current) setLoading(false); });
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    const refreshAuth = () => setSignedIn(Boolean(authApi.token()));
    refreshAuth();
    window.addEventListener("focus", refreshAuth);
    window.addEventListener("storage", refreshAuth);
    return () => { window.removeEventListener("focus", refreshAuth); window.removeEventListener("storage", refreshAuth); };
  }, []);
  const vehicleMenuRef = useRef<HTMLDivElement>(null);
  const vehicleTriggerRef = useRef<HTMLButtonElement>(null);
  const vehicleOptionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  useEffect(() => { void catalogApi.vehicles().then(setVehicles).catch(() => setVehicles([])); }, []);
  useEffect(() => {
    if (!vehicleMenuOpen) return;
    const closeOnOutsideClick = (event: PointerEvent) => {
      if (!vehicleMenuRef.current?.contains(event.target as Node)) setVehicleMenuOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setVehicleMenuOpen(false);
        vehicleTriggerRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [vehicleMenuOpen]);
  useEffect(() => {
    if (!vehicleMenuOpen) return;
    const selectedIndex = vehicles.findIndex(item => item.id === selectedVehicleId);
    vehicleOptionRefs.current[selectedIndex + 1]?.focus();
  }, [selectedVehicleId, vehicleMenuOpen, vehicles]);
  function invalidateEstimate() {
    requestKey.current = "";
    calculationVersion.current += 1;
    setEstimate(null);
    setLead(null);
    setLeadError("");
    setError("");
    setLoading(false);
  }
  function selectVehicle(vehicleId: string) {
    setSelectedVehicleId(vehicleId);
    const selected = vehicles.find(item => item.id === vehicleId);
    if (selected) {
      const selectedPrice = selected.price ?? "";
      setPrice(selectedPrice);
      setDown(typeof selectedPrice === "number" ? Math.round(selectedPrice * 0.3) : "");
      setDepositAmount(typeof selectedPrice === "number" ? Math.round(selectedPrice * 0.1) : "");
    }
    invalidateEstimate();
  }
  async function calculate() {
    const numPrice = typeof price === "number" ? price : 0;
    const numDown = typeof down === "number" ? down : 0;
    const numMonths = typeof months === "number" ? months : 0;
    const priceError = boundedInputError("Giá xe (VND)", price, INPUT_LIMITS.vehicle_price_max);
    if (priceError) {
      setEstimate(null);
      setError(priceError);
      return;
    }
    if (!Number.isFinite(numDown) || numDown < 0 || numDown >= numPrice) {
      setEstimate(null);
      setError("Khoản trả trước phải từ 0 và nhỏ hơn giá xe.");
      return;
    }
    if (!Number.isInteger(numMonths) || numMonths < 6 || numMonths > 60) {
      setEstimate(null);
      setError("Kỳ hạn phải là số nguyên từ 6 đến 60 tháng.");
      return;
    }
    if (rate === "") {
      setEstimate(null);
      setError("Nhập lãi suất giả định để tính; hệ thống không tự mặc định 0%.");
      return;
    }
    const numRate = rate;
    if (!Number.isFinite(numRate) || numRate < 0 || numRate > 40) {
      setEstimate(null);
      setError("Lãi suất giả định phải từ 0 đến 40%/năm.");
      return;
    }
    const requestVersion = ++calculationVersion.current;
    setLoading(true); setError("");
    try {
      const result = await calculatorApi.installmentEstimate({ vehicle_price_vnd: numPrice, down_payment_vnd: numDown, months: numMonths, annual_interest_rate_percent: numRate });
      if (requestVersion === calculationVersion.current) setEstimate(result);
    }
    catch (cause) {
      if (requestVersion === calculationVersion.current) {
        setEstimate(null);
        setError(cause instanceof Error ? cause.message : "Không thể tính khoản trả góp lúc này. Vui lòng thử lại.");
      }
    }
    finally { if (requestVersion === calculationVersion.current) setLoading(false); }
  }
  async function sendRequest() {
    if (submitting.current) return;
    if (!selectedVehicleId) { setLeadError("Chọn mẫu xe trước khi gửi yêu cầu."); return; }
    const catalogPrice = vehicles.find(item => item.id === selectedVehicleId)?.price;
    if (requestKind === "deposit") {
      const depositError = depositInputError(depositAmount, catalogPrice);
      if (depositError) { setLeadError(depositError); return; }
    } else {
      const incomeError = boundedInputError("Thu nhập hàng tháng (VND)", monthlyIncome, INPUT_LIMITS.income_max);
      if (incomeError) { setLeadError(incomeError); return; }
      if (!catalogPrice || !Number.isFinite(catalogPrice) || typeof down !== "number" || !Number.isFinite(down) || down < 0 || down >= catalogPrice) {
        setLeadError("Tiền trả trước phải từ 0 và nhỏ hơn giá xe được ghi trong danh mục; nếu chưa có giá, vui lòng yêu cầu nhân viên tư vấn."); return;
      }
    }
    if (requestKind === "installment" && !estimate) { setLeadError("Hoàn tất ước tính trả góp trước khi gửi yêu cầu."); return; }
    if (!name.trim() || !phone.trim()) { setLeadError("Nhập họ tên và số điện thoại để nhân viên liên hệ."); return; }
    if (requestKind === "installment" && (!occupation.trim() || !monthlyIncome || monthlyIncome <= 0)) { setLeadError("Nhập nghề nghiệp và thu nhập hàng tháng để nhân viên xem xét sơ bộ."); return; }
    if (requestKind === "deposit" && (!depositAmount || depositAmount <= 0)) { setLeadError("Nhập số tiền đặt cọc đề xuất lớn hơn 0."); return; }
    if (!consented) { setLeadError("Vui lòng xác nhận đồng ý chuyển thông tin cho nhân viên liên hệ."); return; }
    const numPrice = typeof price === "number" ? price : 0;
    const numDown = typeof down === "number" ? down : 0;
    const numMonths = typeof months === "number" ? months : 0;
    const numRate = typeof rate === "number" ? rate : 0;
    setLeadError("");
    submitting.current = true;
    setSubmittingRequest(true);
    requestKey.current ||= crypto.randomUUID();
    try {
      const isDeposit = requestKind === "deposit";
      const amount = isDeposit ? Number(depositAmount) : numDown;
      const created = await leadApi.create({ request_key: requestKey.current, kind: requestKind, vehicle_id: selectedVehicleId, customer_name: name, customer_phone: phone, amount_vnd: amount, ...(isDeposit ? {} : { months: numMonths, estimated_monthly_payment_vnd: estimate?.monthly_payment_vnd, monthly_income_vnd: Number(monthlyIncome) }), conversation_summary: `${isDeposit ? `Đề xuất đặt cọc ${amount} VND cho xe ${vehicles.find(item => item.id === selectedVehicleId)?.name ?? "đã chọn"}; chưa thu tiền.` : `Đăng ký trả góp; giá xe dự kiến ${numPrice} VND, trả trước ${numDown} VND, kỳ hạn ${numMonths} tháng, lãi suất giả định ${numRate}%/năm. Nghề nghiệp: ${occupation.trim()}; thu nhập hàng tháng tự khai: ${monthlyIncome} VND.`} Khách đồng ý chuyển thông tin cho nhân viên xem xét; đây không phải phê duyệt tín dụng hay xác nhận giao dịch đặt cọc.` });
      invalidateAccountData();
      setLead(created);
    }
    catch (cause) { setLeadError(cause instanceof Error ? cause.message : "Không gửi được yêu cầu."); }
    finally { submitting.current = false; setSubmittingRequest(false); }
  }
  const selectedVehicle = vehicles.find(item => item.id === selectedVehicleId);
  const loginPrompt = <p className="notice">Đăng nhập để gửi yêu cầu cho nhân viên. <ReturnToLink onClick={event => {
    if (!saveLoginDraft("installment", { price, down, months, rate, name, phone, occupation, monthlyIncome,
      selectedVehicleId, requestKind, depositAmount, requestKey: requestKey.current, estimated: Boolean(estimate) })) {
      event.preventDefault();
      setLeadError("Không lưu được bản nháp. Hãy cho phép bộ nhớ phiên hoặc mở đăng nhập ở tab khác để giữ form hiện tại.");
    }
  }}>Đăng nhập để tiếp tục</ReturnToLink>. Thông tin đã điền sẽ được giữ để bạn kiểm tra trước khi gửi.</p>;
  const requestFields = signedIn ? lead ? <p className="notice" role="status">Đã lưu yêu cầu {lead.lead_id}. Nhân viên cần xác nhận điều kiện thực tế.</p> : <>
    <div className="field"><label htmlFor="installment-name">Họ tên</label><input id="installment-name" className="input" autoComplete="name" required value={name} onChange={e => setName(e.target.value)} /></div>
    <div className="field"><label htmlFor="installment-phone">Số điện thoại</label><input id="installment-phone" className="input" type="tel" autoComplete="tel" required value={phone} onChange={e => setPhone(e.target.value)} /></div>
    {requestKind === "installment" && <><div className="field"><label htmlFor="installment-occupation">Nghề nghiệp / loại công việc</label><input id="installment-occupation" className="input" required value={occupation} onChange={e => setOccupation(e.target.value)} /></div>
    <div className="field"><label htmlFor="installment-income">Thu nhập hàng tháng tự khai (VND)</label><input id="installment-income" className="input" type="text" inputMode="numeric" placeholder="0" required value={formatVndInput(monthlyIncome)} onFocus={e => e.target.select()} onChange={e => setMonthlyIncome(parseVndInput(e.target.value))} />{Number(monthlyIncome) > INPUT_LIMITS.income_warn && <p className="notice" role="status">{INCOME_WARNING}</p>}</div></>}
    {requestKind === "deposit" && <div className="field"><label htmlFor="finance-deposit-amount">Số tiền đặt cọc đề xuất (VND, chưa thu)</label><input id="finance-deposit-amount" className="input" type="text" inputMode="numeric" placeholder="0" required value={formatVndInput(depositAmount)} onFocus={e => e.target.select()} onChange={e => { setDepositAmount(parseVndInput(e.target.value)); invalidateEstimate(); }} /></div>}
    <label className="microcopy"><input type="checkbox" checked={consented} onChange={e => setConsented(e.target.checked)} /> Tôi đồng ý gửi thông tin liên hệ{requestKind === "installment" ? ", nghề nghiệp, thu nhập tự khai và phương án trả góp" : " và đề xuất đặt cọc"} cho nhân viên xử lý.</label>
    <button className="button button-primary" type="button" disabled={submittingRequest} onClick={() => void sendRequest()}>{requestKind === "deposit" ? "Chuyển đề xuất đặt cọc cho nhân viên" : "Chuyển yêu cầu trả góp cho nhân viên"}</button>
  </> : loginPrompt;

  return <div className="container page compact-page"><div className="calculator-layout">
    <section className="panel stack installment-form">{initialRequestKey && <Link className="button button-secondary" href="/advisor">Quay lại cuộc trò chuyện</Link>}<h1>{requestKind === "deposit" ? "Đề xuất đặt cọc" : "Ước tính trả góp"}</h1><p className="notice">{requestKind === "deposit" ? "Đề xuất đặt cọc chỉ cần mẫu xe và số tiền dự kiến. Chưa có thanh toán hoặc thu tiền." : "Giá xe và lãi suất do bạn cung cấp. Kết quả chỉ mang tính tham khảo, không phải đề nghị tín dụng."}</p>
      <div className="field"><label id="finance-vehicle-label">Mẫu xe</label><div className="model-filter profile-filter" ref={vehicleMenuRef}>
        <button ref={vehicleTriggerRef} className="input model-filter-trigger" id="finance-vehicle" type="button" aria-labelledby="finance-vehicle-label" aria-haspopup="listbox" aria-expanded={vehicleMenuOpen} aria-controls="finance-vehicle-options" disabled={!vehicles.length} onClick={() => setVehicleMenuOpen(open => !open)} onKeyDown={event => {
          if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); setVehicleMenuOpen(true); }
        }}>
          <span>{selectedVehicle ? `${selectedVehicle.name} - ${formatVariant(selectedVehicle.variant)}` : "Chọn mẫu xe (không bắt buộc)"}</span>
          <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16"><path d="m3 6 5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </button>
        {vehicleMenuOpen && <div className="model-filter-menu" id="finance-vehicle-options" role="listbox" aria-labelledby="finance-vehicle-label">
          {[null, ...vehicles].map((item, index) => {
            const value = item?.id ?? "";
            const selected = selectedVehicleId === value;
            return <button key={value || "choose-vehicle"} ref={element => { vehicleOptionRefs.current[index] = element; }} className={`model-filter-option${selected ? " is-selected" : ""}`} type="button" role="option" aria-selected={selected} tabIndex={selected ? 0 : -1} onClick={() => {
              selectVehicle(value);
              setVehicleMenuOpen(false);
              vehicleTriggerRef.current?.focus();
            }} onKeyDown={event => {
              const lastIndex = vehicles.length;
              const nextIndex = event.key === "ArrowDown" ? Math.min(index + 1, lastIndex) : event.key === "ArrowUp" ? Math.max(index - 1, 0) : event.key === "Home" ? 0 : event.key === "End" ? lastIndex : -1;
              if (nextIndex >= 0) { event.preventDefault(); vehicleOptionRefs.current[nextIndex]?.focus(); }
              else if (event.key === "Enter" || event.key === " ") { event.preventDefault(); vehicleOptionRefs.current[index]?.click(); }
            }}>{item ? `${item.name} - ${formatVariant(item.variant)}` : "Chọn mẫu xe (không bắt buộc)"}</button>;
          })}
        </div>}
      </div><small className="microcopy">Chọn mẫu xe để tự điền giá tham khảo{requestKind === "installment" ? "; bạn vẫn có thể chỉnh giá bên dưới." : "."}</small></div>
        <div className="field"><label htmlFor="finance-request-kind">Nhu cầu</label><select id="finance-request-kind" className="input" value={requestKind} onChange={e => { setRequestKind(e.target.value as "installment" | "deposit"); invalidateEstimate(); }}><option value="installment">Ước tính / đăng ký trả góp</option><option value="deposit">Đề xuất đặt cọc</option></select></div>
      {requestKind === "installment" ? <>
        <div className="field"><label htmlFor="vehicle-price">Giá xe (VND)</label><input id="vehicle-price" className="input" type="text" inputMode="numeric" placeholder="0" value={formatVndInput(price)} onFocus={e => e.target.select()} onChange={e => { setPrice(parseVndInput(e.target.value)); invalidateEstimate(); }} /></div>
        <div className="field"><label htmlFor="down-payment">Trả trước (VND)</label><input id="down-payment" className="input" type="text" inputMode="numeric" placeholder="0" value={formatVndInput(down)} onFocus={e => e.target.select()} onChange={e => { setDown(parseVndInput(e.target.value)); invalidateEstimate(); }} /></div>
        <div className="field"><label htmlFor="months">Kỳ hạn (tháng; 6–60)</label><input id="months" className="input" type="number" min="6" max="60" step="1" placeholder="24" value={months} onFocus={e => e.target.select()} onChange={e => { setMonths(e.target.value === "" ? "" : Number(e.target.value)); invalidateEstimate(); }} /></div>
        <div className="field"><label htmlFor="annual-rate">Lãi suất giả định (%/năm, bắt buộc; 0–40)</label><input id="annual-rate" className="input" type="number" min="0" max="40" step="0.1" placeholder="Ví dụ: 12" required value={rate} onFocus={e => e.target.select()} onChange={e => { setRate(e.target.value === "" ? "" : Number(e.target.value)); invalidateEstimate(); }} /></div>
        <button className="button button-primary" type="button" disabled={loading} onClick={calculate}>{loading ? "Đang tính…" : "Ước tính trả góp"}</button>
        {error && <p className="field-error" role="alert">{error}</p>}
      </> : <><p className="microcopy">Giá xe tham khảo: {typeof price === "number" && price > 0 ? formatVnd(price) : "Chọn mẫu xe có giá hoặc liên hệ để được xác nhận"}. Không cần nhập lãi suất hay kỳ hạn vay cho đề xuất đặt cọc.</p><p>Nhập số tiền đặt cọc đề xuất và thông tin liên hệ ở khung bên cạnh để nhân viên xác nhận.</p></>}
    </section>
    <section className="panel stack installment-results" aria-live="polite">
      {requestKind === "deposit" ? <>
        <h2>Đề xuất đặt cọc</h2>
        <p className="notice">Đây là yêu cầu để nhân viên xem xét và xác nhận. Website không thu tiền đặt cọc.</p>
        {signedIn && !lead && <><h3>Thông tin để nhân viên liên hệ</h3><p className="microcopy">Chỉ thu thông tin cần thiết cho bước xem xét sơ bộ; không tải CCCD hoặc giấy tờ.</p></>}
        {requestFields}
        {leadError && <p className="field-error" role="alert">{leadError}</p>}
      </> : <>
        <h2>Kết quả ước tính</h2>
        {estimate ? <>
          <dl className="employee-summary"><div><dt>Số tiền còn lại</dt><dd>{formatVnd(estimate.principal_vnd)}</dd></div><div><dt>Góp mỗi tháng</dt><dd>{formatVnd(estimate.monthly_payment_vnd)}</dd></div><div><dt>Tổng trả gồm trả trước</dt><dd>{formatVnd(estimate.total_repayment_vnd)}</dd></div><div><dt>Tổng lãi ước tính</dt><dd>{formatVnd(estimate.total_interest_vnd)}</dd></div></dl>
          <ul className="microcopy">{estimate.assumptions.map((item, i) => <li key={i}>{item}</li>)}</ul>
          {signedIn && !lead && <><h3>Đăng ký trả góp</h3><p className="microcopy">Nhân viên sẽ xem xét sơ bộ và liên hệ xác nhận; kết quả này không phải phê duyệt tín dụng.</p>{requestFields}</>}
          {!signedIn && loginPrompt}
          {leadError && <p className="field-error" role="alert">{leadError}</p>}
        </> : <p style={{ textAlign: "center" }}>Nhập giá xe, khoản trả trước, kỳ hạn và lãi suất để xem kết quả ước tính.</p>}
      </>}
    </section>
  </div></div>;
}
