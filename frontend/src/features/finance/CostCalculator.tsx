"use client";

import { useEffect, useRef, useState } from "react";
import { formatNumber, formatVnd, formatVndInput, parseVndInput } from "@/lib/format";
import { calculatorApi, type CostProfile, type OperatingCostEstimate } from "@/services/proposed-api";
import { INPUT_LIMITS, boundedInputError } from "@/lib/input-bounds";

function formatProfileName(value: string) {
  if (value === "one_battery") return "1 pin";
  if (value === "two_batteries") return "2 pin";
  return value
    .split(/[-_]/)
    .filter(Boolean)
    .map((part) => part[0].toLocaleUpperCase() + part.slice(1))
    .join(" ");
}

const assumptionLabels: Record<string, string> = {
  electricity_price_vnd_per_kwh: "Giá điện/sạc (đồng/kWh)",
  gasoline_price_vnd_per_liter: "Giá xăng (đồng/lít)",
  gas_consumption_l_per_100km: "Tiêu hao xăng (lít/100 km)",
  gasoline_cost_vnd_per_km: "Tiền xăng cho mỗi km (đồng/km)",
  ev_energy_profile: "Điện tiêu thụ ước tính khi sạc (kWh/100 km)",
};

function assumptionSource(source?: string) {
  if (source === "user_input") return "Do chị cung cấp";
  if (source?.startsWith("project_reference_assumption")) return "Giả định tham khảo để tính thử";
  if (source?.startsWith("https://") || source?.startsWith("http://")) return source;
  return "Nguồn tham khảo của hệ thống";
}

