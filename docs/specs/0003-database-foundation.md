# TradeSim specification 0003: SQLite database foundation

**Status:** Implemented and verified — learner exercise available  
**Roadmap checkpoint:** Week 3  
**Date:** 2026-10-19  
**Prerequisite:** Week 2 navigation is implemented and verified.

## 1. Purpose and visible result

Give TradeSim persistent local storage: information remains available after Python stops and starts again. This increment establishes five related tables and adds three fictional practice-stock records. It teaches tables, keys, relationships, constraints, and reading saved data.

The student will initialize the database and list the saved stocks using terminal commands. The browser will keep its current six pages and their existing messages. This is a database milestone; registration, prices, trading, and dashboard behavior arrive in later increments.

This document specifies the required result. The implementation/test plan and executable tests will be written only after specification approval.

## 2. Scope

### Included

- A local SQLite database with a configurable file location.
- Tables named `users`, `stocks`, `stock_quotes`, `holdings`, and `transactions`.
- An explicit setup command that creates missing tables and seeds fictional stocks without deleting existing records.
- A read-only terminal command that lists the saved stock symbols and names.
- Primary keys, foreign keys, uniqueness rules, and constraints on stored values.
- Safe connection management, persistence, and test isolation requirements.
- A beginner lesson explaining the schema and a short persistence exercise.

### Excluded

- Registration, login, passwords entered by users, sessions, or account pages.
- Giving users virtual cash or providing a cash-management interface.
- Market prices, price history, online data sources, or a populated Stocks web page.
- Buy/sell commands, trade processing, profit/loss calculations, or leaderboard ranking.
- AI features, insight logs, charts, external services, or deployment.
- A reset command, destructive database recreation, or a general migration framework.

Empty future-use tables are included because they let the student understand the relationships now. Their presence does not implement the future features.

## 3. User stories

As a student developer, I want one setup command that creates the database, so that I can prepare the project without manually writing SQL each time.

As a learner, I want to list saved fictional stocks after restarting Python, so that I can observe persistence directly.

As a future TradeSim developer, I want invalid references and duplicate ownership records rejected, so that later features can rely on consistent stored data.

As a tester, I want each test to use a temporary database, so that automated checks cannot damage my practice records.

## 4. Required command behavior

These commands describe the future public interface; they are not implemented by this specification.

### Initialize storage

With the virtual environment active, run from the project folder:

```bash
python -m flask --app app init-db
```

On a new setup, this shall create the database directory and file, all five tables, and exactly the three stock records in section 7. The other four tables shall contain no rows. The command shall report success with exit code 0 and a message that identifies the initialized database file.

Running the command again shall preserve existing rows and their values. It shall insert only missing seed symbols, without duplicating or overwriting an existing symbol. It shall not reset cash, holdings, quotes, or transaction records.

All setup changes shall be committed together. If initialization fails, it shall report failure rather than success and roll back changes made by that attempt. A newly created empty file may remain after a failure, but previously committed records must remain intact. An incompatible existing schema shall produce an explanatory error, not an automatic rebuild.

### Read saved practice stocks

```bash
python -m flask --app app list-stocks
```

This command shall read the configured database and print symbols and company names ordered by symbol. Its output shall explicitly label the records as fictional practice data and state that no market prices are included. It shall include all saved stock rows, not just repeat a hard-coded list of three seeds.

It shall not modify the database, populate missing rows, or silently create a new database. If the database is absent or not initialized, it shall return a nonzero exit code and explain how to run `init-db`. If an initialized database contains no stocks, it shall show a clear empty-state message and return success.

These commands shall not require a running web server or network access.

## 5. Database location and lifecycle

| ID | Requirement |
| --- | --- |
| D-FR-1 | Use Python's built-in `sqlite3` module; add no runtime dependency or separate database server. |
| D-FR-2 | The default database shall be `instance/tradesim.db` under the project folder, resolved to an absolute path rather than depending on the process's working directory. |
| D-FR-3 | Flask configuration shall allow an explicit database-path override for isolated tests. Every database operation shall honor that setting. |
| D-FR-4 | Importing the application and visiting the current six pages shall not create a database, initialize tables, or seed records. Initialization is explicit. |
| D-FR-5 | Connections opened by the application shall enable SQLite foreign-key enforcement and be closed when their application context ends. |
| D-FR-6 | Setup shall satisfy the non-destructive, repeatable, all-or-nothing behavior in section 4. |
| D-FR-7 | `list-stocks` shall query persisted rows and satisfy the ordering, read-only, missing-database, and empty-state behavior in section 4. |
| D-FR-8 | The database file and its temporary SQLite sidecar files shall be excluded from version control. Schema definitions and seed definitions remain source-controlled project files. |

The application may reuse one connection within an application context. It must not retain a single global connection across independent requests or command invocations.

## 6. Schema contract

### Shared conventions

