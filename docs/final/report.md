> **Historical baseline:** This report describes the original fictional-price release. The main application was extended on 2026-11-16 with ten Yahoo-backed companies, daily charts and online performance tracking. Read the [current beginner walkthrough](../lessons/0013-online-market-walkthrough.md) for the four new modules, seven added tables, price rules and verified behaviour. The original explanation below is retained as project history.

# TradeSim — final classroom project report

Technical handoff prepared 2026-11-03, following approved specification 0012. TradeSim is a local Flask/SQLite virtual trading application with transparent educational analysis. It uses fictional companies, frozen sample quotes and virtual money. It has no broker connection, real trade or external AI service.

## Requirements and completed behavior

| Requirement | Where it is implemented |
| --- | --- |
| Accounts and one-time $10,000 virtual cash | `auth.py`, `users` |
| Fictional stock information | `market.py`, `stocks`, `stock_quotes` |
| Whole-share virtual buying and selling | `trading.py`, signed forms and atomic transactions |
| Portfolio and profit/loss | `portfolio.py`, `valuation.py` |
| Private transaction history | `history.py` |
| Optional public leaderboard | `leaderboard.py`, `leaderboard_members` |
| Simple educational AI features | `trends.py` rules and `insights.py` fixed prose |
| Evaluation and reliability evidence | `evaluation.py`, independent JSON cases, pytest and browser records |
| Classroom presentation and submission | Separate `demo.py`, slides/script, report, clean ZIP and manifest |

## Application architecture

![Browser, Flask, feature modules, SQLite and rendered HTML](architecture.svg)

The browser requests a page, such as `/portfolio`. Flask matches that URL to a function in `app.py`. Shared hooks check request size and resolve the signed-in user. Private routes require that identity. A feature loader reads the saved facts using `database.py`; the connection is closed when the request's application context ends. Jinja templates render the returned dictionaries into HTML, and `static/style.css` handles appearance.

For mutations, the route checks CSRF before calling the feature operation. The trading module owns its validation and database transaction. Keeping arithmetic, storage and presentation in distinct functions makes unit tests possible without a browser. Integration tests use Flask's pretend browser and isolated SQLite files.

Educational analysis follows a separate path: one read snapshot loads the latest five public quotes, `analyze_samples` calculates facts, and `explain_analysis` turns those same in-memory facts into controlled prose. The evaluation command calls these functions without importing the Flask app object or opening an account database.

## Database design: eight tables

![Database tables and foreign-key relationships](database.svg)

| Table | Purpose and relationships |
| --- | --- |
| `users` | ID, unique case-insensitive nickname, salted password hash, cash cents and creation time. |
| `stocks` | Uppercase symbol, fictional company name and sector. Symbol is its primary key. |
| `stock_quotes` | One positive integer-cent price for a symbol and canonical UTC time. References stocks; symbol/time pair is unique. |
| `holdings` | Current shares and pooled purchase cost for one user/symbol pair. References users and stocks; one pair per holding. |
| `transactions` | Successful BUY/SELL, account, symbol, quantity, execution price, total and time. References users and stocks. |
| `trade_receipts` | Successful signed-form nonce linked to user and one unique transaction. Prevents a repeated successful intent from creating another trade. |
| `sale_results` | One allocated cost per completed sale, keyed to transactions. Preserves information needed for realized gain. |
| `leaderboard_members` | One user ID per participant. Presence means the account opted in. |

Foreign keys reject orphaned references. CHECK constraints enforce important types and bounds. Explicit setup commands compare table definitions and refuse incompatible storage; they do not silently migrate or reset accounts. The original schema contains five tables; later explicit setup commands add the three extensions.

## Identity and exact money

Account creation validates nickname/password inputs, hashes the password with PBKDF2-SHA256 and a random salt, then inserts the account and starting balance together. Login verifies the hash and sets a signed session. Each private request looks up that user again. Form-supplied user IDs cannot choose another account.

Money is stored as whole cents: $125.00 becomes 12,500. Multiplication and subtraction remain integer operations. Human-readable formatting happens at the boundary. Some calculated portfolio totals can exceed one stored SQLite integer, so Python's arbitrary-size integers handle aggregates; stored amounts remain constrained.

## Atomic trade flow

1. A GET form contains CSRF and a signed, timed intent: account, symbol, side, quote ID and a random nonce.
2. A POST validates the session token, quantity and signed intent.
3. `BEGIN IMMEDIATE` reserves the SQLite writer before checking balances. A prior receipt makes a repeated intent return the prior transaction.
4. The code verifies the currently saved quote and enough cash or shares, and checks integer limits.
5. Cash, holdings, transaction, sale cost where relevant and receipt are written in one transaction. Success commits everything. An exception rolls it back.

