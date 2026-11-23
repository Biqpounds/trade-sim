# TradeSim specification 0005: Virtual cash and a basic portfolio

**Status:** Approved, implemented, and technically verified 2026-11-01. Learner exercises remain for the student.  
**Roadmap checkpoint:** Week 5.  
**Date:** 2026-10-26.  
**Prerequisites:** Week 3 storage and Week 4 accounts are implemented. Week 4's deferred browser checks were completed on 2026-11-01 alongside this increment; see its [observations](../lessons/0004-browser-checklist.md).

## 1. Purpose and approval boundary

Replace the Portfolio placeholder with a useful, private, read-only view of the student's saved virtual cash and holdings. A learner should be able to explain where the displayed values come from, why another student's records are not shown, and why opening a page does not change those records.

The project owner initially authorized drafting while deferring Week 4's visual checks, then explicitly approved this specification on 2026-11-01. The subsequent request to continue with everything while the owner sleeps authorizes completing this approved increment without further approval prompts, while retaining plan → tests → implementation order. Week 4 is not marked fully verified by that permission.

The [implementation/test plan](../plans/0005-virtual-cash-and-portfolio-plan.md) records the next stages. Tests must be defined and validated before integration. The continuation request does not expand this increment into trading, AI, or later weeks.

## 2. Visible result

A signed-in student opens `/portfolio` and sees:

- A **Portfolio** heading and the current account's username.
- A **Virtual cash (USD)** section showing the exact balance saved for that account.
- A **Holdings** section showing either an honest empty state or saved stock symbols, company names, and whole-number share quantities.
- Clear text that stock prices, buying/selling, and profit/loss displays are later features.
- The existing navigation, account controls, and educational notices.

A newly registered account normally has **$10,000.00** and no holdings, because Week 4 already inserts its starting cash. This feature reads that record; it does not award the amount again.

At the planning checkpoint the working app remained unchanged. The later implementation and browser checks are recorded below with actual evidence.

## 3. Scope

### Included

- A private, read-only Portfolio page at its existing address.
- Current saved cash formatted exactly as virtual USD with two decimal places.
- Holdings belonging only to the signed-in account, using existing `holdings` and `stocks` records.
- An empty-state explanation when that account has no holdings.
- Safe handling of missing/unavailable storage without inventing a balance.
- Accessible, responsive display using the existing Flask/HTML/CSS design.
- Later pytest coverage and a beginner walkthrough, after the preceding SDD gates.

### Excluded

- Any cash top-up, reset, deposit, withdrawal, editable balance, or new starting-credit rule.
- Creating, editing, deleting, or seeding holdings through the application.
- Quotes, market-data APIs, charting, stock prices, or populated stock-information pages.
- Buy/sell forms, trade processing, transaction-history data, or stock-detail routes.
- Cost-basis display, average purchase prices, current holding values, total portfolio value, profit/loss, or percentage returns.
- Leaderboard rankings, public portfolios, user-selectable account IDs, or administrator access.
- AI explanations, predictions, or financial advice.
- Schema migrations, new database tables, new packages, JavaScript, external services, or deployment.

This is intentionally smaller than a complete trading dashboard. We must not show invented prices or describe cash alone as the total value of an account that also owns stocks.

## 4. User stories

1. As a signed-in learner, I can see my current virtual cash so I understand the amount available for future simulated purchases.
2. As a new learner, I see a clear explanation of my empty holdings rather than an unexplained blank area.
3. As a learner with saved holdings, I can see which fictional stocks and how many shares belong to me, without confusing them with market values.
4. As a student developer, I can trace displayed data back to the appropriate database records and explain why page refreshes do not add money.
5. As a signed-out visitor, I must log in before seeing account-specific information.

## 5. Route and page behavior

| Request | Required result |
| --- | --- |
| Signed-out `GET /portfolio` | HTTP 302 to `/login`; no account data displayed and no database initialization. |
| Signed-in `GET /portfolio`, compatible storage available | HTTP 200 with that account's current cash and holdings. |
| `GET /portfolio` with an invalid, expired, or stale identity | Preserve Week 4's authentication behavior: no access; clear stale identity where applicable and redirect to `/login`. |
| Authenticated Portfolio request that needs unavailable storage | Safe HTTP 503; no invented balance, false empty state, or storage repair. |
| Ordinary `POST /portfolio` within the existing request-size limit, whether signed in or out | HTTP 405 with no portfolio-data changes; this page has no update action. Existing oversized-request handling still returns 413. |

The existing login destination remains `/portfolio`. Its successful redirect will land on the new view after implementation. No new URL or API is introduced. Normal framework handling of HEAD/OPTIONS remains unchanged.

