# Week 8 — Selling and understanding your trade history

## What we built

You can sell practice shares you own and read your private trade history. Selling adds virtual cash, removes shares, and saves the exact execution price. You cannot sell another account's shares or more than your own quantity.

History shows newest trades first. Filters select BUY or SELL and an optional symbol; each page shows up to 20 trades. Filtering changes what you read, not what is stored. A sale can show a positive or negative realized result.

## A sale from beginning to end

The guarded Sell route calls the same form and transaction functions used for buying. The signed form says SELL, so a BUY form cannot be submitted as a sale. The server checks CSRF, quantity, current quote, current ownership, cash limits, and the duplicate-submit receipt.

Inside the transaction it calculates proceeds, allocates some of the holding's original cost, updates cash/shares/cost, inserts a SELL record, inserts its allocated cost in `sale_results`, and records the receipt. If any step fails, all changes roll back. If no shares remain, it deletes the empty holding instead of keeping a meaningless zero-share row.

## Cost basis with a simple example

Suppose you bought three shares for a total of 100 cents. One share's mathematical average cost is 33⅓ cents, but the database stores whole cents.

Our classroom rule is:

```python
allocated_cost = total_cost * shares_sold // shares_owned
```

The `//` operator takes the whole-number quotient. Selling the first share allocates 33 cents and leaves 67 cents with two shares. Selling one more allocates 33 cents and leaves 34 cents with one share. Selling the final share allocates all 34 remaining cents. The three allocated costs total exactly 100 cents.

This rule preserves every cent. It is a deliberately explained simulator rule, not advice about tax reporting.

**Realized result = sale proceeds − allocated cost.** If the first share sells for 40 cents, its realized result is 40 − 33 = +7 cents. If it sells for 20 cents, the result is −13 cents. “Realized” means the sale has happened; the gain or loss is no longer just a change in the estimated value of shares you still hold.

## Why save allocated cost separately?

After a sale, the remaining holding has a smaller cost basis. Looking at that holding later cannot tell us exactly how much cost belonged to an older sale. `sale_results` stores that cost once and links it to the transaction ID. History subtracts the saved cost from the saved proceeds.

The original five table definitions are unchanged. The explicit `init-trading` command adds the sale-cost table alongside the receipt table. Existing/legacy SELL rows without a matching cost record display “Unavailable”; the program does not invent a result for them.

## Why history does not use today's sample price

A transaction is a record of an event. If you bought at $125.00, that price remains in the record even if a later teaching sample is $150.00. Current valuation and historical execution have different jobs.

`load_history()` always filters by the verified user's ID. Optional type/symbol values use bound SQL parameters. The query sorts by time descending and then ID descending, so trades with the same second still have a stable order.

For pagination, the query asks for 21 records but displays at most 20. The extra record tells it whether a Next page link is needed. Invalid page numbers and filters return a controlled 400 response. Filters remain in next/previous links.

## Files to read

- [trading.py](../../trading.py): `allocate_cost()` and the SELL branch inside the shared transaction.
- [history.py](../../history.py): owned transaction queries, pagination, and realized-result calculation.
- [history.html](../../templates/history.html): labeled filters and responsive transaction cards.
- [test_sell_history.py](../../tests/test_sell_history.py): arithmetic, privacy, immutable prices, sale rollback, and simultaneous sale checks.

Before implementation, **23 new cases failed in 0.60s**, showing missing sale/history behavior. A revised empty-history assertion also failed as expected. Actual full verification is recorded in [plan 0008](../plans/0008-selling-and-history-plan.md). All trades made by automated verification use disposable databases.

## Small tasks

1. Buy two practice shares, sell one, and locate both events in History. Explain the change in cash and shares.
2. Work out the three-share/100-cent example on paper. Explain where the last cent goes.
3. Filter to SELL, then clear the filter. Explain why the hidden BUY records were not deleted.
4. Read the concurrent-sale test and explain why only one of two attempts to sell all three shares can succeed.
5. Run `python -m pytest tests/test_sell_history.py -q`. Choose a loss test and describe its expected arithmetic.

The bundled prices are frozen. Buying and immediately selling at the same sample normally produces no gain or loss. Price-change examples in tests use explicitly prepared temporary samples; the application does not invent live price movement. No AI is implemented this week.
