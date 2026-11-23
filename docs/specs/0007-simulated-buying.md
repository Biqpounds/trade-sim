# Specification 0007 — Week 7: simulated buying

**Authority:** Owner's 2026-11-01 instruction to proceed step by step through Week 10 without replies. Document not separately reviewed. Week 6 automated checkpoint passed before this document.

## Visible result and scope

A signed-in learner opens `/buy/<symbol>`, sees a fictional saved price, its timestamp, available cash, and a whole-share quantity field. Submitting a valid CSRF-protected form buys practice shares using fake money. Public stock details offer a Buy with virtual cash link; guests are asked to log in. No sell form yet, external orders, fees, borrowing, fractional shares, or AI.

## Acceptance rules

1. Only the verified current user can buy. GET is read-only. POST requires authentication, valid CSRF, a valid signed form intent, a saved stock and quote, and 1–10,000 ASCII whole shares. Reject empty, negative, decimal, whitespace, exponent, and oversized quantities with clear field/form feedback.
2. The signed intent binds user, BUY side, symbol, quote ID, and a random nonce; it expires after 15 minutes. Never trust posted price, balance, or user ID. A newer quote makes the form stale: reject with 409 and ask the learner to review a fresh form. No quote means no executable form.
3. Inside one `BEGIN IMMEDIATE` transaction, re-read account, latest quote, and holding. Calculate exact integer total, check available cash and signed-64-bit storage bounds, decrease cash, insert/add holding shares and total cost basis, append an immutable BUY transaction, and save the nonce receipt. Commit all or roll back all. Insufficient cash and arithmetic/storage failures never leave partial records.
4. Replaying the same successful form cannot buy twice, including concurrent requests. A database receipt ties that nonce to its user and committed transaction; the replay redirects safely without another write. A fresh form is a new intentional order. Successful POST redirects 303 to Portfolio, so refreshing the result is a read.
5. Add a separate `trade_receipts` extension table through explicit, idempotent `init-trading`; do not rewrite the original five tables. Refuse incompatible extension definitions. No setup on requests; absent extension gives safe 503 for trading while existing read-only pages still work. This extension is included in backups and tests.
6. Preserve safe errors, HTML escaping, no-store, request-size rules, logout, private ownership, and existing cash formatting. Portfolio links to Stocks and stops saying buying is unavailable, but selling, valuation, and AI remain future work this week.
7. Tests cover successful new/additional holding, exact-cash purchase, invalid amounts, insufficient cash, missing/changed quotes, tampered/expired/cross-user intent, CSRF, repeated and concurrent submissions, overflow, forced failure rollback, GET no-write, initialization preservation, and prior regressions. Fixtures never trade in the main database. Explain atomicity and duplicate-submit protection in a lesson.

## Completion record

Implemented after plan and failing-test validation. **475 tests passed in 22.97s** on 2026-11-02. [Plan](../plans/0007-simulated-buying-plan.md) records the two corrected test arrangements; [lesson](../lessons/0007-buying-walkthrough.md) explains actual code. Final browser checks follow Week 10.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
