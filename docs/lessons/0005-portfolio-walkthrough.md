# Week 5: reading your virtual cash and holdings

**Completed:** 2026-11-01.  
**Final automated check:** 428 pytest cases passed in 22.87 seconds.  
**Browser checks:** empty and populated portfolios inspected at 320 × 568 and 1280 × 800; keyboard logout, wrapping, and account forms verified using disposable data.

## 1. What we built and why

Portfolio now shows the signed-in student's saved **virtual cash** and **holdings**. A new account sees `$10,000.00` and “You do not own any practice stocks yet.” An existing account sees its actual saved balance, even if that balance is zero.

Think of the database as a school club's record book. Registration writes your starting points into the book once. Portfolio reads your current record. Looking at the record must not give you extra points.

Three ideas must stay separate:

| Term | Meaning | What we can show now |
| --- | --- | --- |
| Cash | Pretend money available for future simulated purchases. | The saved amount, formatted as virtual USD. |
| Holding | A record saying you own a certain number of shares of a fictional stock. | Symbol, company name, and share quantity. |
| Market value | What those shares would be worth at a particular price. | Not calculated yet; we have no quote feature. |

Buying/selling, transaction records on screen, prices, profit/loss, rankings, and AI remain later milestones. Your holdings normally remain empty until simulated buying is implemented. The three sample companies in the database are a catalog of available companies, not stocks automatically given to everyone.

## 2. Try it when you return

