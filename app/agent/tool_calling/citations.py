"""Resolve evidence IDs to curated sources; never turn model text into citations."""
import json
from urllib.parse import urlparse

from app.tools import catalog, rag
from app.answer_format import format_response


def safe_url(value):
    if isinstance(value, str) and not any(ord(c) < 32 for c in value):
        try:
            parsed = urlparse(value)
            if parsed.scheme in {"https", "http"} and parsed.netloc and not parsed.username and not parsed.password:
                return value
        except ValueError:
            pass
    return None


def resolve_sources(refs):
    registry_path = catalog.ROOT / "data_v4/sources/source_registry.json"
    registry = {}
    if registry_path.exists():
        registry = {r["source_id"]: r for r in json.loads(registry_path.read_text(encoding="utf-8"))["sources"]}
    result, seen = [], set()

    def add(key, title, url=None):
        if key not in seen:
            seen.add(key)
            result.append({"source_id": key, "title": title, "url": safe_url(url)})

    def source(source_id):
        record = registry.get(source_id)
        if record:
            title = {"raw_docx_vinfast_ai_2026_10_03": "Tài liệu tư vấn của dự án",
                     "project_clarifications_2026_10_03": "Thông tin đã được đối chiếu bổ sung"}.get(source_id, record.get("title") or "Tài liệu tham khảo của hệ thống")
            if not record.get("url"):
                title += " (dữ liệu nội bộ dự án)"
            add(source_id, title, record.get("url"))
            return True
        return False

    def provenance(value):
        found = False
        if isinstance(value, dict):
            if value.get("source_id"):
                found = source(value["source_id"]) or found
            prov = value.get("provenance")
            if isinstance(prov, dict) and prov.get("source_id"):
                found = source(prov["source_id"]) or found
            for child in value.values():
                found = provenance(child) or found
        elif isinstance(value, list):
            for child in value:
                found = provenance(child) or found
        return found

    for ref in refs:
        file, record_id = ref.get("file"), ref.get("record_id", ref.get("id"))
        if not file or not record_id:
            continue
        resolved = False
        if file == "data_v4/structured/vehicles.json":
            row = next((v for v in catalog.catalog() if v["vehicle_id"] == record_id), None)
            if row:
                resolved = row.get("source_summary", {}).get("primary_product_source_id") in registry
                source(row.get("source_summary", {}).get("primary_product_source_id"))
                for key in ("pricing", "ranges", "performance", "colors", "license_requirement", "registration_requirement"):
                    resolved = provenance(row.get(key)) or resolved
        elif file == "data_v4/rag/processed/rag_chunks.jsonl":
            chunk = next((c for c in rag._rag_chunks() if c["chunk_id"] == record_id), None)
            if chunk:
                resolved = any(source_id in registry for source_id in chunk.get("source_ids", []))
                for source_id in chunk.get("source_ids", []):
                    source(source_id)
        elif file == "data_v4/policies/policies.json":
            policy = next((p for p in catalog.policies() if p.get("policy_id") == record_id), None)
            if policy:
                resolved = provenance(policy)
                for source_id in policy.get("source_ids", []):
                    resolved = source(source_id) or resolved
        if not resolved:
            if file == "app/tools/cost_calculator.py" and record_id == "gasoline_snapshot":
                from app.tools.cost_calculator import _load_inputs
                gas = _load_inputs()["gasoline"]
                add(file + "#" + record_id, "Giá xăng tham chiếu lưu " + gas["verified_at"] + " — không phải giá hiện hành", gas["source_url"])
            elif file == "app/tools/cost_calculator.py":
                add(file + "#" + record_id, "Giả định giá năng lượng tham khảo của dự án — không phải biểu giá hiện hành")
            elif file == "app/agent/tool_calling/energy_comparison.py":
                add(file + "#" + record_id, "Phạm vi so sánh chi phí năng lượng — giả định cần được khách chọn")
            elif file == "app/tools/installment_calculator.py":
                add(file + "#" + record_id, "Công cụ ước tính trả góp — giả định mô phỏng, chưa phải điều kiện vay")
            elif file == "app/agent/tool_calling/faq_bank.json":
                add(file + "#" + record_id, "Hướng dẫn sử dụng trợ lý")
            else:
                add(file + "#" + record_id, "Thông tin tham khảo của hệ thống")
    return result


def attach_sources(metrics, state):
    try:
        citations = resolve_sources(metrics.get("sources", []))
    except (OSError, ValueError, KeyError, TypeError):
        citations = [{"source_id": ref["file"] + "#" + ref["record_id"],
                      "title": "Thông tin tham khảo của hệ thống", "url": None}
                     for ref in metrics.get("sources", []) if ref.get("file") and ref.get("record_id")]
    metrics["citations"] = citations
    if not citations:
        return format_response(metrics, state)
    answer = metrics.get("answer_text", metrics["reply"])
    footer = "\n\nNguồn tham khảo:\n" + "\n".join(
        f"{i}. {item['title']}" + (f" — {item['url']}" if item["url"] else "")
        for i, item in enumerate(citations, 1))
    metrics["answer_text"] = answer
    metrics["reply"] = answer + footer
    if state.get("history") and state["history"][-1].get("role") == "assistant":
        state["history"][-1]["content"] = metrics["reply"]
    return format_response(metrics, state)
