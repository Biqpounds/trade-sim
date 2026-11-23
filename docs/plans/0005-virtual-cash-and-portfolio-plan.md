# Week 5: virtual cash and portfolio implementation/test plan

**Specification:** [0005](../specs/0005-virtual-cash-and-portfolio.md), approved 2026-11-01.  
**Execution authority:** The owner subsequently requested “just continue with everything, i want to go and sleep.” We will complete this approved increment without additional approval prompts, preserving plan → tests → implementation order. This plan was not separately reviewed by the owner.  
**Scope:** Week 5 only, plus completion of Week 4's deferred visual checks. No trading, valuation, AI, or deployment is authorized by this plan. Both sets of checks were completed on 2026-11-01.

## 1. Outcome and boundaries

Replace only Portfolio's placeholder with the current account's saved virtual cash and holdings. Show a truthful empty state for a new account. Reuse the existing authentication, database schema, blue design, and six-link navigation.

Reading the page must not award money, write records, initialize storage, or select an account from request parameters. The stored balance, not the starting-credit constant, determines what appears.

The specification says **what must happen**. This plan explains **where the code belongs and how tests will check it**. Tests must demonstrate the missing behavior before application edits begin.

## 2. Files and responsibilities

| File | Planned change | Beginner explanation |
| --- | --- | --- |
| `portfolio.py` — new | Exact integer-cents formatter and read-only account/holdings loader. | Small functions prepare facts for the page. |
| `app.py` | Keep the existing protected `/portfolio` route; load data, handle a disappeared account, and render the dedicated template. | The route connects a request to the right data and page. |
| `templates/portfolio.html` — new | Cash section, empty state or three-column holdings table, ownership label, and future-feature notice. | The template displays facts without calculating money or querying storage. |
| `static/style.css` | Portfolio-specific cash/card/table wrapping and spacing. | Make large numbers and long names fit narrow and wide screens. |
| `templates/auth/register.html` | Update only the sentence saying cash display arrives in Week 5. | Registration instructions must reflect the working page. |
| `tests/test_portfolio.py` — new | Formatting units, data-loader checks, route integration, privacy, safe failures, and read-only evidence. | Check both individual rules and the whole request. |
| `tests/test_navigation.py` | Replace only Portfolio's obsolete placeholder-copy case. | The other placeholder pages must still pass their existing checks. |
| `tests/test_auth.py` | Split the shared private-page assertion: History still has no financial data; Portfolio shows only its owner's data. | Keep privacy checks while updating the intentionally changed display rule. |
| `tests/helpers.py`, `tests/test_database.py` | Add `portfolio.py` to both disposable project-copy lists when present. | Restart/import tests must include the new module without using the main database. |
| `docs/lessons/0005-portfolio-walkthrough.md` — later | Explain actual code, concepts, results, limitations, and small tasks. | Document what really works, not just the intention. |
| README, phase guide, spec, and this plan | Record approval, test-first evidence, implementation, and verification limits. | Keep project status accurate. |

Reuse `auth.py`, `security.py`, `database.py`, `schema.sql`, `tests/conftest.py`, base layout, and History's placeholder unchanged unless a demonstrated specification-related defect requires a documented adjustment. No new dependency, Blueprint, API, schema migration, or general data framework is needed.

Avoid circular imports: `app.py` imports the new helpers; `portfolio.py` imports `auth.get_account_db`, not `app`. The existing account module already depends only on Flask context and database/security support.

## 3. Request flow

```text
GET /portfolio
  → existing session validation and login-required guard
  → load data for g.user['id'] using existing read-only storage
  → no account row: clear stale session and redirect to login
  → storage/query failure: existing safe 503 page
  → valid data: format integer cents, render Portfolio, return no-store HTML
```

`g.user` belongs to the current request. No account ID is read from a URL or form. The only identity passed to the loader is the verified current user's ID. The route keeps its name and address; the login redirect therefore needs no changes.

The loader returns plain data. It never calls login, sets cookies, awards cash, or renders HTML. The route remains responsible for redirecting when an account disappears between identity validation and the data query.

## 4. Helper contracts

### `format_usd_cents(cents)`

This pure function accepts an actual integer in the nonnegative SQLite signed-integer range and returns a display string. Reject Boolean, string, float, negative, and out-of-range inputs with `ValueError`; do not silently coerce or round them.

