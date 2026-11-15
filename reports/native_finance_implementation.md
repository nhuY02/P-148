# Finance choices and confirmed requests — 2026-10-16

Implemented native tools for two choices: self-service prefilled form or
AI-assisted request preparation. Both installment and proposed deposit paths
use the existing lead persistence and staff queue, not the generic handoff
ticket. No financial payment or automatic credit approval is implemented.

The frontend uses existing chat/form patterns and theme. Links open another
tab to retain the current chat. Financial values and the request key are
prefilled; contact information is excluded from URLs. Missing inputs from a
chat draft stay empty, including interest assumptions. Login in another tab
does not discard the form; returning refreshes authentication state.

The server generates the full confirmation summary. A separate confirmation
turn submits without a model call. Price changes require a new review. Draft
keys are shared with the form and scoped to account IDs when creating leads;
retries are protected by the lead primary key. SQLite tests cover actual lead
and session persistence, duplicate submissions, staff notifications, cancel,
invalid data, missing authentication and guest-to-account ownership proofs.

The normal history/log redaction remains in place. Validated phone fields are
retained only in the operational finance contact object and pending request
arguments, so confirmation survives saved-session reload.

Live provider smoke (`reports/native_finance_smoke.json`): both installment
simulation and proposed deposit selected `prepare_finance_options`, returned
two choices and passed verification without repair. These smoke runs excluded
all write tools and did not create business leads.

Browser verification on the production build at localhost:3000: both chat
actions rendered; self-service opened a second tab with Amio, 11.6m price,
8m down payment, 12 months and 12% assumed annual rate while retaining chat.
Choosing AI assistance retained those financial details and asked for missing
contact/occupation/income without creating an order. Separate calculator
interaction with an explicitly selected 0% assumption returned 300,000 VND
per month. Narrow viewport inspection found no horizontal overflow. No real
business lead was submitted on the user's database.

Local operations: frontend production server started on 3000. Backend uses
an app bind mount; recreated only the backend container to apply the existing
`.env` native runtime setting (old container was still legacy). Health and
updated OpenAPI were checked. PostgreSQL data volumes were retained. CORS
still permits the configured origins; dev port 3002 was not added.

Tabler skill fallback: Hermes CLI/Tabler MCP was unavailable. Local skill
references and existing application components were used, with CUA browser
verification. No new UI framework or CSS redesign was introduced.

Offline test maintenance: the existing legacy phrasing test required a
synthetic API-key marker to enter its mocked branch because the shared
offline fixture intentionally clears real credentials. The test still uses
its fake phrasing function, and the provider tripwire remains enabled.

Final checks: 226 related backend tests passed, with no external-provider
attempts during offline tests. Rechecked 107 FAQ tests after updating its
simulation wording. Seven frontend adapter/prefill/render tests passed;
TypeScript checking and the 22-route production build passed. Focused Ruff
and diff whitespace checks passed. Backend health and frontend advisor both
returned HTTP 200 after the final restart.
