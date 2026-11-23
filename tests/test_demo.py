"""Week 15: a reproducible demonstration must never reset the main account file."""
import importlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from werkzeug.security import check_password_hash

from helpers import FormPage, login
from test_buy import fields
from test_trends import all_tables


@pytest.fixture()
def demo_app(app, monkeypatch, tmp_path):
    import tempfile
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    settings = dict(app.config)
    try:
        yield importlib.import_module('demo').prepare_demo()
    finally:
        app.config.clear()
        app.config.update(settings)


def test_fixture_has_real_trades_exact_values_and_safe_credentials(demo_app):
    from valuation import load_dashboard
    module = importlib.import_module('demo')
    with closing(sqlite3.connect(demo_app.config['DATABASE'])) as con:
        users = con.execute('SELECT id,username,password_hash FROM users ORDER BY id').fetchall()
        assert len(users) == 2
        assert users[0][1] == 'DemoLearner'
        assert check_password_hash(users[0][2], module.DEMO_PASSWORD)
        assert users[0][2].startswith('pbkdf2:sha256:1000000$')
        trades = con.execute('SELECT trade_type,shares,price_cents,total_cents FROM transactions ORDER BY id').fetchall()
        assert trades == [('BUY',3,12500,37500),('SELL',1,15000,15000)]
        assert con.execute('SELECT COUNT(*) FROM trade_receipts').fetchone()[0] == 2
        assert con.execute('SELECT cost_basis_cents FROM sale_results').fetchone()[0] == 12500
        assert con.execute('SELECT user_id FROM leaderboard_members').fetchall() == [(users[1][0],)]
        assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert con.execute('PRAGMA foreign_key_check').fetchall() == []
    with demo_app.app_context():
        saved = load_dashboard(users[0][0])
    assert saved['cash_balance_cents'] == 977500
    facts = saved['dashboard']
    assert facts['cost_basis'] == 25000 and facts['realized'] == 2500 and facts['unrealized'] == 5000
    assert facts['total_value'] == 1007500 and facts['return_percent'] == '0.75%'
    assert facts['positions'][0]['shares'] == 2


def test_new_launch_is_fresh_and_preserves_existing_database(demo_app):
    first = Path(demo_app.config['DATABASE'])
    before = all_tables(demo_app)
    another = importlib.import_module('demo').prepare_demo()
    second = Path(another.config['DATABASE'])
    assert first != second and first.exists() and second.exists()
    another.config['DATABASE'] = str(first)
    assert all_tables(another) == before
    another.config['DATABASE'] = str(second)
    with closing(sqlite3.connect(second)) as con:
        assert con.execute('SELECT cash_balance_cents FROM users WHERE username=?',('DemoLearner',)).fetchone()[0] == 977500


def test_demo_signin_and_trade_still_require_real_forms(demo_app):
    module = importlib.import_module('demo')
    client = demo_app.test_client()
    assert demo_app.config['SESSION_COOKIE_NAME'] == 'tradesim_demo'
    assert 'Demo mode' in client.get('/').text
    assert login(client, username='DemoLearner',password=module.DEMO_PASSWORD).status_code == 303
    assert '$9,775.00' in client.get('/portfolio').text
    before = all_tables(demo_app)
    assert client.post('/buy/ACME',data={'shares':'1'}).status_code == 400
    token = fields(client)['csrf_token']
    assert client.post('/buy/ACME',data={'shares':'1','csrf_token':token,'intent':'forged'}).status_code == 400
    assert all_tables(demo_app) == before
    data = fields(client, quantity='1')
    assert client.post('/buy/ACME',data=data).status_code == 303
    after = all_tables(demo_app)
    assert client.post('/buy/ACME',data=data).status_code == 303
    assert all_tables(demo_app) == after


@pytest.mark.parametrize('value', ['5051','0','65536','not-a-port'])
def test_demo_refuses_main_port_or_invalid_port(value):
    import argparse
    with pytest.raises(argparse.ArgumentTypeError): importlib.import_module('demo').demo_port(value)


def test_demo_has_no_user_database_path_parameter():
    import inspect
    assert list(inspect.signature(importlib.import_module('demo').prepare_demo).parameters) == []


def test_skip_link_targets_focusable_main_and_normal_page_is_not_demo(client):
    page = FormPage(client.get('/').text)
    assert page.attributes('a')[0]['href'] == '#main-content'
    assert page.attributes('main')[0]['id'] == 'main-content'
    assert page.attributes('main')[0]['tabindex'] == '-1'
    assert 'Demo mode' not in page.text
    assert 'Start with $10,000' in page.text