Use integer quotient/remainder (for example, `divmod(cents, 100)`) to obtain whole dollars and leftover cents. Format dollars with comma grouping and cents with exactly two digits. No float division, currency library, locale dependency, or database access is needed.

For example: 105 cents gives quotient 1 and remainder 5, so the output is `$1.05`. This changes the representation, not the stored amount. Test every specification example, including the maximum SQLite integer, with literal expected strings.

### `load_portfolio(user_id)`

Accept an internally supplied, verified positive integer ID. Obtain the existing, schema-checked connection with `get_account_db(read_only=True)`. Use one parameterized SELECT to gather the cash and holdings together:

- Start from `users`, restricted by its ID using a bound parameter.
- LEFT JOIN `holdings` by `holdings.user_id = users.id`.
- LEFT JOIN `stocks` by the holding's symbol.
- Select only cash, symbol, company name, and shares; order by the holding symbol.
- Do not select passwords, cost basis, quotes, transactions, or another user's rows.

A LEFT JOIN keeps the account row even when there are no matching holdings. That is essential: “account exists with no holdings” is not “account does not exist.” A single data statement also avoids assembling cash and holdings from two separate database reads.

Return either:

- `None` when no user row exists; or
- a dictionary with `cash_balance_cents` as an integer and `holdings` as a list of dictionaries containing only `symbol`, `company_name`, and `shares`.

For an empty portfolio, the account row's holding fields are null; return an empty list, not a fake holding. Existing constraints normally ensure valid data. If an actual holding has no matching company or invalid quantity, fail safely with 503 rather than silently hiding it as an empty portfolio. Expected SQLite/storage errors also use 503; never convert them to a zero balance.

The route validates/formats the loaded cash. A formatter failure for inconsistent stored data maps to safe 503, not a partial page. No new caching or session fields are introduced.

## 5. Template and layout

The dedicated template extends `base.html`, retains the Portfolio title and ownership text, and uses two labeled sections:

1. **Virtual cash (USD):** formatted saved cash plus a short pretend-money explanation.
2. **Holdings:** the exact empty-state sentence from the spec, or a table captioned “Your saved practice holdings” with Symbol, Company, and Shares headers (`scope="col"`).

Use stable element IDs such as `cash-value`, `holdings-empty`, and `holdings-table` so tests inspect the intended element rather than finding an unrelated amount elsewhere on the page. Keep normal Jinja escaping. Pass only the formatted cash, holdings list, and current username needed for display.

Use full-width, fixed-layout table columns, sensible padding, and text wrapping. Permit wrapping inside a long number or unbroken company name rather than making the page wider than a phone. Preserve table semantics and keyboard focus styles; do not hide columns, truncate cash, add scripts, or replace the table with nonsemantic boxes.

A separate future-features sentence may mention prices/trading/profit-loss, but must not suggest the working cash/holdings view itself is still unavailable. History stays unchanged. Registration keeps its one-time starter-cash explanation and updates only the outdated display timing.

## 6. Test setup and isolation

Reuse pytest fixtures, Flask test clients, the existing test-only key, real password hashing, and temporary database paths. The main database must not be opened for fixture writes. Prepared rows may be added only to isolated test storage.

Use `create_user` to arrange users with different balances and `execute_sql` to arrange selected holdings, extra fictional stocks, and unrelated quote/transaction rows. Include two users owning different quantities of the same symbol and another symbol owned only by the other user. This catches ownership mistakes that disjoint symbols could hide.

Most display tests use prepared signed clients to avoid repeating expensive password creation; at least one end-to-end case must register and log in through the real forms. Keep real CSRF protection enabled. Independent clients, not two tabs sharing cookies, establish account-isolation evidence.

A small HTML parser in the new test file will capture the cash element and table rows/caption/headers. Check that parser against fixed sample markup before relying on it. Tests must compare actual table cells, not just substrings appearing somewhere in the page.

Compare all five temporary tables before and after repeated reads and rejected requests. Instrument the loader's connection, where appropriate, to observe bound query parameters and the read-only request. A scoped SQLite authorizer can reject unexpected reads/writes on the application connection without interfering with fixture setup or in-memory schema checking.

For failures, use temporary missing/empty/corrupt/incompatible databases and a short-lived exclusive SQLite lock with a short test-only timeout. Simulate a query error *after* identity lookup as well, so the new loader's failure handling is exercised rather than only the old authentication guard. Simulate a deleted account between the guard and loader without touching saved project data.

