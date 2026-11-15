# Runtime runbook

This runbook applies to the selected `app/` runtime. Do not launch `src.main:app` for this pipeline.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

The default database is local SQLite. Local runs should use `APP_ENV=development`; the backend creates a process-local signing key when `JWT_SECRET_KEY` is blank and issues a guest JWT for the first chat turn. Existing guest sessions expire when the backend restarts if that ephemeral key is in use. Production must use a persistent `JWT_SECRET_KEY` identical to the login issuer's signing secret. Startup applies the app-specific Alembic migration at `app/migrations/versions/`; run it explicitly with `python -m alembic -c app/alembic.ini upgrade head` when preparing the database. Root `alembic.ini` still points to the legacy `src/` runtime and must not be used for this app schema. Back up production databases and run the migration as a single deployment step before upgrading app replicas.

## Provider modes

- **Jev live:** set `TYPESAFE_API_KEY`, API URL/model and timeout. Unconfigured or failed Jev routes to a clarification.
- **GPT live:** set `OPENAI_API_KEY`, compatible base URL and `EXECUTOR_MODEL`. GPT receives the current-turn evidence only. Provider failure uses a fixed template.
- **Offline tests/eval:** replace classifier with `FakeIntentClassifier`; set provider keys to non-empty disabled sentinels when `env_ignore_empty` could reload a local `.env`. Eval runner does this before importing the runtime.
- **Cost:** set both input/output price rates per model. If usage or a rate is unavailable, response cost is `null`; do not substitute a zero price.

## Verify local service

```powershell
python -m pytest --noconftest tests/test_intent_pipeline.py tests/test_req11_16.py tests/test_session_ownership.py tests/test_calculation_tools.py tests/test_contracts.py tests/test_read_only_tools.py tests/test_catalog_repository.py tests/test_rule_workflow.py tests/test_conversation_persistence.py tests/test_jev_adapter.py tests/test_intent_classifier.py tests/test_slot_extraction.py -q
python eval/run.py
```

`GET /health` is a liveness check. `/staff/handoffs` and resolve require `STAFF_API_KEY`; never put the key in a command history or client bundle.

## Session authentication and ownership

In development and production, the first `POST /api/v1/chat` or `POST /api/v1/chat/stream` may omit auth and receives a signed guest `session_token`; the frontend sends it as Bearer auth for continuation. Guest tokens expire after 12 hours and are bound to the persisted conversation owner. New guest tokens share the network-scoped AI quota, so creating a new conversation does not reset the limit. `POST /chat` and `GET /sessions/{id}` still require Bearer auth. Guest chat tokens do not authorize account, lead submission, staff or admin endpoints; these still require an active account session. Session IDs alone never authorize access, and ownerless legacy conversations remain inaccessible.

## Rate limit and deployment notes

`RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS` control a per-process in-memory limit on chat endpoints. It is suitable only as a local backstop. Put a shared limit at the reverse proxy/API gateway for multi-worker or EC2 deployments. Keep ingress private until authentication, retention, encryption, DB backups and migration procedure are approved. No AWS deployment or cloud resource creation is included here.

## Data and retention

Persisted chat text applies phone/ID regex redaction; this does not encrypt data and may miss other PII. Set DB-level encryption and backups at infrastructure level. Retention, deletion and application encryption/key rotation need a project decision before production use. Handoff summaries intentionally omit raw customer text and contact details.

## API docs in production

Docker Compose defaults to APP_ENV=production. Set APP_ENV=production in the deployment .env (an explicit development value overrides the default), configure a persistent JWT_SECRET_KEY, then run docker compose up -d --no-deps backend. Verify /health returns 200 and /docs, /redoc, /openapi.json return 404. Local development may explicitly use APP_ENV=development when Swagger is needed.