Submitted query or form values such as `user_id`, `username`, `cash_balance_cents`, `symbol`, or `next` must not select another account, change saved/displayed balances, filter ownership, or control a redirect. There is no account-selector or per-user public portfolio URL in this increment.

## 6. Functional requirements

### P-CASH-1 — Read the current saved balance

Obtain `cash_balance_cents` from the current authenticated user's existing database row. Do not hard-code the starting amount, compute cash from transaction history, use a URL value, or copy a balance from the session cookie.

An unchanged account has an unchanged balance after refresh, repeated login/logout, and application restart. If a valid balance is changed in isolated test data between requests, the next Portfolio request shall show the saved replacement value, not a cached starter amount.

Registration remains the only operation that assigns the one-time starting cash. Opening Portfolio does not insert or update a user, holding, quote, or transaction. Zero is a valid balance; an unavailable balance is an error, not zero.

### P-CASH-2 — Exact, clear money formatting

Label the amount **Virtual cash (USD)**. Use a dollar sign, comma thousands separators, a decimal point, and exactly two decimal places. The displayed value must be derived from integer cents without conversion through binary floating-point values or rounding to whole dollars.

| Saved integer cents | Required display |
| --- | --- |
| `0` | `$0.00` |
| `1` | `$0.01` |
| `105` | `$1.05` |
| `1000000` | `$10,000.00` |
| `432100` | `$4,321.00` |
| `1234567` | `$12,345.67` |
| `9223372036854775807` | `$92,233,720,368,547,758.07` |

The last example is the maximum positive SQLite integer; it tests precision, not a balance we expect a student to earn. All valid stored nonnegative integer balances must format exactly. No rounding loss or scientific notation is acceptable. Existing database constraints continue to define valid storage.

The page must not label this cash as profit, account value, a deposit, withdrawable funds, or real money. Keep a nearby plain-language explanation that it is pretend money for future simulated trades.

### P-HOLD-1 — Show only saved holdings owned by the current account

Use existing holdings filtered by the verified current user's ID. Match each holding's `symbol` to `stocks.symbol` to obtain the saved company name. Order the display by symbol in ascending alphabetical order.

For a nonempty result, show a semantic table with these columns:

| Column | Meaning |
| --- | --- |
| Symbol | The saved fictional stock symbol. |
| Company | The corresponding saved company name. |
| Shares | The whole-number quantity owned by this account. |

Each owned symbol appears once, as enforced by the existing uniqueness rule. Read all of that user's saved holdings, not just a hard-coded list of ACME, BRAVO, and CEDAR. Do not display rows merely because a symbol exists in the stock catalog.

Do not show prices, sector, cost basis, price-derived totals, or profit/loss in this increment. Do not read quote or transaction records to assemble this page. The same symbol may legitimately be owned by different users; their quantities must not be combined.

The three seeded stock records are a **catalog**, not free stocks granted to every account. Saved holdings will normally remain empty until a later trading feature creates them. Nonempty cases can be verified using temporary test data; no demo holdings may be added to the student's main database for verification.

### P-HOLD-2 — Honest empty state

When the current user has zero holdings, show **“You do not own any practice stocks yet.”** Explain that buying and selling will be added in later weeks. Do not show a table containing made-up zero-share rows or other accounts' holdings. Do not claim that buying already works.

The empty state must still show the user's actual virtual cash, including `$0.00` when that is the saved value. A database/query failure must not be disguised as “no holdings.”

### P-UI-1 — Preserve navigation and explain the milestone

Retain the six main navigation destinations, Portfolio's active-page indicator, the signed-in account header, and the CSRF-protected logout button. Keep one main landmark and one Portfolio page heading, an appropriate page title, English language metadata, and the responsive viewport declaration.

Portfolio must no longer describe its cash/holdings display as entirely “Coming soon” or say that it does not display financial data. It must instead distinguish the working read-only view from the later price/trading/profit-loss features.

Preserve the shared notices exactly:

- “No real money and no real trades are involved.”
- “Educational use only; not financial advice.”

The other five main destinations retain their current behavior. History remains a private placeholder with no cash or transaction-data display. Registration's helper text currently says its cash display arrives in Week 5; after this feature is implemented, update only that stale statement to say saved virtual cash is visible in Portfolio after login. Do not change registration rules or the starting amount.

### P-UI-2 — Accessibility and narrow/wide screens

Use clear section headings and visible labels. The holdings table must have a meaningful caption and column headers associated with their columns. Names, long valid usernames, stock symbols, large balances, and company names must remain readable without overlapping other content.