Subprocess persistence tests use disposable copies including the new source module, the existing sanitized environment helper, and test-only credentials. Keep cookies, hashes, keys, and password values out of test logging/output. Never weaken production hashing or session rules to speed up tests.

## 7. Requirement-to-test mapping

AC numbers refer to specification 0005, section 9.

| Test group | Requirements / AC | Evidence to define before implementation |
| --- | --- | --- |
| Exact formatting | P-CASH-2; AC 3, 14 | All seven specified amounts, zero/one-cent boundaries, no floats/scientific notation, and invalid internal inputs rejected. |
| New account | P-CASH-1, P-HOLD-2; AC 2 | Real registration/login, own name, exact `$10,000.00`, required empty state, no fake holdings. |
| Current saved balance | P-CASH-1; AC 3–4 | Prepared nonstarter balances including zero and maximum integer; change temporary cash between requests and observe the next display. |
| Data shape and join | P-HOLD-1/2; AC 7–8 | Loader returns only approved keys, sorted saved holdings including nonseed symbols; account without holdings remains a valid account; absent user returns None. |
| Ownership | P-SAFE-1; AC 1, 5–6 | Independent clients, shared-symbol/different-quantity cases, other-user-only rows excluded, query inputs ignored, guest/invalid sessions denied. |
| Read-only behavior | P-DATA-1; AC 6, 10 | All five tables unchanged after requests, logout/login, and repeated initialization; ordinary POST405 and oversized POST413 do not change records. Bound ID parameter, read-only connection, no quote/transaction reads. |
| Persistence | P-CASH-1; AC 10 | Disposable subprocess reads the same saved nonstarter balance/holdings after restart; existing key/expiry tests remain intact. |
| Error handling | P-DATA-2; AC 11 | Missing/empty/corrupt/incompatible/locked files; injected post-authentication query failure; safe 503 without fake amounts, empty state, paths, or SQL. |
| Disappeared identity | P-DATA-2; AC 1 | Account removed after guard but before data load gives login redirect and clears identity, not a zero-cash page. |
| Output and session safety | P-SAFE-1; AC 12 | Company/name markup escaped; template receives no hash; cookies/logs contain no account financial data; no-store responses and security regression suite remain valid. |
| Page semantics and boundaries | P-UI-1/2; AC 9, 13 | Correct cash/holdings sections, caption/header cells, notices/nav; no quote/valuation/trading controls; History/public pages unchanged; registration text updated. |
| Visual/manual | P-UI-2; AC 15 | Empty/nonempty states, long username/name/large cash, 320 × 568 and 1280 × 800, no horizontal page overflow, keyboard focus/logout. Report unavailable tools honestly. |
| Learner explanation | AC 16 | Actual code walkthrough and small exercises; do not claim the student has completed exercises automatically. |

No predicted test count is promised. Parameterized input examples will produce more cases than test functions.

## 8. Precisely scoped regression updates

1. In `test_navigation.py`, remove Portfolio only from the placeholder-content parameter list and add a replacement Portfolio data-content check. Keep six-destination identity/navigation/stylesheet/notice tests, guest redirects, and all other placeholder assertions.
2. In `test_auth.py`, split `test_private_pages_show_only_current_identity_without_financial_data`: keep History's no-financial-data/no-table assertions, and give Portfolio an own-data assertion. Preserve resistance to another user's ID/name and exclusion of that other user's data.
3. In `tests/helpers.py::copy_project` and the disposable import test in `test_database.py`, include `portfolio.py` when it exists. The module is not created until Implementation. Keep no-storage-on-import and absolute-path assertions unchanged.
4. Preserve all unrelated account, password, CSRF, session, database, and helper tests. Do not add `skip`/`xfail` to required checks, silently follow redirects in private-page checks, or weaken a test to accept the old placeholder.

## 9. Execution stages

### A. Planning — this document

Record specification approval and the owner's request to continue without extra prompts. Inspect the existing code/test contracts. Do not change application or test files while writing the plan.

### B. Define and validate tests — before implementation

Write the new tests and the scoped regression updates. Import the not-yet-created portfolio module inside test functions so collection remains possible. Run collection, the new cases, and relevant existing cases; record the red baseline and inspect failures.

Fix faulty test setup or assertions before relying on a failure. An absent formatter or missing cash element is expected at this stage; syntax errors or broken fixtures are not. Validate the test parser separately. After the tests are defined and the expected failures confirmed, continue under the owner's execution authorization.

