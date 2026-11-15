import { Suspense } from "react";
import { HistoryView } from "@/features/history/HistoryView";
export default function HistoryPage() { return <Suspense fallback={<div className="container history-panel" role="status">Đang tải lịch sử…</div>}><HistoryView /></Suspense>; }