export function CostCalculator() {
  const [profiles, setProfiles] = useState<CostProfile[]>([]);
  const [vehicle, setVehicle] = useState("");
  const [charging, setCharging] = useState<"home" | "public" | "">("");
  const [dailyKm, setDailyKm] = useState<number | "">("");
  const [days, setDays] = useState<number | "">(30);
  const [electricityPrice, setElectricityPrice] = useState<number | "">("");
  const [estimate, setEstimate] = useState<OperatingCostEstimate | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const calculationVersion = useRef(0);
  useEffect(() => () => { calculationVersion.current += 1; }, []);

  function invalidateEstimate() {
    calculationVersion.current += 1;
    setEstimate(null);
    setError("");
    setLoading(false);
  }
  const selectedProfile = profiles.find((profile) => `${profile.vehicle_id}|${profile.configuration_id}` === vehicle);
  const selectedProfileLabel = selectedProfile ? `${formatProfileName(selectedProfile.vehicle_id)} - ${formatProfileName(selectedProfile.configuration_id)}` : "Chọn mẫu xe và số lượng pin";
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const profileMenuRef = useRef<HTMLDivElement>(null);
  const profileTriggerRef = useRef<HTMLButtonElement>(null);
  const profileOptionRefs = useRef<Array<HTMLButtonElement | null>>([]);

  useEffect(() => {
    if (!profileMenuOpen) return;
    const closeOnOutsideClick = (event: PointerEvent) => {
      if (!profileMenuRef.current?.contains(event.target as Node)) setProfileMenuOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setProfileMenuOpen(false);
        profileTriggerRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsideClick);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [profileMenuOpen]);

  useEffect(() => {
    if (profileMenuOpen) {
      const selectedIndex = profiles.findIndex((profile) => `${profile.vehicle_id}|${profile.configuration_id}` === vehicle);
      profileOptionRefs.current[selectedIndex + 1]?.focus();
    }
  }, [profileMenuOpen, profiles, vehicle]);

  useEffect(() => {
    calculatorApi.costProfiles().then(({ profiles: available }) => {
      setProfiles(available);
    }).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : "Chưa tải được thông tin xe. Chị thử lại sau nhé."));
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const km = Number(params.get("dailyKm"));
    if (Number.isFinite(km) && km > 0) setDailyKm(km);
    if (params.get("charging") === "limited") setCharging("public");
  }, []);

  async function calculate() {
    invalidateEstimate();
    const requestVersion = calculationVersion.current;
    if (!vehicle) {
      setError("Vui lòng chọn mẫu xe và số lượng pin.");
      return;
    }
    if (!charging) {
      setError("Vui lòng chọn điều kiện sạc (Tại nhà hoặc Sạc công cộng).");
      return;
    }
    const distance = typeof dailyKm === "number" ? dailyKm : 0;
    const distanceError = boundedInputError("Quãng đường mỗi ngày (km)", dailyKm, INPUT_LIMITS.daily_km_max);
    if (distanceError) {
      setError(distanceError);
      return;
    }
    const daysCount = typeof days === "number" ? days : 30;
    if (!Number.isInteger(daysCount) || daysCount < 1 || daysCount > 31) {
      setError("Số ngày sử dụng mỗi tháng phải từ 1 đến 31 ngày.");
      return;
    }
    const electricityError = electricityPrice === "" ? undefined : boundedInputError("Giá điện (VND/kWh)", electricityPrice, INPUT_LIMITS.electricity_price_max);
    if (electricityError) {
      setError(electricityError);
      return;
    }

    const [vehicleId, configurationId] = vehicle.split("|");
    setLoading(true); setError("");
    try {
      const result = await calculatorApi.costEstimate({
        vehicle_id: vehicleId,
        configuration_id: configurationId,
        daily_distance_km: distance,
        days_per_month: daysCount,
        charging_mode: charging,
        ...(typeof electricityPrice === "number" ? { electricity_price_vnd_per_kwh: electricityPrice } : {})
      });
      if (requestVersion === calculationVersion.current) setEstimate(result);
    } catch (cause) {
      if (requestVersion === calculationVersion.current) {
        setEstimate(null);
        setError(cause instanceof Error ? cause.message : "Chưa tính được chi phí. Chị thử lại sau nhé.");
      }
    } finally {
      if (requestVersion === calculationVersion.current) setLoading(false);
    }
  }

  return <div className="cost-page">
    <header className="cost-page-head"><h1>Công cụ tính chi phí sử dụng</h1></header>
    <div className="calculator-layout cost-calculator">
      <section id="assumptions" className="cost-form stack">
        <h2>Hành trình và giả định</h2>
        <p className="microcopy">Ước tính chi phí năng lượng theo quãng đường và điều kiện sạc; chưa bao gồm chi phí thuê/đổi pin và các khoản sở hữu khác.</p>
        <div className="form-grid">
          <div className="field"><label id="vehicle-profile-label">Mẫu xe và số lượng pin <span style={{ color: "#e53935" }}>*</span></label><div className="model-filter profile-filter" ref={profileMenuRef}>
            <button ref={profileTriggerRef} className="input model-filter-trigger" id="vehicle-profile" type="button" aria-labelledby="vehicle-profile-label" aria-haspopup="listbox" aria-expanded={profileMenuOpen} aria-controls="vehicle-profile-options" onClick={() => setProfileMenuOpen((open) => !open)} onKeyDown={(event) => {
              if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                setProfileMenuOpen(true);
              }
            }}>
              <span title={selectedProfileLabel}>{selectedProfileLabel}</span>
              <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16"><path d="m3 6 5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </button>
            {profileMenuOpen && <div className="model-filter-menu" id="vehicle-profile-options" role="listbox" aria-labelledby="vehicle-profile-label">
              {[{ vehicle_id: "", configuration_id: "" }, ...profiles].map((profile, index) => {
                const value = profile.vehicle_id ? `${profile.vehicle_id}|${profile.configuration_id}` : "";
                const selected = vehicle === value;
                return <button key={value || "choose-profile"} ref={(element) => { profileOptionRefs.current[index] = element; }} className={`model-filter-option${selected ? " is-selected" : ""}`} type="button" role="option" aria-selected={selected} tabIndex={selected ? 0 : -1} onClick={() => {
                  setVehicle(value);
                  invalidateEstimate();
                  setProfileMenuOpen(false);
                  profileTriggerRef.current?.focus();
                }} onKeyDown={(event) => {
                  const lastIndex = profiles.length;
                  const nextIndex = event.key === "ArrowDown" ? Math.min(index + 1, lastIndex) : event.key === "ArrowUp" ? Math.max(index - 1, 0) : event.key === "Home" ? 0 : event.key === "End" ? lastIndex : -1;
                  if (nextIndex >= 0) {
                    event.preventDefault();
                    profileOptionRefs.current[nextIndex]?.focus();
                  } else if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    profileOptionRefs.current[index]?.click();
                  }
                }}>{profile.vehicle_id ? `${formatProfileName(profile.vehicle_id)} - ${formatProfileName(profile.configuration_id)}` : "Chọn mẫu xe và số lượng pin"}</button>;
              })}
            </div>}
          </div></div>
          <div className="field"><label htmlFor="charging">Điều kiện sạc <span style={{ color: "#e53935" }}>*</span></label><select className="input" id="charging" value={charging} onChange={e => { setCharging(e.target.value as "home" | "public" | ""); invalidateEstimate(); }}><option value="">Chọn điều kiện sạc</option><option value="home">Tại nhà</option><option value="public">Sạc công cộng</option></select></div>
          <div className="field"><label htmlFor="daily-km">Km mỗi ngày <span style={{ color: "#e53935" }}>*</span></label><input className="input" id="daily-km" type="number" min="0" max={INPUT_LIMITS.daily_km_max} step="any" placeholder="0" value={dailyKm} onFocus={e => e.target.select()} onChange={e => { setDailyKm(e.target.value === "" ? "" : Number(e.target.value)); invalidateEstimate(); }} /><small className="microcopy">Lớn hơn 0, tối đa {formatNumber(INPUT_LIMITS.daily_km_max)} km/ngày.</small>{Number(dailyKm) > INPUT_LIMITS.daily_km_warn && Number(dailyKm) <= INPUT_LIMITS.daily_km_max && <p className="notice" role="status">Quãng đường khá cao. Chị kiểm tra có nhầm km/ngày với km/tháng không nhé.</p>}</div>
          <div className="field"><label htmlFor="days">Ngày sử dụng mỗi tháng</label><input className="input" id="days" type="number" min="1" max="31" placeholder="30" value={days} onFocus={e => e.target.select()} onChange={e => { setDays(e.target.value === "" ? "" : Number(e.target.value)); invalidateEstimate(); }} /></div>
          <div className="field"><label htmlFor="electricity">Giá điện riêng (VND/kWh)</label><input className="input" id="electricity" type="text" inputMode="numeric" placeholder="0" value={formatVndInput(electricityPrice)} onFocus={e => e.target.select()} onChange={e => { setElectricityPrice(parseVndInput(e.target.value)); invalidateEstimate(); }} /><small className="microcopy">Để trống để dùng giá mặc định; nếu nhập, tối đa {formatNumber(INPUT_LIMITS.electricity_price_max)} VND/kWh.</small>{Number(electricityPrice) > INPUT_LIMITS.electricity_price_warn && Number(electricityPrice) <= INPUT_LIMITS.electricity_price_max && <p className="notice" role="status">Giá điện khá cao. Chị kiểm tra lại đơn vị VND/kWh nhé.</p>}</div>
        </div>
        <button className="button button-primary" type="button" disabled={loading} onClick={calculate}>{loading ? "Đang tính…" : "Ước tính chi phí"}</button>
        {error && <p className="field-error" role="alert">{error}</p>}
      </section>
      <section id="results" className="cost-results stack" aria-live="polite"><h2>Kết quả so sánh</h2>
        {estimate ? <>
          <div className="result-hero"><small>{formatNumber(estimate.monthly_distance_km)} km/tháng · {estimate.charging_mode === "home" ? "sạc tại nhà" : "sạc công cộng"}</small><strong>{formatVnd(Math.abs(estimate.estimated_saving_per_month_vnd))} / tháng</strong></div>
          <div className="result-grid"><div className="result-card"><span>Xe điện / km</span><strong>{formatVnd(estimate.electricity_cost_per_km_vnd)}</strong></div><div className="result-card"><span>Xe xăng / km</span><strong>{formatVnd(estimate.gasoline_cost_per_km_vnd)}</strong></div><div className="result-card"><span>Xe điện / tháng</span><strong>{formatVnd(estimate.electricity_cost_per_month_vnd)}</strong></div><div className="result-card"><span>Xe xăng / tháng</span><strong>{formatVnd(estimate.gasoline_cost_per_month_vnd)}</strong></div></div>
          <p className="microcopy">{estimate.estimated_saving_per_month_vnd >= 0 ? "Xe điện thấp hơn xe xăng" : "Xe điện cao hơn xe xăng"} theo các giả định đã chọn.</p>
          <ul className="microcopy">{estimate.warnings.map((warning, i) => <li key={i}>{warning}</li>)}</ul>
          <details><summary>Thông tin dùng để tính</summary><ul className="microcopy">{estimate.assumptions.map((item, i) => <li key={i}>{assumptionLabels[item.name] ?? "Thông tin tham khảo"}: {item.value ?? item.wall_basis_kwh_per_100km ?? "chưa có thông tin"} · {assumptionSource(item.source)} · {item.verified_at ? `xác minh ${item.verified_at}` : "chưa có ngày xác minh"}</li>)}</ul></details>
        </> : <p style={{ textAlign: "center" }}>Nhập thông tin hành trình và điều kiện sạc để xem kết quả ước tính.</p>}
      </section>
    </div>
  </div>;
}
