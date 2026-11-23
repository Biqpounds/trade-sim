# Week 10 — An optional classroom leaderboard

## What we built and why

The Leaderboard page compares participating students' **total virtual account values**. Everyone begins with the same $10,000 of pretend money. This makes a useful programming exercise in sorting, percentages, database relationships, and privacy. It does not measure real investing skill.

Creating an account does not put it on the board. A signed-in student must press **Join leaderboard** after reading what becomes visible: their nickname, total virtual value, and return. **Leave leaderboard** removes that listing without deleting the account or any trades. Cash breakdowns, owned shares, and transaction history stay private.

## Follow one click through the code

1. The browser requests `/leaderboard`. `app.py` calls `load_leaderboard()` in [leaderboard.py](../../leaderboard.py).
2. The loader opens a read transaction: a consistent snapshot of the database. It selects accounts that have a row in `leaderboard_members`.
3. For each participant, it calls `dashboard_in_snapshot()` from [valuation.py](../../valuation.py). The dashboard and leaderboard therefore use the same arithmetic.
4. A participant without every required sample price is counted as waiting. Missing information is not treated as a zero-dollar holding.
5. The loader builds small dictionaries containing only the allowed public information, sorts them, assigns ranks, and keeps the first 50 entries.
6. [leaderboard.html](../../templates/leaderboard.html) turns those dictionaries into labeled cards. The template is responsible for presentation, not calculating balances.

Joining is a separate POST request. The route checks the login session and CSRF token, reads the current user's identity from `g.user`, and calls `change_membership()`. A posted `user_id` cannot enroll someone else. The database change commits before a 303 redirect reloads the board.

Think of GET as reading the classroom noticeboard. POST is handing in a signed request to change your participation. Refreshing the noticeboard should never sign you up.

## How ranking works

Suppose these are three participating accounts:

| Nickname | Total virtual value | Rank |
| --- | --- | --- |
| Alex | $10,075.00 | 1 |
| Bea | $10,075.00 | 1 |
| Chris | $10,020.00 | 3 |

Alex and Bea tie for first. Chris is third because two people are ahead. This is called **competition ranking**: 1, 1, 3. Nicknames give ties a predictable display order without breaking the tie.

In `eligible.sort(...)`, the negative total places larger amounts first. `casefold()` makes nickname ordering consistent across letter case. Sorting uses exact integer cents, not formatted money strings. Alphabetically sorting `"$900.00"` and `"$10,000.00"` would not reliably compare their amounts.

The return formula is:

```text
total virtual value = cash + sum(shares × saved sample price)
change = total virtual value − 1,000,000 cents
return percent = change ÷ 1,000,000 × 100
```

For $10,075, the change is $75 and return is 0.75%. The shared $10,000 start means sorting by total gives the same ranking as sorting by exact return. Rounded return labels are not used to break ties.

## Why one extra table is enough

`leaderboard_members` contains one column: `user_id`. Its primary key prevents duplicate participation, and its foreign key links it to an existing user. A row means “joined”; no row means “not joined.” We do not save copied balances here because those copies would become outdated after a trade.

`INSERT ... ON CONFLICT ... DO NOTHING` makes repeated joining harmless. Deleting an already-absent membership also does nothing. This is **idempotency**: repeating the same action has the same result as doing it once.

The eight tables now have separate jobs:

| Table | Everyday analogy | Purpose |
| --- | --- | --- |
| `users` | Student account card | Nickname, password hash, virtual cash |
| `stocks` | Product catalog | Fictional symbols and company information |
| `stock_quotes` | Dated price list | Saved teaching prices in integer cents |
| `holdings` | Current inventory | Shares and remaining cost owned by a user |
| `transactions` | Receipt book | Completed BUY/SELL quantities and execution prices |
| `trade_receipts` | Duplicate-request check | Links a successful form nonce to its transaction |
| `sale_results` | Cost allocation note | The cost assigned to a completed sale |
| `leaderboard_members` | Participation list | Accounts that chose to appear publicly |

The original five table definitions remain unchanged. Explicit setup commands add three extension tables. Ordinary page visits never create tables or import quotes.

## The tests and what they prove

[test_leaderboard.py](../../tests/test_leaderboard.py) covers private defaults, joining/leaving, ties, changing valuations, missing prices, forged identities, guest access, CSRF, incompatible storage, large integers, and escaped nicknames. Its initial run had **13 expected failures** before implementation; the focused run then passed all 13.

The final browser walkthrough found that stock detail, Buy, and Sell pages did not mark Stocks as the current navigation section. We added three regression cases first; all three failed. The shared template was then fixed. The final complete suite passed **527 tests in 24.19 seconds** on 2026-11-02, with no skipped or expected-failure cases. These checks are evidence for the defined behavior, not a claim of production readiness.

Read [the browser and storage verification record](0010-browser-verification.md) for the observed practice journey, screenshots, and backup details. The test account and its changing-price example were separate from the main database.

## Small tasks for you

1. Open the app, create a practice account if needed, and inspect Leaderboard before joining. Explain why creating an account and choosing public participation are different actions.
2. Join, observe the nickname/value/return shown, then leave. Check that Portfolio and History still work.
3. On paper, rank totals of $10,100, $10,100, $10,050, and $9,900. Expected ranks: 1, 1, 3, 4.
4. Run `python -m pytest tests/test_leaderboard.py -q`. Read the forged-identity test and explain why the server must select the user from the session.
5. Find `eligible[:50]` and explain Python list slicing. The limit controls display size; this small classroom implementation still calculates every participant before sorting. It is not designed for millions of accounts.
6. Give a two-minute explanation of a trade: browser form → Flask route → validation → atomic database changes → dashboard. Then explain how the leaderboard reuses the dashboard calculation.

These are learning exercises for you to complete; automated verification has not completed them on your behalf. The [HTML study guide](../../tradesim-week-10-guide.html) collects the architecture, weekly lessons, formulas, and a short presentation script.

## Where we stop

Weeks 1–10 are implemented. Learn remains a placeholder. Week 11 will introduce measured trends and a transparent rule-based explainer, followed later by educational insights and evaluation. No AI service, live market feed, real trading, or public deployment has been added.
