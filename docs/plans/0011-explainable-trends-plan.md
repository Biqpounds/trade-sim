# Plan 0011 — Five-sample trend explanations

**Specification:** [Approved 0011](../specs/0011-explainable-trends.md).  
**Authority:** Owner approved the specification on 2026-11-02. Follow the user's stated sequence: plan → pytest definition and validated failures → implementation. This plan is not claimed to be separately user-reviewed.  
**Status:** Completed after the recorded test-first sequence; see execution record below.

## 1. Three small parts

1. **Read facts:** a database loader finds a stock and its five newest samples. One read transaction keeps the company's name and quotes from the same snapshot.
2. **Calculate:** a pure function receives sample dictionaries and returns a result dictionary. “Pure” means that it changes no saved data and gives the same answer for the same input.
3. **Explain:** a template displays those facts, the rule, and its limitations. It does not calculate trade prices or tell the learner to trade.

Keeping these jobs separate makes the arithmetic easy to check without running a browser or opening a database.

## 2. Planned files and interfaces

| File | Planned responsibility |
| --- | --- |
| `tests/test_trends.py` | New arithmetic, route, snapshot, privacy, and import-preservation checks, written first |
| `tests/test_navigation.py` | Replace only the obsolete Learn-placeholder expectation |
| `tests/test_quotes.py` | Update the bundled quote count from 9 to 15 after defining the new dataset contract |
| `tests/helpers.py`, `tests/test_database.py` | Include `trends.py` in isolated subprocess copies when it exists |
| `trends.py` | Pure `analyze_samples(samples)` and read-only `load_trend(symbol)` |
| `app.py` | Render the Learn introduction and add `GET /learn/<symbol>` |
| `templates/learn.html`, `templates/trend.html` | Introductory lesson and per-stock evidence/explanation |
| `templates/base.html`, `templates/stock_detail.html` | Learn current-section marker and stock-to-explanation link |
| `templates/index.html` | Replace the now-obsolete “insights planned” summary with accurate rule-based wording |
| `data/sample_quotes.json` | Add only the six approved older samples |
| README, phase guide, Week 11 lesson/HTML guide | Actual behavior, small exercises, architecture and verification |

Reuse existing page/card/table styles; change CSS only if an observed layout problem requires it. No dependency or schema changes. Preserve the Week 10 HTML guide as a historical checkpoint and add a focused Week 11 guide linked from current documentation.

`analyze_samples` accepts a list of zero to five dictionaries with `price_cents` and `recorded_at`. It validates actual integer prices and canonical, strictly increasing UTC times, copies its inputs, and rejects invalid values with `ValueError`. More than five inputs or unordered/duplicate times are programmer errors; the loader is responsible for selecting and ordering the window.

Its dictionary includes sample count, required count, copied samples, and nullable result fields. With fewer than five samples, label, average, comparison, price change and percentage remain `None`. Complete results include the exact sum, rounded average cents, label, average relationship, change cents, percentage text and a fixed factual reason. No private-account fields enter this result.

Use integer sums/differences. For average display, divide the sum by five using quotient/remainder and round up when twice the remainder is at least five. Compare `5 * newest_price` with the unrounded sum. Reuse Week 9's tested `format_percent` for percentage rounding, adding a plus sign only for a positive displayed change. Keep zero free of a negative sign.

`load_trend` checks the symbol, opens existing read-only storage, begins a transaction, looks up the company, then selects quotes with `ORDER BY recorded_at DESC, id DESC LIMIT 5`. Reverse this small list for chronological presentation and pass it to the pure function. Unknown stocks give 404; incompatible storage or invalid facts give safe 503. GET never imports or writes.

## 3. Tests before implementation

Use the existing temporary-database fixtures, HTML parser helpers, real session protections, and CLI runner. Import the proposed `trends` module inside individual tests so an absent module produces understandable test failures rather than preventing collection of the entire suite.

| Requirement | Checks and expected evidence |
| --- | --- |
| T11-1 | Learn introduction works without storage; public detail route; stock/detail/back links; one current Learn link; unsupported POST gives 405 |
| T11-2 | Counts 0–4 have no metrics; newest five selected by time despite insertion order; unrelated symbols excluded; irregular gaps accepted; deterministic/non-mutating input and database reads |
| T11-2 snapshot | A controlled external update between the company read and quote read cannot mix old company facts with new quotes; use a temporary WAL database and keep its connection alive |
| T11-3 | Hand-calculated sums, averages, changes; positive/negative half-up percentage cases; no negative zero; near-equal rounded values classified using exact comparison; sum beyond SQLite's stored-integer range |
| T11-4 | Rising, Falling, Flat, Mixed, repeated values, and mixed paths with positive/zero overall change |
| T11-5 | The actual five dated prices, formula, average, percentage label, rule and date range are present; incomplete pages omit complete metrics |
| T11-6 | Fixed factual reasons and limitations for every category; no trade form/action or recommendation in the explanation; public result lacks financial/account fields; company text escaped |
| T11-7 | All nine old sample tuples preserved; six specified tuples added; 15 total; unchanged latest quote IDs/prices after backfill; idempotence; conflict rolls back all inserts; unrelated tables unchanged |
| T11-8 | Malformed/unknown symbols, missing/incompatible storage, invalid selected facts, cache header, shared notices, page structure and prior trading/account regression suite |

