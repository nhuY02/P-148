# Data v4 migration report

Generated: 2026-10-03

## Outcome

Data v4 is implemented as a parallel, versioned data bundle. Data v3 was not deleted or overwritten. The backend defaults to `DATA_VERSION=v3`; setting `DATA_VERSION=v4` routes catalog, recommendation, cost/TCO, seed, and RAG consumers through the compatibility repository while preserving the legacy API DTO.

The v4 semantic validator passes, and the complete backend test suite passes with both v3 and v4 selected. This makes v4 safe for a staged runtime switch with the v3 fallback retained. The external embedding index has deliberately not been mutated.

## Inventory

- Vehicle IDs (10):
  - `vinfast-amio-s2`
  - `vinfast-zgoo`
  - `vinfast-feliz-2025`
  - `vinfast-viper`
  - `vinfast-kyo`
  - `vinfast-evo`
  - `vinfast-kinet`
  - `vinfast-flazz-max`
  - `vinfast-feliz-ii`
  - `vinfast-evo-grand-limited`
- Structured vehicle records: 10
- Battery/configuration records: 17
- Configuration-bound energy profiles: 17
- Common policies: 4
- Production RAG documents: 77 (7 common + 70 vehicle documents)
- Canonical RAG chunks: 77
- Resolved conflict records: 7
- Unresolved/unknown fact occurrences retained explicitly: 120

The unknown count is a conservative field-level count. It includes unavailable numeric/text facts and feature statuses explicitly marked `unknown`; none were silently converted to `false`, `0`, or unsupported.

The recurring unresolved fields are configuration-specific cargo volume/curb weight, rated motor power, charger output/power, DC-fast-charge support, and several connectivity details (`bluetooth`, `esim`, `fota`). The standalone second-battery purchase price remains unknown for Viper and Evo as required. Amio S2 swap support and several model-level USB/side-stand details also remain unknown where the raw record did not establish them. These are preserved for later source enrichment rather than guessed.

## Schema and source-of-truth changes

- Raw DOCX is preserved as an evidence archive, not used as the runtime knowledge base.
- Important facts use `{value, provenance}` records with evidence level, stable source ID, URL/title where available, raw document, capture/effective dates, and notes.
- Pricing separates purchase-with-battery, vehicle-without-battery/rental-version, monthly rental fees, battery purchase prices, and swap service fees.
- Battery systems separate technical operability from commercial defaults and configuration-specific energy/range.
- Range is configuration-aware and keeps test conditions/evidence instead of flattening one- and two-battery values.
- Features/connectivity use the enum `supported | not_supported | optional | unknown | config_specific`.
- Charging keeps standard charging, DC fast charging, external removable-battery charging, and swap as distinct concepts.
- Shared warranty, rental, swap, and maintenance rules live in policy records referenced by vehicles.
- RAG chunks contain machine-readable vehicle/configuration/capability applicability. Conflict logs, validator rules, and source registries are excluded from the corpus.

## Canonical conflict decisions

1. Kinet standard 0-100% charging time is 4.5 hours; the raw 8.5-hour statement is rejected from the current canonical fact.
2. Feliz 2025 canonical maximum motor power is 2,800 W; 3,000 W is rejected.
3. Evo uses the technical product dimensions as canonical while retaining both the technical and HDSD variants with provenance.
4. Evo Grand Limited has rental=false, swap=false, auxiliary battery=true, USB not supported, and side-stand sensor supported; generic conditional rental/swap wording is not promoted.
5. ZGoo keeps maximum speed 39 km/h while retaining 0-50 km/h under 16 seconds only as a manufacturer test protocol; no speed inference is allowed.
6. Flazz Max keeps maximum speed 49 km/h with the same acceleration-protocol exception.
7. A platform/sibling hill-climb statement is retained only as advisory evidence and is not promoted to an exact Flazz Max fact.

The complete machine-readable decisions are in `reports/conflict_resolution.json`.

## Runtime compatibility changes

`src/services/data_repository.py` is the version boundary and exposes:

- `list_vehicles()` / `get_vehicle()`
- `get_vehicle_configuration()`
- `get_current_price()`
- `get_range_for_config()`
- `get_feature_status()`
- `get_policy()`
- `get_effective_battery_cost()`
- `get_capabilities()`
- `get_energy_inputs()`

For v4 it maps canonical records back to the legacy DTO expected by the current API/frontend. Existing consumers changed to use the repository or version-aware loaders:

- `src/services/vehicle_service.py`
- `src/agents/tools/cost_calculator.py`
- `src/api/endpoints/catalog.py`
- `src/api/endpoints/recommendations.py`
- `src/db/seed.py`
- `src/rag/loader.py`
- `src/rag/retriever.py`
- `src/rag/vector_store.py`

The frontend contract was not changed.

## Validation and tests

| Check | Result |
| --- | --- |
| Data v4 semantic and cross-file validator | PASS: 10 vehicles, 17 configurations, 17 energy profiles, 4 policies, 77 chunks |
| New Data v4 regression tests | PASS: 11 tests |
| Full backend suite with `DATA_VERSION=v3` | PASS: 242 tests |
| Full backend suite with `DATA_VERSION=v4` | PASS: 242 tests |
| Existing final-bundle validator | PASS |
| Ruff on all changed Python files | PASS |
| Full repository Ruff | Not clean: 49 pre-existing findings in legacy scripts/data tooling outside this migration |
| Frontend TypeScript typecheck | PASS |
| Frontend production build | Not verified: existing `next/font` Google Inter loader failed while resolving font CSS; no Data v4/API/type error was reported |

The legacy `scripts/validate_vehicle_data.py` is itself stale: it resolves `vehicles.json` at repository root and therefore reports zero model files. The maintained bundle validator and the new v4 validator both pass.

## Embedding migration

- Namespace/version manifest: prepared for v4.
- Ingest script: `scripts/ingest_rag_v4.py`.
- Dry-run validation: PASS for all 77 chunks.
- External/paid ingest: not executed.
- Current vector data: untouched and rollback-safe.

To ingest later, provide the required embedding credentials/configuration, then explicitly opt in:

```powershell
$env:DATA_VERSION = "v4"
$env:ALLOW_EXTERNAL_EMBEDDING_INGEST = "1"
.\.venv\Scripts\python.exe scripts\ingest_rag_v4.py --execute
```

## Remaining manual steps

1. Stage the switch by setting `DATA_VERSION=v4` in the target environment and restarting the backend; keep v3 files during the observation window.
2. Run the embedding ingest only after confirming the desired vector backend/credentials. Until then, runtime can still build the existing in-memory v4 index from the canonical chunks.
3. Independently repair or vendor the frontend Google font if an offline/restricted-network production build is required.
4. Delete Data v3 only after production acceptance; this migration intentionally leaves it intact.