- Numeric `id` columns are integer primary keys, generated when omitted.
- Required columns cannot be `NULL`. No blank usernames, symbols, company names, sectors, or password-hash values are accepted.
- Money fields store **whole-number cents**, and share quantities store whole numbers. Fractional values such as 1.5 shares or 12.5 cents are invalid; monetary and quantity columns must store integer values.
- New row creation times use UTC text in the format `YYYY-MM-DDTHH:MM:SSZ` when not supplied. The initialization process does not create any sample users or activity.
- Foreign keys reference existing parent records. Deleting a referenced parent is rejected; it does not silently cascade into deleting holdings or history.
- Future application validation still has a role. Database constraints protect the stated stored-data rules; they do not by themselves implement trading permissions or password security.

### `users` — future account ownership

| Column | Stored value and rule |
| --- | --- |
| `id` | Integer primary key. |
| `username` | Required, nonblank text; unique with case-insensitive comparison for ASCII letters. Further registration-format rules belong to Week 4. |
| `password_hash` | Required, nonblank text reserved for a password hash; there shall be no plaintext-password column. Hash creation and checking belong to Week 4. |
| `cash_balance_cents` | Required nonnegative integer, default 0. The database setup does not grant starting money. |
| `created_at` | Required UTC creation timestamp, generated when omitted. |

### `stocks` — allowed fictional practice symbols

| Column | Stored value and rule |
| --- | --- |
| `symbol` | Required, nonblank text primary key; symbols are stored in uppercase ASCII letters, 1–10 characters. |
| `company_name` | Required, nonblank text. |
| `sector` | Required, nonblank text describing the fictional company. |

### `stock_quotes` — reserved for later sample prices

| Column | Stored value and rule |
| --- | --- |
| `id` | Integer primary key. |
| `symbol` | Required foreign key to `stocks.symbol`. |
| `price_cents` | Required positive integer. |
| `recorded_at` | Required UTC timestamp identifying the observation. No automatic timestamp is assumed for imported sample observations. |

The pair `(symbol, recorded_at)` shall be unique. This prevents the same symbol from having two quotes with the same observation time. No quote records are seeded in this increment.

### `holdings` — reserved for later owned shares

| Column | Stored value and rule |
| --- | --- |
| `id` | Integer primary key. |
| `user_id` | Required foreign key to `users.id`. |
| `symbol` | Required foreign key to `stocks.symbol`. |
| `shares` | Required positive integer. Zero ownership is represented by the absence of a holding row. |
| `cost_basis_cents` | Required nonnegative integer representing the total recorded purchase cost of the currently owned shares. |

The pair `(user_id, symbol)` shall be unique: one current holding per user and symbol. Setup creates no holdings.

The roadmap's `average_cost` was a conceptual display value. This specification stores total cost basis instead: two shares costing 1,001 cents in total can be represented exactly, even though their average cost is 500.5 cents. Future portfolio code can calculate the displayed average. Partial-sale allocation and rounding rules will be specified before selling is implemented.

### `transactions` — reserved for later simulated trade history

| Column | Stored value and rule |
| --- | --- |
| `id` | Integer primary key. |
| `user_id` | Required foreign key to `users.id`. |
| `symbol` | Required foreign key to `stocks.symbol`. |
| `trade_type` | Required text: exactly `BUY` or `SELL`. |
| `shares` | Required positive integer. |
| `price_cents` | Required positive integer recording the simulated execution price. |
| `total_cents` | Required positive integer, equal to `shares × price_cents`. |
| `created_at` | Required UTC creation timestamp, generated when omitted. |

The schema stores a trade record; it does not perform a trade, update cash, or calculate profits. Rules for atomic cash/holdings/history updates belong to the later trading specifications. No transactions are seeded here.

### Relationships in plain language

- One user can have many holdings and many transaction records.
- One stock can have many quotes, holdings, and transaction records.
- A holding or transaction cannot refer to an unknown user or stock.

## 7. Fictional seed data

| Symbol | Company name | Sector |
| --- | --- | --- |
| ACME | Acme Practice Company | Technology |
| BRAVO | Bravo Learning Company | Consumer Goods |
| CEDAR | Cedar Demo Company | Energy |

These records are invented teaching data. They are not assertions about real companies or market tickers, and they contain no prices. Initialization inserts a missing symbol with these values; it preserves any existing row with that symbol.

## 8. Data integrity, error handling, and regression requirements

| ID | Requirement |
| --- | --- |
| D-QR-1 | The schema shall enforce the required values, integer/positive-value rules, uniqueness, relationships, and total calculation described above. |
| D-QR-2 | Executed SQL with supplied data values shall use bound parameters instead of constructing SQL by inserting values into strings. |
| D-QR-3 | Expected setup and query failures shall return explanatory terminal messages with nonzero exit codes; they shall not claim successful initialization or erase existing data. |
| D-QR-4 | Committed data shall remain available through a new connection and a new command invocation. |
| D-QR-5 | Pytest database checks shall use fresh temporary files and close connections; they shall not initialize, overwrite, or query the student's default practice database. |
| D-QR-6 | All existing homepage and navigation requirements remain valid, including their notices and placeholder messages. The current 36 test cases remain part of regression verification. |
| D-QR-7 | The project shall include a student-readable explanation of each table, the relationships, commands, cents representation, and persistence exercise. |