Do not generate expected arithmetic by calling the production function. Use explicit examples from the specification. For impossible-to-store values such as Python booleans, test the pure function directly; a focused loader test can inject malformed selected data without weakening the production schema. A separate real-storage fixture can contain an invalid canonical date that passes SQLite's structural checks, to verify the 503 boundary.

For privacy checks, prepare another user's distinctive balance/holding and compare all eight tables before/after reads; the existing five-table helper alone is insufficient to assert extension preservation. Only fixed known table identifiers may be used in test snapshot queries.

Validate collection, then run the new/revised checks against Week 10. Record the actual failures and any already-passing inherited behavior. If a failure is caused by a broken test arrangement, fix that arrangement and revalidate before feature implementation. Do not skip cases or weaken assertions to obtain a green result.

## 4. Implementation sequence after the failing baseline

1. Add pure validation and arithmetic; run focused function tests.
2. Add the read-only snapshot loader and its error handling; run focused loader tests.
3. Add routes, templates and navigation. Display the input table, pattern/reason, latest-versus-average relationship, metric cards, formula and limitations. Keep incomplete states clear and truthful.
4. Append the six older JSON records; retain the existing importer and its conflict behavior. Only the dataset contract's historical count assertion changes.
5. Run all new tests and the full suite. Resolve observed defects before browser verification. Record actual results rather than predicting a final count.

## 5. Browser and main-data verification

Use a disposable SQLite database with sample prices and an isolated loopback preview. Check the Learn → Stocks → stock detail → explanation → back journey as a guest. Inspect Rising, Falling, Flat and a temporary Mixed example, plus a three-sample stock. Verify the displayed rule matches the facts and keyboard focus is visible. Check 320 × 568 and 1280 × 800, long company text and large amounts, and save representative screenshots. Restore the viewport and stop the disposable preview afterward.

Read current main storage before changing it; users may have created accounts since the last checkpoint. Save a verified SQLite backup under ignored `instance/backups/`. Run only the existing explicit sample-import command, compare all pre-existing rows and latest quotes, check integrity/foreign keys, and confirm only the absent approved older samples were added. Preserve any newer/user-defined records. If a conflict exists, do not overwrite it; report it and use the separate demonstration database.

Restart only the owned local app preview if needed, then verify the new public pages. Never register, trade, or join the leaderboard in a main account as part of this feature.

## 6. Explain and finish

Write the Week 11 walkthrough with a concrete trace from URL to loader to pure function to HTML. Explain averages, neighbor comparisons, exact integer money, missing data, and why this is a human-written rule system rather than a trained predictive model. Give the student small arithmetic, code-reading and pytest tasks; do not mark them complete for the student.

Create a local Week 11 HTML companion, link it and the lesson from README/status records, and retain earlier checkpoint evidence. Validate document links and record browser limits honestly. Stop at Week 11; do not build the Week 12 generator.

## Execution record

Planning completed before tests. The new/revised checks were then run against Week 10: **61 failed, 61 passed in 0.97s**. Failures matched the missing trend module/routes, unchanged Learn placeholder, and the not-yet-extended sample dataset. Collection succeeded. The inherited invalid-symbol 404 checks already passed; they are not evidence that the new endpoint existed. Implementation followed this validated baseline; browser checks and the main-database import had not yet occurred at that checkpoint.

**Completed 2026-11-02:** Pure arithmetic/validation checks passed 38 cases. The first focused integration run passed 121 with one label-capitalization failure; the template label was corrected. The first full run passed 590 with one omitted homepage-feature phrase; accurate copy restored that phrase while preserving the original assertions. The final full suite passed **591 in 24.07s**, with 64 new cases and no skips/xfail. No feature code changed after that run.

Browser verification covered the planned guest journey, all four labels, a three-sample state, long names and maximum stored values, 320 × 568 and 1280 × 800 layouts, current navigation, back links and visible keyboard focus. Saved screenshots and limitations are in the [verification record](../lessons/0011-verification.md). The temporary viewport was reset, test tab closed and temporary server stopped.

Main storage was backed up to `instance/backups/week10-before-week11-20261102-094922613060.db`; integrity and all original records were verified. The existing importer added exactly six older quotes, total fifteen, preserving every prior record and latest quote ID/price. Integrity/foreign-key checks passed. The normal loopback preview was restarted on port 5051. No main-account actions were performed.

Delivered the [detailed lesson](../lessons/0011-trends-walkthrough.md), [Week 11 HTML companion](../../tradesim-week-11-guide.html), and updated README/phase status. Student exercises remain for the student. The standalone HTML guide is checked structurally and for local links; direct local-file browser rendering is not claimed. Week 12 remains outside this increment.

Final handoff: the normal `/learn/ACME` page was verified in the browser with $120.40 average, +$9.00 change, +7.76%, and Rising. The existing normal-preview tab was retained on that page. The HTML guide passed balanced-tag, heading/anchor and link-target checks; updated Markdown links resolved. The authentication/security/database/schema foundation files retained their previous hashes.
