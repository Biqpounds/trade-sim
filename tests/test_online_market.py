"""Spec 0013: independent market fixtures; never contact Yahoo in this suite."""
import copy
import importlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from helpers import FormPage, execute_sql

UTC = timezone.utc
NOW = datetime(2026, 11, 16, 16, 0, tzinfo=UTC)
FINANCIAL = ('users', 'holdings', 'transactions', 'sale_results', 'trade_receipts', 'leaderboard_members')


def read_tables(app):
    """Include extension tables too; the older helper intentionally covers only core tables."""
    with sqlite3.connect(app.config['DATABASE']) as connection:
        tables=[row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {name:connection.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall() for name in tables}


def feature(module):
    # Deliberate red baseline: a required feature is missing, not broken collection.
    assert importlib.util.find_spec(module) is not None, f'Spec 0013 feature missing: {module}'
    return importlib.import_module(module)


def bundle(price='100.00', at='2026-11-16T15:59:00Z', symbol='AAPL'):
    return {'symbol': symbol, 'currency': 'USD', 'exchange_timezone': 'America/New_York',
            'quote': {'price': price, 'observed_at': at, 'kind': 'minute'},
            'bars': [{'date': f'2026-11-{day:02}', 'close': str(90+i*2), 'complete': True}
                     for i, day in enumerate([9, 10, 11, 12, 13])],
            'splits': [], 'coverage_start': '2025-11-16', 'coverage_end': '2026-11-16'}


@pytest.fixture
def online(app, user_id, monkeypatch):
    monkeypatch.setitem(app.config, 'MARKET_MODE', 'online')
    state = SimpleNamespace(app=app, user=user_id, now=NOW)
    monkeypatch.setitem(app.config, 'MARKET_NOW', lambda: state.now)
    for command in ('init-trading', 'init-leaderboard'):
        result = app.test_cli_runner().invoke(args=[command])
        assert result.exit_code == 0, result.output
    storage = feature('market_storage')
    with app.app_context():
        from database import get_db
        storage.migrate_market(get_db())
    return state


def save(state, payload=None):
    refresh = feature('market_refresh')
    with state.app.app_context():
        from database import get_db
        return refresh.persist_bundle(get_db(), (payload or {}).get('symbol', 'AAPL'),
                                      payload or bundle(), state.now)


def trade(state, side, amount, symbol='AAPL', token=None):
    from trading import execute_trade, load_trade_form
    with state.app.app_context():
        intent = token or load_trade_form(state.user, symbol, side)['intent']
        return execute_trade(state.user, symbol, side, str(amount), intent)


def dashboard(state):
    from valuation import load_dashboard
    with state.app.app_context():
        return load_dashboard(state.user)['dashboard']


def csrf(client, path='/stocks'):
    client.get(path)
    with client.session_transaction() as session:
        return session['csrf_token']


def test_migration_is_additive_repeatable_and_catalog_is_exact(online):
    before = read_tables(online.app)
    with online.app.app_context():
        from database import get_db
        c = get_db()
        feature('market_storage').migrate_market(c)
        symbols = {r[0] for r in c.execute('SELECT symbol FROM market_instruments')}
        assert symbols == {'AAPL','MSFT','GOOGL','AMZN','NVDA','META','TSLA','NFLX','JPM','KO'}
        assert c.execute('SELECT COUNT(*) FROM market_migrations WHERE version=13').fetchone()[0] == 1
    after = read_tables(online.app)
    for name in FINANCIAL:
        assert before[name] == after[name]
    assert before == after


def test_migration_rejects_conflicting_new_schema_atomically(app, initialized_db):
    storage = feature('market_storage')
    execute_sql(app, 'CREATE TABLE market_state (wrong TEXT)')
    before = read_tables(app)
    with app.app_context():
        from database import get_db
        with pytest.raises(Exception, match='[Ii]ncompatible'):
            storage.migrate_market(get_db())
    assert read_tables(app) == before


@pytest.mark.parametrize('value,expected', [('12.345',1235),('0.005',1),(150,15000),('0.0049',None),
                                           (True,None),(False,None),('NaN',None),('Infinity',None),
                                           ('0',None),('-1',None),('1e30',None),(None,None)])
def test_provider_prices_are_exact_finite_positive_cents(value, expected):
    fn = feature('market_provider').price_cents
    if expected is None:
        with pytest.raises(ValueError): fn(value)
    else:
        assert fn(value) == expected


@pytest.mark.parametrize('change', ['currency','future','naive','missing','duplicate','bad_date','bad_split','bool_complete'])
def test_invalid_provider_bundles_are_rejected(change):
    fn = feature('market_provider').normalise_bundle
    b = bundle()
    if change == 'currency': b['currency'] = 'EUR'
    elif change == 'future': b['quote']['observed_at'] = '2027-01-01T00:00:00Z'
    elif change == 'naive': b['quote']['observed_at'] = '2026-11-16T15:59:00'
    elif change == 'missing': del b['quote']['price']
    elif change == 'duplicate': b['bars'].append(dict(b['bars'][0], close='999'))
    elif change == 'bad_date': b['bars'][0]['date'] = '2026-02-30'
    elif change == 'bad_split': b['splits'] = [{'date':'2026-11-16','ratio':-2}]
    elif change == 'bool_complete': b['bars'][0]['complete'] = 'yes'
    with pytest.raises(ValueError): fn('AAPL', b, NOW)


def test_date_only_quote_keeps_its_precision():
    fn = feature('market_provider').normalise_bundle
    b = bundle(); b['quote'] = {'price':'100','kind':'daily','observed_at':'2026-11-13'}
    got = fn('AAPL', b, NOW)
    assert got['quote']['kind'] == 'daily'
    assert got['quote']['observed_at'] == '2026-11-13'
    assert got['quote']['price_cents'] == 10000


def test_same_quote_does_not_change_identity_or_financial_records(online):
    before = read_tables(online.app)
    first = save(online)
    online.now += timedelta(seconds=61)
    second = save(online)
    assert first == second
    after = read_tables(online.app)
    for name in FINANCIAL: assert before[name] == after[name]
    with online.app.app_context():
        from database import get_db
        assert get_db().execute('SELECT COUNT(*) FROM market_quote_details').fetchone()[0] == 1


def test_conflicting_quote_rejection_preserves_saved_history(online):
    save(online)
    before = read_tables(online.app)
    with pytest.raises(ValueError): save(online, bundle(price='999'))
    assert read_tables(online.app) == before


def test_refresh_is_shared_and_failure_does_not_extend_success(online):
    refresh = feature('market_refresh')
    class Provider:
        calls = 0
        fail = False
        def fetch(self, symbol, **kwargs):
            self.calls += 1
            if self.fail: raise RuntimeError('PRIVATE provider detail')
            return bundle(symbol=symbol)
    provider = Provider()
    assert refresh.refresh_symbol(online.app, 'AAPL', provider)['status'] == 'updated'
    assert refresh.refresh_symbol(online.app, 'AAPL', provider)['status'] == 'cached'
    assert provider.calls == 1
    with online.app.app_context():
        from database import get_db
        before = dict(get_db().execute("SELECT * FROM market_state WHERE symbol='AAPL'").fetchone())
    online.now += timedelta(seconds=61); provider.fail = True
    result = refresh.refresh_symbol(online.app, 'AAPL', provider)
    assert result['status'] == 'failed' and 'PRIVATE' not in str(result)
    assert refresh.refresh_symbol(online.app, 'AAPL', provider)['status'] == 'cached'
    assert provider.calls == 2
    with online.app.app_context():
        from database import get_db
        after = dict(get_db().execute("SELECT * FROM market_state WHERE symbol='AAPL'").fetchone())
    assert before['checked_at'] == after['checked_at']
    assert after['attempted_at'] > before['attempted_at']


def test_provider_is_called_outside_database_write_transaction(online):
    refresh = feature('market_refresh')
    class Provider:
        def fetch(self, symbol, **kwargs):
            c = sqlite3.connect(online.app.config['DATABASE'], timeout=0.1)
            c.execute('BEGIN IMMEDIATE'); c.rollback(); c.close()
            return bundle(symbol=symbol)
    assert refresh.refresh_symbol(online.app, 'AAPL', Provider())['status'] == 'updated'


def test_later_gain_loss_and_partial_full_sales_match_independent_example(online):
    save(online); trade(online, 'BUY', 10)
    a = dashboard(online)
    assert (a['total_value'],a['unrealized'],a['realized']) == (1000000,0,0)
    online.now += timedelta(minutes=1)
    save(online, bundle('120','2026-11-16T16:00:00Z'))
    assert (dashboard(online)['unrealized'],dashboard(online)['total_value']) == (20000,1020000)
    online.now += timedelta(minutes=1)
    save(online, bundle('90','2026-11-16T16:01:00Z'))
    assert (dashboard(online)['unrealized'],dashboard(online)['total_value']) == (-10000,990000)
    online.now += timedelta(minutes=1)
    save(online, bundle('120','2026-11-16T16:02:00Z'))
    trade(online,'SELL',4)
    a = dashboard(online)
    assert (a['realized'],a['unrealized'],a['total_value'],a['cost_basis']) == (8000,12000,1020000,60000)
    online.now += timedelta(minutes=1)
    save(online, bundle('90','2026-11-16T16:03:00Z'))
    trade(online,'SELL',6)
    a = dashboard(online)
    assert (a['realized'],a['unrealized'],a['total_value'],a['return_percent']) == (2000,0,1002000,'0.20%')
    with online.app.app_context():
        from history import load_history
        sales = load_history(online.user,side='SELL')['trades']
    assert [(x['realized'],x['realized_percent']) for x in sales] == [(-6000,'-10.00%'),(8000,'20.00%')]
    assert all(x['source'] == 'Yahoo Finance via yfinance' for x in sales)


def test_trade_intent_rejects_new_quote_but_completed_receipt_is_idempotent(online):
    from trading import load_trade_form, TradeError
    save(online)
    with online.app.app_context(): old = load_trade_form(online.user,'AAPL','BUY')['intent']
    online.now += timedelta(minutes=1); save(online,bundle('101','2026-11-16T16:00:00Z'))
    with pytest.raises(TradeError): trade(online,'BUY',1,token=old)
    with online.app.app_context(): good = load_trade_form(online.user,'AAPL','BUY')['intent']
    first = trade(online,'BUY',1,token=good)
    online.now += timedelta(minutes=1); save(online,bundle('102','2026-11-16T16:01:00Z'))
    before = read_tables(online.app)
    assert trade(online,'BUY',1,token=good) == first
    assert read_tables(online.app) == before


@pytest.mark.parametrize('side,shares', [('BUY',10000),('SELL',1),('BUY',0),('BUY',-1),('BUY','1.5')])
def test_invalid_online_trades_leave_financial_rows_unchanged(online,side,shares):
    from trading import TradeError
    save(online); before = read_tables(online.app)
    with pytest.raises(TradeError): trade(online,side,shares)
    assert read_tables(online.app) == before


def test_stale_cache_is_last_known_and_cannot_trade_or_rank(online):
    from trading import TradeError
    from leaderboard import change_membership, load_leaderboard
    save(online); trade(online,'BUY',1)
    with online.app.app_context(): change_membership(online.user,'join')
    online.now += timedelta(minutes=6)
    with pytest.raises(TradeError): trade(online,'BUY',1)
    a=dashboard(online)
    assert a['total_value']==1000000 and a['valuation_label']=='Last-known valuation'
    with online.app.app_context(): assert not load_leaderboard(online.user)['entries']


def test_split_across_holding_suspends_value_and_trades(online):
    from trading import TradeError
    save(online); trade(online,'BUY',2)
    online.now += timedelta(days=1)
    b=bundle('50','2026-11-17T15:59:00Z'); b['coverage_end']='2026-11-17'
    b['splits']=[{'date':'2026-11-17','ratio':'2'}]
    save(online,b)
    assert dashboard(online)['total_value'] is None
    with pytest.raises(TradeError,match='[Ss]plit|[Cc]orporate'): trade(online,'SELL',1)
    with pytest.raises(TradeError): trade(online,'BUY',1)


def test_legacy_records_stay_visible_but_online_legacy_trading_is_blocked(online, signed_client):
    from trading import TradeError
    execute_sql(online.app,"INSERT INTO stock_quotes(symbol,price_cents,recorded_at) VALUES ('ACME',12500,'2026-01-05T12:00:00Z')")
    with pytest.raises(TradeError,match='[Ll]egacy|[Ff]ictional'): trade(online,'BUY',1,'ACME')
    page=signed_client.get('/stocks/ACME')
    assert page.status_code==200 and 'Legacy' in page.text


def test_chart_ranges_and_completed_daily_insight_ignore_execution_observations(online, client):
    b=bundle(); b['bars'].insert(0,{'date':'2026-05-01','close':'55','complete':True})
    b['bars'].append({'date':'2026-11-16','close':'100','complete':False})
    save(online,b)
    one=client.get('/market/AAPL/history?period=1mo')
    year=client.get('/market/AAPL/history?period=1y')
    assert one.status_code==year.status_code==200
    assert '2026-05-01' not in str(one.json) and '2026-05-01' in str(year.json)
    assert one.json['currency']=='USD' and 'user_id' not in str(one.json)
    from trends import load_trend
    with online.app.app_context(): got=load_trend('AAPL')
    assert [x['price_cents'] for x in got['analysis']['samples']]==[9000,9200,9400,9600,9800]
    assert got['analysis']['average_cents']==9400


@pytest.mark.parametrize('path',['/market/INVALID/history','/market/AAPL/history?period=bad','/market/aapl/history'])
def test_public_data_endpoints_validate_allowlists(online,client,path):
    assert client.get(path).status_code in (400,404)


def test_online_ui_contains_prices_charts_status_and_no_fictional_claim_for_real_company(online,client):
    save(online)
    catalog=client.get('/stocks')
    assert catalog.status_code==200 and 'Apple' in catalog.text and 'Coca-Cola' in catalog.text
    page=client.get('/stocks/AAPL')
    assert page.status_code==200
    for text in ('Simulated buy price','Simulated sell price','1 month','3 months','1 year','Yahoo Finance','Refresh prices'):
        assert text in page.text
    assert '<canvas' in page.text and '<table' in page.text
    assert 'Fictional sample data' not in page.text
    assert 'cdn.jsdelivr' not in page.text


def test_public_refresh_requires_csrf_and_requests_only_allowlisted_symbols(online,client,monkeypatch):
    refresh=feature('market_refresh'); calls=[]
    monkeypatch.setattr(refresh,'request_refresh',lambda app,symbols=None,**kw: calls.append(symbols) or {'status':'pending'})
    assert client.post('/market/refresh',data={'symbol':'AAPL'}).status_code==400
    token=csrf(client)
    assert client.post('/market/refresh',data={'csrf_token':token,'symbol':'BAD'}).status_code in (400,404)
    response=client.post('/market/refresh',data={'csrf_token':token,'symbol':'AAPL'},headers={'Accept':'application/json'})
    assert response.status_code in (200,202) and calls==[['AAPL']]


def test_trade_estimate_and_history_remain_private(online,signed_client,client):
    save(online); trade(online,'BUY',2)
    sell=signed_client.get('/sell/AAPL')
    assert sell.status_code==200 and 'Estimated realised' in sell.text
    assert 'data-trade-estimate' in sell.text
    anonymous=online.app.test_client()
    assert anonymous.get('/history').status_code==302
    assert anonymous.get('/portfolio').status_code==302
    assert 'Average purchase cost' in signed_client.get('/portfolio').text


def test_packaged_release_contains_online_modules_and_local_chart_assets(tmp_path):
    import zipfile
    from package_submission import build_submission
    root=tmp_path/'source'; (root/'static'/'vendor').mkdir(parents=True)
    files={'market_provider.py':'# provider','market_storage.py':'# storage','market_online.py':'# reads',
           'market_refresh.py':'# refresh','static/market.js':'// charts','static/vendor/chart.umd.js':'// vendor',
           'static/vendor/LICENSE.chartjs.txt':'MIT','instance/provider-cache/cookies.db':'PRIVATE'}
    for path,body in files.items():
        f=root/path; f.parent.mkdir(parents=True,exist_ok=True);f.write_text(body)
    target=tmp_path/'submission.zip';build_submission(root,target)
    with zipfile.ZipFile(target) as z:
        assert set(files)-{'instance/provider-cache/cookies.db'} <= set(z.namelist())
        assert 'instance/provider-cache/cookies.db' not in z.namelist()


def test_confirmed_receipt_is_owned_and_keeps_execution_facts(online,signed_client,create_user):
    save(online)
    identifier=trade(online,'BUY',2)
    before=signed_client.get(f'/trades/{identifier}')
    assert before.status_code==200 and '$200.00' in before.text and '$9,800.00' in before.text
    online.now+=timedelta(minutes=1);save(online,bundle('120','2026-11-16T16:00:00Z'))
    after=signed_client.get(f'/trades/{identifier}')
    assert '$100.00' in after.text and '$9,800.00' in after.text
    other=online.app.test_client()
    other_id=create_user('ReceiptOther')
    with other.session_transaction() as session: session['user_id']=other_id
    assert other.get(f'/trades/{identifier}').status_code==404


def test_concurrent_refresh_has_one_provider_call(online):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    refresh=feature('market_refresh');entered=Event();release=Event()
    class Provider:
        calls=0
        def fetch(self,symbol,**kwargs):
            self.calls+=1;entered.set()
            assert release.wait(timeout=5)
            return bundle(symbol=symbol)
    provider=Provider()
    with ThreadPoolExecutor(max_workers=2) as pool:
        future=pool.submit(refresh.refresh_symbol,online.app,'AAPL',provider)
        assert entered.wait(timeout=5)
        second=refresh.refresh_symbol(online.app,'AAPL',provider)
        release.set()
        assert future.result(timeout=5)['status']=='updated'
    assert second['status']=='pending' and provider.calls==1


def test_partial_failure_and_rate_backoff_are_symbol_specific(online):
    from market_provider import ProviderError
    refresh=feature('market_refresh')
    class Provider:
        calls=[]
        def fetch(self,symbol,**kwargs):
            self.calls.append(symbol)
            if symbol=='MSFT':raise ProviderError('do not leak this',rate_limited=True)
            return bundle(symbol=symbol)
    provider=Provider()
    assert refresh.refresh_symbol(online.app,'AAPL',provider)['status']=='updated'
    assert refresh.refresh_symbol(online.app,'MSFT',provider)['status']=='failed'
    online.now+=timedelta(seconds=61)
    assert refresh.refresh_symbol(online.app,'MSFT',provider)['status']=='cached'
    with online.app.app_context():
        from database import get_db
        from market_online import quote_status
        assert quote_status(get_db(),'AAPL')['quote']['price_cents']==10000
        msft=quote_status(get_db(),'MSFT')
        assert msft['quote'] is None and 'do not leak' not in str(msft)


def test_overnight_cached_value_keeps_its_last_known_asof(online):
    save(online);trade(online,'BUY',1)
    online.now+=timedelta(days=1)
    value=dashboard(online)
    assert value['total_value']==1000000 and value['valuation_label']=='Last-known valuation'


def test_new_purchase_after_split_has_no_false_historic_loss(online):
    b=bundle();b['splits']=[{'date':'2026-11-16','ratio':'2'}]
    save(online,b);trade(online,'BUY',1)
    assert dashboard(online)['unrealized']==0


def test_position_period_resets_after_full_sale_and_repurchase(online):
    save(online);trade(online,'BUY',1);trade(online,'SELL',1)
    online.now+=timedelta(minutes=2);save(online,bundle('101','2026-11-16T16:01:00Z'))
    trade(online,'BUY',1)
    position=dashboard(online)['positions'][0]
    assert position['first_purchase_at']=='2026-11-16T16:02:00Z'
    assert position['gain_cents']==0


def test_rounded_average_never_replaces_allocated_cost(online):
    save(online,bundle('100'));trade(online,'BUY',2)
    online.now+=timedelta(minutes=1);save(online,bundle('150','2026-11-16T16:00:00Z'));trade(online,'BUY',1)
    trade(online,'SELL',1)
    value=dashboard(online)
    assert value['cost_basis']==23334 and value['realized']==3334 and value['unrealized']==6666


def test_public_gets_do_not_fetch_or_change_any_records(online,client,monkeypatch):
    save(online)
    class Forbidden:
        def fetch(self,*args,**kwargs):raise AssertionError('GET contacted provider')
    monkeypatch.setitem(online.app.config,'MARKET_PROVIDER',Forbidden())
    before=read_tables(online.app)
    for path in ('/stocks','/stocks/AAPL','/market/status','/market/AAPL/history','/learn/AAPL'):
        assert client.get(path).status_code==200
    assert read_tables(online.app)==before


@pytest.mark.parametrize('path', ['/market/status', '/market/AAPL/history', '/stocks/legacy'])
def test_unmigrated_online_storage_has_safe_setup_error(app,initialized_db,client,monkeypatch,path):
    monkeypatch.setitem(app.config,'MARKET_MODE','online')
    assert client.get(path).status_code==503


def test_main_defaults_to_online_without_creating_storage(tmp_path):
    import subprocess,sys
    from helpers import copy_project,clean_environment
    copied=copy_project(tmp_path/'online-project')
    environment=clean_environment();environment.pop('TRADESIM_MARKET_MODE',None)
    result=subprocess.run([sys.executable,'-c',"import app; print(app.app.config['MARKET_MODE'])"],
                          cwd=copied,env=environment,capture_output=True,text=True,check=True)
    assert result.stdout.strip()=='online'
    assert not (copied/'instance'/'tradesim.db').exists()


def test_cli_migration_makes_a_verified_backup_and_preserves_accounts(app,initialized_db):
    import sqlite3
    from pathlib import Path
    before=read_tables(app)
    result=app.test_cli_runner().invoke(args=['init-online-market'])
    assert result.exit_code==0,result.output
    backups=list((Path(app.config['DATABASE']).parent/'backups').glob('before-online-*.db'))
    assert len(backups)==1
    with sqlite3.connect(backups[0]) as connection:
        assert connection.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        for table,rows in before.items():
            assert connection.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()==rows
    after=read_tables(app)
    for table in ('users','stock_quotes','holdings','transactions'):
        assert after[table]==before[table]


def test_zero_purchase_cost_percentage_is_unavailable(online):
    save(online);trade(online,'BUY',1)
    execute_sql(online.app,'UPDATE holdings SET cost_basis_cents=0 WHERE user_id=?',(online.user,))
    value=dashboard(online)['positions'][0]
    assert value['gain_cents']==10000 and value['gain_percent'] is None


def test_new_quote_without_required_action_coverage_cannot_value_holding(online):
    from trading import TradeError
    save(online);trade(online,'BUY',1)
    online.now+=timedelta(days=1)
    b=bundle('110','2026-11-17T15:59:00Z');b['bars']=None;b['splits']=None
    save(online,b)
    assert dashboard(online)['total_value'] is None
    with pytest.raises(TradeError):trade(online,'SELL',1)


def test_fresh_check_cannot_make_old_observation_tradeable(online):
    from trading import TradeError
    b=bundle('100','2026-11-06T15:59:00Z');save(online,b)
    with pytest.raises(TradeError):trade(online,'BUY',1)


def test_online_leaderboard_has_an_explicit_snapshot_time(online,client):
    assert '2026-11-16T16:00:00Z' in client.get('/leaderboard').text


def test_real_company_is_not_labelled_fictional_and_sell_form_shows_cost(online,signed_client):
    save(online);trade(online,'BUY',2)
    assert 'FICTIONAL COMPANY' not in signed_client.get('/stocks/AAPL').text
    assert 'data-cost-estimate' in signed_client.get('/sell/AAPL').text


def test_portfolio_shows_holdings_total_and_observation_age(online,signed_client):
    save(online);trade(online,'BUY',2)
    page=signed_client.get('/portfolio')
    assert 'Total holdings value' in page.text and 'Observation age:' in page.text
    online.now+=timedelta(days=1)
    from market_online import quote_status
    from database import get_db
    with online.app.app_context():
        quote=quote_status(get_db(),'AAPL')['quote']
        assert quote['age_label']=='1 day, 0 hours, 1 minute'


def test_second_tab_observes_existing_pending_refresh(online):
    from market_refresh import request_refresh
    execute_sql(online.app,'UPDATE market_state SET lease_until=?,lease_token=? WHERE symbol=?',
                ('2026-11-16T16:02:00Z','already-checking','AAPL'))
    result=request_refresh(online.app,['AAPL'])
    assert result['status']=='pending'


@pytest.mark.parametrize('points',[0,1])
def test_empty_and_one_point_charts_have_truthful_fallbacks(online,client,points):
    if points:
        payload=bundle();payload['bars']=payload['bars'][-1:];save(online,payload)
    response=client.get('/market/AAPL/history')
    assert len(response.json['points'])==points
    page=client.get('/stocks/AAPL')
    assert page.status_code==200
    if points:
        assert '2026-11-13' in page.text and '<canvas' in page.text and '<table' in page.text
    else:
        assert 'No price history is available yet' in page.text and '<canvas' not in page.text


def test_expired_lease_is_recovered_and_old_worker_cannot_overwrite(online):
    from market_refresh import refresh_symbol,persist_bundle
    from database import get_db
    execute_sql(online.app,'UPDATE market_state SET lease_until=?,lease_token=? WHERE symbol=?',
                ('2026-11-16T15:59:00Z','old-worker','AAPL'))
    class Provider:
        def fetch(self,symbol,**kwargs):return bundle(symbol=symbol)
    assert refresh_symbol(online.app,'AAPL',Provider())['status']=='updated'
    before=read_tables(online.app)
    with online.app.app_context(),pytest.raises(ValueError):
        persist_bundle(get_db(),'AAPL',bundle('120'),online.now,'old-worker')
    assert read_tables(online.app)==before
