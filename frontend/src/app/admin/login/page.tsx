import { StaffAccessView } from "@/features/auth/StaffAccessView";
import { StaffLayout } from "@/shared/layouts/StaffLayout";

export default function AdminLoginPage() {
  return <StaffLayout><StaffAccessView role="admin" /></StaffLayout>;
}
