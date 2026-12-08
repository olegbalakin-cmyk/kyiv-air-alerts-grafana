# SEO-MONTHLY-AUTO-ACTIVATED-2026-12-08-01

Owner GO 2026-12-08. PR #274 exact tested head b7ff13e69f6eda6d79f18df6e76a1f8b2779e24c merged main f93aff96e2525675923c586c0600848c0f55601a.

- Development #48035919129 SUCCESS, artifact #16156421516 SHA256 e99ff5fa737997e4fa1308614c009987c0b80a9e867b3733b95126dd39f14327.
- Main #48036201885 SUCCESS, artifact #16156383890 SHA256 4b322f28e8d8c63b11a048922dabbe8742873fed3e815e5587fc5ec45be2eb96. Both 22 unit tests + 10 archive tests PASS. Simulated prior baseline 392 -> 415, all 23 November city-months/46 pages and CSV/sitemap PASS; actual published November 415 -> 415 NO_CHANGE; publish step skipped. Logs and artifact metadata verified. No production deployment by this workflow.
- Current Netlify 6b17c12162032dc4df20ecc1 READY/locked reconfirmed. C6, Neon, casualty/backfill and site-prod not changed.
- Schedule 08:23 UTC days 3-10 monthly, default main; explicit SEO_MONTHLY_AUTO_PUBLISH=true. Push/manual read-only. Same production concurrency; first-attempt schedule only. Previous completed Kyiv month must cover all 23; exact +23 months; 48h source freshness, full build and exact live baseline checks. Old-month revisions, backlog, incomplete data, unapproved frontend changes block. Pin matches audited Dec8 source; repin with separately reviewed frontend release. Existing guarded Netlify publisher rechecks and relocks. No repeat if month already published. No automatic retroactive revision.
- First actual scheduled run and physical new-month publication not yet observed. Next scheduled check December 9; first expected eligible new month December 2026, January 3-10, 2027. GitHub cron execution not guaranteed; blocked state is not publication. Next: verify scheduler and first real publication. Disable automatic publishing via SEO_MONTHLY_AUTO_PUBLISH=false if necessary.

See [implementation and contract](seo-monthly-archive-2026-12-04.md).
