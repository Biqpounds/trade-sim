# Week 6 — Fictional stock prices

## What we built

Stocks now lists fictional companies and their latest saved sample prices. Select a company to see its dated price history. The yellow notice explains that these are fixed teaching examples, not live market prices.

The sample file contains three days for three companies. ACME ends at $125.00, BRAVO at $80.00, and CEDAR at $50.00. No online account, API key, or network feed is needed. Dates belong to the dataset; reopening the page does not make old data current.

## Follow the data

`data/sample_quotes.json` → explicit import command → `stock_quotes` table → `market.py` query → Flask route → HTML template.

**JSON** is a text format for lists and named values. A record such as `{"symbol":"ACME","price_cents":12500,"recorded_at":"2026-01-05T12:00:00Z"}` has three named fields. The price is an integer number of cents. The `Z` means UTC, a shared time standard.

`read_sample_quotes()` validates the entire file before any write. It checks keys, types, positive prices, dates, and duplicate symbol/time pairs. Checking `type(price) is int` also rejects Python's Boolean values, which otherwise behave like integers.

`load-sample-quotes` starts a database transaction. A transaction groups changes so either every row is accepted or none of them is. Identical existing quotes are left alone; conflicting values cause the whole import to roll back. This prevents half of a dataset being silently installed.

`latest_quote()` sorts timestamps from newest to oldest. It does not assume the last inserted row has the newest date. This matters when historical data is imported after a newer quote.

`load_market()` obtains a read-only connection. A GET request reads data; it never imports the file or resets prices. Missing prices receive an honest message. Missing storage produces a safe error rather than invented prices.

The templates loop through stock dictionaries and price history. Jinja escapes company names. A table caption and column headers explain the history. CSS lets long names and times wrap on a small screen.

## Files to explain

- [market.py](../../market.py): validation, import command, and read queries.
- [sample_quotes.json](../../data/sample_quotes.json): deliberately small, inspectable dataset.
- [stocks.html](../../templates/stocks.html) and [stock_detail.html](../../templates/stock_detail.html): catalog and detail displays.
- [test_quotes.py](../../tests/test_quotes.py): behavior and import checks.

## Test-first evidence

Before implementation, the new test file had **16 failures and 5 passes** in 0.45 seconds. The failures identified the missing module, importer, and price display. Invalid detail URLs already returned 404. The full result after implementation is recorded in [plan 0006](../plans/0006-sample-quotes-plan.md).

Tests use temporary databases. They compare records before/after GET requests and failed imports, check duplicate/conflicting data, and ensure public pages do not reveal private cash.

## Small tasks

1. Open Stocks, then ACME. Find the newest sample and explain why its date is not today's date.
2. Read one JSON record and predict its displayed price without running the code.
3. Explain why an unavailable price must not be displayed as `$0.00`.
4. Run `python -m pytest tests/test_quotes.py -q`. Pick the failed-import test and explain why the earlier rows must also be rolled back.
5. In a temporary test database only, add an older quote after a newer one. Predict which will appear as current. The automated test already demonstrates this safely.

For a new installation, initialize the database first, then explicitly run `python -m flask --app app load-sample-quotes`. Repeating this command preserves identical samples; it is not a reset command. Later weeks use these same saved sample prices for simulated trades. No AI is added this week: the concepts are structured data, validation, ordering, and transactions.
