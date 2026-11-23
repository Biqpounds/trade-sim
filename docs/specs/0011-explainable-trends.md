# Specification 0011 — Week 11: explainable sample-price trends

**Status:** Approved by the owner (“Approve”) on 2026-11-02.  
**Written:** 2026-11-02.  
**Current working checkpoint:** Week 10; 527 passing tests in the recorded final run.  
**Authority:** The owner approved this specification after reviewing its proposal. Proceed within its scope in the requested SDD order: write the plan, define and validate pytest tests, then implement. This records specification approval, not separate review of the plan or code.

## 1. What we are building

Add a small educational trend explainer that describes the **five latest saved fictional prices** for a stock. It will show the exact input prices, a five-sample simple moving average, the overall percentage change, a pattern label, and a short explanation of the rule that produced it.

This is a **rule-based educational analysis feature**. A person writes its rules; it does not train a machine-learning model, learn from users, use a language model, or predict a future price. Describing these distinctions accurately is part of the lesson.

The learner should be able to point to every number and explain why the program gave its result. The existing virtual trading, private account information, and leaderboard behavior remain intact.

## 2. Why this is the next step

Weeks 6–10 supplied saved prices and working practice trades. Week 11 introduces the input → calculation → classification → explanation sequence without adding an external service. A **classification** simply places an input into a named category according to rules.

A moving average is the average of a fixed-size window of observations. When a newer sample is saved, the window moves forward: include that new sample and drop the oldest of the previous five. These are **five samples**, not necessarily five days. The page must show their dates rather than assuming regular spacing.

## 3. User stories

- As a learner, I can open Learn and understand the difference between describing saved data and forecasting the future.
- As a learner, I can select a fictional stock from Stocks and open its explanation without creating an account.
- As a learner, I can see the prices, formula, rule, and date range behind a label so I can reproduce the answer with a calculator.
- As a learner, I get an honest insufficient-data message when the program cannot apply its rule.
- As a student presenting this project, I can explain what this rule-based feature does and what it cannot do.

## 4. Scope boundaries

Included: a Learn introduction, a public explanation page for each existing stock, one fixed five-sample method, short factual rule explanations, six additional older teaching samples, and beginner documentation.

Deferred: a chatbot, external AI API, model training, live prices, price predictions, personalized suggestions, confidence scores, buy/sell signals, automatic trading, a configurable analysis window, downloadable reports, and the broader Week 12 educational-insight generator. No new database table, dependency, credential, scheduled job, or public deployment is required.

## 5. Acceptance requirements

### T11-1 — Pages and navigation

1. `GET /learn` becomes a working introductory page with heading **Learn**. Explain the five-sample method, the meaning of a moving average, and its limitations. Provide a clear link to Stocks to choose a company. This introduction must still work for a guest without initialized database storage.
2. `GET /learn/<symbol>` is a public, read-only explanation page for a known fictional stock. Its heading and title identify the symbol. Use the same uppercase ASCII symbol convention as existing stock-detail pages.
3. Every stock-detail page links to its explanation, including when it has insufficient samples. The explanation links back to that stock's detail and to Learn.
4. Keep the six main navigation destinations. Learn is the only current navigation destination on `/learn` and `/learn/<symbol>`; Stocks remains current on stock-detail/Buy/Sell pages.
5. Explanation pages must not offer a recommended trade or automatically initiate one.

### T11-2 — Input facts and consistent reading

1. Read company identity and its latest **up to five** saved quotes in one consistent read snapshot. Use saved UTC timestamps to select the newest samples, never insertion order. Present the selected window oldest to newest.
2. Use only that symbol's data. Ignore older samples outside the selected window when calculating its current result. Irregular time gaps are permitted and remain visible.
3. Validate the selected prices as positive integer cents within the existing SQLite stored-integer limit. Booleans, floating-point numbers, zero, negatives, and malformed values are invalid inputs. Selected timestamps must be valid canonical UTC timestamps, with no duplicate time within the selected window.
4. Fewer than five valid samples gives a normal 200 page stating **Not enough samples** and showing the available count, such as “3 of 5 required samples available.” Show any available dated prices; do not invent missing ones or display a partial-window average, change percentage, or trend label. Zero samples is also a supported state.
5. Identical inputs produce identical analysis. Page visits must not save analysis records, import prices, change account balances, or otherwise mutate the database.

### T11-3 — Exact calculations

Let `p1` through `p5` be the selected prices in chronological order, all in cents. Compute:

