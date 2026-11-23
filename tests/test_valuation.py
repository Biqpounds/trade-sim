"""Week 9 exact arithmetic and private snapshot dashboard contracts."""
import importlib
import sqlite3
from contextlib import closing

import pytest
from helpers import FormPage, execute_sql, read_tables
from test_buy import ready, fields
from test_quotes import quote


def values():
    return importlib.import_module('valuation')


@pytest.mark.parametrize('cents,expected', [(0,'$0.00'), (-105,'-$1.05'), (2**64,'$184,467,440,737,095,516.16')])
def test_aggregate_formatter_is_exact_beyond_storage_limits(cents, expected):
    assert values().format_value(cents) == expected


@pytest.mark.parametrize('numerator,denominator,expected', [(1,32,'3.13%'), (-1,32,'-3.13%'), (1,1000000,'0.00%'), (0,1,'0.00%'), (1000000,1000000,'100.00%')])
def test_percent_rounds_half_up_with_integers(numerator, denominator, expected):
    assert values().format_percent(numerator, denominator) == expected


def test_empty_and_zero_accounts_have_truthful_totals():
    result = values().calculate_values(1000000, [], 0)
    assert result['total_value'] == 1000000 and result['unrealized'] == 0
    assert result['gain_since_start'] == 0 and result['return_percent'] == '0.00%'
    zero = values().calculate_values(0, [], 0)
    assert zero['total_value'] == 0 and zero['return_percent'] == '-100.00%'


def test_gain_loss_and_missing_quote_propagation():
    positions = [dict(symbol='ACME',shares=2,cost_basis_cents=200,price_cents=150),
                 dict(symbol='BRAVO',shares=3,cost_basis_cents=300,price_cents=50)]
    result = values().calculate_values(100, positions, -50)
    assert result['holdings_value'] == 450 and result['total_value'] == 550
    assert result['unrealized'] == -50 and result['realized'] == -50
    assert result['positions'][0]['value_cents'] == 300
    assert result['positions'][0]['gain_cents'] == 100
    positions[1]['price_cents'] = None
    result = values().calculate_values(100, positions, None)
    assert result['total_value'] is None and result['unrealized'] is None
    assert result['return_percent'] is None and result['realized'] is None
    assert result['positions'][0]['value_cents'] == 300
    assert result['positions'][1]['value_cents'] is None


def test_large_aggregate_uses_python_integers():
    maximum = 2**63-1
    result = values().calculate_values(maximum, [dict(symbol='ACME',shares=maximum,cost_basis_cents=0,price_cents=maximum)], 0)
    assert result['total_value'] == maximum + maximum * maximum
    assert isinstance(result['total_value'], int)


def test_dashboard_combines_actual_trades_and_preserves_all_records(app, signed_client, user_id):
    ready(app)
    signed_client.post('/buy/ACME', data=fields(signed_client, quantity='3'))
    quote(app, price=15000, at='2026-01-06T12:00:00Z')
    signed_client.post('/sell/ACME', data=fields(signed_client, side='sell', quantity='1'))
    before = read_tables(app)
    with app.app_context():
        result = values().load_dashboard(user_id)['dashboard']
    assert result['total_value'] == 1007500 and result['gain_since_start'] == 7500
    assert result['unrealized'] == 5000 and result['realized'] == 2500
    assert result['return_percent'] == '0.75%'
    response = signed_client.get('/portfolio')
    assert response.status_code == 200 and '$10,075.00' in response.text
    assert 'Unrealized result' in response.text and 'Realized result' in response.text
    assert '0.75%' in response.text and '2026-01-06T12:00:00Z' in response.text
    assert FormPage(response.text).attributes('meter')
    assert 'no-store' in response.headers['Cache-Control'] and read_tables(app) == before


def test_missing_quote_and_legacy_sale_cost_stay_unavailable(app, signed_client, user_id):
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (user_id,'ACME',2,200))
    execute_sql(app, 'INSERT INTO transactions(user_id,symbol,trade_type,shares,price_cents,total_cents) VALUES (?,?,?,?,?,?)', (user_id,'ACME','SELL',1,100,100))
    with app.app_context():
        result = values().load_dashboard(user_id)['dashboard']
    assert result['total_value'] is None and result['realized'] is None
    response = signed_client.get('/portfolio')
    assert 'Unavailable' in response.text and 'missing a saved sample price' in response.text
    assert not FormPage(response.text).attributes('meter')


def test_dashboard_does_not_mix_other_accounts(app, signed_client, user_id, create_user):
    other = create_user('PrivateOther', balance=12345678)
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (other,'BRAVO',17,100))
    response = signed_client.get('/portfolio?user_id=' + str(other))
    assert '$123,456.78' not in response.text and 'PrivateOther' not in response.text
    assert 'Total virtual value' in response.text and '$10,000.00' in response.text


def test_dashboard_reads_one_snapshot_when_saved_values_change_mid_read(app, signed_client, user_id, monkeypatch):
    valuation = values()
    quote(app, price=100)
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (user_id,'ACME',2,200))
    original = valuation.load_portfolio
    def change_after_cash(identifier):
        result = original(identifier)
        execute_sql(app, 'UPDATE users SET cash_balance_cents=500 WHERE id=?', (user_id,))
        execute_sql(app, 'UPDATE stock_quotes SET price_cents=150 WHERE symbol=?', ('ACME',))
        return result
    monkeypatch.setattr(valuation, 'load_portfolio', change_after_cash)
    # Keep WAL sidecars alive for this runtime's read-only SQLite connection.
    with closing(sqlite3.connect(app.config['DATABASE'])) as keeper:
        keeper.execute('PRAGMA journal_mode=WAL')
        keeper.execute('SELECT id FROM users').fetchall()
        with app.app_context():
            result = valuation.load_dashboard(user_id)
    assert result['cash_balance_cents'] == 1000000
    assert result['dashboard']['total_value'] == 1000200
