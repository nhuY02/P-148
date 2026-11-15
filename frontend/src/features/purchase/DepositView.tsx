"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { authApi, leadApi, type LeadRecord } from "@/services/auth-api";
import { catalogApi, type SalesStore } from "@/services/proposed-api";
import type { Vehicle } from "@/lib/types";
import { formatVnd, formatVndInput, parseVndInput } from "@/lib/format";
import { invalidateAccountData } from "@/features/history/account-data-cache";
import { ReturnToLink } from "@/shared/ui/ReturnToLink";
import { captureLoginDraft, saveLoginDraft, takeLoginDraft } from "@/services/login-draft";
import { depositInputError } from "@/lib/input-bounds";

function formatVariant(variant: string) {
  return variant
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((part) => part[0].toLocaleUpperCase() + part.slice(1))
    .join(" ");
}

export function DepositView() {
  const [requestKind, setRequestKind] = useState<"purchase_advice" | "deposit">("purchase_advice");
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [stores, setStores] = useState<SalesStore[]>([]);
  const [vehicleId, setVehicleId] = useState("");
  const [branchId, setBranchId] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [depositAmount, setDepositAmount] = useState<number | "">("");
  const [consented, setConsented] = useState(false);
  const [created, setCreated] = useState<LeadRecord | null>(null);
  const [newRequestReady, setNewRequestReady] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [vehicleMenuOpen, setVehicleMenuOpen] = useState(false);
  const vehicleMenuRef = useRef<HTMLDivElement>(null);
  const vehicleTriggerRef = useRef<HTMLButtonElement>(null);
  const vehicleOptionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  useEffect(() => captureLoginDraft("deposit", { requestKind, vehicleId, branchId, name, phone, depositAmount },
    () => setError("Không lưu được bản nháp. Hãy cho phép bộ nhớ phiên hoặc mở đăng nhập ở tab khác để giữ form hiện tại.")),
  [requestKind, vehicleId, branchId, name, phone, depositAmount]);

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
    if (vehicleMenuOpen) {
      const selectedIndex = vehicles.findIndex((item) => item.id === vehicleId);
      vehicleOptionRefs.current[selectedIndex + 1]?.focus();
    }
  }, [vehicleId, vehicleMenuOpen, vehicles]);

  useEffect(() => { if (new URLSearchParams(window.location.search).get("kind") === "deposit") setRequestKind("deposit"); }, []);
  useEffect(() => {
    const draft = takeLoginDraft("deposit", authApi.token());
    if (!draft) return;
    if (draft.requestKind === "deposit" || draft.requestKind === "purchase_advice") setRequestKind(draft.requestKind);
    if (typeof draft.vehicleId === "string") setVehicleId(draft.vehicleId);
    if (typeof draft.branchId === "string") setBranchId(draft.branchId);
    if (typeof draft.name === "string") setName(draft.name);
    if (typeof draft.phone === "string") setPhone(draft.phone);
    if (typeof draft.depositAmount === "number" && draft.depositAmount >= 0) setDepositAmount(draft.depositAmount);
  }, []);
  useEffect(() => { void Promise.all([catalogApi.vehicles(), catalogApi.stores()]).then(([catalog, locations]) => {
    setVehicles(catalog); setStores(locations.items);
  }).catch(cause => setError(cause instanceof Error ? cause.message : "Không tải được thông tin mẫu xe và điểm bán.")).finally(() => setLoading(false)); }, []);
  const vehicle = vehicles.find(item => item.id === vehicleId);
  function startAnotherRequest() {
    setCreated(null);
    setNewRequestReady(true);
    setError("");
    setVehicleId("");
    setBranchId("");
    window.scrollTo({ top: 0, left: 0, behavior: "smooth" });
  }
  async function submit(event: FormEvent) {
    event.preventDefault(); setError(""); setNewRequestReady(false); setSaving(true);
    try {
      if (!vehicleId && !branchId && requestKind === "purchase_advice") throw new Error("Vui lòng chọn mẫu xe và điểm bán trước khi gửi yêu cầu.");
      if (!vehicleId) throw new Error("Vui lòng chọn một mẫu xe trước khi gửi yêu cầu.");
      if (requestKind === "purchase_advice" && !branchId) throw new Error("Vui lòng chọn điểm bán muốn liên hệ trước khi gửi yêu cầu.");
      if (!authApi.token()) throw new Error("Đăng nhập trước khi gửi yêu cầu.");
      if (requestKind === "deposit") {
        const depositError = depositInputError(depositAmount, vehicle?.price);
        if (depositError) throw new Error(depositError);
      }
      if (requestKind === "deposit" && !consented) throw new Error("Vui lòng xác nhận đồng ý chuyển thông tin cho nhân viên.");
      const summary = requestKind === "deposit"
        ? `Khách gửi đề xuất đặt cọc ${depositAmount} VND; đây chỉ là yêu cầu để nhân viên xác nhận, chưa thu tiền. Khách đồng ý chuyển thông tin liên hệ cho nhân viên.`
        : "Khách yêu cầu nhân viên liên hệ tư vấn mua xe.";
      const lead = await leadApi.create({ kind: requestKind, vehicle_id: vehicleId, preferred_branch_id: branchId || undefined, customer_name: name, customer_phone: phone, amount_vnd: requestKind === "deposit" ? Number(depositAmount) : 0, conversation_summary: summary });
      invalidateAccountData();
      setCreated(lead);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Không gửi được yêu cầu."); }
    finally { setSaving(false); }
  }
  return <div className="container purchase-request-page"><div className="purchase-request-layout"><section className="purchase-request-form stack" aria-labelledby="order-form-title">
    <h1 id="order-form-title">{requestKind === "deposit" ? "Đăng ký đề xuất đặt cọc" : "Yêu cầu nhân viên liên hệ"}</h1>
    <p className="notice">{requestKind === "deposit" ? "Đây là đề xuất để nhân viên xem xét và xác nhận. Chưa có thanh toán hay thu tiền đặt cọc." : "Gửi thông tin để nhân viên liên hệ tư vấn mẫu xe và điểm bán. Bạn chưa cần thanh toán ở bước này."}</p>
    <div className="field"><label htmlFor="request-kind">Nhu cầu</label><select id="request-kind" className="input" value={requestKind} onChange={e => { setRequestKind(e.target.value as "purchase_advice" | "deposit"); setCreated(null); }}><option value="purchase_advice">Tư vấn mua xe</option><option value="deposit">Đề xuất đặt cọc</option></select></div>
    {loading ? <p role="status">Đang tải thông tin mẫu xe và điểm bán…</p> : <form className="stack" onSubmit={submit}>
      <div className="field"><label id="purchase-vehicle-label">Mẫu xe <span aria-hidden="true" style={{ color: "var(--danger)" }}>*</span><span className="sr-only"> (bắt buộc)</span></label><div className="model-filter profile-filter purchase-vehicle-filter" ref={vehicleMenuRef}>
        <button ref={vehicleTriggerRef} className="input model-filter-trigger" id="purchase-vehicle" type="button" aria-labelledby="purchase-vehicle-label" aria-haspopup="listbox" aria-expanded={vehicleMenuOpen} aria-controls="purchase-vehicle-options" aria-required="true" aria-invalid={!vehicle && Boolean(error)} disabled={vehicles.length === 0} onClick={() => setVehicleMenuOpen((open) => !open)} onKeyDown={(event) => {
          if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            setVehicleMenuOpen(true);
          }
        }}>
          <span>{vehicle ? `${vehicle.name} - ${formatVariant(vehicle.variant)}` : "Chọn mẫu xe"}</span>
          <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16"><path d="m3 6 5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </button>
        {vehicleMenuOpen && <div className="model-filter-menu" id="purchase-vehicle-options" role="listbox" aria-labelledby="purchase-vehicle-label">
          {[null, ...vehicles].map((item, index) => {
            const value = item?.id ?? "";
            const selected = vehicleId === value;
            return <button key={value || "choose-vehicle"} ref={(element) => { vehicleOptionRefs.current[index] = element; }} className={`model-filter-option${selected ? " is-selected" : ""}`} type="button" role="option" aria-selected={selected} tabIndex={selected ? 0 : -1} onClick={() => {
              setVehicleId(value);
              setCreated(null);
              if (value && branchId) setNewRequestReady(false);
              setError(currentError => currentError
                ? (value ? (branchId ? "" : "Vui lòng chọn điểm bán muốn liên hệ trước khi gửi yêu cầu.") : (branchId ? "Vui lòng chọn một mẫu xe trước khi gửi yêu cầu." : "Vui lòng chọn mẫu xe và điểm bán trước khi gửi yêu cầu."))
                : "");
              setVehicleMenuOpen(false);
              vehicleTriggerRef.current?.focus();
            }} onKeyDown={(event) => {
              const lastIndex = vehicles.length;
              const nextIndex = event.key === "ArrowDown" ? Math.min(index + 1, lastIndex) : event.key === "ArrowUp" ? Math.max(index - 1, 0) : event.key === "Home" ? 0 : event.key === "End" ? lastIndex : -1;
              if (nextIndex >= 0) {
                event.preventDefault();
                vehicleOptionRefs.current[nextIndex]?.focus();
              } else if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                vehicleOptionRefs.current[index]?.click();
              }
            }}>{item ? `${item.name} - ${formatVariant(item.variant)}` : "Chọn mẫu xe"}</button>;
          })}
        </div>}
      </div></div>
      {vehicle && <dl className="purchase-summary"><div><dt>Giá xe tham khảo</dt><dd>{vehicle.price === null ? "Liên hệ xác nhận" : formatVnd(vehicle.price)}</dd></div><div><dt>Tầm hoạt động tiêu chuẩn</dt><dd>{vehicle.rangeKm === null ? "Chưa có" : `${vehicle.rangeKm} km`}</dd></div><div><dt>Nguồn xác minh</dt><dd>{vehicle.officialUrl ? <a className="purchase-source-link" href={vehicle.officialUrl} target="_blank" rel="noopener noreferrer">Xem trang thông tin xe ↗</a> : "Chưa có liên kết nguồn"}<small>Ngày xác minh: {vehicle.sourceUpdatedAt}</small></dd></div></dl>}
      <div className="field"><label htmlFor="purchase-store">Điểm bán muốn liên hệ {requestKind === "purchase_advice" && <><span aria-hidden="true" style={{ color: "var(--danger)" }}>*</span><span className="sr-only"> (bắt buộc)</span></>}</label><select id="purchase-store" className="input" value={branchId} aria-required={requestKind === "purchase_advice"} aria-invalid={requestKind === "purchase_advice" && !branchId && Boolean(error)} onChange={e => {
        const value = e.target.value;
        setBranchId(value);
        if (value && vehicleId) setNewRequestReady(false);
        setError(currentError => currentError
          ? (value ? (vehicleId ? "" : "Vui lòng chọn một mẫu xe trước khi gửi yêu cầu.") : (vehicleId ? "Vui lòng chọn điểm bán muốn liên hệ trước khi gửi yêu cầu." : "Vui lòng chọn mẫu xe và điểm bán trước khi gửi yêu cầu."))
          : "");
      }}><option value="">Chọn điểm bán{requestKind === "deposit" ? " (không bắt buộc)" : ""}</option>{stores.map(store => <option key={store.location_id} value={store.location_id}>{store.name} · {store.province_city}</option>)}</select></div>
      {requestKind === "deposit" && <div className="field"><label htmlFor="deposit-amount">Số tiền đặt cọc đề xuất (VND)</label><input id="deposit-amount" className="input" type="text" inputMode="numeric" placeholder="0" required value={formatVndInput(depositAmount)} onFocus={e => e.target.select()} onChange={e => setDepositAmount(parseVndInput(e.target.value))} /></div>}
      <div className="field"><label htmlFor="customer-name">Họ tên</label><input id="customer-name" className="input" autoComplete="name" required value={name} onChange={e => setName(e.target.value)} /></div>
      <div className="field"><label htmlFor="customer-phone">Số điện thoại</label><input id="customer-phone" className="input" type="tel" autoComplete="tel" required value={phone} onChange={e => setPhone(e.target.value)} /></div>
      {requestKind === "deposit" && <label className="microcopy"><input type="checkbox" checked={consented} onChange={e => setConsented(e.target.checked)} /> Tôi đồng ý gửi họ tên, số điện thoại và đề xuất đặt cọc cho nhân viên để xác nhận.</label>}
      {error && <p className="field-error" role="alert">{error}</p>}
      {newRequestReady && <p className="notice" role="status">Đã đặt lại mẫu xe và điểm bán. Họ tên và số điện thoại vẫn được giữ lại; hãy chọn mẫu xe và điểm bán để tiếp tục.</p>}
      {created && <p className="notice" role="status">Đã lưu yêu cầu {created.lead_id}. Nhân viên sẽ xem trong hàng đợi. <Link href="/history">Xem yêu cầu của tôi</Link></p>}
      {authApi.token() ? created
        ? <button className="button button-primary" type="button" onClick={startAnotherRequest}>Tạo yêu cầu mới</button>
        : <button className="button button-primary" type="submit" disabled={saving}>{saving ? "Đang gửi…" : requestKind === "deposit" ? "Chuyển đề xuất cho nhân viên" : "Gửi yêu cầu tư vấn"}</button>
        : <ReturnToLink className="button button-primary" onClick={event => {
          if (!saveLoginDraft("deposit", { requestKind, vehicleId, branchId, name, phone, depositAmount })) {
            event.preventDefault();
            setError("Không lưu được bản nháp. Hãy cho phép bộ nhớ phiên hoặc mở đăng nhập ở tab khác để giữ form hiện tại.");
          }
        }}>Đăng nhập để gửi yêu cầu</ReturnToLink>}
    </form>}
  </section></div></div>;
}
