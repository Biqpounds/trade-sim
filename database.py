"""SQLite connections and the two Week 3 terminal commands."""

import sqlite3
from contextlib import closing
from pathlib import Path

import click
from flask import current_app, g
from flask.cli import with_appcontext


SCHEMA_PATH = Path(__file__).resolve().with_name("schema.sql")
SEED_STOCKS = [
    ("ACME", "Acme Practice Company", "Technology"),
    ("BRAVO", "Bravo Learning Company", "Consumer Goods"),
    ("CEDAR", "Cedar Demo Company", "Energy"),
]


class DatabaseSetupError(Exception):
    """An expected setup problem we can explain in the terminal."""


def get_db(*, create=False, read_only=False):
    """Open the configured file lazily and reuse it within this app context."""
    if create and read_only:
        raise ValueError("A read-only connection cannot create storage.")

    path = Path(current_app.config["DATABASE"]).resolve()
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        raise DatabaseSetupError(
            f"Database is not initialized at {path}. "
            "Run: python -m flask --app app init-db"
        )

    mode = "ro" if read_only else ("rwc" if create else "rw")
    connections = g.setdefault("database_connections", {})
    key = (str(path), mode)
    if key not in connections:
        # URI modes keep a read-only request from creating or changing the file.
        connection = sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error:
            connection.close()
            raise
        connections[key] = connection
    return connections[key]


def close_db(error=None):
    """Release connections at context end; unsaved changes are discarded."""
    connections = g.pop("database_connections", {})
    for connection in connections.values():
        connection.close()


def schema_statements():
    """Read this project's simple, semicolon-separated table definitions."""
    # schema.sql contains only table statements, with no triggers or semicolons
    # inside strings/comments. A future migration format would need its own reader.
    return [part.strip() for part in SCHEMA_PATH.read_text(encoding="utf-8").split(";") if part.strip()]


def expected_definitions(statements):
    """Ask SQLite for the canonical table definitions in an in-memory copy."""
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.execute("PRAGMA foreign_keys = ON")
        for statement in statements:
            reference.execute(statement)
        return dict(reference.execute(
            "SELECT name, sql FROM sqlite_master WHERE type = 'table'"
        ))


def check_schema(connection, expected, *, require_all):
    """Refuse incompatible tables instead of silently rebuilding user data."""
    existing = {
        row[0]: (row[1], row[2]) for row in connection.execute(
            "SELECT name, type, sql FROM sqlite_master WHERE type IN ('table', 'view')"
        )
    }
    for name, definition in expected.items():
        if name not in existing:
            if require_all:
                raise DatabaseSetupError(
                    "Database is not initialized. Run: python -m flask --app app init-db"
                )
        elif existing[name] != ("table", definition):
            raise DatabaseSetupError(
                f"Incompatible database schema for {name}. "
                "Existing data was preserved; review the schema before continuing."
            )


def init_db():
    """Create missing tables and seed symbols as one all-or-nothing operation."""
    statements = schema_statements()
    expected = expected_definitions(statements)
    connection = get_db(create=True)
    # BEGIN includes table creation in the transaction. The context manager
    # commits on success or rolls back if any statement raises an exception.
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        check_schema(connection, expected, require_all=False)
        for statement in statements:
            connection.execute(statement)
        connection.executemany(
            "INSERT INTO stocks (symbol, company_name, sector) VALUES (?, ?, ?) "
            "ON CONFLICT(symbol) DO NOTHING",
            SEED_STOCKS,
        )


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create missing database tables and fictional practice-stock records."""
    try:
        init_db()
    except (sqlite3.Error, OSError, DatabaseSetupError) as error:
        raise click.ClickException(f"Database initialization failed: {error}") from error
    path = Path(current_app.config["DATABASE"]).resolve()
    click.echo(f"Database ready: {path}")
    click.echo("Fictional practice stocks are available. Existing records were preserved.")


@click.command("list-stocks")
@with_appcontext
def list_stocks_command():
    """Display saved fictional symbols without changing storage."""
    try:
        connection = get_db(read_only=True)
        check_schema(connection, expected_definitions(schema_statements()), require_all=True)
        stocks = connection.execute(
            "SELECT symbol, company_name FROM stocks ORDER BY symbol"
        ).fetchall()
    except (sqlite3.Error, OSError, DatabaseSetupError) as error:
        raise click.ClickException(f"Cannot list stocks from the database: {error}") from error
    click.echo("Fictional practice stocks - no market prices included.")
    if not stocks:
        click.echo("No stocks saved yet.")
    for stock in stocks:
        click.echo(f"{stock['symbol']} | {stock['company_name']}")


def init_app(app):
    """Register lifecycle handling and CLI commands without opening a file."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(list_stocks_command)
