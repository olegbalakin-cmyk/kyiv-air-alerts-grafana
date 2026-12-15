# Ask diagnostics preview only — 2026-12-15

The owner-reported exact query was absent from the test D1 journal (run 49539813883). Eight previously completed entries existed (49540127311). A browser-header probe reached the actual Worker and confirmed CORS and negative request validation (49540310649); the generic-client 403 did not prove a persistent outage.

Record each successfully verified, rate-admitted request before inference in the isolated test D1 `ask_attempts` table. An attempt can remain accepted if interrupted; otherwise it has a bounded terminal category. Correlate with the existing private answer journal via a hashed receipt; never log raw tokens, IPs, raw errors or a public read endpoint. Both tables retain at most 90 days under the existing daily bounded cleanup. No bypass or relaxation of Turnstile/rate limits. No retry of inference, no paid plan or production change. A request blocked before reaching the Worker cannot be durably logged on the server; display a client-generated reference and a distinct network/timeout/challenge error.

Keep the existing answer journal and historical rows untouched. The migration is additive and idempotent on the explicitly verified test database only. Storage failures must not suppress a valid answer. Real owner browser retest and combined archive/tutorial corrective QA remain gates before production.
