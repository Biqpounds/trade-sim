"""Add online market records without replacing the original account ledger."""
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext

from database import DatabaseSetupError, check_schema, expected_definitions, get_db, schema_statements

COMPANIES = [
    ('AAPL', 'Apple', 'Technology'), ('MSFT', 'Microsoft', 'Technology'),
    ('GOOGL', 'Alphabet, Class A', 'Communication Services'), ('AMZN', 'Amazon', 'Consumer Discretionary'),
    ('NVDA', 'NVIDIA', 'Technology'), ('META', 'Meta Platforms', 'Communication Services'),
    ('TSLA', 'Tesla', 'Consumer Discretionary'), ('NFLX', 'Netflix', 'Communication Services'),
    ('JPM', 'JPMorgan Chase', 'Financial Services'), ('KO', 'Coca-Cola', 'Consumer Staples'),
]
SYMBOLS = frozenset(row[0] for row in COMPANIES)
SOURCE = 'Yahoo Finance via yfinance'
UTC_FORMAT = '%Y-%m-%dT%H:%M:%SZ'

SCHEMAS = [
    '''CREATE TABLE IF NOT EXISTS market_migrations (
        version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS market_instruments (
        symbol TEXT PRIMARY KEY REFERENCES stocks(symbol) ON DELETE RESTRICT,
        currency TEXT NOT NULL CHECK(currency='USD'), source TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS market_quote_details (
        quote_id INTEGER PRIMARY KEY REFERENCES stock_quotes(id) ON DELETE RESTRICT,
        source TEXT NOT NULL, currency TEXT NOT NULL CHECK(currency='USD'),
        kind TEXT NOT NULL CHECK(kind IN ('minute','daily')),
        observed_at TEXT NOT NULL, retrieved_at TEXT NOT NULL,
        exchange_timezone TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS market_state (
        symbol TEXT PRIMARY KEY REFERENCES market_instruments(symbol) ON DELETE RESTRICT,
        quote_id INTEGER REFERENCES market_quote_details(quote_id) ON DELETE RESTRICT,
        checked_at TEXT, attempted_at TEXT, history_checked_at TEXT,
        coverage_start TEXT, coverage_end TEXT,
        error TEXT, failure_count INTEGER NOT NULL DEFAULT 0,
        retry_after TEXT, lease_until TEXT, lease_token TEXT,
        CHECK(failure_count>=0)
    )''',
    '''CREATE TABLE IF NOT EXISTS market_daily_bars (
        symbol TEXT NOT NULL REFERENCES market_instruments(symbol) ON DELETE RESTRICT,
        trading_date TEXT NOT NULL,
        close_cents INTEGER NOT NULL CHECK(typeof(close_cents)='integer' AND close_cents>0),
        complete INTEGER NOT NULL CHECK(complete IN (0,1)),
        PRIMARY KEY(symbol,trading_date)
    )''',
    '''CREATE TABLE IF NOT EXISTS market_actions (
        symbol TEXT NOT NULL REFERENCES market_instruments(symbol) ON DELETE RESTRICT,
        action_date TEXT NOT NULL, split_ratio TEXT NOT NULL,
        PRIMARY KEY(symbol,action_date)
    )''',
    '''CREATE TABLE IF NOT EXISTS market_trade_details (
        transaction_id INTEGER PRIMARY KEY REFERENCES transactions(id) ON DELETE RESTRICT,
        quote_id INTEGER NOT NULL REFERENCES market_quote_details(quote_id) ON DELETE RESTRICT,
        source TEXT NOT NULL, cash_after_cents INTEGER NOT NULL CHECK(cash_after_cents>=0)
    )''',
]


def online_enabled():
    return current_app.config.get('MARKET_MODE', 'online') == 'online'


def market_now():
    clock = current_app.config.get('MARKET_NOW')
    value = clock() if clock else datetime.now(timezone.utc)
    if value.tzinfo is None:
        raise ValueError('The market clock must include a timezone.')
    return value.astimezone(timezone.utc).replace(microsecond=0)


def utc_text(value):
    return value.astimezone(timezone.utc).strftime(UTC_FORMAT)


def parse_utc(value):
    parsed = datetime.strptime(value, UTC_FORMAT).replace(tzinfo=timezone.utc)
    if utc_text(parsed) != value:
        raise ValueError('Use a canonical UTC timestamp.')
    return parsed


def online_storage_exists(connection):
    return bool(connection.execute("SELECT 1 FROM sqlite_master WHERE name='market_migrations' AND type='table'").fetchone())


def migrate_market(connection):
    """Validate first, then add tables and companies in one repeatable transaction."""
    from trading import TRADE_SCHEMA, SALE_SCHEMA
    from leaderboard import BOARD_SCHEMA
    extensions = [TRADE_SCHEMA, SALE_SCHEMA, BOARD_SCHEMA] + SCHEMAS
    with connection:
        connection.execute('BEGIN IMMEDIATE')
        check_schema(connection, expected_definitions(schema_statements()), require_all=True)
        check_schema(connection, expected_definitions(extensions), require_all=False)
        for statement in extensions:
            connection.execute(statement)
        for symbol, name, sector in COMPANIES:
            existing = connection.execute('SELECT company_name,sector FROM stocks WHERE symbol=?', (symbol,)).fetchone()
            if existing is not None and tuple(existing) != (name, sector):
                raise ValueError('An existing stock conflicts with the online catalogue; records were preserved.')
            connection.execute('INSERT INTO stocks(symbol,company_name,sector) VALUES (?,?,?) ON CONFLICT(symbol) DO NOTHING',
                               (symbol, name, sector))
            connection.execute("INSERT INTO market_instruments(symbol,currency,source) VALUES (?,'USD',?) ON CONFLICT(symbol) DO NOTHING",
                               (symbol, SOURCE))
            connection.execute('INSERT INTO market_state(symbol) VALUES (?) ON CONFLICT(symbol) DO NOTHING', (symbol,))
        connection.execute('INSERT INTO market_migrations(version,applied_at) VALUES (13,?) ON CONFLICT(version) DO NOTHING',
                           (datetime.now(timezone.utc).strftime(UTC_FORMAT),))


def backup_database(connection, folder):
    """SQLite's backup API produces a consistent copy; never overwrite a backup."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    path = folder / ('before-online-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8] + '.db')
    path.touch(exist_ok=False)
    with sqlite3.connect(path) as target:
        connection.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('The backup could not be verified.')
    return path


@click.command('init-online-market')
@with_appcontext
def init_online_market_command():
    """Back up existing storage, then add the approved online-market extension."""
    try:
        connection = get_db()
        folder = Path(current_app.config['DATABASE']).parent / 'backups'
        backup = backup_database(connection, folder)
        migrate_market(connection)
    except (sqlite3.Error, OSError, ValueError, RuntimeError, DatabaseSetupError) as error:
        raise click.ClickException('Online setup failed; existing records were preserved. ' + str(error)) from None
    click.echo(f'Backup: {backup}')
    click.echo('Online market ready: 10 companies. Account balances and completed trades were preserved.')