These requirements apply to storage within the local class project. The schema does not yet provide authentication, a secure API, or full transaction-history immutability against someone editing the database directly.

## 9. Acceptance criteria

1. On a fresh configured path, `init-db` succeeds and creates all five tables plus the three specified stock rows; other tables are empty.
2. Re-running initialization preserves the number and values of existing records, including edited seed names and unrelated valid stock rows. A missing seed symbol is restored without replacing other rows.
3. `list-stocks` displays saved rows ordered by symbol, including an additional fictional row inserted in a temporary verification database. It labels the data as fictional and contains no market prices.
4. Listing missing/uninitialized storage produces clear instructions and a nonzero result without creating a database. Listing an initialized empty stocks table succeeds with an empty-state message.
5. Reopening storage through a new connection and command invocation returns the committed seed data.
6. Invalid references, duplicate keys/pairs, blank required text, invalid symbols, negative cash, nonpositive quantities/prices, fractional stored quantities/money, invalid trade types, and inconsistent transaction totals are rejected.
7. Valid test-only rows demonstrate the user-to-holding and stock-to-quote relationships. Attempts to delete referenced users/stocks are rejected.
8. A failed initialization rolls back that attempt's changes and preserves previously committed data. An incompatible schema is reported without destructive repair.
9. Every application-managed connection enables foreign keys and is closed after its context. Tests use only their configured temporary storage.
10. Importing the app or visiting its six current pages leaves an absent database absent. All existing homepage/navigation checks still pass.
11. The walkthrough provides a repeatable persistence demonstration and a simple explanation of the cents and cost-basis choices.

Acceptance evidence will be collected with pytest and the documented local commands after approval. Detailed test cases and implementation steps belong to the following Planning phase.

## 10. Student explanation

Think of a database as related school record sheets. A `users` table is a student roster; each row has a unique ID. A `holdings` table is like a record of books borrowed by students: it refers to the owner's ID instead of repeating the whole student record.

- A **table** stores one category of information.
- A **row** is one record, such as ACME's name and sector.
- A **primary key** uniquely identifies a row.
- A **foreign key** points to an existing row in another table.
- A **constraint** is a rule the database enforces, such as refusing negative cash.
- A **commit** saves the current changes; a **rollback** cancels uncommitted changes after failure.
- **Persistence** means saved data is still present after the program exits.

The future exercise is to initialize storage, list the three records, exit Python, then run the listing command again. Seeing the same records demonstrates persistence. Account and trading records remain empty until their own features are approved.

## 11. Approval record

Review this specification before the implementation/test plan is written. Once approved, proceed through Planning, Testing, and Implementation in that order, with tests defined and run before application changes.

- Approved by: Project owner, responding “lets continue” to the specification approval request.
- Date: 2026-10-19
- Requested changes: None. Proceed through Planning, Testing, and Implementation in sequence.

## 12. Verification record

**Date:** 2026-10-19

- Plan written before tests; tests written and run before database/application implementation.
- Initial suite: **92 failed, 37 passed**. Missing database commands/configuration caused the expected failures; all 36 Week 1–2 checks still passed.
- Completed suite: `.venv/bin/python -m pytest -q --tb=short` → **129 passed in 1.77s**. The 93 database cases include command behavior, parameterized schema constraints, persistence, connection lifetime, and rollback.
- A trigger-induced seed failure proved that both partial seed inserts and new table creation roll back while existing data stays intact.
- Repeated initialization preserved edited seeds, unrelated valid records, and all five tables' saved data. Missing seed symbols were restored. A compatible partial schema could be completed; an incompatible schema was refused without rebuilding it.
- Listing was checked for sorted persisted data, read-only access, missing/uninitialized storage, and an empty table. Corrupt storage and invalid directory errors preserve the existing content.
- Schema checks covered required values, integer cents/shares, uppercase symbols, timestamps, uniqueness, foreign keys, referenced-parent deletion, and transaction totals. Test-only data did not create real user accounts or trades.
- Test databases used temporary paths. A disposable project import proved that the default path is absolute and that importing the app does not create storage. All six page requests also leave absent storage absent.
- Local demonstration: `init-db` created `instance/tradesim.db`; a separate `list-stocks` Python process displayed ACME, BRAVO, and CEDAR with their expected names.
- Read-only inspection of the local database found **3 stocks** and **0 users, quotes, holdings, and transactions**.
- Existing pages and all 36 original page tests remain unchanged in behavior. No new package was installed.

The compatibility check deliberately compares stored table definitions strictly. It does not migrate schemas or repair arbitrary existing data. The current SQL reader handles this project's five simple table statements; future triggers or migrations need a separately designed reader. The database does not yet implement login or trading logic.

See [the Week 3 walkthrough](../lessons/0003-database-walkthrough.md) for the commands and student explanation checkpoint.
