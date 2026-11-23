"""Week 10 consent, ranking, privacy, and persistence contracts."""
import importlib

import pytest
from helpers import FormPage, assert_redirect, execute_sql, get_token, read_tables
from test_quotes import quote


def initialize_board(app):
    result = app.test_cli_runner().invoke(args=['init-leaderboard'])
    assert result.exit_code == 0, result.output


def participate(client, action='join', **extra):
    return client.post('/leaderboard/participation', data={
        'csrf_token':get_token(client, '/portfolio'), 'action':action, **extra})


def test_default_privacy_join_and_leave_preserve_financial_records(app, signed_client, user_id):
    initialize_board(app)
    guest = app.test_client()
    before = read_tables(app)
    assert 'StudentOne' not in guest.get('/leaderboard').text
    consent = signed_client.get('/leaderboard')
    assert 'nickname, total virtual value, and return' in consent.text
    assert 'Join leaderboard' in consent.text
    assert_redirect(participate(signed_client), '/leaderboard')
    response = guest.get('/leaderboard')
    assert 'StudentOne' in response.text and '$10,000.00' in response.text and '0.00%' in response.text
    assert_redirect(participate(signed_client), '/leaderboard')
    assert_redirect(participate(signed_client, 'leave'), '/leaderboard')
    assert_redirect(participate(signed_client, 'leave'), '/leaderboard')
    assert 'StudentOne' not in guest.get('/leaderboard').text
    assert read_tables(app) == before


def test_rank_ties_missing_quotes_and_private_shape(app, create_user):
    initialize_board(app)
    beta = create_user('Beta', balance=1100000)
    alpha = create_user('Alpha', balance=1100000)
    third = create_user('Third', balance=900000)
    missing = create_user('Waiting', balance=2000000)
    hidden = create_user('HiddenAccount', balance=9999999)
    for user in (beta, alpha, third, missing):
        execute_sql(app, 'INSERT INTO leaderboard_members(user_id) VALUES (?)', (user,))
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (missing,'ACME',1,100))
    before = read_tables(app)
    with app.app_context():
        result = importlib.import_module('leaderboard').load_leaderboard()
    assert [(row['rank'],row['username']) for row in result['entries']] == [(1,'Alpha'),(1,'Beta'),(3,'Third')]
    assert result['waiting'] == 1
    assert all(set(row) == {'rank','username','total_value','return_percent'} for row in result['entries'])
    html = app.test_client().get('/leaderboard').text
    assert 'HiddenAccount' not in html and 'cash_balance_cents' not in html
    assert 'awaiting complete sample prices' in html
    assert read_tables(app) == before


def test_value_uses_holdings_and_refreshes_with_saved_quotes(app, create_user):
    initialize_board(app)
    person = create_user('Holder', balance=950000)
    execute_sql(app, 'INSERT INTO leaderboard_members(user_id) VALUES (?)', (person,))
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (person,'ACME',4,50000))
    quote(app)
    with app.app_context():
        row = importlib.import_module('leaderboard').load_leaderboard()['entries'][0]
    assert row['total_value'] == 1000000 and row['return_percent'] == '0.00%'
    quote(app, price=15000, at='2026-01-06T12:00:00Z')
    with app.app_context():
        row = importlib.import_module('leaderboard').load_leaderboard()['entries'][0]
    assert row['total_value'] == 1010000 and row['return_percent'] == '1.00%'


def test_only_current_account_can_change_membership(app, signed_client, user_id, create_user):
    initialize_board(app)
    other = create_user('OtherConsent')
    assert_redirect(participate(signed_client, user_id=other, total_value=999999), '/leaderboard')
    with app.app_context():
        from database import get_db
        assert [row[0] for row in get_db(read_only=True).execute('SELECT user_id FROM leaderboard_members')] == [user_id]
    assert 'OtherConsent' not in app.test_client().get('/leaderboard').text


@pytest.mark.parametrize('problem', ['guest', 'csrf', 'action', 'get', 'oversized'])
def test_invalid_membership_actions_do_not_change_records(app, signed_client, user_id, problem):
    initialize_board(app)
    before = read_tables(app)
    if problem == 'guest':
        response = app.test_client().post('/leaderboard/participation', data={'action':'join'})
        assert_redirect(response, '/login', 302)
    elif problem == 'get':
        assert signed_client.get('/leaderboard/participation').status_code == 405
    else:
        data = {'action':'join', 'csrf_token':get_token(signed_client, '/portfolio')}
        if problem == 'csrf': data['csrf_token'] = 'bad'
        if problem == 'action': data['action'] = 'reset'
        if problem == 'oversized': data['padding'] = 'x'*16385
        response = signed_client.post('/leaderboard/participation', data=data)
        assert response.status_code == (413 if problem == 'oversized' else 400)
    with app.app_context():
        from database import get_db
        assert get_db(read_only=True).execute('SELECT count(*) FROM leaderboard_members').fetchone()[0] == 0
    assert read_tables(app) == before


def test_setup_absent_and_missing_database_are_not_rankings(app, client, initialized_db):
    response = client.get('/leaderboard')
    assert response.status_code == 200 and 'Leaderboard setup is pending' in response.text
    assert 'Join leaderboard' not in response.text
    assert 'no-store' in response.headers['Cache-Control']


def test_public_leaderboard_missing_database_fails_safely(app, client):
    from pathlib import Path
    assert client.get('/leaderboard').status_code == 503
    assert not Path(app.config['DATABASE']).exists()


def test_extension_setup_idempotence_and_incompatible_refusal(app, signed_client, user_id):
    initialize_board(app)
    participate(signed_client)
    before = read_tables(app)
    initialize_board(app)
    assert 'StudentOne' in app.test_client().get('/leaderboard').text
    assert read_tables(app) == before
    execute_sql(app, 'ALTER TABLE leaderboard_members ADD COLUMN unexpected TEXT')
    assert app.test_cli_runner().invoke(args=['init-leaderboard']).exit_code != 0
    assert signed_client.get('/leaderboard').status_code == 503
    assert signed_client.post('/leaderboard/participation', data={'action':'leave','csrf_token':get_token(signed_client,'/portfolio')}).status_code == 503
    assert read_tables(app) == before


def test_large_values_and_escaped_nicknames(app, create_user):
    initialize_board(app)
    person = create_user('Escaped', balance=2**63-1)
    execute_sql(app, 'UPDATE users SET username=? WHERE id=?', ('<b>Test</b>',person))
    execute_sql(app, 'INSERT INTO leaderboard_members(user_id) VALUES (?)', (person,))
    quote(app, price=2**63-1)
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (person,'ACME',2**63-1,0))
    response = app.test_client().get('/leaderboard')
    assert response.status_code == 200
    assert '&lt;b&gt;Test&lt;/b&gt;' in response.text and '<b>Test</b>' not in response.text
    assert 'e+' not in FormPage(response.text).text
