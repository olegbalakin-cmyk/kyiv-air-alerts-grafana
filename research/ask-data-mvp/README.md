# Ask the data — isolated research MVP (2026-12-14)

**Not a production change.** The standalone preview and Worker are not deployed. No C2/C6, Neon, casualty, backfill, Netlify, release pin or regular data update changes.

## Architecture
- Preview uses the existing public Git-only dashboard URL and accepts only same-generation production-authorized embedded historical index (23 verified cities). An explicitly selected immutable archive mode is available for offline evidence. No implicit stale fallback. Date ranges are Kyiv calendar days; missing coverage fails closed.
- One Gemini-family open model call (Gemma 4 on Cloudflare Workers AI) interprets a question into a strictly allowlisted plan; no SQL, credentials, tool calls, full data or user-controlled URLs. The browser calculates all results and renders bilingual deterministic text, never LLM-generated figures. No account, source data or API key is sent to the model. User question alone is sent, so warn users not to include personal data.
- Operations: total, comparison, ranking, extreme day, latest zero-time/zero-start day, latest such Saturday/Sunday, average by weekday. Current day, live alerts, casualties and forecasts are intentionally unsupported. District provenance, Sevastopol caveat, coverage and generation are explicit. A day with no starts but an overnight alert is NOT clear.
- Data source reference: site-prod 32db3eacac791c0dff3ad53170b613552e45dda3; historical archive blob 5a88388445f0bb6c6ed58cb3972ca1b6bc577bc0, generated 2026-11-13T10:08:11.334497+02:00. The archive is older than current dashboard. Do not present it as current.
- Worker requires exact origin, server-side Turnstile host/action check, rate limit 3 per minute/IP/location and bounded body/output, one model call, no retries. Free plan only: 10,000 neurons/day, further operations fail; never upgrade or enable prepaid/paid billing for this feature. Cloudflare rate limiting is approximate; no claim of a strict request count. Model format/quality and actual quota use still need physical tests.

## Run isolated preview
Serve this folder locally with `python3 -m http.server 8080` and open `http://localhost:8080/`. Four preset operations exercise real data without an LLM; archive checkbox selects immutable old data. Browser network and live-generation compatibility remain unverified. For offline core tests, obtain the pinned archive from the public Git raw path above and run `node test.mjs /path/to/historical-daily-kpi.json`. Run the same against a downloaded same-release dashboard for live parity. No production deployment is part of this step.

## Cloudflare setup — owner action required before actual model test
1. Create/sign into a Cloudflare account, confirm Workers Free (not Paid). Open Workers & Pages and Workers AI.
2. Create a Turnstile widget for a separate preview hostname; keep its secret server-side. Configure ALLOWED_ORIGIN (exact HTTPS origin) and TURNSTILE_HOSTNAME in an isolated Worker, and set TURNSTILE_SECRET via Wrangler secret command. Configure distinct rate-limit namespace if already used. Deploy only after review and explicit free-plan confirmation.
3. Set preview.mjs CONFIG.endpoint to the isolated Worker URL and CONFIG.siteKey to public Turnstile key. Host only a non-production preview. Never commit the Turnstile secret or a Cloudflare token.
4. Test at least 40 UA/EN real questions, ambiguous inputs, unsupported requests, month/year and DST boundaries, wrong origin, forged/replayed token, quota failure, browser mobile, all 23 city sources, fresh and stale data. Compare the calculation to existing chart/CSV, record actual model tokens, latency, quality, and exact source commit. Actual end-to-end and Cloudflare quota tests are release gates; no automatic deploy.

Official references: https://developers.cloudflare.com/workers-ai/platform/pricing/ ; https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/ ; https://developers.cloudflare.com/turnstile/get-started/server-side-validation/ ; https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/ .

## 2026-12-14 physical REST inference checkpoint (research only)
Workers Free owner-confirmed. Final evaluation: 60/60 exact plans and deterministic outcomes, 98 core and 10 calendar assertions, same-release 23-city snapshot. See `model-evaluation-proof.json` for verified Actions and artifact SHA-256. Estimated 813 questions/day at the observed mean token usage; not a hard throughput or billing guarantee. No Worker deployment, Turnstile activation, browser QA, or production release. Next: isolated preview runtime and browser gate.

## Natural language rendering (research)
Owner manual query #49377560046 succeeded with one actual inference. The revised response renderer answers the selected operation first, uses human-readable Kyiv-local dates, bilingual grammar, explicit ranking ties and source scope, and derives comparison percentages from the lower value. Elapsed-time shares use real Kyiv calendar seconds including DST. Calculation and model interpretation remain unchanged. No additional inference, production integration or deployment. Test proof required before repinning the owner workflow.
