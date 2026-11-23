# Week 3: give TradeSim a memory

TradeSim now has a SQLite database containing three fictional companies. You can close Python, run a new command, and read those same records. This is **persistence**: information remains after a program stops.

This week changes storage behind the website. Your browser still shows the six Week 2 pages. Accounts, prices, and simulated trading will use this database in later weeks.

## 1. Try the result first

Open a terminal and run:

```bash
cd "/Users/biqpounds/Desktop/TRADE SIM"
source .venv/bin/activate
python -m flask --app app list-stocks
```

The local database has already been initialized. You should see:

```text
Fictional practice stocks - no market prices included.
ACME | Acme Practice Company
BRAVO | Bravo Learning Company
CEDAR | Cedar Demo Company
```

The output comes from saved database rows, rather than a list printed directly by Python. These are invented practice companies, and no stock prices are stored yet.

On a fresh copy of the project, first run:

```bash
python -m flask --app app init-db
```

`init-db` means “initialize the database.” It creates missing tables and adds missing practice symbols. Running it again keeps existing records. It is not a reset command.

Each terminal command starts a Python process, does its work, and exits. You do not need the web server running to use either command.

## 2. What each new file does

| File | Its job |
| --- | --- |
| [schema.sql](../../schema.sql) | The blueprint for tables, columns, and rules. |
| [database.py](../../database.py) | Opens/closes connections and implements the two terminal commands. |
| [app.py](../../app.py) | Now also tells Flask where storage lives and registers database support. |
| [tests/test_database.py](../../tests/test_database.py) | Checks persistence, constraints, errors, and repeat setup using temporary databases. |
| [tests/conftest.py](../../tests/conftest.py) | Supplies a separate temporary database path to each test. |
| `.gitignore` (working folder only) | Excludes local database files and test cache from version control. Hidden configuration files are omitted from the classroom ZIP. |
| `instance/tradesim.db` | The actual saved data. This is a database file, not Python or a text document to edit. |

You can think of `schema.sql` as a blank school-record form and `tradesim.db` as the filing cabinet containing filled-in forms. Both matter: the schema gives structure, while the database stores actual records.

## 3. Tables, rows, and columns

A **table** holds one kind of record. A **row** is one record. A **column** holds one property of that record.

For example, the `stocks` table has the columns `symbol`, `company_name`, and `sector`. One row contains ACME, Acme Practice Company, and Technology.

The database has five tables:

| Table | Purpose | Current saved rows |
| --- | --- | --- |
| `users` | Future accounts, password hashes, and virtual balances. | 0 |
| `stocks` | The allowed practice companies. | 3 |
| `stock_quotes` | Future sample prices at particular times. | 0 |
| `holdings` | Future records of which shares a user owns. | 0 |
| `transactions` | Future simulated buy/sell records. | 0 |

Creating an empty table does not implement the feature. For example, a `users` table exists, but there is no registration form or login logic yet.

## 4. Keys connect records

A **primary key** is a unique identifier. A user's integer `id` identifies one user, and a stock's `symbol` identifies one practice company.

A **foreign key** refers to a record in another table. A future holding will have a `user_id` and a `symbol`. Those values point to an existing user and stock.

Imagine a library loan record containing a student ID and a book ID. The school does not need to repeat the entire student's details in every loan. In the same way, holdings can refer to users and stocks through their keys.

This SQL line in `holdings` expresses one relationship:

```sql
user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT
```

It means the owner ID is required, must refer to an existing user, and prevents deleting that user while a holding still refers to them. `get_db()` enables SQLite's foreign-key checks for each connection.

## 5. Constraints catch invalid records

A **constraint** is a rule SQLite checks when a row is inserted or changed.

- `NOT NULL` means the value cannot be missing.
- `UNIQUE` prevents duplicates, such as two holdings for the same user and stock.
- `CHECK` requires a condition to be true.

For example:

```sql
CHECK (typeof(shares) = 'integer' AND shares > 0)
```

This requires a stored whole-number quantity greater than zero. A value of 1.5 shares, zero, or a negative number is rejected. Whole-number shares are a deliberate simplification for this class project.

The longer text checks use `trim` to reject text made entirely of spaces, tabs, or newlines. Symbol checks allow only 1–10 uppercase English letters. Timestamp checks require the documented UTC format. You do not need to memorize every SQL function now; start by identifying which rule each check protects.

These database rules do not replace future application checks. For instance, the schema can store a positive trade quantity but cannot yet decide whether a logged-in person owns those shares. That requires later trading code.

## 6. Why money uses cents

We store money in integer cents: $10.25 is stored as `1025`. This avoids relying on approximate decimal values for currency arithmetic.

