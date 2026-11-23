# Week 3: database implementation and test plan

**Spec:** [0003-database-foundation.md](../specs/0003-database-foundation.md)  
**Date:** 2026-10-19  
**Status:** Implementation and verification complete.

## 1. Small implementation pieces

| File | Responsibility |
| --- | --- |
| `schema.sql` | Define the five tables and their required values, keys, uniqueness, integer cents, timestamps, and reference rules. |
| `database.py` | Open configured connections, close them at context end, initialize atomically, and register `init-db` and `list-stocks`. Store the three fictional seeds here. |
| `app.py` | Configure an absolute default path under `instance/` and register database support. Keep all existing page behavior. |
| `.gitignore` | Ignore local instance storage, SQLite sidecars, and pytest cache. |
| `tests/conftest.py` | Give every test a temporary configured database path and restore Flask configuration afterward. |
| `tests/test_database.py` | Verify commands, persistence, safe repeat initialization, schema rejection, rollback, constraints, and connection lifecycle. |
| `docs/lessons/0003-database-walkthrough.md` | Explain SQL, the five tables, foreign keys, cents, commits, and terminal exercises. |

Python's existing `sqlite3` and Flask's existing CLI support are sufficient. Do not install packages.

## 2. Database design decisions

- Store schema as five ordinary `CREATE TABLE IF NOT EXISTS` statements. Execute them individually inside one explicitly started transaction; seed inserts belong to that same transaction.
- Compare existing relevant table definitions to definitions built from our schema in a temporary in-memory database. Reject differences instead of rebuilding tables. This is deliberately conservative: even an equivalent hand-edited definition may require review. It is not a migration system.
- Keep unknown extra tables intact. Check the five TradeSim tables, including constraints, without rewriting their existing data.
- Open connections lazily. `get_db()` opens existing storage; `get_db(create=True)` permits creation only for initialization; `get_db(read_only=True)` uses SQLite's read-only file mode for listing.
- Cache connections by path and access mode within Flask's application context, and close all of them at teardown. Each connection enables foreign keys. In-memory compatibility checks close their connections explicitly.
- Initialization uses an explicit transaction and targeted conflict handling on the seed symbol. Seed names are bound parameters; existing seed rows keep their current values.
- Missing/uninitialized storage produces a friendly CLI error. Importing the app or requesting its current pages never opens storage.
- Enforce integer storage with `typeof(...)`, positive/nonnegative checks, and the required trade-total equality. Reject whitespace-only text and invalid uppercase symbols. Normalize timestamp validation to the specified UTC format; creation timestamps default to the current UTC time.

## 3. Requirement-to-test mapping

| Test area | Spec requirements | Observable evidence |
| --- | --- | --- |
| Fresh initialization | D-FR-1/2/3/6; acceptance 1 | All five tables, exactly three stock seeds, empty remaining tables, success path displayed. |
| Repeat and partial initialization | D-FR-6; acceptance 2/8 | Existing rows and edits survive; only missing seeds are inserted; compatible missing tables can be created. |
| Listing and persistence | D-FR-7, D-QR-4; acceptance 3/4/5 | Sorted saved rows, fictional/no-price label, new connection/invocation reads same records, missing and empty cases. |
| Constraints and relationships | D-QR-1; acceptance 6/7 | Valid test-only records accepted; bad values, duplicate pairs, unknown parents, and referenced-parent deletion rejected. |
| Atomic failure | D-FR-6, D-QR-3; acceptance 8 | Inject a seed-insert failure with a test-only SQLite trigger; prove both newly created tables and partial inserts roll back. |
| Incompatible or corrupt storage | D-FR-6, D-QR-3 | Clear nonzero error; existing content unchanged; no destructive repair. |
| Connection lifecycle/read-only mode | D-FR-5/7; acceptance 9 | Foreign keys enabled; same context can reuse a connection; teardown closes it; uncommitted writes do not persist; listing mode rejects writes. |
| SQL parameter binding | D-QR-2 | A seed company name containing quotes/SQL-like text is stored as text and cannot modify the schema. |
| No implicit writes and isolation | D-FR-3/4, D-QR-5/6; acceptance 10 | Temporary project import and page visits create no database; test paths are temporary; existing 36 cases still pass. |

Tests exercise the CLI and database together. Parameterized constraint cases check each field's storage contract. Small helper checks cover connection reuse/closing. No future login or trading service is introduced by test records.

## 4. Ordered execution

1. Record approval and finish this plan.
2. Write tests against the commands and small connection API before editing the application.
3. Run pytest. Confirm collection works and new failures identify missing database functionality. Record the expected failing baseline.
4. Add the schema and database module, then integrate configuration and CLI registration with Flask.
5. Run pytest; investigate and correct relevant failures. Preserve existing page tests.
6. Once checks pass, run the actual local initialization and listing commands in separate Python processes to demonstrate persistence. Preserve any existing local data.
7. Refresh the running local server if needed so it uses the integrated app; pages remain as specified in Week 2.
8. Record evidence, update README/progress, and provide a beginner walkthrough and practice commands.

## 5. Limits and learning checkpoint

This milestone provides database storage, not accounts or trade processing. The database enforces local storage rules; later app code must enforce permissions and update cash, holdings, and history together. The compatibility comparison is intentionally strict until a later migration specification exists.

The student should be able to identify a primary key, trace a holding's foreign keys, explain why cents are integers, and demonstrate that committed records persist across commands.

## 6. Execution record

Before application changes, `.venv/bin/python -m pytest -q --tb=no` ran 129 cases: **92 failed, 37 passed in 1.37s**. All 36 existing cases passed, as did the new check that page requests do not create storage. Representative failures confirmed the absent `init-db`/`list-stocks` commands and missing default `DATABASE` configuration. Collection worked without errors. Implementation follows this observed baseline.

After implementation, `.venv/bin/python -m pytest -q --tb=short` reported **129 passed in 1.77s**. No requirement was relaxed to make tests pass.

The real `init-db` command succeeded. A separate Python process ran `list-stocks` and printed all three fictional records. A read-only count confirmed 3 stocks and no user, quote, holding, or transaction rows. The walkthrough and README now describe these commands. All 36 existing page tests passed; page content/styles did not change in this increment.

See [the specification's verification record](../specs/0003-database-foundation.md#12-verification-record) for detail and limitations.
