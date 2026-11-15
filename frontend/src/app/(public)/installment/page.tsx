import { InstallmentView } from "@/features/purchase/InstallmentView";
import { financePrefill, type FinanceQuery } from "@/lib/finance-prefill";

export default async function InstallmentPage({ searchParams }: { searchParams: Promise<FinanceQuery> }) {
  const params = await searchParams;
  return <InstallmentView {...financePrefill(params)} />;
}
