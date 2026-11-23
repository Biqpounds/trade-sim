# Specification 0008 — Week 8: selling and transaction history

**Authority:** Owner's instruction to complete each week through Week 10 without further replies. Written 2026-11-02 after Week 7's full passing checkpoint; no claim of separate document review.

## Requirements

1. Add protected `/sell/<symbol>` GET/POST using the existing form safeguards and signed SELL intent. Allow 1–10,000 whole shares and no more than the current user's owned quantity. No short selling, borrowing, fees, fractional shares, real trades, or AI.
2. In one immediate transaction, recheck quote/ownership, add exact proceeds to cash, remove sold shares and allocated cost basis, append a SELL transaction, store the allocated cost, and record the intent receipt. Reject cash overflow and overselling without any writes. Full sale deletes the empty holding. Preserve BUY behavior and duplicate/concurrent submission protection.
3. Cost allocation is the simulator's average-cost rule: for a partial sale, `allocated_cents = old_total_cost * sold_shares // old_shares`; for a full sale allocate all remaining cost. Remainder cents stay with the remaining holding. Realized result is proceeds minus allocated cost; it can be negative. This is an educational model, not tax accounting guidance.
4. Explicit `init-trading` adds `sale_results(transaction_id PRIMARY KEY/FK, cost_basis_cents nonnegative integer)` while preserving receipts and the original five tables. Missing required sale storage means safe 503. Failed sale-result/receipt insertion rolls back cash, holdings, and transaction.
5. Replace History's placeholder with only the current user's transactions, newest first by timestamp then ID. Show type, fictional symbol, whole shares, execution price, total, UTC time, and realized result for sales with saved cost. Later quotes never rewrite past prices. A legacy sale without a cost record displays “Unavailable”, never invented profit.
6. Filter History with optional BUY/SELL and uppercase symbol; paginate 20 records at a time with bounded positive page numbers, preserved filters, and clear empty state. Invalid filters/pages return 400. User-ID/query attempts never change ownership. Reads never mutate records. History remains usable for empty accounts before trading setup; legacy rows are readable with unavailable cost marked honestly.
7. Use semantic transaction cards and labeled filter controls, retaining notices, escaping, keyboard focus, and responsive behavior. Detail/Portfolio copy must acknowledge working buys/sells/history. No profit dashboard yet.
8. Define tests before implementation: partial/full sale, basis remainder conservation, loss/gain, replay, wrong-side intent, concurrent overselling, overflow, rollback, missing quote, privacy, immutable historical price, ordering, filters/pages, empty/legacy history, and existing regressions. Write a beginner lesson.

## Superseded expectations

Only History's placeholder/no-transaction-display rules and stale selling copy change. The basic three-column Portfolio holding list stays intact until the next dashboard increment. Account and schema-compatibility protections remain.

**Execution:** Implemented after the plan and validated failing tests. Final full suite: **497 passed in 23.16s** on 2026-11-02. [Lesson](../lessons/0008-selling-history-walkthrough.md) saved. Browser verification remains for the final integrated checkpoint.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
