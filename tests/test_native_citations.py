from app.agent.tool_calling.citations import attach_sources, resolve_sources, safe_url
from app.tools.rag import search_policy_rag


def test_vehicle_reference_has_real_product_link_and_no_model_supplied_link():
    sources = resolve_sources([{"file": "data_v4/structured/vehicles.json", "record_id": "vinfast-kyo"}])
    assert any(source["url"] and "vinfast" in source["url"] for source in sources)
    assert not safe_url("javascript:alert(1)")
    assert not safe_url("https://user:secret@example.com")
    assert not safe_url("https://example.com\nInjected")


def test_rag_reference_resolves_warranty_document_urls():
    result = search_policy_rag("chính sách bảo hành pin LFP")
    citations = resolve_sources(result["sources"])
    assert any(citation["url"] and (".pdf" in citation["url"] or "vinfast" in citation["url"]) for citation in citations)
    assert any("nội bộ" in citation["title"] for citation in citations if citation["url"] is None)


def test_sources_append_once_to_cli_history_and_keep_separate_api_answer():
    metrics = {"reply": "**Kyo** theo catalog.", "sources": [{"file": "data_v4/structured/vehicles.json", "record_id": "vinfast-kyo"}]}
    state = {"history": [{"role": "assistant", "content": metrics["reply"]}]}
    result, state = attach_sources(metrics, state)
    assert "Nguồn tham khảo:" in result["reply"] and "https://" in result["reply"]
    assert result["answer_text"] == "Kyo theo catalog."
    assert "*" not in result["reply"]
    result, state = attach_sources(result, state)
    assert result["reply"].count("Nguồn tham khảo:") == 1
    assert state["history"][-1]["content"] == result["reply"]
