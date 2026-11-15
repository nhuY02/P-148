type LocationDocument = Document & {
  permissionsPolicy?: { allowsFeature: (feature: string) => boolean };
  featurePolicy?: { allowsFeature: (feature: string) => boolean };
};

export function locationPolicyAllows(document: Document): boolean {
  const policy = (document as LocationDocument).permissionsPolicy ?? (document as LocationDocument).featurePolicy;
  try { return policy?.allowsFeature("geolocation") ?? true; }
  catch { return true; }
}

export async function locationPermission(navigator: Navigator): Promise<PermissionStatus | null> {
  try { return await navigator.permissions?.query({ name: "geolocation" }) ?? null; }
  catch { return null; } // Safari/older browsers may not implement this permission query.
}

export function locationFailure(code: number, state?: PermissionState): string {
  if (code === 1 && state === "granted") return "Trang đã được cấp quyền, nhưng thiết bị hoặc trình duyệt vẫn chặn truy cập vị trí. Kiểm tra dịch vụ Vị trí và quyền của trình duyệt trong cài đặt thiết bị, rồi thử lại.";
  if (code === 1 && state === "denied") return "Quyền vị trí của trang đang bị chặn. Mở cài đặt quyền của trang trong trình duyệt để cho phép, rồi thử lại. Bạn cũng có thể chọn điểm trên bản đồ.";
  if (code === 1) return "Trình duyệt không cho phép truy cập vị trí ở lần thử này. Kiểm tra quyền của trang và dịch vụ Vị trí trên thiết bị, hoặc chọn điểm trên bản đồ.";
  if (code === 2) return "Thiết bị chưa xác định được vị trí. Kiểm tra dịch vụ Vị trí và kết nối mạng, rồi thử lại hoặc chọn điểm trên bản đồ.";
  if (code === 3) return "Lấy vị trí quá thời gian chờ. Thử lại ở nơi có tín hiệu tốt hơn hoặc chọn điểm trên bản đồ.";
  return "Chưa lấy được vị trí. Thử lại hoặc chọn điểm trên bản đồ.";
}
