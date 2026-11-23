# Plan 0009 — Portfolio dashboard

1. Add `tests/test_valuation.py`; update the one obsolete Portfolio future-feature-copy assertion. Keep the basic `load_portfolio` unit tests and its SELECT contract intact. Validate failing tests before source edits.
2. Add `valuation.py` with pure exact-money/percentage helpers, `calculate_values(cash, positions, realized)`, and `load_dashboard(user_id)`. Begin a read transaction on the reused read-only connection before calling the basic loader; obtain cost basis, latest quote per symbol, and aggregate sale results in that same snapshot. Missing values propagate as None.
3. Keep pure arithmetic separate from SQL. Python integers handle aggregate values beyond SQLite's single-value range. The percentage helper works in hundredths of a percent with integer half-up rounding. Do not redefine the old cash formatter's input limits.
4. Route Portfolio through the snapshot loader, retaining the missing-user redirect. Extend `portfolio.html` with metric cards, position cards, and labeled native meters. Keep the existing three-column holdings table for continuity. Add focused dashboard CSS, update stale homepage text, and include the module in subprocess copies.
5. Run focused/full tests, write a lesson separating cash/value/realized/unrealized, record the actual results, then begin Week 10. Inspect all new cards/meters at the planned narrow/wide viewports in the final browser pass.

Tests map to spec: query/isolation/snapshot/no-write → 1; numeric scenarios/routes → 2; None propagation → 3; exact large values/rounding → 4; semantic HTML and browser checks → 5; full regression → 6; lesson/test record → 7.

**Execution:** New red baseline: **15 failed in 0.44s**. During verification, corrected WAL fixture lifetime and scoped one additional, explicitly superseded no-cost-basis assertion to the original simple holdings table. Focused dashboard/basic-portfolio run: **61 passed in 1.88s**. Full suite: **512 passed in 23.42s** on 2026-11-02. [Lesson](../lessons/0009-dashboard-walkthrough.md) delivered. No main database writes; final browser verification remains.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
