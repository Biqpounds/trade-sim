# Specification 0009 — Week 9: portfolio value and profit/loss

**Authority:** Ongoing owner instruction to complete through Week 10 without replies; written after Week 8 passed, 2026-11-02. No separate document-review claim.

## Outcome and formulas

Extend the private Portfolio with a dashboard using saved fictional quotes. Keep exact cash and the basic holdings list. Clearly label all valuation as sample-based, not a real-money value.

- Holding value = shares × latest saved sample price.
- Unrealized result = holding value − remaining total cost basis.
- Realized result = sum of saved sale proceeds − their saved allocated costs.
- Total virtual value = cash + all holding values.
- Change since starting cash = total virtual value − 1,000,000 cents.
- Return since start = change / 1,000,000 × 100 percent; display two decimals using integer half-up rounding.

## Acceptance rules

1. Read one consistent database snapshot of the current account, holdings, current quotes, and historical sale costs. No writes, no other-account data, no cached balance. Preserve guest/session/error rules and the basic Week 5 helper's public contract.
2. Show cash, total virtual value, overall change/return, realized and unrealized results, and remaining cost basis. Each owned position shows saved price/date, value, remaining cost, and unrealized result. Use signed results so losses are unmistakable; labels carry meaning without relying on color.
3. If any owned symbol lacks a quote, mark its value and all affected totals/return “Unavailable”. Show cash and known rows normally, with an explanation. Never treat missing prices as zero. If a legacy sale lacks saved cost, realized total is unavailable independently of current valuation. A database/query failure remains a safe 503.
4. Use Python integer arithmetic, not floating-point money or SQLite SUM products that can overflow. Valid aggregate display values can exceed the maximum single stored integer. Keep the earlier stored-cash formatter's validation contract; add a separate aggregate display formatter. Percentages use exact integer rounding.
5. Include a simple accessible allocation visual for cash and known positions when the full value is available and positive. Text labels and percentages accompany native meters; no JavaScript required. Empty/zero/missing-data states remain understandable. Cards, long values, and tables must fit 320 × 568 and 1280 × 800.
6. Preserve trading, immutable history, CSRF, no-store, notices, and price source labels. Update stale Portfolio/home text. AI remains later. No schema or new dependency this week.
7. Define tests before implementation for empty/new accounts, gains/losses, partial sales, totals/percentages, missing quotes/cost, large integers, isolation, snapshot consistency, no writes, and prior regressions. Write a high-school-level lesson with arithmetic examples.

## Deliberate supersession

Week 5's ban on quote/valuation/profit display applies only to its historical checkpoint and basic loader; this increment now permits those private fields. Public pages still never show private portfolio data. The new dashboard must not silently change existing test contracts unrelated to this expansion.

**Execution:** Implemented after plan and failing tests. Full suite **512 passed in 23.42s**, 2026-11-02. [Lesson](../lessons/0009-dashboard-walkthrough.md) saved. Browser verification follows Week 10.

**Week 10 follow-up:** The combined browser checks and main-database backup/setup are now complete. See the [observed verification record](../lessons/0010-browser-verification.md). Final regression suite: **527 passed in 24.19s** on 2026-11-02. The earlier figures above remain historical checkpoints.
