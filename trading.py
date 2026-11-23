"""Small, atomic practice trades. Nothing connects to a real broker."""
import re
import secrets

import click
from flask import abort, current_app
from flask.cli import with_appcontext
from itsdangerous import BadData, URLSafeTimedSerializer

from auth import STORAGE_ERRORS, get_account_db
from database import check_schema, expected_definitions, get_db, schema_statements
from market import latest_quote, load_market
from portfolio import MAX_SQLITE_INTEGER
from market_storage import online_enabled, market_now, utc_text, SOURCE

TRADE_SCHEMA = '''CREATE TABLE IF NOT EXISTS trade_receipts (
    token TEXT PRIMARY KEY NOT NULL CHECK (length(token) = 64),
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    transaction_id INTEGER NOT NULL UNIQUE REFERENCES transactions(id) ON DELETE RESTRICT
)'''
SALE_SCHEMA = '''CREATE TABLE IF NOT EXISTS sale_results (
    transaction_id INTEGER PRIMARY KEY REFERENCES transactions(id) ON DELETE RESTRICT,
    cost_basis_cents INTEGER NOT NULL
        CHECK (typeof(cost_basis_cents) = 'integer' AND cost_basis_cents >= 0)
)'''


class TradeError(Exception):
    """An expected trade rejection with a safe explanation for the learner."""
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def check_trading_schema(connection, require_sales=False):
    check_schema(connection, expected_definitions([TRADE_SCHEMA]), require_all=True)
    if require_sales:
        check_schema(connection, expected_definitions([SALE_SCHEMA]), require_all=True)


@click.command('init-trading')
@with_appcontext
def init_trading_command():
    """Explicitly add duplicate-submit receipts without rewriting old tables."""
    try:
        connection = get_db()
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            check_schema(connection, expected_definitions(schema_statements()), require_all=True)
            check_schema(connection, expected_definitions([TRADE_SCHEMA]), require_all=False)
            connection.execute(TRADE_SCHEMA)
            check_schema(connection, expected_definitions([SALE_SCHEMA]), require_all=False)
            connection.execute(SALE_SCHEMA)
    except STORAGE_ERRORS:
        raise click.ClickException('Trading setup failed; existing records were preserved.') from None
    click.echo('Practice trading storage ready. Existing records were preserved.')


def parse_shares(value):
    if not isinstance(value, str) or not re.fullmatch(r'[1-9][0-9]{0,4}', value) or int(value) > 10000:
        raise TradeError('Enter a whole number of shares from 1 to 10,000, without spaces or leading zeros.')
    return int(value)


def allocate_cost(cost, owned, sold):
    """Allocate whole cents; a partial sale leaves rounding cents in the holding."""
    if (any(type(value) is not int for value in (cost, owned, sold))
            or not 0 <= cost <= MAX_SQLITE_INTEGER or not 0 < sold <= owned <= MAX_SQLITE_INTEGER):
        raise TradeError('The saved holding cannot support this sale.')
    return cost * sold // owned


def intent_serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt='tradesim-practice-order-v1')


def make_intent(user_id, symbol, side, quote_id):
    return intent_serializer().dumps({'user_id':user_id, 'symbol':symbol, 'side':side,
                                     'quote_id':quote_id, 'nonce':secrets.token_hex(32)})


def read_intent(token, user_id, symbol, side):
    try:
        data = intent_serializer().loads(token, max_age=900)
        if (not isinstance(data, dict) or data.get('user_id') != user_id
                or data.get('symbol') != symbol or data.get('side') != side
                or type(data.get('quote_id')) is not int
                or not isinstance(data.get('nonce'), str)
                or not re.fullmatch(r'[0-9a-f]{64}', data['nonce'])):
            raise ValueError()
        return data
    except (BadData, ValueError, TypeError):
        raise TradeError('This trade form expired or is invalid. Reopen it and review the quoted price.') from None


def load_trade_form(user_id, symbol, side):
    try:
        connection = get_account_db(read_only=True)
        check_trading_schema(connection, require_sales=side == 'SELL')
        stock = load_market(symbol)
        user = connection.execute('SELECT cash_balance_cents FROM users WHERE id=?', (user_id,)).fetchone()
        if user is None:
            abort(503)
        holding = connection.execute('SELECT shares FROM holdings WHERE user_id=? AND symbol=?', (user_id, symbol)).fetchone()
        blocked = None
        cost = None
        if online_enabled():
            from market_online import trade_eligibility
            blocked = trade_eligibility(connection,user_id,symbol)
        if side == 'SELL':
            cost_row = connection.execute('SELECT cost_basis_cents FROM holdings WHERE user_id=? AND symbol=?',(user_id,symbol)).fetchone()
            cost = cost_row['cost_basis_cents'] if cost_row else 0
        return {'stock':stock, 'cash':user['cash_balance_cents'],
                'owned':holding['shares'] if holding else 0,
                'blocked':blocked,'holding_cost':cost,
                'intent':make_intent(user_id, symbol, side, stock['quote']['id']) if stock['quote'] else None}
    except STORAGE_ERRORS:
        abort(503)


