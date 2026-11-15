import { formatLoginWait } from "./use-login-lockout";

export function LoginLockoutNotice({ remaining }: { remaining: number }) {
  return <div className="login-lockout-notice" id="login-lockout-notice">
    <p role="status">Tài khoản tạm khóa do nhập sai mật khẩu nhiều lần.</p>
    <p>Vui lòng thử lại sau <strong role="timer" aria-live="off">{formatLoginWait(remaining)}</strong>.</p>
    <p>Chị có thể đổi email để đăng nhập tài khoản khác.</p>
  </div>;
}
