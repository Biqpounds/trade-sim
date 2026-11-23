# Plan 0008 — Selling and history

1. Write `tests/test_sell_history.py`, update only History's superseded placeholder checks, and validate failures against Week 7. Use existing buy helpers to arrange real purchases in temporary storage.
2. Extend `trading.py` with `SALE_SCHEMA`, explicit setup checks, and a pure `allocate_cost` helper. Keep the shared lock/intent/receipt flow; split only the BUY/SELL balance/holding calculation. Insert each sale's allocated cost inside the same transaction.
3. Add `history.py` to load owned transaction rows with bound filters and `LIMIT 21 OFFSET ...`, returning 20 plus a next-page flag. If optional sale storage exists, validate it and join saved cost; otherwise display legacy cost as unknown. Use no browser-supplied owner. Add copied-module entries.
4. Add a SELL route sharing trade rendering, correct the submit wording, and link from stock details. Replace History with `history.html` containing accessible filter controls and transaction cards, not a wide six-column phone table.
5. Run targeted and full tests, explain average-cost allocation with a three-share example and rounding remainder, record actual results, then begin Week 9. Browser checks follow the final integrated checkpoint.

Tests map directly to requirements: sell/basis/lock/replay/error cases → 1–4; privacy/history/filters/legacy/immutable-price cases → 5–6; structure/previous-page regressions → 7; lesson and recorded red/green results → 8.

**Execution:** New tests: **23 failed in 0.60s** before implementation; revised empty-history assertion also failed as expected. Focused buy/sell run: **50 passed in 0.90s**. Full suite: **497 passed in 23.16s** on 2026-11-02. [Lesson](../lessons/0008-selling-history-walkthrough.md) delivered. No automated main-database trades. Browser verification deferred to the Week 10 walkthrough.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
