# Week 11 — Explain a price pattern with visible rules

## What we built

Learn now introduces a five-sample trend explainer. Open a fictional stock's detail page and select **Explain … sample pattern**. You can use it without logging in because it analyzes public teaching prices, not a private portfolio.

The page shows five dated prices, their average, the price change, a pattern label, and the rule that explains that label. Fewer than five samples produces **Not enough samples**, with the real count. It does not fill gaps with guessed values.

This is your first **rule-based analysis** feature. We wrote the rules ourselves. It is not a trained machine-learning model, and it does not predict future prices. That distinction is an important part of presenting the project honestly.

## Start with the arithmetic

ACME's five teaching prices are $116, $118, $120, $123, and $125.

```text
Sum = 116 + 118 + 120 + 123 + 125 = 602
Average = 602 / 5 = $120.40
Overall price change = 125 − 116 = +$9
Percentage change = 9 / 116 × 100 = +7.76%, rounded
```

The four neighboring changes are +$2, +$2, +$3 and +$2. No step decreases, and the newest price is above the average. Our rule therefore returns **Rising**.

This percentage describes the sample price between the first and last observation. It is not your account's return. The feature never reads how much cash or how many shares you own.

## Why it is called a moving average

Imagine a picture frame that fits exactly five numbers. If a sixth, newer sample arrives, slide the frame one place: drop the oldest and include the newest. The average changes because the selected group changes.

The window includes the newest sample. These are five observations, not necessarily five consecutive days. The saved UTC timestamps tell you the actual period. Our normal dataset stays frozen until an explicit import; refreshing the page does not create another sample.

## The rules are small enough to explain

| Pattern | Rule |
| --- | --- |
| Flat | All five prices are equal. |
| Rising | No neighboring step decreases, and the newest price is above the exact average. |
| Falling | No neighboring step increases, and the newest price is below the exact average. |
| Mixed | Both increases and decreases occur. |

Zero-change steps are allowed for Rising and Falling; there must still be an actual increase or decrease somewhere. For example, 100, 100, 101, 101, 102 is Rising under our rule.

Consider 100, 130, 90, 110, 120. The final price is higher than the first, but the steps include a fall from 130 to 90. The result is **Mixed**, even though the overall price change is +20%. Similarly, 100, 120, 80, 100, 100 is Mixed rather than Flat: ending where you started does not mean nothing changed along the way.

## Follow the code from a click to the page

1. A browser opens `/learn/ACME`. Flask calls `trend_detail()` in [app.py](../../app.py).
2. The route calls `load_trend('ACME')` in [trends.py](../../trends.py).
3. The loader validates the symbol and opens the existing database read-only. A read transaction keeps the company's name and quote records in one consistent snapshot.
4. It selects at most five quotes using saved time descending, then reverses the small list so the oldest selected sample comes first.
5. It passes those dictionaries to `analyze_samples()`, which checks inputs, performs arithmetic, and returns another dictionary containing facts and a label.
6. [trend.html](../../templates/trend.html) places those results into HTML. The existing CSS arranges cards and tables for a phone or desktop.

The separate [learn.html](../../templates/learn.html) introduction needs no database query. It can explain the method even before storage has been initialized.

## Read the Python in small pieces

`samples` is a **list**: an ordered collection. Each item is a **dictionary**, pairing a name such as `price_cents` with a value. The function copies each input dictionary so its result cannot accidentally change the caller's input.

```python
prices = [sample['price_cents'] for sample in saved]
```

This list comprehension means: “For each saved sample, take its price and put it in a new list.” It produces values such as `[11600, 11800, 12000, 12300, 12500]`. The values are cents, not dollars.

The neighboring-change expression subtracts `prices[index - 1]` from `prices[index]`. List positions start at zero; `prices[-1]` means the final item. With five prices, there are four neighboring pairs.

`all(change >= 0 for change in changes)` asks whether every step is zero or positive. `if`, `elif`, and `else` then choose exactly one label. The fixed `REASONS` dictionary supplies the factual explanation for that label.

`analyze_samples()` is a **pure function**: it reads its input and returns an answer without opening a database, making a request, or changing saved records. That makes it easy to test with a small list.

## Why exact comparisons matter

For $99.99, $100, $100, $100, $100, the exact average is $99.998. The page rounds it to $100.00. The latest price also displays as $100.00, but it is slightly above the unrounded average.

Comparing the displayed strings would lose that distinction. Instead, the code compares `5 × latest_price` against `sum_of_prices`. Multiplying both sides by five removes the division without changing which side is larger. All amounts stay integer cents during classification.

For displaying the average, `divmod(total, 5)` gives whole cents and a remainder. A remainder at least half of five rounds upward. The existing `format_percent()` helper from Week 9 handles percentage rounding and avoids negative zero. Formatting changes the display, never the saved price.

## What happens when something is wrong?

- Zero to four valid samples: a normal page explains how many are available; result fields stay `None`, meaning unknown/not calculated.
- Invalid input to the calculation function: it raises `ValueError`, making a bad assumption visible to the calling code or test.
- Unknown/malformed stock symbol: the safe 404 page.
- Missing/incompatible storage or damaged selected records: the safe 503 page. The app does not repair or replace records during a page visit.

No request here imports quotes or creates storage. Incomplete data and invalid data are different situations: a short valid history is expected; corrupt saved facts require an error.

## What changed in the database?

There are still eight tables. We added two older quotes for each existing fictional stock, bringing the bundled dataset from nine quotes to fifteen. The old nine rows were preserved.

The latest bundled prices remain ACME $125, BRAVO $80, and CEDAR $50. Adding older history does not change those current execution prices. A fresh backup was verified before the explicit import; all pre-existing rows and latest quote IDs/prices were compared afterward. The [verification record](0011-verification.md) contains the actual results.

## How we tested it

The specification was approved, then the [implementation/test plan](../plans/0011-explainable-trends-plan.md) was written. New tests and the two deliberately revised historical expectations first produced **61 failures and 61 passes** before feature implementation. The failures showed missing behavior, not a broken test collection.

The final full suite passed **591 tests in 24.07 seconds**. The 64 new Week 11 cases include hand-calculated examples, rounding, invalid inputs, incomplete data, privacy, newest-five selection, consistent snapshots, and safe quote imports. Two earlier expectations changed: Learn is no longer a placeholder, and the bundled quote count is now fifteen.

During verification, one label capitalization was corrected and the homepage's existing educational-insight wording was restored while accurately describing the new explainer. No tests were skipped or marked as expected failures. Browser checks used a separate database and included phone layouts, long names, very large values, and keyboard focus.

## Your small tasks

1. Open [ACME's explanation](http://127.0.0.1:5051/learn/ACME). Recalculate $120.40 and +7.76% on paper, then compare.
2. Open BRAVO and CEDAR. Explain why their labels are Falling and Flat without just reading the labels aloud.
3. Predict the label for 100, 120, 110, 130, 140. Explain which single fall prevents Rising.
4. Read `analyze_samples()` from top to bottom. Point to input validation, the insufficient-data return, arithmetic, classification, and result construction.
5. Run `python -m pytest tests/test_trends.py -q`. Choose one arithmetic test and one route test. Explain why they test different layers.
6. Explain why the read snapshot is like one photograph of a record book, rather than combining pages photographed before and after an edit.
7. Practice saying: “My explainer applies rules I wrote to five saved fictional prices. It shows its evidence. It is not a trained prediction model and gives no trading recommendation.”

Your exercises remain for you to complete. [The Week 11 HTML guide](../../tradesim-week-11-guide.html) provides a shorter visual study companion. Week 12's broader educational insight generator has not been built.
