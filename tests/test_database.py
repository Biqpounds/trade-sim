"""Storage behavior from spec 0003; written before database implementation."""

import importlib
import re
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from helpers import clean_environment


PROJECT = Path(__file__).resolve().parents[1]
TABLES = {"users", "stocks", "stock_quotes", "holdings", "transactions"}
SEEDS = [
    ("ACME", "Acme Practice Company", "Technology"),
    ("BRAVO", "Bravo Learning Company", "Consumer Goods"),
    ("CEDAR", "Cedar Demo Company", "Energy"),
]

# These records exist only in disposable test databases, not in the real app.
VALID_ROWS = {
    "users": {"username": "student", "password_hash": "test-only-hash", "cash_balance_cents": 1000000},
    "stocks": {"symbol": "ORION", "company_name": "Orion Classroom", "sector": "Education"},
    "stock_quotes": {"symbol": "ACME", "price_cents": 500, "recorded_at": "2026-10-19T10:00:00Z"},
    "holdings": {"user_id": 1, "symbol": "ACME", "shares": 2, "cost_basis_cents": 1001},
    "transactions": {"user_id": 1, "symbol": "ACME", "trade_type": "BUY", "shares": 2, "price_cents": 500, "total_cents": 1000},
}


def initialize(app):
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    return result


def connect(app):
    """Test-only connection to the configured temporary path."""
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def insert_row(connection, table, values):
    # Table/column identifiers come only from constants in this test file.
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    return connection.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", tuple(values.values())
    )


def table_names(connection):
    return {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )}


def test_initialize_creates_five_tables_and_only_fictional_stocks(app):
    path = Path(app.config["DATABASE"])
    assert not path.exists()
    result = initialize(app)
    assert str(path) in result.output
    with closing(connect(app)) as connection:
        assert table_names(connection) == TABLES
        assert connection.execute("SELECT * FROM stocks ORDER BY symbol").fetchall() == SEEDS
        for table in TABLES - {"stocks"}:
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        assert "password_hash" in columns
        assert "password" not in columns


def test_reinitialization_preserves_all_saved_records(app):
    initialize(app)
    with closing(connect(app)) as connection:
        for table, values in VALID_ROWS.items():
            insert_row(connection, table, values)
        connection.execute("UPDATE stocks SET company_name = ? WHERE symbol = ?", ("My Acme edit", "ACME"))
        connection.commit()
        before = list(connection.iterdump())
    initialize(app)
    with closing(connect(app)) as connection:
        assert list(connection.iterdump()) == before


def test_reinitialization_restores_only_missing_seed_symbols(app):
    initialize(app)
    with closing(connect(app)) as connection:
        connection.execute("DELETE FROM stocks WHERE symbol = 'CEDAR'")
        connection.execute("UPDATE stocks SET company_name = 'Keep this name' WHERE symbol = 'ACME'")
        insert_row(connection, "stocks", VALID_ROWS["stocks"])
        connection.commit()
    initialize(app)
    with closing(connect(app)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM stocks").fetchone()[0] == 4
        assert connection.execute("SELECT company_name FROM stocks WHERE symbol = 'ACME'").fetchone()[0] == "Keep this name"
        assert connection.execute("SELECT * FROM stocks WHERE symbol = 'CEDAR'").fetchone() == SEEDS[2]


def test_listing_reads_sorted_persisted_rows_without_writes(app):
    initialize(app)
    with closing(connect(app)) as connection:
        insert_row(connection, "stocks", VALID_ROWS["stocks"])
        connection.commit()
    path = Path(app.config["DATABASE"])
    before = path.read_bytes()
    result = app.test_cli_runner().invoke(args=["list-stocks"])
    assert result.exit_code == 0, result.output
    assert "fictional" in result.output.lower()
    assert "no market prices" in result.output.lower()
    symbols = ["ACME", "BRAVO", "CEDAR", "ORION"]
    assert [result.output.index(symbol) for symbol in symbols] == sorted(result.output.index(symbol) for symbol in symbols)
    for _, name, _ in SEEDS + [tuple(VALID_ROWS["stocks"].values())]:
        assert name in result.output
    assert path.read_bytes() == before


@pytest.mark.parametrize("existing_file", [False, True])
def test_listing_missing_or_uninitialized_database_never_creates_or_seeds(app, existing_file):
    path = Path(app.config["DATABASE"])
    if existing_file:
        path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(path)):
            pass
    before = path.read_bytes() if existing_file else None
    result = app.test_cli_runner().invoke(args=["list-stocks"])
    assert result.exit_code != 0
    assert "init-db" in result.output
    if existing_file:
        assert path.read_bytes() == before
    else:
        assert not path.exists()
        assert not path.parent.exists()


