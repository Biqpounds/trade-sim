# Week 9 — Portfolio value and profit/loss

## What we built

Portfolio now explains what your virtual account contains and how its saved sample values compare with its costs. Cash remains visible on its own. Metric cards show total virtual value, change/return since starting, realized and unrealized results, and remaining cost basis. Position cards show the exact sample date and price used. A labeled meter chart shows allocation between cash and holdings.

## Work through one example

Start with $10,000. Buy three ACME shares at $125 each: cash becomes $9,625 and total cost basis is $375.

In a temporary teaching scenario, a later sample becomes $150. Sell one share. Proceeds are $150, allocated cost is $125, and realized result is $25. Cash becomes $9,775. Two shares remain with $250 of cost basis.

Those two shares have sample value 2 × $150 = $300. Their **unrealized** result is $300 − $250 = $50. Total virtual value is $9,775 + $300 = $10,075. Change since starting is $75, and return is $75 ÷ $10,000 × 100 = 0.75%.

The $25 realized plus $50 unrealized results explain the $75 overall change for this normal account journey. Manually prepared legacy records may not form a complete journey, so the program does not claim that identity always holds for arbitrary edited data.

## The terms matter

| Label | Question it answers |
| --- | --- |
| Virtual cash | How much pretend money is currently unspent? |
| Remaining cost basis | What virtual cost belongs to the shares still held? |
| Sample value | What do those shares amount to at the latest saved teaching price? |
| Unrealized result | How does that current sample value compare with remaining cost? |
| Realized result | What result was recorded by completed sales? |
| Total virtual value | What is cash plus all current holding values? |
| Return since start | How large is the total change relative to the common $10,000 start? |

A missing sample price is not zero. If one holding has no quote, affected totals and return say “Unavailable”. Cash and any known position values remain readable. A legacy sale with no saved allocated cost makes realized result unavailable, independently of current valuation.

## How the code works

`load_dashboard()` opens a **read transaction** and then calls the original basic portfolio loader. Cost basis, quotes, and sale results are read inside that same transaction. This gives the page one consistent snapshot, like taking one photograph of the record book rather than combining photographs taken before and after a trade.

The basic Week 5 `load_portfolio()` contract remains unchanged. It still returns only saved cash and the simple owned-holdings list. The new loader adds a separate `dashboard` dictionary for additional calculations.

`calculate_values()` is a pure function. It copies the position dictionaries, multiplies shares by prices, adds totals, and propagates unknown values as `None`. It does not connect to a database or change records. Its inputs and outputs can therefore be checked with small arithmetic examples.

Python integers can represent large aggregate results. A single SQLite balance has a storage limit, but adding or multiplying valid holdings for display may exceed that limit. `format_value()` handles these calculated amounts exactly. The original `format_usd_cents()` still validates stored cash; we did not silently change its rules.

Percentages are calculated as integer hundredths of a percent. Half-up rounding means 3.125% becomes 3.13%. No intermediate money value becomes a floating-point number. Display rounding never changes a saved balance.

## The visual chart

Each native HTML `<meter>` has a text label and percentage. Cash and holdings divide the total virtual value. Independent percentage rounding can make displayed labels add to 99.99% or 100.01%; exact money totals remain unchanged. The chart is omitted when total value is zero or incomplete.

CSS arranges metric cards into columns when space permits and one column on a phone. Large numbers and names wrap. A negative sign and written labels explain losses without requiring someone to distinguish red from green.

## Files and evidence

- [valuation.py](../../valuation.py): pure arithmetic and snapshot loading.
- [portfolio.html](../../templates/portfolio.html): cash, metrics, holdings, position details, and allocation.
- [test_valuation.py](../../tests/test_valuation.py): exact examples, large integers, missing data, isolation, and a concurrent-change snapshot check.

The new tests initially had **15 expected failures in 0.44s**. Verification also identified a historical no-cost-basis assertion that this specification deliberately supersedes; it now checks the original simple table rather than banning the new cards. The snapshot test keeps a SQLite WAL connection open while another connection changes temporary records, so this runtime's read-only connection can use the journal correctly. Full results are in [plan 0009](../plans/0009-portfolio-dashboard-plan.md).

## Small tasks

1. Recalculate the three-share example without looking at the answers.
2. Explain why selling one share does not make all of a position's gain “realized”.
3. Find the `None` checks in `calculate_values()`. Explain why missing quotes must not disappear from a total.
4. Run `python -m pytest tests/test_valuation.py -q`. Describe the snapshot test in ordinary language.
5. Compare cash and total virtual value on your page after a practice purchase. Explain why buying at the same saved price moves value from cash into holdings without immediately creating a gain.

The normal dataset remains frozen; the changing-price example is exercised in temporary tests. No AI or prediction is added this week. These measurements will later provide explainable inputs for educational insights.