Open [TradeSim Portfolio](http://127.0.0.1:5051/portfolio). If you are signed out, it sends you to Log In. Use your own existing practice account; the screenshot accounts below exist only in temporary verification data.

1. Log in and find your username and virtual cash.
2. Read the Holdings section. An empty section is expected for a new account.
3. Refresh. The amount should stay the same.
4. Log out, then open Portfolio again. You should return to Log In.

The normal preview was started on port 5051 with the existing database preserved. A newly generated session key may require you to log in again. Your account has not been deleted.

If the preview is no longer running, start it from the project folder with the virtual environment active:

```bash
python -m flask --app app run --host 127.0.0.1 --port 5051
```

Keep the terminal running while using the page. The temporary verification server on port 5052 has been stopped.

## 3. Follow one click through the code

```text
Browser requests /portfolio
    → auth.py validates the session and loads the current user's ID/name
    → @login_required checks that an account is signed in
    → app.py asks portfolio.py for that user's saved facts
    → one read-only SQL query combines the user's cash with owned holdings
    → Python formats the integer cents
    → portfolio.html fills in the values and builds the table or empty message
    → style.css makes the result readable on the screen
```

| File | What changed | Why it belongs there |
| --- | --- | --- |
| [portfolio.py](../../portfolio.py) | Two small functions: `format_usd_cents()` and `load_portfolio()`. | Preparing data is separate from drawing the page. |
| [app.py](../../app.py) | The protected Portfolio route now loads, checks, and displays real saved data. | A route connects an address to a response. |
| [portfolio.html](../../templates/portfolio.html) | A cash section and either a holdings table or an empty-state message. | HTML describes the page's structure. |
| [style.css](../../static/style.css) | Focused styles for cash, sections, and wrapping table columns. | CSS controls appearance and size. |
| [register.html](../../templates/auth/register.html) | One help sentence now points to the working Portfolio page. | Instructions should describe what the app actually does. |
| [test_portfolio.py](../../tests/test_portfolio.py) | 46 new test cases for formatting, ownership, data access, and failures. | Tests check the rules before and after implementation. |

The authentication, security, database connection module, and database schema were reused without modification.

## 4. How the cents formatter works

The database stores whole-number cents. For example, `105` means 105 cents, not 105 dollars. Here is the calculation in `format_usd_cents()`:

```python
dollars, remaining_cents = divmod(cents, 100)
return f"${dollars:,}.{remaining_cents:02d}"
```

`divmod(105, 100)` returns `(1, 5)`: one complete group of 100, with five left over. The two variables receive those two results.

The `f` starts a formatted string. `{dollars:,}` inserts commas between groups of three digits. `{remaining_cents:02d}` prints the remaining cents using at least two digits, adding a leading zero when needed. Together they produce `$1.05`.

We never convert the amount to a floating-point number. A float represents some fractions approximately; integer arithmetic lets us keep every cent exact, even for the largest valid stored integer.

The function checks its input first. Negative numbers, decimal numbers, strings, and values too large for SQLite are rejected. `True` and `False` are also rejected: Python treats them as a special kind of integer, but a yes/no value is not a cash amount.

This is a **pure function**: its answer depends only on its input. It does not read the database or change anything. That makes it easy to unit test.

## 5. How the database query works

`load_portfolio(user_id)` uses three existing tables:

| Table | Useful fields this week |
| --- | --- |
| `users` | The account ID and its cash in cents. |
| `holdings` | The owner's ID, stock symbol, and shares owned. |
| `stocks` | A stock symbol and its company name. |

The query starts with the current user's row. It connects holdings using `holdings.user_id = users.id`, then connects company details using `stocks.symbol = holdings.symbol`.

These connections are **LEFT JOINs**. Imagine attaching matching pages to a student's folder: the folder stays in the result even when there are no pages to attach. Without that behavior, an account with no holdings could accidentally disappear from the result.

`WHERE u.id = ?` restricts the result to the verified account. The ID is supplied separately as `(user_id,)`; the comma makes this a one-item tuple. The placeholder keeps the value as data instead of mixing it into SQL instructions. `ORDER BY h.symbol` places holdings in alphabetical order.

The route gets the ID from `g.user`, which authentication prepared for this request. It never trusts an account ID typed into the address bar. Two users can own ACME at the same time without having their share quantities mixed together.

The loader returns a dictionary, which gives names to related values:

```python
{
    "cash_balance_cents": 1000000,
    "holdings": []
}
```

The empty list means the account exists but has no holdings. For a populated account, the list contains dictionaries with `symbol`, `company_name`, and `shares`. Returning `None` has a different meaning: the account no longer exists.

## 6. Why reading must not change records

The loader requests `get_account_db(read_only=True)` and executes a `SELECT`. It contains no `INSERT`, `UPDATE`, or `DELETE`. It also does not run database initialization. The read-only connection provides an additional barrier against accidental writes.

Registration remains the only place that awards starting cash. Refreshing Portfolio or logging in again cannot award it again. Cash is read from SQLite on each request; it is not stored in the browser cookie or replaced with a hard-coded `$10,000.00`.

The page does not query prices or transactions. Reading only the needed fields keeps the data flow easier to explain and avoids passing password hashes or unrelated records to the template.

## 7. Empty, zero, missing, and broken are different

| Situation | Correct response |
| --- | --- |
| Valid account, zero cash | Show `$0.00`. |
| Valid account, no holdings | Show the empty-holdings explanation. |
| Account disappears between login checking and the portfolio query | Clear the stale session and return to Log In. |
| Storage is missing, locked, corrupt, or incompatible | Show the existing safe 503 error page. |

A 503 response means the server cannot currently provide the requested information. Pretending the balance is zero would give the student false information. The app does not repair or replace a damaged database automatically.

## 8. How the HTML and CSS work

The template extends `base.html`, so it inherits the same navigation, account controls, and notices as other pages. An `{% if holdings %}` condition chooses between a table and the empty message. A `{% for holding in holdings %}` loop creates one row per holding.

Jinja escapes inserted text, so a company name containing HTML-like characters is displayed as text. Table captions and `scope="col"` headers describe the data for assistive tools. The only form on Portfolio is the existing protected Log Out form.

The table uses a fixed layout: column widths share the available space. Long values wrap rather than pushing the page beyond a phone's width. A narrow-screen CSS rule gives the Symbol and Shares headers enough room. The largest test values may occupy multiple lines; their digits are not removed or rounded.

## 9. How SDD was followed

You approved [specification 0005](../specs/0005-virtual-cash-and-portfolio.md), then authorized continued work without more prompts. The [implementation/test plan](../plans/0005-virtual-cash-and-portfolio-plan.md) was written before test or application changes; it was not separately reviewed by you.

| Checkpoint | Actual result |
| --- | --- |
| Test collection before implementation | 428 cases collected successfully. |
| Full run against the old application | 38 failed; 390 passed. Failures showed the missing Portfolio behavior. |
| Focused check after implementation | 54 passed; 158 unrelated cases deselected for that focused run. |
| First full implementation run | 428 passed in 26.19 seconds. |
| Final full run after the mobile table refinement | 428 passed in 22.87 seconds. No skips or xfails. |

Only earlier assertions deliberately replaced by the approved Portfolio requirements were revised. History still has its old feature boundary. Test helpers were updated to include the new Python file in disposable project copies.

The tests include exact formatting, two independent accounts owning different quantities of the same symbol, repeated reads that preserve every table, safe storage failures, and a fresh-process persistence check. Tests use temporary databases, not your saved records.

Browser inspection covered both Portfolio states and extreme saved values at both planned sizes. The previously deferred Week 4 account checks were also completed; see the [observations](0004-browser-checklist.md). Browser accounts used a separate temporary database. A fixture nickname initially had 32 characters; login correctly rejected it. The fixture was corrected to the intended valid 30 characters before the long-name checks. No account-validation code was changed.

The main database's file checksum matched its value before this work. The database schema and authentication/security modules also remained unchanged. These checks demonstrate the specific requirements; they are not a claim of a complete public-service security audit.

## 10. Small tasks for you

These exercises are still yours to do. You do not need to finish them all at once.

1. **Five minutes — trace the cash.** Find `cash_balance_cents` in the query and `cash_display` in the template. Explain why changing template text is not how we change a saved balance.
2. **Five minutes — predict the formatter.** Write the answers for `0`, `1`, `105`, and `1234567` cents. Then run `python -m pytest tests/test_portfolio.py -q -k format` and compare the examples.
3. **Ten minutes — explain ownership.** Draw one user, two holdings, and two stocks. Add arrows between matching IDs/symbols. Explain why a catalog row alone does not mean you own shares.
4. **Five minutes — try the page.** Log in, refresh, and log in again. Explain why your starting cash does not increase.
5. **Ten minutes — read one integration test.** Find `test_account_disappearing_between_guard_and_loader_clears_identity`. Explain what it arranges, what request it makes, and what it checks. Do not delete a real account to try this; the test already uses temporary storage.
6. **Two minutes — presentation practice.** Explain, in your own words: “The session identifies the student, a filtered query reads their records, Python formats cents, and the template displays the result.” Then explain why cash alone is not total portfolio value.

No AI is implemented this week. Accurate data selection and clear explanations are foundations for the later educational AI features. The next roadmap topic is controlled sample stock quotes; it starts with its own specification.

## 11. Verified screenshots

These show disposable verification accounts, not your saved account or real money.

![New-account Portfolio on desktop](../screenshots/week-05-empty-desktop.jpg)

[Empty Portfolio on mobile](../screenshots/week-05-empty-mobile.jpg) · [Saved holdings on desktop](../screenshots/week-05-holdings-desktop.jpg) · [Saved holdings on mobile](../screenshots/week-05-holdings-mobile.jpg)
