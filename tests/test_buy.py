"""Week 7 trade tests: all writes use disposable pytest databases."""
import importlib
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3

import pytest
from itsdangerous import TimestampSigner
from helpers import FormPage, execute_sql, read_tables, assert_redirect
from test_quotes import quote


def ready(app):
    result = app.test_cli_runner().invoke(args=['init-trading'])
    assert result.exit_code == 0, result.output
    quote(app)


def fields(client, side='buy', symbol='ACME', quantity='2'):
    page = client.get(f'/{side}/{symbol}')
    assert page.status_code == 200
    with client.session_transaction() as stored:
        csrf = stored['csrf_token']
    return {'csrf_token':csrf, 'intent':FormPage(page.text).field('intent')['value'], 'shares':quantity}


def receipts(app):
    with closing(sqlite3.connect(app.config['DATABASE'])) as db:
        return db.execute('SELECT * FROM trade_receipts ORDER BY token').fetchall()


@pytest.mark.parametrize('value', ['', '0', '-1', '1.5', '1e2', ' 2 ', '01', '10001', '١', '9'*100])
def test_quantity_rejects_noncanonical_or_out_of_bounds_values(value):
    trading = importlib.import_module('trading')
    with pytest.raises(trading.TradeError):
        trading.parse_shares(value)


@pytest.mark.parametrize('value,expected', [('1',1), ('10000',10000)])
def test_quantity_accepts_whole_shares(value, expected):
    assert importlib.import_module('trading').parse_shares(value) == expected


def test_buy_updates_cash_holding_cost_and_one_immutable_record(app, signed_client, user_id):
    ready(app)
    form = fields(signed_client)
    form.update(user_id=999, price_cents=1, total_cents=1, cash_balance_cents=999999)
    assert_redirect(signed_client.post('/buy/ACME', data=form), '/portfolio')
    saved = read_tables(app)
    assert saved['users'][0]['cash_balance_cents'] == 975000
    assert saved['holdings'][0]['shares'] == 2 and saved['holdings'][0]['cost_basis_cents'] == 25000
    assert saved['transactions'][0]['trade_type'] == 'BUY'
    assert saved['transactions'][0]['total_cents'] == 25000
    assert len(receipts(app)) == 1
    assert_redirect(signed_client.post('/buy/ACME', data=form), '/portfolio')
    assert read_tables(app) == saved and len(receipts(app)) == 1
    assert_redirect(signed_client.post('/buy/ACME', data=fields(signed_client, quantity='1')), '/portfolio')
    saved = read_tables(app)
    assert saved['holdings'][0]['shares'] == 3 and saved['holdings'][0]['cost_basis_cents'] == 37500
    assert saved['users'][0]['cash_balance_cents'] == 962500


def test_exact_cash_purchase_can_reach_zero(app, signed_client, user_id):
    ready(app)
    execute_sql(app, 'UPDATE users SET cash_balance_cents=12500 WHERE id=?', (user_id,))
    assert_redirect(signed_client.post('/buy/ACME', data=fields(signed_client, quantity='1')), '/portfolio')
    assert read_tables(app)['users'][0]['cash_balance_cents'] == 0


@pytest.mark.parametrize('failure', ['cash', 'quantity', 'csrf', 'intent', 'quote', 'overflow', 'rollback'])
def test_failed_buy_preserves_every_record(app, signed_client, user_id, failure):
    ready(app)
    form = fields(signed_client)
    expected = 400
    if failure == 'cash':
        execute_sql(app, 'UPDATE users SET cash_balance_cents=1 WHERE id=?', (user_id,))
    elif failure == 'quantity':
        form['shares'] = '2.5'
    elif failure == 'csrf':
        form['csrf_token'] = 'bad'
    elif failure == 'intent':
        form['intent'] = 'tampered'
    elif failure == 'quote':
        quote(app, price=15000, at='2026-01-06T12:00:00Z')
        expected = 409
    elif failure == 'overflow':
        execute_sql(app, 'INSERT INTO holdings (user_id,symbol,shares,cost_basis_cents) VALUES (?, ?, ?, ?)',
                    (user_id, 'ACME', 2**63-1, 0))
    elif failure == 'rollback':
        execute_sql(app, "CREATE TRIGGER fail_receipt BEFORE INSERT ON trade_receipts BEGIN SELECT RAISE(ABORT, 'test-only-failure'); END")
        expected = 503
    before = read_tables(app)
    before_receipts = receipts(app)
    response = signed_client.post('/buy/ACME', data=form)
    assert response.status_code == expected
    assert 'test-only-failure' not in response.text
    assert read_tables(app) == before and receipts(app) == before_receipts


