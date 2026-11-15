import { InternalAccountView } from "@/features/account/InternalAccountView";
import { StaffLayout } from "@/shared/layouts/StaffLayout";

export default function AdminAccountPage() {
  return <StaffLayout><InternalAccountView role="admin" /></StaffLayout>;
}