```text
sample sum = p1 + p2 + p3 + p4 + p5
five-sample simple moving average = sample sum / 5
overall price change = p5 − p1
overall percentage change = (p5 − p1) / p1 × 100
step changes = p2 − p1, p3 − p2, p4 − p3, p5 − p4
```

The average **includes the newest sample**. This definition must be visible; it is not a comparison with five earlier prices excluding the latest.

Retain exact integer arithmetic for sums, differences, comparisons, and intermediate money calculations. Python can represent a sum larger than a single SQLite stored integer; five individually valid large prices must not overflow the analysis.

Display the average as virtual USD rounded half-up to the nearest cent, and percentage change rounded half-up to two decimal places. Negative changes must keep a minus sign; zero must not appear as negative zero. Label percentage change as the **sample price change**, not the user's portfolio return.

For an exact latest-versus-average comparison, compare `5 × p5` with the sample sum. Classification must use this unrounded comparison. Explain that rounded display amounts can look equal even when the underlying average differs by a fraction of a cent.

### T11-4 — Visible classification rules

Evaluate these rules in this order. The threshold for an individual step is zero cents: a zero change is allowed in a rising/falling sequence, but a reversal is not.

| Label | Required evidence |
| --- | --- |
| **Flat** | All five selected prices are exactly equal. |
| **Rising** | Every step change is zero or positive, and the newest price is strictly above the exact five-sample average. At least one increase therefore exists. |
| **Falling** | Every step change is zero or negative, and the newest price is strictly below the exact five-sample average. At least one decrease therefore exists. |
| **Mixed** | None of the rules above holds; the selected sequence contains increases and decreases. |

Also show whether the newest price is above, below, or equal to the exact average. This comparison alone must not determine the pattern label. A mixed sequence can end above its average or at its starting price.

Do not call these categories universal market definitions or claim that other methods would necessarily agree. They are the stated rules of this small classroom feature.

### T11-5 — Explain the evidence on the page

For a complete window, display:

- The fictional stock's symbol and company name.
- A clear **Rule-based explainer · five saved samples** label.
- All five input prices and UTC timestamps in chronological order.
- The first and latest timestamp, latest price, average, overall price change, and percentage change, with clear units.
- The pattern label and a short factual reason tied to its rule. For example: “None of these four steps decreased, and the latest sample is above the five-sample average.”
- The formula and definitions, with enough detail to reproduce the result without reading Python.

For Mixed, explain that both increases and decreases occur within the selected window. For Flat, say that all five prices are equal. For incomplete data, explain only the missing-sample requirement and show the available facts.

### T11-6 — Honest educational language and privacy

1. Always display **Fictional sample data — not live market prices.** Retain the shared educational-use/no-real-trades notices.
2. Explain that these labels describe the selected saved observations and do not predict future prices or give a reason to buy or sell. Frozen or sparse samples cannot establish a real market trend.
3. Use fixed factual wording connected to calculated results. No promises, trading recommendations, personalized advice, certainty about the future, or invented confidence/probability scores.
4. The analysis uses public fictional company/quote facts only. It does not use or expose cash, holdings, trade history, passwords, or leaderboard membership. Existing signed-in account controls may still show the current visitor's nickname.
5. No outside network calls or user-data transmission are introduced. No AI key or account is requested.

### T11-7 — Supply five samples without moving existing trade prices

The bundled dataset currently contains three samples per stock, dated January 3–5, 2026 at 12:00 UTC. Add these six **older** fictional records to the bundled dataset after approval and test definition:

| Symbol | 2026-01-01T12:00:00Z | 2026-01-02T12:00:00Z | Existing latest, unchanged |
| --- | --- | --- | --- |
| ACME | 11,600 cents ($116) | 11,800 cents ($118) | 12,500 cents ($125), Jan 5 |
| BRAVO | 8,400 cents ($84) | 8,300 cents ($83) | 8,000 cents ($80), Jan 5 |
| CEDAR | 5,000 cents ($50) | 5,000 cents ($50) | 5,000 cents ($50), Jan 5 |

Preserve all nine existing bundled records exactly. Use the existing explicit `load-sample-quotes` command; do not import during application startup or a web request. Identical existing rows remain unchanged, and conflicting rows must retain the existing atomic refusal behavior.

A fresh initialized sample database will contain 15 quotes. The three existing latest bundled prices remain unchanged, so this historical backfill does not itself change current trade prices or valuations. Do not overwrite any newer or unrelated user-saved quotes.

