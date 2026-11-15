import { AuthView } from "@/features/auth/AuthView";
import { AuthLayout } from "@/shared/layouts/AuthLayout";
export default function LoginPage() { return <AuthLayout><AuthView mode="login" /></AuthLayout>; }