def test_signed_intent_cannot_cross_user_symbol_or_side(app, signed_client, user_id, create_user):
    ready(app)
    form = fields(signed_client)
    other = app.test_client()
    other_id = create_user('OtherBuyer')
    with other.session_transaction() as stored:
        stored['user_id'] = other_id
    other_form = fields(other)
    other_form['intent'] = form['intent']
    before = read_tables(app)
    assert other.post('/buy/ACME', data=other_form).status_code == 400
    assert signed_client.post('/buy/BRAVO', data=form).status_code == 400
    assert read_tables(app) == before


def test_expired_intent_is_rejected(app, signed_client, user_id, monkeypatch):
    ready(app)
    form = fields(signed_client)
    trading = importlib.import_module('trading')
    quote_id = read_tables(app)['stock_quotes'][0]['id']
    with monkeypatch.context() as patch:
        patch.setattr(TimestampSigner, 'get_timestamp', lambda self: int(time.time()) - 1000)
        # Age only the order intent; changing the browser's session clock would
        # test login expiry instead of the trade form's independent lifetime.
        with app.app_context():
            form['intent'] = trading.make_intent(user_id, 'ACME', 'BUY', quote_id)
    before = read_tables(app)
    assert signed_client.post('/buy/ACME', data=form).status_code == 400
    assert read_tables(app) == before


def test_buy_access_and_get_are_read_only(app, client, signed_client, user_id):
    ready(app)
    before = read_tables(app)
    guest = app.test_client()
    assert_redirect(guest.get('/buy/ACME'), '/login', 302)
    assert_redirect(guest.post('/buy/ACME'), '/login', 302)
    assert signed_client.get('/buy/UNKNOWN').status_code == 404
    page = signed_client.get('/buy/BRAVO')
    assert page.status_code == 200 and 'No sample price loaded' in page.text
    assert 'name="intent"' not in page.text
    form = fields(signed_client)
    assert read_tables(app) == before and receipts(app) == []
    form['padding'] = 'x'*16385
    assert signed_client.post('/buy/ACME', data=form).status_code == 413
    assert read_tables(app) == before


def test_extension_requires_explicit_setup_and_reinitialization_preserves_records(app, signed_client, user_id):
    before = read_tables(app)
    assert signed_client.get('/buy/ACME').status_code == 503
    assert read_tables(app) == before
    ready(app)
    assert_redirect(signed_client.post('/buy/ACME', data=fields(signed_client)), '/portfolio')
    before, before_receipts = read_tables(app), receipts(app)
    assert app.test_cli_runner().invoke(args=['init-trading']).exit_code == 0
    assert app.test_cli_runner().invoke(args=['init-db']).exit_code == 0
    assert read_tables(app) == before and receipts(app) == before_receipts


def test_concurrent_replays_commit_only_one_trade(app, signed_client, user_id):
    ready(app)
    intent = fields(signed_client)['intent']
    trading = importlib.import_module('trading')
    def run():
        with app.app_context():
            return trading.execute_trade(user_id, 'ACME', 'BUY', '2', intent)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert results[0] == results[1]
    assert len(read_tables(app)['transactions']) == 1 and len(receipts(app)) == 1


def test_two_concurrent_orders_cannot_overspend(app, signed_client, user_id):
    ready(app)
    execute_sql(app, 'UPDATE users SET cash_balance_cents=12500 WHERE id=?', (user_id,))
    intents = [fields(signed_client, quantity='1')['intent'] for _ in range(2)]
    trading = importlib.import_module('trading')
    def run(intent):
        with app.app_context():
            try:
                trading.execute_trade(user_id, 'ACME', 'BUY', '1', intent)
                return 'bought'
            except trading.TradeError:
                return 'rejected'
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, intents))
    assert sorted(results) == ['bought', 'rejected']
    assert read_tables(app)['users'][0]['cash_balance_cents'] == 0
    assert len(read_tables(app)['transactions']) == 1