For a partial sale, allocated cost is `total_cost * shares_sold // shares_owned`. Rounding cents remain with the holding. Selling the whole holding removes it and allocates all remaining cost. History displays execution prices, which later quotes do not rewrite.

## Portfolio calculations

The prepared example starts at $10,000, buys three shares at $125 and sells one at $150. Cash is $9,775; two shares worth $300 remain, with $250 purchase cost. Total value is $10,075. Realized gain is $25 and unrealized gain is $50. Return is ($10,075 − $10,000) ÷ $10,000 × 100 = 0.75%.

The dashboard reads cash, holdings, prices and sale costs in one snapshot so its facts agree. Missing prices make affected totals unavailable rather than zero. An old sale without preserved allocated cost has unavailable realized results. The optional leaderboard reuses the same valuation rules, compares total values, shares ties and exposes only nickname, total value and return for opted-in accounts.

## Educational AI method

This is a human-written rules-first system. It has no learned parameters, training data split, language-model API or prediction model. Five saved samples give four neighboring changes. All equal gives Flat. No decrease plus newest above the exact average gives Rising. No increase plus newest below it gives Falling. Both directions gives Mixed. Unchanged steps are allowed in a Rising/Falling window.

The newest-versus-average check compares `5 * newest` with the sum. It avoids a rounded display changing the label. Average and percentage are rounded only for display, using integer arithmetic. A window can be Mixed while its overall change is positive.

The explanation uses fixed templates, visible measurements, one learning concept and a reflection question. It has a short word limit and permanent non-advice notice. Sample range is highest minus lowest, never a risk or confidence score. Incomplete histories show their true count without invented statistics. The generator has no access to a user's holdings or cash.

## Evaluation and test evidence

The versioned dataset contains **18 independent scenarios**, including monotonic/paused/mixed paths, flat values, a rounding tie, tiny/large integers, incomplete histories and invalid inputs. The [evaluation report](../evaluation/report.html) shows all 18 passing. Each complete example compares numeric facts as well as its category, and content checks cover the notice, question, length and selected advice phrases. Deliberately incorrect expectations and broken implementations are tested to make sure failures are reported.

These results mean agreement with specified rules, not real-market forecasting accuracy. Coverage remains finite. Test outputs are evidence for the exercised inputs and environment, not a guarantee of universal correctness.

The first final full-suite run passed **647 tests**. The [verification record](../lessons/0012-0016-verification.md) records both final runs, archive/extraction checks, timings and limits. Tests cover money arithmetic, ownership, CSRF, malformed inputs, rollback, duplicate forms, stale prices, schema compatibility, snapshot consistency, evaluation output and demo isolation. Tests use temporary databases; they do not register or trade in the main app.

Actual browser observations include prepared demo values/history, rejected and successful purchases, registration/login/logout, optional board participation, educational explanations, selected narrow/wide layouts and keyboard focus. Genuine screenshots are included. Peer feedback and a screen-reader audit were not performed.

## SDD and incremental development

The project retains historical specifications, plans and lessons. Specification 0012 consolidated Weeks 12–16 and received explicit owner approval. Plan 0012 came next. Each new behavior had tests defined and its missing behavior observed before implementation. The record includes a test-helper correction for pages with both logout and trade CSRF inputs; it does not disguise that correction as a perfect first run.

## Limitations and future work

This release runs locally, uses frozen fictional data and supports whole shares without fees or real market mechanics. The rules use only five observations. Account recovery, MFA, rate limiting, server-side session revocation, production deployment and external security certification are outside the approved scope. The [security review](security-review.md) describes the actual controls and limits.

A trained-model experiment would need a separately defined dataset, target, split and evaluation suitable for the course rubric. No trained-model claim is made here. Usability could be improved through genuine classmate feedback and screen-reader testing. Any public deployment would need a separate operational and security plan.

## Student reflection and disclosure — complete this yourself

- The feature I personally understand best is: **[your answer]**.
- A test or bug I investigated myself was: **[your real example]**.
- A database relationship I can explain is: **[your explanation]**.
- Work generated or assisted by AI: **[truthful description following class rules]**.
- Feedback I actually received and changes I made: **[only genuine feedback]**.

Technical completion does not establish student authorship or understanding. Read the code, complete lesson tasks, rehearse and submit through the school's system yourself.
