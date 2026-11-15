import { InternalAccountView } from "@/features/account/InternalAccountView";
import { StaffLayout } from "@/shared/layouts/StaffLayout";

export default function StaffAccountPage() {
  return <StaffLayout><InternalAccountView role="staff" /></StaffLayout>;
}