The `cash_balance_cents` column defaults to 0. Registration will assign the approved starting virtual balance in a later increment. Running setup never grants money.

`cost_basis_cents` records the total purchase cost assigned to a holding. For example, a total cost of 1,001 cents for two shares is stored exactly. The average is 500.5 cents per share, which the future display code can calculate. Rules for allocating cost when selling part of a holding will be specified later.

## 7. Follow initialization through the code

1. Flask finds the registered `init-db` command.
2. `schema_statements()` reads the table definitions from `schema.sql`.
3. `expected_definitions()` builds a tiny temporary database in memory so SQLite can report the expected table definitions.
4. `get_db(create=True)` opens or creates the configured local file.
5. `check_schema()` checks any existing TradeSim tables against the expected definitions.
6. One transaction creates missing tables and inserts missing seed symbols.
7. Success commits the changes. An error rolls them back and produces an explanatory message.
8. Flask's context cleanup closes the connection.

The temporary in-memory database is only for checking definitions; your practice records remain in the file. The comparison is intentionally strict. Hand-editing table definitions can cause an incompatibility error, and the program will not delete data to repair it automatically.

## 8. Commit and rollback

Here is the important structure from `init_db()`:

```python
with connection:
    connection.execute("BEGIN IMMEDIATE")
    # Check/create tables and insert seed rows here.
```

A **database transaction** groups related changes. When the block finishes successfully, the changes are committed—saved together. If an exception occurs, the changes in this transaction are rolled back.

Think of submitting a school form that needs every required section. You want one completed submission, not half a saved form. Similarly, setup must not save two companies and half the schema if a later step fails.

This use of “transaction” means a group of database changes. The table named `transactions` will eventually store simulated stock trades. The two meanings are related but not identical.

## 9. Parameters keep text separate from SQL instructions

The seed insert uses question-mark placeholders:

```python
connection.executemany(
    "INSERT INTO stocks (symbol, company_name, sector) VALUES (?, ?, ?) "
    "ON CONFLICT(symbol) DO NOTHING",
    SEED_STOCKS,
)
```

`executemany` repeats the insert for each seed row. The `?` markers tell SQLite where data values belong. A company name containing a quote is handled as text instead of being treated as part of the SQL command.

`ON CONFLICT(symbol) DO NOTHING` means an existing symbol keeps its existing row. It does not suppress every kind of data error; an invalid new record still fails.

## 10. How listing and cleanup work

`list-stocks` calls `get_db(read_only=True)`, which opens SQLite in read-only mode. It reads:

```sql
SELECT symbol, company_name FROM stocks ORDER BY symbol
```

`SELECT` asks for columns, `FROM` identifies the table, and `ORDER BY` sorts the result. The rows are then printed. Listing does not create, seed, or update the database.

Flask's `g` object holds connection references for the current application context. Think of it as a temporary work tray for one command or request. `close_db()` empties that tray and closes its connections afterward; it is not permanent global storage.

The app's `DATABASE` setting identifies the file. It normally points to `instance/tradesim.db`; tests replace it with a temporary location. Merely importing `app.py` or visiting the current pages does not open/create that file.

## 11. How we proved it works

The tests were written before implementation. Initially, **92 failed and 37 passed**, mostly because the database commands did not exist. After implementation, **all 129 cases passed**: 36 existing page checks plus 93 database checks.

Examples of what they verify:

- Repeating setup keeps saved data and avoids duplicate seeds.
- Reading in a new Python process finds committed records.
- Invalid amounts, duplicates, and unknown owners/stocks are rejected.
- A deliberate insertion failure rolls back partial inserts and new tables.
- An incompatible schema or corrupt file produces an error without being rebuilt.
- A quote-containing seed name remains data and cannot delete a table.
- Connections close after use; read-only connections reject writes.

Temporary test records demonstrate relationships without adding sample users or trades to your actual practice database. The shared test fixture restores the app's configuration afterward.

## 12. Your short practice task

1. Run `python -m flask --app app list-stocks` and identify one row and its two displayed columns.
2. Run `python -m flask --app app init-db` again, then list the stocks. You should still see three seed symbols, not six.
3. Close the terminal, open another, activate the environment, and list again. Explain why the records survived.
4. Run `python -m pytest -q` and look for `129 passed`.
5. Find the foreign key in the `holdings` table and explain which record it points to.

For your presentation, try: “TradeSim stores data in a SQLite file. The schema defines five related tables and constraints that reject invalid records. Initialization commits its changes together and can be repeated without resetting data. Tests use temporary files, and a separate command proves the saved records survive after Python exits.”

The next topic is registration and login. It will use the `users` table after a separate specification is approved.