def execute_trade(user_id, symbol, side, quantity, intent):
    """Lock, validate, and commit all changes together; return the receipt ID."""
    shares = parse_shares(quantity)
    signed = read_intent(intent, user_id, symbol, side)
    if side not in ('BUY', 'SELL'):
        raise TradeError('This trade action is not available.')
    try:
        connection = get_account_db(read_only=False)
        with connection:
            # Reserve the writer before reading balances, preventing overspending.
            connection.execute('BEGIN IMMEDIATE')
            check_trading_schema(connection, require_sales=side == 'SELL')
            receipt = connection.execute('SELECT user_id, transaction_id FROM trade_receipts WHERE token=?', (signed['nonce'],)).fetchone()
            if receipt is not None:
                if receipt['user_id'] != user_id:
                    raise TradeError('This trade form is invalid.')
                return receipt['transaction_id']
            if online_enabled():
                from market_online import trade_eligibility
                blocked = trade_eligibility(connection,user_id,symbol)
                if blocked:
                    raise TradeError(blocked,409)
            user = connection.execute('SELECT cash_balance_cents FROM users WHERE id=?', (user_id,)).fetchone()
            price = latest_quote(connection, symbol)
            if user is None:
                raise TradeError('This account is no longer available.', 409)
            if price is None or price['id'] != signed['quote_id']:
                raise TradeError('The saved price changed. Review the new price before submitting again.', 409)
            total = price['price_cents'] * shares
            if total > MAX_SQLITE_INTEGER:
                raise TradeError('This practice trade is too large to store.')
            holding = connection.execute('SELECT shares, cost_basis_cents FROM holdings WHERE user_id=? AND symbol=?', (user_id, symbol)).fetchone()
            cash = user['cash_balance_cents']
            if side == 'BUY':
                if total > cash:
                    raise TradeError('You do not have enough virtual cash for this purchase.')
                new_shares = shares + (holding['shares'] if holding else 0)
                new_cost = total + (holding['cost_basis_cents'] if holding else 0)
                new_cash = cash - total
                if max(new_shares, new_cost) > MAX_SQLITE_INTEGER:
                    raise TradeError('This holding would exceed the storage limit.')
            else:
                if holding is None or shares > holding['shares']:
                    raise TradeError('You do not own enough practice shares for this sale.')
                allocated = allocate_cost(holding['cost_basis_cents'], holding['shares'], shares)
                new_shares = holding['shares'] - shares
                new_cost = holding['cost_basis_cents'] - allocated
                new_cash = cash + total
                if new_cash > MAX_SQLITE_INTEGER:
                    raise TradeError('The sale would exceed the virtual cash storage limit.')
            connection.execute('UPDATE users SET cash_balance_cents=? WHERE id=?', (new_cash, user_id))
            if new_shares == 0:
                connection.execute('DELETE FROM holdings WHERE user_id=? AND symbol=?', (user_id, symbol))
            else:
                connection.execute(
                    'INSERT INTO holdings (user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?) '
                    'ON CONFLICT(user_id,symbol) DO UPDATE SET shares=excluded.shares,cost_basis_cents=excluded.cost_basis_cents',
                    (user_id, symbol, new_shares, new_cost))
            if online_enabled():
                record = connection.execute(
                    'INSERT INTO transactions (user_id,symbol,trade_type,shares,price_cents,total_cents,created_at) VALUES (?,?,?,?,?,?,?)',
                    (user_id,symbol,side,shares,price['price_cents'],total,utc_text(market_now())))
                connection.execute('INSERT INTO market_trade_details(transaction_id,quote_id,source,cash_after_cents) VALUES (?,?,?,?)',
                                   (record.lastrowid,price['id'],SOURCE,new_cash))
            else:
                record = connection.execute(
                    'INSERT INTO transactions (user_id,symbol,trade_type,shares,price_cents,total_cents) VALUES (?,?,?,?,?,?)',
                    (user_id, symbol, side, shares, price['price_cents'], total))
            if side == 'SELL':
                connection.execute('INSERT INTO sale_results (transaction_id,cost_basis_cents) VALUES (?,?)',
                                   (record.lastrowid, allocated))
            connection.execute('INSERT INTO trade_receipts (token,user_id,transaction_id) VALUES (?,?,?)',
                               (signed['nonce'], user_id, record.lastrowid))
            return record.lastrowid
    except STORAGE_ERRORS:
        abort(503)
