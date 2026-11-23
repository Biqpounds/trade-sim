# Plan 0007 — Buy with virtual cash

1. Define `tests/test_buy.py` using isolated accounts, quotes, and a future `init-trading` command. Extract the intent field by name (the page also has logout CSRF). Validate expected failures before creating application code.
2. Add `trading.py`: explicit extension setup/checking, `parse_shares`, timed signed intents, a `TradeError` with safe message/status, read-only form loading, and `execute_trade(user_id, symbol, side, quantity, intent)`. Initially support BUY only. Use existing `itsdangerous` supplied with Flask, no new package.
3. `trade_receipts(token PRIMARY KEY, user_id FK, transaction_id UNIQUE FK)` provides durable duplicate detection. Authenticate the signed payload before reading its nonce. Begin an immediate write transaction, check receipt first, then latest quote/balance/holding, and record every change together. Let raised errors exit the context to roll back.
4. Add `/buy/<symbol>` in `app.py`, protected by existing login guard and CSRF. `trade.html` shows price/date/available cash, quantity and error summary. Link from detail/Portfolio; update only stale buying copy. Keep the separate read-only Week 5 loader contract unchanged.
5. Update copied-module lists for subprocess tests. Run focused and full tests; record results before Week 8. Later final setup uses a verified backup before explicit extension creation in the main database, with no automated trades there.

Requirement map: input/auth/intent tests → 1–2; success/overflow/rollback/concurrency → 3–4; extension tests → 5; navigation/privacy regressions → 6; lesson and test record → 7. Browser checks accompany the final disposable end-to-end demo.

**Execution:** Before implementation, **27 failed in 0.50s**, all for absent trading behavior. First focused verification: 25 passed, 2 failed because the guest test shared the signed client and the expiry test also aged the session signer. Corrected those arrangements without relaxing assertions. Final full suite on 2026-11-02: **475 passed in 22.97s**. [Lesson](../lessons/0007-buying-walkthrough.md) saved. No trades or schema changes performed in the main database at this checkpoint. Browser verification remains scheduled for the combined Week 10 check.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