At 320 × 568 and 1280 × 800 viewport sizes, the page must remain usable without horizontal page overflow. Wrap long text as necessary; do not hide cash digits or silently replace a company name with unexplained truncation. Normal vertical scrolling is allowed. Existing links and logout controls must remain keyboard-usable with visible focus.

Inspect both empty and nonempty holdings states using isolated verification data. Automated HTML assertions complement, but do not replace, the visual and keyboard checks. Unavailable checks remain explicitly unverified.

## 7. Security, storage, and failure requirements

### P-SAFE-1 — Reuse identity protection

Keep Week 4's login/session validation, 30-minute inactivity lifetime, cookie settings, CSRF rules, logout behavior, request-size limit, and no-store HTML policy. Portfolio's data is private even if the browser supplies a different user's ID or name.

The only account identity comes from the validated current user. No password or password hash is passed to the Portfolio template. Do not add cash or holdings to cookies, query strings, or logs. Preserve parameterized SQL and Jinja escaping for all displayed names and symbols.

Separate browser clients must continue to see only their own account data. A successful request for user A must not cause a later request by user B to reuse A's identity, cash, or holdings. No authenticated financial information is added to public pages or their shared header.

### P-DATA-1 — Read existing storage without mutation

Honor the existing configured database path and connection lifecycle. Use existing-storage, read-only access for Portfolio data and preserve the schema compatibility checks. No database file, table, seed record, account, or holding is created on a Portfolio request.

The five-table schema, foreign-key rules, balances, saved records, `init-db`, and `list-stocks` behavior remain unchanged. Tests shall compare stored data before and after successful reads, refreshes, rejected requests, and expected failures.

### P-DATA-2 — Safe failures without fabricated data

When required storage is missing, uninitialized, incompatible, corrupt, locked, or otherwise unavailable, return the existing safe 503 page with setup guidance. Do not reveal paths, SQL, submitted values, passwords, or tracebacks. Do not automatically rebuild or repair storage.

A missing user is an authentication failure, not an account with zero cash. If that user no longer exists when account data is resolved, discard the stale identity and send the visitor to login. If the user exists but a balance/holdings query fails, show 503 rather than a partially successful portfolio with invented values.

Signed-out visitors must still be redirected without opening or initializing storage. Logout must retain its ability to clear a valid session during an outage without needing a database lookup.

## 8. Deliberate changes to earlier requirements

When implemented, this approved specification supersedes these earlier expectations **for Portfolio only**:

- Week 2/4's Portfolio placeholder and its “cash and holdings display is coming in Week 5” wording become a working read-only data view.
- Week 4's prohibition on displaying financial data or a holdings table on Portfolio is replaced by this document's limited private display. The corresponding prohibition on History remains.
- Registration's outdated cash-display timing sentence is updated as described in P-UI-1, with no change to account creation.

All unrelated navigation, authentication, security, storage, and future-feature boundaries remain in force. In the later Testing stage, replace only assertions intentionally superseded by these rules; retain and extend account-isolation checks rather than deleting them. No existing test changes during specification drafting.

## 9. Acceptance criteria

The future implementation is acceptable when these observable checks have evidence:

1. A signed-out Portfolio request redirects to login without creating or requiring storage; invalid/expired/stale sessions cannot reveal account data.
2. A newly registered and logged-in account sees its own username, `$10,000.00` virtual cash, and the required empty-holdings message.
3. An existing account with a different valid saved balance sees that exact amount, including zero and the cent/large-integer examples in P-CASH-2.
4. A saved balance changed in temporary test data is reflected on the next request; no hard-coded or session-cached starting balance is used.
5. Two clients with different balances and holdings see only their own records, including distinct share quantities for a symbol both own.
6. Query/form values claiming another user, balance, or destination do not control identity, displayed cash, or redirects; ordinary POST Portfolio is rejected with 405 and no data changes, while existing request-size protections remain in force.
7. Saved holdings display each owned symbol, its company name, and its whole-number shares, ordered alphabetically by symbol, including valid symbols beyond the default seed list.
8. A stock catalog row without a current-user holding is not displayed as an owned stock. Empty holdings remain empty even if another user owns stocks.
9. Portfolio contains no fabricated positions, cash top-up action, market prices, cost-basis display, trade controls, portfolio valuation, or profit/loss claims.
10. Refresh, login/logout, restart, and existing initialization behavior preserve balances and all saved records; the new page adds no database-writing operation.
11. Required storage failures produce safe 503 responses, not fake zero balances, a false empty state, repaired storage, or exposed technical details.
12. HTML escaping, parameterized values, no-store responses, session limits, account isolation, and outage logout continue to work; cookies contain no balances or holdings.
13. Portfolio's title, heading, sections, navigation, account controls, and notices are correct. History and all other pages keep their existing feature boundaries; registration no longer promises a cash display that has already been implemented.
14. Automated checks cover exact currency formatting, empty/nonempty holdings, ownership, read-only behavior, failures, and applicable earlier regressions using pytest and temporary data. They do not write demo accounts/holdings into the main database.
15. Visual and keyboard checks cover both viewport sizes and both holdings states, including long text and a large valid balance. Outcomes are recorded honestly; unavailable checks are not passes.
16. A beginner walkthrough explains cash versus holdings versus market value, integer cents, ownership filtering, table relationships, and read-only requests, with small exercises.

