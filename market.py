"""Fictional sample prices: explicit import and read-only market pages."""
import json
import re
from datetime import datetime
from pathlib import Path

import click
from flask import abort
from flask.cli import with_appcontext

from auth import STORAGE_ERRORS, get_account_db
from database import check_schema, expected_definitions, get_db, schema_statements
from portfolio import MAX_SQLITE_INTEGER
from market_storage import SYMBOLS, online_enabled

SAMPLE_PATH = Path(__file__).resolve().parent / 'data' / 'sample_quotes.json'
UTC_FORMAT = '%Y-%m-%dT%H:%M:%SZ'


def read_sample_quotes(path):
    """Validate the entire JSON input before opening a write transaction."""
    records = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(records, list) or not records:
        raise ValueError('Expected a nonempty list of sample quotes.')
    seen = set()
    for row in records:
        if not isinstance(row, dict) or set(row) != {'symbol', 'price_cents', 'recorded_at'}:
            raise ValueError('Each quote needs symbol, price_cents, and recorded_at.')
        symbol, price, timestamp = row['symbol'], row['price_cents'], row['recorded_at']
        if not isinstance(symbol, str) or not re.fullmatch(r'[A-Z]{1,10}', symbol):
            raise ValueError('Invalid fictional symbol.')
        if type(price) is not int or not 0 < price <= MAX_SQLITE_INTEGER:
            raise ValueError('Sample prices must be positive integer cents.')
        if not isinstance(timestamp, str) or datetime.strptime(timestamp, UTC_FORMAT).strftime(UTC_FORMAT) != timestamp:
            raise ValueError('Use a valid canonical UTC timestamp.')
        key = (symbol, timestamp)
        if key in seen:
            raise ValueError('Duplicate sample timestamp.')
        seen.add(key)
    return records


def latest_quote(connection, symbol):
    """Use the saved timestamp, never insertion order or a browser price."""
    if online_enabled() and symbol in SYMBOLS:
        from market_online import quote_status
        return quote_status(connection, symbol)['quote']
    row = connection.execute(
        'SELECT id, price_cents, recorded_at FROM stock_quotes WHERE symbol = ? '
        'ORDER BY recorded_at DESC, id DESC LIMIT 1', (symbol,)
    ).fetchone()
    if row is not None and (type(row['price_cents']) is not int or not 0 < row['price_cents'] <= MAX_SQLITE_INTEGER):
        abort(503)
    return dict(row) if row is not None else None


def load_market(symbol=None):
    """Read the catalog, or one stock with its sample history."""
    if symbol is not None and not re.fullmatch(r'[A-Z]{1,10}', symbol):
        abort(404)
    try:
        connection = get_account_db(read_only=True)
        if symbol is None:
            sql = ('SELECT s.symbol,s.company_name,s.sector FROM stocks s JOIN market_instruments m ON m.symbol=s.symbol ORDER BY s.symbol'
                   if online_enabled() else 'SELECT symbol, company_name, sector FROM stocks ORDER BY symbol')
            rows = connection.execute(sql).fetchall()
        else:
            rows = connection.execute('SELECT symbol, company_name, sector FROM stocks WHERE symbol = ?', (symbol,)).fetchall()
            if not rows:
                abort(404)
        stocks = []
        for row in rows:
            stock = dict(row)
            stock['quote'] = latest_quote(connection, row['symbol'])
            stock['is_online'] = online_enabled() and row['symbol'] in SYMBOLS
            stock['legacy'] = online_enabled() and row['symbol'] not in SYMBOLS
            if stock['is_online']:
                from market_online import quote_status
                stock['market_status'] = quote_status(connection,row['symbol'])
            stocks.append(stock)
        if symbol is not None:
            stocks[0]['history'] = [dict(row) for row in connection.execute(
                'SELECT price_cents, recorded_at FROM stock_quotes WHERE symbol = ? ORDER BY recorded_at, id', (symbol,))]
            return stocks[0]
        return stocks
    except STORAGE_ERRORS:
        abort(503)


@click.command('load-sample-quotes')
@with_appcontext
def load_sample_quotes_command():
    """Import bundled fictional data explicitly, preserving existing records."""
    try:
        records = read_sample_quotes(SAMPLE_PATH)
        connection = get_db()
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            check_schema(connection, expected_definitions(schema_statements()), require_all=True)
            for row in records:
                saved = connection.execute('SELECT price_cents FROM stock_quotes WHERE symbol = ? AND recorded_at = ?',
                                           (row['symbol'], row['recorded_at'])).fetchone()
                if saved is not None:
                    if saved['price_cents'] != row['price_cents']:
                        raise ValueError('A saved sample conflicts with the input; no prices were replaced.')
                    continue
                connection.execute('INSERT INTO stock_quotes (symbol, price_cents, recorded_at) VALUES (?, ?, ?)',
                                   (row['symbol'], row['price_cents'], row['recorded_at']))
    except (*STORAGE_ERRORS, ValueError, TypeError):
        raise click.ClickException('Sample import failed. Check initialized storage and the dataset; saved records were preserved.') from None
    click.echo('Fictional sample quotes ready. These are frozen teaching prices, not live market data.')