Before importing into the main database during implementation verification, create and verify a fresh backup. Confirm existing records are preserved afterward. If a conflicting historical quote exists, preserve it, report the conflict, and demonstrate the feature using isolated test data rather than silently replacing records.

### T11-8 — Error and regression behavior

- Unknown or malformed symbols return the existing safe 404 response.
- A valid known-symbol explanation requires compatible existing storage; missing/incompatible storage or invalid selected saved facts return a safe 503. Do not show a traceback or fabricate a result.
- The public Learn introduction does not depend on storage. Existing global account/session error behavior remains unchanged.
- The new explanation endpoint does not accept POST mutations; unsupported methods return the existing 405 behavior.
- Retain HTML escaping, HTML no-store headers, semantic headings/table captions, visible keyboard focus, and readable layouts at 320 × 568 and 1280 × 800. Meaning must not depend on color alone.
- Account access rules, CSRF, signed trade forms, duplicate protection, cost allocation, private history, dashboard formulas, and optional leaderboard membership retain their current contracts.

## 6. Observable acceptance examples

These are expected outcomes, not tests already written or run. Dollar amounts below represent exact integer-cent inputs.

| Selected prices, oldest → newest | Expected result |
| --- | --- |
| $116, $118, $120, $123, $125 | Rising; average $120.40; latest above average; change +$9.00; +7.76% |
| $84, $83, $82, $81, $80 | Falling; average $82.00; latest below average; change −$4.00; −4.76% |
| $50, $50, $50, $50, $50 | Flat; average $50.00; latest equals average; zero change |
| $100, $130, $90, $110, $120 | Mixed; average $110.00; latest above average; +20.00% overall change does not make the sequence Rising |
| $100, $120, $80, $100, $100 | Mixed; average $100.00; latest equals average; zero overall change does not make the sequence Flat |
| $100, $100, $101, $101, $102 | Rising; zero-change steps do not count as reversals |
| $99.99, $100, $100, $100, $100 | Rising; average displays $100.00 but exact latest price is above the unrounded average |
| Zero, one, two, three, or four valid samples | Not enough samples; truthful count; no computed classification or five-sample metrics |
| More than five samples, saved out of order | Select the five newest by saved time; exclude older prices from this analysis |
| A malformed selected price or timestamp | Safe unavailable/error outcome; no misleading calculation and no database changes |

Further required verification covers five descending prices with repeated values, large valid integer prices, correct half-up formatting, irregular sample dates, public-page privacy, symbol escaping, missing/incompatible storage, no implicit initialization/import, unchanged data after repeated reads, and preservation of pre-existing rows when the six older samples are imported.

## 7. Learning outcomes and handoff

The finished lesson must explain lists, neighboring values, sums/averages, percentages, conditional rules, pure calculations, database ordering, and the difference between rule-based analysis and a trained model. Include the actual files/functions once they exist, a worked example, and short exercises:

1. Calculate ACME's five-sample average by hand and explain its label.
2. Create a mixed sequence on paper that ends above its average. Explain why the overall change alone is insufficient.
3. Predict what should happen with only four samples, then inspect that behavior in a temporary test.
4. Read a unit test and an integration test and explain what each checks.
5. Explain why a label describing historical samples is not a prediction or trade instruction.

Update the project README/status and extend the learning guide with the implemented Week 11 behavior after verification, preserving historical Week 10 evidence. Record actual test and browser results; do not claim exercises were completed by the student.

## 8. Definition of done and approval gate

Completion requires an approved specification, a subsequent implementation/test plan, pytest unit/integration tests defined and validated against the unimplemented feature, implementation that satisfies the requirements, a passing full regression suite, a disposable-data browser check, preserved main records, and the beginner walkthrough.

**Approval record:** The original draft stopped before planning or implementation. The owner subsequently replied “Approve.” The next stage is documented in [plan 0011](../plans/0011-explainable-trends-plan.md); execution evidence will be recorded there as it happens.

**Completion record, 2026-11-02:** Implemented after the plan and validated failing tests. Final full suite: **591 passed in 24.07s**. Guest browser navigation, all labels, incomplete data, phone/desktop layouts, large values, and keyboard focus were checked with a separate database. Main storage was backed up before adding only the six approved older quotes; existing records and latest prices were preserved. See the [walkthrough](../lessons/0011-trends-walkthrough.md), [verification evidence](../lessons/0011-verification.md), and [HTML guide](../../tradesim-week-11-guide.html). No Week 12 feature was added.