The [plan](../plans/0005-virtual-cash-and-portfolio-plan.md) contains the detailed design, helper interfaces, requirement-to-test mapping, implementation sequence, and actual execution results.

## 10. Beginner explanation and small learning tasks

### A portfolio page is a view, not a new bank account

Think of the database as a school club's record book. Registration wrote the member's starting points into that book once. Opening Portfolio reads the current record; looking at it should not award more points.

**Cash** is the pretend money available for future purchases. A **holding** records how many shares of one stock belong to an account. **Market value** would require a price as well as a quantity. We do not yet have the quote feature, so this week does not calculate market value or total profit.

### Why use integer cents?

The saved number `105` means 105 cents. Split it into one whole dollar and five remaining cents, then display `$1.05`. This is formatting, not creating or changing money. Keeping whole-number cents avoids losing precision through approximate fractional values.

### Why are there two tables for stocks and holdings?

The `stocks` table describes a fictional company. The `holdings` table says which user owns shares of its symbol. Matching those tables by symbol lets the page display a company name without copying that name into every user's holding record. Filtering by the verified user's ID keeps the records private.

A future Python data structure can group the balance and a list of holding records for the page. A dictionary names related values; a list represents zero or more holdings. The exact code and file responsibilities will be explained in the approved plan and eventual walkthrough.

### Tasks for after implementation

1. Log in and identify the number that came from `users.cash_balance_cents`. Explain why it is not text permanently typed into the template.
2. Explain why ACME can appear in the stock catalog while your holdings remain empty.
3. Predict the display for `105` cents and for zero cents before checking the test examples.
4. Use two isolated test accounts with different prepared values to demonstrate ownership filtering. Do not manually alter your main database just to try the exercise.
5. Refresh the page and log in again; explain why these actions must not award more starting cash.
6. Explain why a zero balance and a database error must look different.

No AI concept is implemented in this increment. It teaches data modelling, simple data structures, precise formatting, SQL relationships, authorization, and the separation between reading and writing records.

## 11. Approval and verification record

| Stage | Status |
| --- | --- |
| Permission to draft ahead | Granted through “continue” on 2026-10-26 in response to the explicit request to defer Week 4 visual checks and draft specification 0005. |
| Week 4 manual verification | Completed with browser observations on 2026-11-01; [checklist](../lessons/0004-browser-checklist.md). Earlier drafting permission did not count as evidence. |
| Specification 0005 | Approved by “i approve” on 2026-11-01. |
| Implementation/test plan 0005 | [Written](../plans/0005-virtual-cash-and-portfolio-plan.md) before tests/application edits. The owner authorized continuation without additional approval prompts; the plan was not separately reviewed. |
| New/revised Week 5 tests | Defined and validated before application edits: 428 collected; full red baseline **38 failed, 390 passed in 25.99s**. |
| Week 5 application implementation | Completed: two portfolio helpers, guarded route, dedicated template, focused CSS, and updated registration help. No schema, dependency, trading, or AI changes. |
| Automated verification | Final full suite **428 passed in 22.87s**, with no skips or xfails. |
| Browser verification | Empty and populated states inspected at both planned viewport sizes; long names, maximum integer cash/share fixtures, notices, focus, and keyboard logout checked. No horizontal page overflow. Temporary viewport restored and verification server stopped. |
| Data preservation | Main database checksum unchanged; no automated fixtures in it. Authentication, security, database module, and schema checksums unchanged. |
| Learner handoff | [Week 5 walkthrough](../lessons/0005-portfolio-walkthrough.md) explains actual code, test evidence, screenshots, and small tasks. Normal local preview started at port 5051; guest Portfolio redirects to login. |
| Verification during drafting | Reviewed existing schema, routes, account rules, roadmap, and affected test expectations. Documentation only; no new pytest run or browser result is claimed. |

Specification approval allowed Planning. The later continuation request authorizes the ordered test and implementation stages for this scope. Neither permission marks Week 4's deferred checks complete, skips test definition/validation, or authorizes trading or AI development.
