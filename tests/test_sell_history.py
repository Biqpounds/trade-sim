"""Week 8 contracts: selling, cost allocation, and private history."""
import importlib
from concurrent.futures import ThreadPoolExecutor

import pytest
from helpers import FormPage, assert_redirect, execute_sql, read_tables
from test_buy import ready, fields, receipts
from test_quotes import quote


def purchase(app, client):
    ready(app)
    assert_redirect(client.post('/buy/ACME', data=fields(client, quantity='3')), '/portfolio')


@pytest.mark.parametrize('cost,owned,sold,expected', [(100,3,1,33), (67,2,1,33), (34,1,1,34), (37500,3,2,25000), (2**63-1,3,3,2**63-1)])
def test_cost_allocation_keeps_all_remainder_cents(cost, owned, sold, expected):
    assert importlib.import_module('trading').allocate_cost(cost, owned, sold) == expected


def test_partial_and_full_sales_keep_basis_and_history(app, signed_client, user_id):
    purchase(app, signed_client)
    quote(app, price=15000, at='2026-01-06T12:00:00Z')
    sale = fields(signed_client, side='sell', quantity='1')
    assert_redirect(signed_client.post('/sell/ACME', data=sale), '/portfolio')
    saved = read_tables(app)
    assert saved['users'][0]['cash_balance_cents'] == 977500
    assert saved['holdings'][0]['shares'] == 2 and saved['holdings'][0]['cost_basis_cents'] == 25000
    assert saved['transactions'][-1]['trade_type'] == 'SELL'
    assert_redirect(signed_client.post('/sell/ACME', data=sale), '/portfolio')
    assert read_tables(app) == saved
    assert_redirect(signed_client.post('/sell/ACME', data=fields(signed_client, side='sell', quantity='2')), '/portfolio')
    saved = read_tables(app)
    assert saved['holdings'] == [] and saved['users'][0]['cash_balance_cents'] == 1007500
    with app.app_context():
        from database import get_db
        assert [r[0] for r in get_db(read_only=True).execute('SELECT cost_basis_cents FROM sale_results ORDER BY transaction_id')] == [12500,25000]
    history = signed_client.get('/history')
    assert '$25.00' in history.text and '$50.00' in history.text


@pytest.mark.parametrize('failure', ['oversell', 'none', 'overflow', 'wrong_side', 'csrf', 'changed_quote', 'rollback'])
def test_rejected_sale_rolls_back_every_change(app, signed_client, user_id, failure):
    purchase(app, signed_client)
    form = fields(signed_client, side='sell', quantity='1')
    expected = 400
    if failure == 'oversell':
        form['shares'] = '4'
    elif failure == 'none':
        execute_sql(app, 'DELETE FROM holdings WHERE user_id=?', (user_id,))
    elif failure == 'overflow':
        execute_sql(app, 'UPDATE users SET cash_balance_cents=? WHERE id=?', (2**63-1, user_id))
    elif failure == 'wrong_side':
        form['intent'] = fields(signed_client)['intent']
    elif failure == 'csrf':
        form['csrf_token'] = 'bad'
    elif failure == 'changed_quote':
        quote(app, price=16000, at='2026-01-07T12:00:00Z')
        expected = 409
    else:
        execute_sql(app, "CREATE TRIGGER fail_sale BEFORE INSERT ON sale_results BEGIN SELECT RAISE(ABORT, 'private-test-error'); END")
        expected = 503
    before, before_receipts = read_tables(app), receipts(app)
    response = signed_client.post('/sell/ACME', data=form)
    assert response.status_code == expected
    assert 'private-test-error' not in response.text
    assert read_tables(app) == before and receipts(app) == before_receipts


def test_concurrent_sales_cannot_sell_same_shares_twice(app, signed_client, user_id):
    purchase(app, signed_client)
    intents = [fields(signed_client, side='sell', quantity='3')['intent'] for _ in range(2)]
    trading = importlib.import_module('trading')
    def sell(intent):
        with app.app_context():
            try:
                trading.execute_trade(user_id, 'ACME', 'SELL', '3', intent)
                return 'sold'
            except trading.TradeError:
                return 'rejected'
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(sell, intents))
    assert sorted(results) == ['rejected','sold']
    assert read_tables(app)['holdings'] == []
    assert len(read_tables(app)['transactions']) == 2


def test_history_is_private_filtered_paginated_and_preserves_execution_price(app, signed_client, user_id, create_user):
    purchase(app, signed_client)
    other = create_user('OtherTrader')
    execute_sql(app, 'INSERT INTO transactions(user_id,symbol,trade_type,shares,price_cents,total_cents) VALUES (?,?,?,?,?,?)',
                (other,'BRAVO','BUY',99,12345,99*12345))
    for _ in range(21):
        execute_sql(app, 'INSERT INTO transactions(user_id,symbol,trade_type,shares,price_cents,total_cents) VALUES (?,?,?,?,?,?)',
                    (user_id,'ACME','BUY',1,100,100))
    quote(app, price=16000, at='2026-01-07T12:00:00Z')
    before = read_tables(app)
    response = signed_client.get('/history?user_id=' + str(other))
    page = FormPage(response.text)
    assert len(page.attributes('article')) == 20
    assert 'Next page' in response.text and 'OtherTrader' not in page.text and '$123.45' not in page.text
    assert '$160.00' not in page.text
    second = signed_client.get('/history?page=2&side=BUY&symbol=ACME')
    assert len(FormPage(second.text).attributes('article')) == 2 and '$125.00' in second.text
    assert 'No matching practice trades' in signed_client.get('/history?side=SELL').text
    assert read_tables(app) == before
    assert_redirect(app.test_client().get('/history'), '/login', 302)


@pytest.mark.parametrize('query', ['side=BAD', 'symbol=acme', 'page=0', 'page=-1', 'page=1.5', 'page=10001'])
def test_bad_history_filters_are_400(signed_client, query):
    assert signed_client.get('/history?' + query).status_code == 400


def test_history_order_and_negative_realized_result(app, signed_client, user_id):
    purchase(app, signed_client)
    quote(app, price=10000, at='2026-01-08T12:00:00Z')
    signed_client.post('/sell/ACME', data=fields(signed_client, side='sell', quantity='1'))
    response = signed_client.get('/history')
    text = FormPage(response.text).text
    assert '-$25.00' in text
    assert text.index('SELL · ACME') < text.index('BUY · ACME')


def test_legacy_history_missing_cost_is_not_fabricated(app, signed_client, user_id):
    execute_sql(app, 'INSERT INTO transactions(user_id,symbol,trade_type,shares,price_cents,total_cents) VALUES (?,?,?,?,?,?)',
                (user_id,'ACME','SELL',1,100,100))
    response = signed_client.get('/history')
    assert response.status_code == 200 and 'Unavailable' in response.text
    assert 'Realized result' in response.text and '$0.00' not in response.text
