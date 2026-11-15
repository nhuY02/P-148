export const formatVnd = (value: number) => new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND", maximumFractionDigits: 0 }).format(value);
export const formatNumber = (value: number) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(value);
export const formatVndInput = (value: number | "") => value === "" ? "" : Math.trunc(value).toLocaleString("vi-VN");
export const parseVndInput = (value: string): number | "" => {
  // Do not turn a negative amount or exponent into a different positive amount.
  if (!/^[\d.,\s]*$/.test(value)) return "";
  const digits = value.replace(/\D/g, "");
  return digits ? Number(digits) : "";
};