### C. Implement in small pieces

1. Add and check the pure money formatter.
2. Add and check the read-only loader and explicit data shape.
3. Connect the existing guarded route, including stale-account/failure paths.
4. Add the template, focused styles, and corrected registration copy.
5. Run the full suite and fix specification-related failures without hiding or weakening checks.

### D. Verify and explain

Run the full suite with existing and new tests. Inspect the result through the supported browser tool if available, using a disposable initialized database for prepared accounts/holdings. Do not use the main database for automated demo data. Stop temporary verification servers afterward; keep the user's existing preview separate.

If browser tools remain unavailable, record the limitation and leave both Week 4's deferred checks and Week 5's new visual checks open. HTTP checks are useful evidence, not substitutes for screenshots or keyboard inspection. Do not install a replacement browser or publish the app to work around a local tooling limitation.

Refresh the user's existing loopback preview safely after verification, without resetting data. Document any server restart's normal effect: a generated fallback key invalidates old sessions, but accounts remain saved. Add the beginner walkthrough and update project status with actual evidence. Stop after this approved increment; no Week 6 specification or implementation is implied.

## 10. Learner handoff

The walkthrough will explain the route → read-only query → dictionary/list → formatted value → HTML journey. It will show why a LEFT JOIN preserves an account with no holdings, why integer remainder matters for cents, why the catalog is not ownership, and why reading must not award money.

Small tasks: locate the cash source, predict `105` cents, explain the empty state, compare two isolated users, refresh without changing balance, and distinguish zero cash from a storage error. Prepared-data exercises must use an isolated database, not manual edits to the student's main records.

## 11. Execution record

| Item | Current status |
| --- | --- |
| Specification approval | Owner explicitly replied “i approve” on 2026-11-01. |
| Continue-through authority | Owner requested completion without further prompts on 2026-11-01; limited here to approved Week 5 scope and ordered SDD stages. |
| Last verified baseline | Week 4: 382 passed in 238.50 seconds on 2026-10-26. Not presented as a new run. |
| Plan | Written before test/application edits; execution authorized, not separately user-reviewed. |
| New tests / red baseline | Before application edits on 2026-11-01, **428 cases collected in 0.23s**. Focused new/revised coverage: **38 failed, 16 passed, 158 deselected in 2.28s**. Failures identify the absent portfolio module, missing cash/holdings display, and old placeholder behavior; the parser/setup checks pass. Application module checksums were unchanged at this checkpoint. |
| Full red baseline | **38 failed, 390 passed in 25.99s** before any application edits. Every failure matched missing Week 5 behavior; no collection/setup failure or skipped requirement. |
| Implementation / green suite | Implementation started only after the full red baseline completed. Focused check: **54 passed, 158 deselected in 2.20s**. First full run: **428 passed in 26.19s**. Final run after responsive CSS refinement: **428 passed in 22.87s**. No skips/xfails; no tests changed during implementation. |
| Browser verification | In-app browser available again. At **320 × 568** and **1280 × 800**, inspected empty/populated Portfolio, long username/company name, maximum valid cash/share counts, notices, and keyboard focus/logout. Document widths matched viewport widths. Narrow table columns were refined after inspection so header words remain together; reloaded and rechecked successfully. Screenshots linked in the lesson. |
| Week 4 deferred checks | Registration, invalid registration, wrong-password feedback, successful login, History, guest redirects, labels, Tab/Shift+Tab, Enter submission, and Enter/Space logout checked. Both forms/errors and long signed-in name inspected at both sizes. See [observations](../lessons/0004-browser-checklist.md). |
| Browser fixture correction | Initial prepared nickname had 32 characters, so login correctly rejected it. Corrected only the disposable fixture to 30 characters, then completed checks. No application rule was relaxed. |
| Main database and schema | Preserved: database SHA-256 remains `f5b70da6b6082f16df2376c251790c9accf790fe08ac02c8a9f60305e3ecfe48`. Schema, database module, auth, and security hashes also unchanged. |
| Preview cleanup and handoff | Temporary test server on port 5052 stopped, test tab closed, viewport override reset. Normal port-5051 preview started; guest Portfolio visibly redirects to Log In. No automated account created there. |
| Explanation | [Beginner walkthrough](../lessons/0005-portfolio-walkthrough.md) delivered. The student's practice exercises are not claimed as completed. |
