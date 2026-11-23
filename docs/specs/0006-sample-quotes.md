# Specification 0006 — Week 6: fictional sample stock quotes

**Authority:** On 2026-11-01 the owner instructed completion step by step through Week 10 without stopping for replies. This authorizes the stages of specifications 0006–0010 without individual review pauses; it does not imply the owner reviewed each new document. Each specification and plan precedes its tests and implementation.

## Outcome

Replace Stocks with a public, read-only fictional stock catalog and detail pages. Prices come from a bundled JSON teaching dataset imported explicitly into the existing `stock_quotes` table. No network, real market feed, trading, or AI this week.

## Requirements and acceptance

1. `/stocks` lists saved symbols alphabetically, company/sector, latest saved sample price in exact integer cents, and the quote's UTC time. Links open `/stocks/<symbol>` with chronological sample-price history. Unknown/malformed symbols return 404.
2. Prices are visibly labeled **Fictional sample data — not live market prices**. Dates describe the frozen dataset, never the current time. Missing quotes say “No sample price loaded”; no fabricated zero price. Empty catalogs are explained.
3. `load-sample-quotes` explicitly validates and imports bundled JSON atomically. It requires compatible initialized storage, accepts positive integer cents (not booleans), uppercase symbols, and canonical valid UTC timestamps. Repeating identical input makes no changes. Conflicting saved samples, unknown symbols, invalid or duplicate input cause an error and rollback all rows. Existing accounts, holdings, transactions, and prices are preserved.
4. GET requests never initialize storage, import quotes, or change any records. Missing/incompatible/corrupt storage returns safe 503, including guest Stocks. Other public pages keep their access rules.
5. Retain navigation, escaping, one main heading, semantic history table, notices, no-store HTML, and responsive layout. Do not display private balances in public pages.
6. Unit/integration tests cover latest/date ordering, read-only requests, missing quotes, invalid symbols, import validation/idempotence/rollback, unavailable storage, and regressions. Use temporary storage only. Provide a beginner lesson about JSON, queries, timestamps, and cents.

## Deliberate earlier-test changes

Stocks stops being a placeholder and now needs storage. Revise only those placeholder and guest-no-storage expectations, retaining the no-creation assertions. Add the new module/data to disposable project copies. Schema and account rules remain unchanged.

## Completion record

Implemented after plan and validated failing tests. Full suite: **448 passed in 23.72s**. See [plan](../plans/0006-sample-quotes-plan.md) and [lesson](../lessons/0006-quotes-walkthrough.md). Combined browser verification follows Week 10.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
