import { INPUT_LIMITS } from "./input-bounds";

export type FinanceQuery = Record<string, string | string[] | undefined>;

function numeric(query: FinanceQuery, key: string, min: number, max: number, integer = false) {
  const raw = query[key];
  if (typeof raw !== "string" || !raw.trim()) return undefined;
  const value = Number(raw);
  return Number.isFinite(value) && value >= min && value <= max && (!integer || Number.isInteger(value)) ? value : undefined;
}

export function financePrefill(query: FinanceQuery) {
  const price = numeric(query, "price", 1, INPUT_LIMITS.vehicle_price_max);
  const down = numeric(query, "down", 0, INPUT_LIMITS.vehicle_price_max);
  return {
    initialVehicleId: typeof query.vehicle === "string" ? query.vehicle : "",
    initialPrice: price,
    initialDown: down !== undefined && (price === undefined || down < price) ? down : undefined,
    initialMonths: numeric(query, "months", 6, 60, true),
    initialRate: numeric(query, "rate", 0, 40),
    initialDeposit: numeric(query, "deposit", 1, INPUT_LIMITS.vehicle_price_max),
    initialKind: query.kind === "deposit" ? "deposit" as const : "installment" as const,
    initialRequestKey: typeof query.requestKey === "string" && /^[a-zA-Z0-9-]{1,100}$/.test(query.requestKey) ? query.requestKey : undefined,
  };
}
