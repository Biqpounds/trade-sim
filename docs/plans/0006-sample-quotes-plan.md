# Plan 0006 — Sample quotes

Specification: [0006](../specs/0006-sample-quotes.md). Execution authorized through Week 10, without individual document-review claims.

1. Add `tests/test_quotes.py` before implementation. Import missing functions inside tests; verify collection and expected failures. Update only superseded Stocks assertions in navigation/auth/security/database tests and copied-module lists.
2. Add `data/sample_quotes.json` (three fictional symbols, three dated samples each). `market.py` owns JSON validation, atomic explicit import, latest-quote lookup, catalog/detail loading, and the Flask CLI command. Reuse current storage checks and exact cents formatting. No schema change.
3. Replace the `/stocks` route and add `/stocks/<symbol>` using `stocks.html` and `stock_detail.html`. Use cards for the catalog, an accessible history table, and clear source/date labels. Reuse base CSS with a small reusable table/card extension.
4. Run focused and full pytest. Preserve main records; enable the sample dataset in the normal preview only after the final Week 10 backup/setup step. Inspect the completed UI with disposable data at narrow/wide sizes during final browser verification.
5. Write a lesson and record actual red/green results. Then start specification 0007.

Tests map to requirements: catalog/detail/latest/missing → 1–2; input boundaries/idempotence/transaction rollback → 3; data snapshots/missing storage → 4; notices/escaping/navigation → 5; full suite and lesson → 6.

**Execution:** New tests before implementation: **16 failed, 5 passed in 0.45s**; failures matched absent functionality. Full implementation run: **448 passed in 23.72s**. One obsolete Stocks placeholder case was superseded; 21 new cases added. [Lesson](../lessons/0006-quotes-walkthrough.md) delivered. Browser checks are deferred to the combined Week 10 walkthrough, not counted as passed here. No main database writes at this checkpoint.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
