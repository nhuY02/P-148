// The backend and UI read the same supported ranges; these are not lender policies.
import limits from "../../../app/input_limits.json";
export const INPUT_LIMITS = limits;

export function boundedInputError(label: string, value: number | "", maximum: number, allowZero = false): string | undefined {
  if (value === "" || !Number.isFinite(value) || value < 0 || (!allowZero && value === 0) || value > maximum) {
    return `${label} phải ${allowZero ? "từ 0" : "lớn hơn 0"} và không vượt ${maximum.toLocaleString("vi-VN")} trong phạm vi công cụ hỗ trợ.`;
  }
}

export function depositInputError(amount: number | "", price: number | null | undefined): string | undefined {
  const error = boundedInputError("Tiền đặt cọc (VND)", amount, limits.vehicle_price_max);
  if (error) return error;
  if (!price || !Number.isFinite(price) || price <= 0) return "Chưa có giá tham khảo trong danh mục xe để đối chiếu. Vui lòng gửi yêu cầu tư vấn để nhân viên xác nhận.";
  if (Number(amount) > price) return "Tiền đặt cọc không được vượt giá xe được ghi trong danh mục.";
}

export const INCOME_WARNING = "Thu nhập tự khai khá cao. Vui lòng kiểm tra số tiền theo tháng và đơn vị VND trước khi gửi.";
