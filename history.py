"""Private, read-only views of immutable practice-trade records."""
import re

from flask import abort
from auth import STORAGE_ERRORS, get_account_db
from database import check_schema, expected_definitions
from portfolio import format_usd_cents
from trading import SALE_SCHEMA
from market_storage import online_enabled, online_storage_exists


def signed_money(cents):
    return ('-' if cents < 0 else '+' if cents > 0 else '') + format_usd_cents(abs(cents))


def sale_storage_exists(connection):
    exists = connection.execute("SELECT 1 FROM sqlite_master WHERE name='sale_results'").fetchone()
    if exists:
        check_schema(connection, expected_definitions([SALE_SCHEMA]), require_all=True)
    return bool(exists)


def describe_trade(connection, row):
    """History and receipts explain the same saved execution facts."""
    from valuation import format_percent
    trade = dict(row)
    cost = trade['allocated_cost']
    trade['realized'] = trade['total_cents'] - cost if trade['trade_type'] == 'SELL' and cost is not None else None
    trade['realized_percent'] = (format_percent(trade['realized'], cost)
                                 if trade['realized'] is not None and cost > 0 else None)
    trade.update(source='Fictional classroom sample', quote_observed_at=None, cash_after_cents=None)
    if online_storage_exists(connection):
        provenance = connection.execute(
            'SELECT m.source,m.cash_after_cents,d.observed_at,d.kind FROM market_trade_details m '
            'JOIN market_quote_details d ON d.quote_id=m.quote_id WHERE m.transaction_id=?', (trade['id'],)).fetchone()
        if provenance:
            trade.update(source=provenance['source'], quote_observed_at=provenance['observed_at'],
                         quote_kind=provenance['kind'], cash_after_cents=provenance['cash_after_cents'])
    return trade


def load_receipt(user_id, transaction_id):
    """Ownership is part of the query, so another person's trade stays private."""
    try:
        connection = get_account_db(read_only=True)
        has_costs = sale_storage_exists(connection)
        cost = 's.cost_basis_cents' if has_costs else 'NULL'
        join = 'LEFT JOIN sale_results s ON s.transaction_id=t.id' if has_costs else ''
        row = connection.execute('SELECT t.*, ' + cost + ' AS allocated_cost FROM transactions t '
                                 + join + ' WHERE t.id=? AND t.user_id=?', (transaction_id, user_id)).fetchone()
        if row is None:
            abort(404)
        return describe_trade(connection, row)
    except STORAGE_ERRORS:
        abort(503)


def load_history(user_id, side='', symbol='', page='1'):
    if (side not in ('', 'BUY', 'SELL') or (symbol and not re.fullmatch(r'[A-Z]{1,10}', symbol))
            or not re.fullmatch(r'[1-9][0-9]{0,4}', page) or int(page) > 10000):
        abort(400)
    number = int(page)
    try:
        connection = get_account_db(read_only=True)
        # Legacy trades stay readable, but absent sale cost is never called zero.
        has_costs = sale_storage_exists(connection)
        cost = 's.cost_basis_cents' if has_costs else 'NULL'
        join = 'LEFT JOIN sale_results s ON s.transaction_id=t.id' if has_costs else ''
        conditions, values = ['t.user_id=?'], [user_id]
        if side:
            conditions.append('t.trade_type=?')
            values.append(side)
        if symbol:
            conditions.append('t.symbol=?')
            values.append(symbol)
        sql = ('SELECT t.id,t.symbol,t.trade_type,t.shares,t.price_cents,t.total_cents,t.created_at, '
               + cost + ' AS allocated_cost FROM transactions t ' + join + ' WHERE '
               + ' AND '.join(conditions) + ' ORDER BY t.created_at DESC,t.id DESC LIMIT 21 OFFSET ?')
        rows = connection.execute(sql, (*values, (number-1)*20)).fetchall()
        trades = []
        for row in rows[:20]:
            trades.append(describe_trade(connection, row))
        return {'trades':trades, 'page':number, 'has_next':len(rows)>20, 'side':side, 'symbol':symbol}
    except STORAGE_ERRORS:
        abort(503)
