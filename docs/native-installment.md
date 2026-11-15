# Native installment consultation

General financing questions use `search_policy_rag` to retrieve actual policy.
The LLM still selects tools; there is no keyword dispatch for financing.
Missing policy must be disclosed rather than filled with assumed lender terms.

`estimate_installment` accepts either `down_payment_vnd` (cash amount) or
`down_payment_pct` (fraction), never both. The calculator converts cash using the
sourced purchase-with-battery catalog price and rejects down payments at or
above that price. Existing fraction-based callers remain supported.

The calculator computes monthly payments given a term and APR. A down payment
alone cannot determine loan duration. The assistant asks the customer's monthly
repayment capacity or preferred term; it must not invent lender-approved terms.
Configuration values still require their existing source and effective date.

When calculation assumptions are missing, status remains `not_configured` and
the calculation is not listed as successful. The native adapter separately
retrieves `verified_context` from the catalog. Evidence and presentation use
only that sourced context, not unsuccessful calculation inputs or missing
assumptions. This preserves model and price citations in clarification replies.

Customer down payments can be repeated in explicitly personal phrases such as
“khoản trả trước của anh là 8 triệu”. They are not evidence for price, mandatory
down payment, interest or term. If both draft and repair fail verification, a
verified clarification can be generated from the missing financing fields and
sourced catalog context instead of the generic fallback.

Regression tests: `tests/test_native_installment.py`. These cover deterministic
calculations, validation, evidence boundaries, source presentation and scripted
native-loop responses. Scripted tests do not measure live model routing accuracy.

## Self-service and assisted requests

`prepare_finance_options` supplies two server-generated actions: a same-site
prefilled `/installment` link and a message choosing AI assistance. It supports
both installment simulations and proposed deposits. Only financial fields go
into the URL, never contact details. The form opens in another tab to retain
the existing chat. Missing chat inputs remain blank; rates are explicit
simulation assumptions rather than claims about lender policy. Both native
simulation and website use `app/tools/installment_calculator.py`.

`create_finance_request` prepares a complete, server-formatted summary. The
subsequent confirmation executes without another model request. Registered,
active customer identity is supplied by HTTP context, never by tool arguments.
CLI/guests cannot submit. Confirmed requests call the same `create_lead_record`
service as the form, producing an actual `pending_review` lead and staff
notification. Cancel, missing inputs, database failures and changed prices
cannot be reported as successful submissions.

The financial draft has a deterministic request key shared between both paths.
The lead ID is derived from account plus request key, with primary-key conflict
handling for concurrent retries. Unrelated accounts cannot collide or retrieve
one another's leads with the same request key. Changing financial form fields
starts a new request key; unchanged form retries reuse it.

Contact data is retained separately as operational `finance_contact` state.
Only validated phone fields in that object and in a pending finance proposal
are exempted from state redaction. Chat history, messages, logs, other summaries
and unrelated native memory keep their existing redaction. This supports
collecting details over multiple turns and confirming after session reload.

If a guest logs in in another tab, the next authenticated JSON/SSE request may
claim that guest conversation only with both the account bearer token and the
valid, matching signed guest `session_token` already held by the adapter. The
account must be an active customer. Ownership is changed with a conditional
update; other guest tokens, expired proofs, staff accounts, historical
ownerless sessions and customer-to-customer transfers remain rejected.

Validation: `tests/test_native_finance_flow.py` exercises real SQLite lead and
session persistence, cancellation, shared-form deduplication, cross-account
isolation, guest/CLI rejection, changed prices and partial contact collection.
`python -m eval.native_finance_smoke --live` explicitly opts into provider calls
with no write tools or lead database access.