def test_listing_empty_initialized_storage_does_not_reseed(app):
    initialize(app)
    with closing(connect(app)) as connection:
        connection.execute("DELETE FROM stocks")
        connection.commit()
    result = app.test_cli_runner().invoke(args=["list-stocks"])
    assert result.exit_code == 0, result.output
    assert "no stocks" in result.output.lower()
    with closing(connect(app)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM stocks").fetchone()[0] == 0


def test_data_persists_in_a_new_python_process(app):
    initialize(app)
    script = (
        "import sys; from app import app; "
        "app.config['DATABASE'] = sys.argv[1]; "
        "result = app.test_cli_runner().invoke(args=['list-stocks']); "
        "print(result.output); sys.exit(result.exit_code)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, app.config["DATABASE"]],
        cwd=PROJECT, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    assert "Acme Practice Company" in result.stdout


INVALID_VALUES = [
    ("users", "username", None), ("users", "username", " \t\n"),
    ("users", "password_hash", None), ("users", "password_hash", " \r\n"),
    ("users", "cash_balance_cents", -1), ("users", "cash_balance_cents", 1.5),
    ("users", "cash_balance_cents", None), ("users", "created_at", None),
    ("users", "created_at", "not-a-date"),
    ("stocks", "symbol", None), ("stocks", "symbol", ""),
    ("stocks", "symbol", "abc"), ("stocks", "symbol", "A1"),
    ("stocks", "symbol", "ABCDEFGHIJK"), ("stocks", "symbol", "ÁBC"),
    ("stocks", "symbol", "A B"), ("stocks", "symbol", "ABC\x00Z"),
    ("stocks", "company_name", None), ("stocks", "company_name", " \t"),
    ("stocks", "sector", None), ("stocks", "sector", "\n\r"),
    ("stock_quotes", "symbol", "MISSING"), ("stock_quotes", "symbol", None),
    ("stock_quotes", "price_cents", 0), ("stock_quotes", "price_cents", -10),
    ("stock_quotes", "price_cents", 1.5), ("stock_quotes", "price_cents", None),
    ("stock_quotes", "recorded_at", None), ("stock_quotes", "recorded_at", "invalid"),
    ("stock_quotes", "recorded_at", "2026-02-30T10:00:00Z"),
    ("holdings", "user_id", 999), ("holdings", "user_id", None),
    ("holdings", "symbol", "MISSING"), ("holdings", "symbol", None),
    ("holdings", "shares", 0), ("holdings", "shares", -1),
    ("holdings", "shares", 1.5), ("holdings", "shares", None),
    ("holdings", "cost_basis_cents", -1), ("holdings", "cost_basis_cents", 0.5),
    ("holdings", "cost_basis_cents", None),
    ("transactions", "user_id", 999), ("transactions", "user_id", None),
    ("transactions", "symbol", "MISSING"), ("transactions", "symbol", None),
    ("transactions", "trade_type", "HOLD"), ("transactions", "trade_type", "buy"),
    ("transactions", "trade_type", None),
    ("transactions", "shares", 0), ("transactions", "shares", -1),
    ("transactions", "shares", 1.5), ("transactions", "shares", None),
    ("transactions", "price_cents", 0), ("transactions", "price_cents", -1),
    ("transactions", "price_cents", 0.5), ("transactions", "price_cents", None),
    ("transactions", "total_cents", 999), ("transactions", "total_cents", 0),
    ("transactions", "total_cents", -1), ("transactions", "total_cents", 0.5),
    ("transactions", "total_cents", None), ("transactions", "created_at", None),
]


@pytest.mark.parametrize("table,column,value", INVALID_VALUES)
def test_invalid_stored_values_are_rejected(app, table, column, value):
    initialize(app)
    with closing(connect(app)) as connection:
        if table in ("holdings", "transactions"):
            insert_row(connection, "users", VALID_ROWS["users"])
        values = {**VALID_ROWS[table], column: value}
        with pytest.raises(sqlite3.IntegrityError):
            insert_row(connection, table, values)


@pytest.mark.parametrize("table", sorted(TABLES))
def test_duplicate_keys_or_pairs_are_rejected(app, table):
    initialize(app)
    with closing(connect(app)) as connection:
        if table in ("holdings", "transactions"):
            insert_row(connection, "users", VALID_ROWS["users"])
        values = dict(VALID_ROWS[table])
        if table == "transactions":
            values["id"] = 1
        insert_row(connection, table, values)
        if table == "users":
            values["username"] = "STUDENT"
        with pytest.raises(sqlite3.IntegrityError):
            insert_row(connection, table, values)


@pytest.mark.parametrize("child,parent", [
    ("holdings", "users"), ("transactions", "users"),
    ("holdings", "stocks"), ("transactions", "stocks"), ("stock_quotes", "stocks"),
])
def test_referenced_parents_cannot_be_deleted(app, child, parent):
    initialize(app)
    with closing(connect(app)) as connection:
        insert_row(connection, "users", VALID_ROWS["users"])
        insert_row(connection, child, VALID_ROWS[child])
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(f"DELETE FROM {parent}")


def test_valid_relationships_defaults_and_both_trade_types(app):
    initialize(app)
    with closing(connect(app)) as connection:
        connection.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", ("learner", "test-hash"))
        cash, created_at = connection.execute("SELECT cash_balance_cents, created_at FROM users").fetchone()
        assert cash == 0
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", created_at)
        insert_row(connection, "holdings", VALID_ROWS["holdings"])
        insert_row(connection, "stock_quotes", VALID_ROWS["stock_quotes"])
        for trade_type in ("BUY", "SELL"):
            insert_row(connection, "transactions", {**VALID_ROWS["transactions"], "trade_type": trade_type})
        result = connection.execute(
            "SELECT users.username, stocks.company_name, holdings.shares, holdings.cost_basis_cents "
            "FROM holdings JOIN users ON users.id = holdings.user_id "
            "JOIN stocks ON stocks.symbol = holdings.symbol"
        ).fetchone()
        assert result == ("learner", "Acme Practice Company", 2, 1001)


def test_failed_seed_insert_rolls_back_new_tables_and_partial_inserts(app):
    initialize(app)
    # Prepare only the compatible stocks table at a second temporary path.
    with closing(connect(app)) as connection:
        stocks_sql = connection.execute("SELECT sql FROM sqlite_master WHERE name = 'stocks'").fetchone()[0]
    app.config["DATABASE"] = str(Path(app.config["DATABASE"]).with_name("partial.db"))
    with closing(connect(app)) as connection:
        connection.execute(stocks_sql)
        insert_row(connection, "stocks", VALID_ROWS["stocks"])
        connection.execute(
            "CREATE TRIGGER reject_cedar BEFORE INSERT ON stocks "
            "WHEN NEW.symbol = 'CEDAR' BEGIN SELECT RAISE(ABORT, 'test seed failure'); END"
        )
        connection.commit()
        before = list(connection.iterdump())
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code != 0
    assert "test seed failure" in result.output.lower()
    with closing(connect(app)) as connection:
        assert list(connection.iterdump()) == before
        assert table_names(connection) == {"stocks"}


def test_compatible_partial_schema_can_be_completed(app):
    initialize(app)
    with closing(connect(app)) as connection:
        stocks_sql = connection.execute("SELECT sql FROM sqlite_master WHERE name = 'stocks'").fetchone()[0]
    app.config["DATABASE"] = str(Path(app.config["DATABASE"]).with_name("partial.db"))
    with closing(connect(app)) as connection:
        connection.execute(stocks_sql)
        insert_row(connection, "stocks", VALID_ROWS["stocks"])
        connection.commit()
    initialize(app)
    with closing(connect(app)) as connection:
        assert table_names(connection) == TABLES
        assert connection.execute("SELECT COUNT(*) FROM stocks").fetchone()[0] == 4


def test_incompatible_schema_is_not_rebuilt(app):
    path = Path(app.config["DATABASE"])
    path.parent.mkdir(parents=True)
    with closing(connect(app)) as connection:
        # Same column names, but missing the approved validation constraints.
        connection.execute("CREATE TABLE stocks (symbol TEXT PRIMARY KEY, company_name TEXT, sector TEXT)")
        insert_row(connection, "stocks", VALID_ROWS["stocks"])
        connection.commit()
        before = list(connection.iterdump())
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code != 0
    assert "incompatible" in result.output.lower()
    with closing(connect(app)) as connection:
        assert list(connection.iterdump()) == before


@pytest.mark.parametrize("command", ["init-db", "list-stocks"])
def test_corrupt_file_is_reported_and_preserved(app, command):
    path = Path(app.config["DATABASE"])
    path.parent.mkdir(parents=True)
    original = b"This is not a SQLite database."
    path.write_bytes(original)
    result = app.test_cli_runner().invoke(args=[command])
    assert result.exit_code != 0
    assert "database" in result.output.lower()
    assert path.read_bytes() == original


def test_invalid_directory_is_reported_without_overwriting_it(app):
    directory = Path(app.config["DATABASE"]).parent
    directory.write_text("Preserve this file.")
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code != 0
    assert "database" in result.output.lower()
    assert directory.read_text() == "Preserve this file."


def test_connections_enforce_references_reuse_and_close(app):
    initialize(app)
    database = importlib.import_module("database")
    with app.app_context():
        first = database.get_db()
        assert database.get_db() is first
        assert first.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError):
            first.execute("INSERT INTO stock_quotes (symbol, price_cents, recorded_at) VALUES ('UNKNOWN', 100, '2026-10-19T10:00:00Z')")
    with pytest.raises(sqlite3.ProgrammingError):
        first.execute("SELECT 1")
    with app.app_context():
        second = database.get_db()
        assert second is not first
        assert second.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_read_only_connection_cannot_be_promoted_to_writable(app):
    initialize(app)
    database = importlib.import_module("database")
    with app.app_context():
        writable = database.get_db()
        readonly = database.get_db(read_only=True)
        assert writable is not readonly
        assert readonly.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            readonly.execute("DELETE FROM stocks")
    with pytest.raises(sqlite3.ProgrammingError):
        readonly.execute("SELECT 1")


def test_uncommitted_changes_are_discarded_at_context_end(app):
    initialize(app)
    database = importlib.import_module("database")
    with app.app_context():
        insert_row(database.get_db(), "users", VALID_ROWS["users"])
    with closing(connect(app)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_seed_names_are_bound_as_data(app, monkeypatch):
    initialize(app)
    database = importlib.import_module("database")
    name = "Practice'); DROP TABLE stocks; --"
    monkeypatch.setattr(database, "SEED_STOCKS", [("ORION", name, "Education")])
    initialize(app)
    with closing(connect(app)) as connection:
        assert connection.execute("SELECT company_name FROM stocks WHERE symbol = 'ORION'").fetchone()[0] == name
        assert table_names(connection) == TABLES


def test_pages_do_not_create_the_configured_database(app, client):
    for path in ("/", "/stocks", "/leaderboard", "/learn", "/register", "/login"):
        assert client.get(path).status_code == (503 if path in ("/stocks", "/leaderboard") else 200)
    for path in ("/portfolio", "/history"):
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == "/login"
    assert not Path(app.config["DATABASE"]).exists()
    assert not Path(app.config["DATABASE"]).parent.exists()


def test_import_has_absolute_default_path_but_no_storage_side_effect(tmp_path):
    # Import a disposable copy, so the student's default DB is never touched.
    project_copy = tmp_path / "project"
    project_copy.mkdir()
    for name in ("app.py", "database.py", "schema.sql", "auth.py", "security.py", "portfolio.py", "market.py", "trading.py", "history.py", "valuation.py", "leaderboard.py", "trends.py", "insights.py", "market_storage.py", "market_provider.py", "market_refresh.py", "market_online.py"):
        if (PROJECT / name).exists():
            shutil.copy2(PROJECT / name, project_copy / name)
    script = (
        "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
        "from app import app; p = Path(app.config['DATABASE']); "
        "assert p == Path(sys.argv[1]) / 'instance' / 'tradesim.db'; "
        "assert p.is_absolute(); assert not p.exists(); assert not p.parent.exists()"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(project_copy)],
        cwd=tmp_path, env=clean_environment(), capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr
