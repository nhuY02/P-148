# Data v4 Vietnamese RAG Migration Report

Date: 2026-10-04. Network/external evidence used: none.

## Baseline and result

- Before: 77 Markdown documents, 77 chunks, English runtime headings/text.
- After: 83 Markdown documents, 171 deterministic section-level chunks, `language="vi"`.
- Machine metadata remains English: IDs, field names, enums, policy/source IDs, topic, capability and configuration metadata.
- Runtime headings are `THÔNG TIN NGUỒN`, `HƯỚNG DẪN / LƯU Ý SỬ DỤNG` and, where needed, `GIỚI HẠN KẾT LUẬN`.

## Sources and guardrails

Only `super_data_vinfast_motorbike.docx` through its checked archive, `raw_evidence_archive.json`, `source_registry.json`, and canonical structured/policy data were used. No web search, scrape, external embedding or persistent vector ingest was performed.

Vehicle numeric facts are rendered from canonical structured Data v4. The generator does not promote raw conflicts, sibling/platform facts, or unknown values. All seven conflict decisions remain unchanged. `unknown` is rendered as “chưa xác minh”, never as false/zero.

## New common safety topics

- `battery_safety.md`
- `charging_safety.md`
- `water_and_flood_usage.md`
- `battery_storage.md`
- `fire_and_overheating_response.md`
- `common_misconceptions.md`

The fire/overheating document deliberately states that the archive does not contain a complete official firefighting procedure. It gives only supported prevention and escalation guidance; it does not invent emergency steps.

## Chunking and validation

`scripts/build_rag_v4.py` creates stable section IDs and preserves vehicle/configuration/applicability/capability/source metadata. Short atomic sections remain short rather than being padded with unrelated text. The schema now requires `language` and validates `vi`.

- Data v4 semantic validator: PASS.
- Vietnamese RAG smoke: PASS, 26/26 cases.
- Capability filtering prevents battery swap/rental policy chunks from leaking into Evo Grand Limited.
- Price/range examples route to structured data instead of RAG.
