# Week 7 — Buying with virtual cash

## What we built

You can select a fictional stock, open its Buy form, and purchase whole practice shares. The page shows the saved sample price, its date, your available virtual cash, and the quantity you are about to submit. This is arithmetic inside the classroom database; no real trading service is involved.

For example, two ACME shares at $125.00 cost $250.00. A new account's $10,000.00 becomes $9,750.00, its ACME holding becomes two shares, and one BUY transaction records the event.

## Follow the request

1. The browser requests `/buy/ACME`. The login guard verifies the account.
2. `load_trade_form()` reads the saved quote and cash. It also creates a signed order intent. Reading the form does not buy anything.
3. The learner submits a quantity. The route checks the existing CSRF token.
4. `execute_trade()` checks the quantity and signed intent, opens a database transaction, then reads the current price, cash, and shares again.
5. If all rules pass, it updates cash and holdings, appends a transaction, and saves a receipt. The changes commit together.
6. A 303 redirect takes the browser to Portfolio. Refreshing Portfolio is a read, not another purchase.

## Why check again after showing the form?

The form could have stayed open while another request spent cash or a teacher imported a newer sample. The page's displayed values are not permission to spend an old balance. The server must re-read the saved facts when processing the order.

The browser sends a quantity and signed intent, not an authoritative price. Adding `price_cents=1` or another student's ID to a request does not change the server's calculation or ownership.

`parse_shares()` accepts 1–10,000 whole shares using ordinary ASCII digits. It rejects decimals, negative values, spaces, leading zeros, and very long values. The server checks these rules even if a browser input looks valid.

## The transaction is an all-or-nothing envelope

Imagine a school club transferring points into prize tickets. Subtracting points without recording tickets would be wrong. Recording tickets without subtracting points would also be wrong.

The database transaction keeps cash, shares, cost basis, the trade record, and the receipt in one envelope. `with connection:` commits on success and rolls back when an exception leaves the block. `BEGIN IMMEDIATE` reserves the writer before checking the balance. Two requests cannot both spend the same old cash.

Money stays in integer cents. Python can multiply very large integers, but SQLite has a maximum stored integer. The code checks totals, share additions, and accumulated cost basis before storing them.

**Cost basis** means the total virtual amount paid for the shares still held. Buying two shares for 25,000 cents sets a 25,000-cent basis. Buying another for 12,500 cents produces three shares and a 37,500-cent basis. It is a total, not a per-share quote.

## Why the form has two different tokens

The CSRF token checks that the action comes through the account's form flow. The **signed order intent** binds this particular form to an account, stock, BUY action, quote ID, and random nonce. A nonce is a one-use random identifier.

`URLSafeTimedSerializer` comes with Flask's existing dependencies. Its signature detects changes; it does not encrypt the contents. The intent contains no password. It expires after 15 minutes. A changed quote makes the order stale and asks the learner to review a fresh form.

A successful nonce is saved in `trade_receipts`, pointing to its committed transaction. If the same form is submitted twice, the second request finds that receipt and does not buy twice. This works across concurrent requests and process restarts while the signed form remains valid. Opening and submitting a fresh form is a new intentional purchase.

## The small database extension

The original five tables are unchanged. `init-trading` explicitly adds `trade_receipts` and checks its definition. No request creates tables automatically. Later Week 8 extends the same setup command for sale cost records.

For a fresh installation, run the setup commands in the README. Repeating setup preserves existing accounts and trades; it does not reset them.

## Code and tests to read

- [trading.py](../../trading.py): validation, signed intents, storage setup, and atomic trade processing.
- [trade.html](../../templates/trade.html): the shared trade form, labels, price/date, and errors.
- [app.py](../../app.py): the guarded Buy route and redirect.
- [test_buy.py](../../tests/test_buy.py): successful purchases, bad input, replay, concurrency, expiry, and rollback.

The initial test run had **27 expected failures** because trading did not exist. During verification, two test arrangements were corrected: a separate guest client was needed, and only the intent's timestamp should be aged—not the login cookie. No acceptance rule was relaxed. The final full result is recorded in [plan 0007](../plans/0007-simulated-buying-plan.md).

## Small tasks

1. Predict your balance after buying one ACME share. Try one practice purchase and compare the result.
2. Explain why `GET /buy/ACME` and `POST /buy/ACME` have different responsibilities.
3. Find the `BEGIN IMMEDIATE` statement and explain the two-request overspending problem it prevents.
4. Run `python -m pytest tests/test_buy.py -q`. Read the forced-receipt-failure test: why must the earlier cash/holding updates be undone too?
5. Explain the difference between re-submitting one form and submitting a newly opened form.

These are student exercises, not actions performed automatically in your account. All verification purchases use temporary databases. This week teaches validation, exact arithmetic, transactions, and idempotency (handling the same request again without repeating its effect). AI remains a later milestone.
