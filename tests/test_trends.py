"""Week 11 contracts, written before the trend feature."""
import copy
import importlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from helpers import FormPage, assert_notices, execute_sql
from test_quotes import quote


def trends():
    return importlib.import_module('trends')


def samples(prices):
    return [{'price_cents': price, 'recorded_at': f'2026-01-{index:02d}T12:00:00Z'}
            for index, price in enumerate(prices, start=1)]


def save_samples(app, prices, symbol='ACME'):
    for row in samples(prices):
        quote(app, symbol, row['price_cents'], row['recorded_at'])


def all_tables(app):
    # Fixed names include the extensions omitted by the older five-table helper.
    tables = ('users', 'stocks', 'stock_quotes', 'holdings', 'transactions',
              'trade_receipts', 'sale_results', 'leaderboard_members')
    with closing(sqlite3.connect(Path(app.config['DATABASE']).as_uri() + '?mode=ro', uri=True)) as connection:
        existing = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        return {name: connection.execute('SELECT * FROM ' + name + ' ORDER BY rowid').fetchall()
                for name in tables if name in existing}


@pytest.mark.parametrize('prices,label,mean,relation,change,percent', [
    ([11600,11800,12000,12300,12500], 'Rising',12040,'above',900,'+7.76%'),
    ([8400,8300,8200,8100,8000], 'Falling',8200,'below',-400,'-4.76%'),
    ([5000]*5, 'Flat',5000,'equal to',0,'0.00%'),
    ([10000,13000,9000,11000,12000], 'Mixed',11000,'above',2000,'+20.00%'),
    ([10000,12000,8000,10000,10000], 'Mixed',10000,'equal to',0,'0.00%'),
    ([10000,10000,10100,10100,10200], 'Rising',10080,'above',200,'+2.00%'),
    ([10200,10200,10100,10100,10000], 'Falling',10120,'below',-200,'-1.96%'),
    ([9999,10000,10000,10000,10000], 'Rising',10000,'above',1,'+0.01%'),
    ([10001,10000,10000,10000,10000], 'Falling',10000,'below',-1,'-0.01%'),
    ([3200,3200,3200,3200,3300], 'Rising',3220,'above',100,'+3.13%'),
    ([3200,3200,3200,3200,3100], 'Falling',3180,'below',-100,'-3.13%'),
    ([1000000,1000000,1000000,1000000,999999], 'Falling',1000000,'below',-1,'0.00%'),
])
def test_analysis_matches_hand_calculated_examples(prices, label, mean, relation, change, percent):
    data = samples(prices)
    before = copy.deepcopy(data)
    result = trends().analyze_samples(data)
    assert result['label'] == label
    assert result['average_cents'] == mean
    assert result['average_relation'] == relation
    assert result['price_sum_cents'] == sum(prices)
    assert result['price_change_cents'] == change
    assert result['percent_change'] == percent
    assert result['count'] == result['required'] == 5
    assert data == before
    assert result == trends().analyze_samples(data)
    result['samples'][0]['price_cents'] = 1
    assert data == before


@pytest.mark.parametrize('count', range(5))
def test_incomplete_window_has_no_invented_metrics(count):
    result = trends().analyze_samples(samples([10000]*count))
    assert result['count'] == count and result['required'] == 5
    for key in ('label','average_cents','average_relation','price_change_cents','percent_change','price_sum_cents','reason'):
        assert result[key] is None


@pytest.mark.parametrize('bad', [True, False, 0, -1, 1.5, '100', None, 2**63])
def test_invalid_prices_are_rejected_even_in_incomplete_windows(bad):
    with pytest.raises(ValueError):
        trends().analyze_samples(samples([bad]))


@pytest.mark.parametrize('timestamp', ['yesterday', '2026-02-30T12:00:00Z', '2026-01-01', '2026-01-01T12:00:00+00:00', None])
def test_invalid_sample_times_are_rejected(timestamp):
    with pytest.raises(ValueError):
        trends().analyze_samples([{'price_cents':100, 'recorded_at':timestamp}])


@pytest.mark.parametrize('data', [None, {}, [None], [{}], samples([100]*6),
                                 samples([100,200])[::-1], samples([100])*2])
def test_invalid_container_size_or_order_is_rejected(data):
    with pytest.raises(ValueError):
        trends().analyze_samples(data)


def test_large_prices_and_irregular_times_remain_exact():
    maximum = 2**63-1
    data = samples([maximum]*5)
    data[-1]['recorded_at'] = '2026-11-01T12:00:00Z'
    result = trends().analyze_samples(data)
    assert result['price_sum_cents'] == maximum*5
    assert result['average_cents'] == maximum
    assert result['label'] == 'Flat' and result['percent_change'] == '0.00%'


def test_learn_introduction_works_without_creating_database(app, client):
    response = client.get('/learn')
    assert response.status_code == 200
    page = FormPage(response.text)
    assert 'moving average' in page.text.lower() and 'five' in page.text.lower()
    assert 'not a trained' in page.text.lower()
    assert '/stocks' in [a.get('href') for a in page.attributes('a')]
    assert not Path(app.config['DATABASE']).exists()


def test_public_explanation_shows_evidence_and_correct_navigation(app, initialized_db, client):
    save_samples(app, [11600,11800,12000,12300,12500])
    before = all_tables(app)
    response = client.get('/learn/ACME')
    assert response.status_code == 200
    page = FormPage(response.text)
    for text in ('Rising', '$120.40', '+$9.00', '+7.76%', 'Sample price change',
                 'Rule-based explainer', 'includes the newest', 'four steps', 'not predict'):
        assert text in page.text
    for day in range(1,6):
        assert f'2026-01-{day:02d}T12:00:00Z' in page.text
    links = page.attributes('a')
    assert [a.get('href') for a in links if a.get('aria-current') == 'page'] == ['/learn']
    assert '/stocks/ACME' in [a.get('href') for a in links]
    assert '/learn/ACME' in client.get('/stocks/ACME').text
    assert not page.attributes('form')
    assert not any((a.get('href') or '').startswith(('/buy/','/sell/')) for a in links)
    assert page.attributes('caption') and len(page.attributes('h1')) == 1
    assert 'no-store' in response.headers['Cache-Control']
    assert_notices(response)
    assert client.get('/learn/ACME').status_code == 200
    assert all_tables(app) == before


@pytest.mark.parametrize('count', range(5))
def test_public_incomplete_page_has_count_and_link_from_stock(app, initialized_db, client, count):
    save_samples(app, [100]*count)
    response = client.get('/learn/ACME')
    assert response.status_code == 200
    assert 'Not enough samples' in response.text
    assert f'{count} of 5 required samples available' in response.text
    assert 'Sample price change' not in response.text
    assert '/learn/ACME' in client.get('/stocks/ACME').text


def test_loader_selects_newest_five_not_insertion_order(app, initialized_db):
    for day in (7,2,6,1,5,4,3):
        quote(app, price=day*100, at=f'2026-01-{day:02d}T12:00:00Z')
    quote(app, symbol='BRAVO', price=999999)
    with app.app_context():
        result = trends().load_trend('ACME')
    assert result['symbol'] == 'ACME'
    assert [r['price_cents'] for r in result['analysis']['samples']] == [300,400,500,600,700]
    assert result['analysis']['average_cents'] == 500


@pytest.mark.parametrize('symbol', ['UNKNOWN','acme','A1','ABCDEFGHIJK',"A%27"])
def test_bad_or_unknown_symbol_404(initialized_db, client, symbol):
    assert client.get('/learn/'+symbol).status_code == 404


def test_missing_storage_and_post_do_not_initialize(app, client):
    assert client.get('/learn/ACME').status_code == 503
    assert client.post('/learn/ACME').status_code == 405
    assert not Path(app.config['DATABASE']).exists()


def test_incompatible_storage_is_safe_503(app, client):
    path = Path(app.config['DATABASE']); path.parent.mkdir()
    with closing(sqlite3.connect(path)) as connection:
        connection.execute('CREATE TABLE stocks (symbol TEXT)')
    response = client.get('/learn/ACME')
    assert response.status_code == 503 and 'Traceback' not in response.text


@pytest.mark.parametrize('price,at', [(0,'2026-01-01T12:00:00Z'), (100,'2026-01-01T99:00:00Z')])
def test_corrupt_selected_storage_fails_without_repair(app, initialized_db, client, price, at):
    # Simulate damaged data in this disposable database only; production rules stay enabled.
    with closing(sqlite3.connect(app.config['DATABASE'])) as connection:
        connection.execute('PRAGMA ignore_check_constraints=ON')
        with connection:
            connection.execute('INSERT INTO stock_quotes(symbol,price_cents,recorded_at) VALUES (?,?,?)', ('ACME',price,at))
    before = all_tables(app)
    assert client.get('/learn/ACME').status_code == 503
    assert all_tables(app) == before


def test_public_analysis_does_not_use_private_data_and_escapes_company(app, signed_client, user_id, create_user):
    save_samples(app, [10000,13000,9000,11000,12000])
    other = create_user('PrivateOther', balance=12345678)
    execute_sql(app, 'INSERT INTO holdings(user_id,symbol,shares,cost_basis_cents) VALUES (?,?,?,?)', (other,'ACME',17,100))
    execute_sql(app, 'UPDATE stocks SET company_name=? WHERE symbol=?', ('<script>Company</script>','ACME'))
    for command in ('init-trading','init-leaderboard'):
        assert app.test_cli_runner().invoke(args=[command]).exit_code == 0
    execute_sql(app, 'INSERT INTO leaderboard_members(user_id) VALUES (?)', (other,))
    before = all_tables(app)
    response = signed_client.get('/learn/ACME?user_id='+str(other))
    assert response.status_code == 200
    assert '&lt;script&gt;Company&lt;/script&gt;' in response.text and '<script>' not in response.text
    assert 'PrivateOther' not in response.text and '$123,456.78' not in response.text
    with app.app_context():
        result = trends().load_trend('ACME')
    assert set(result) == {'symbol','company_name','sector','analysis'}
    assert not {'cash_balance_cents','holdings','password_hash','transactions'} & set(result['analysis'])
    assert all_tables(app) == before


@pytest.mark.parametrize('prices,reason', [([100,200,300,400,500],'None of these four steps decreased'),
    ([500,400,300,200,100],'None of these four steps increased'), ([100]*5,'All five'),
    ([100,300,200,300,100],'increases and decreases')])
def test_all_categories_have_factual_reasons_and_limits(app, initialized_db, client, prices, reason):
    save_samples(app, prices)
    response = client.get('/learn/ACME')
    assert response.status_code == 200 and reason in response.text
    text = FormPage(response.text).text.lower()
    for forbidden in ('you should buy','you should sell','guaranteed','will rise','will fall','confidence score'):
        assert forbidden not in text
    assert 'not predict' in text and 'not a trained' in text


def test_loader_does_not_mix_snapshots(app, initialized_db, monkeypatch):
    module = trends()
    save_samples(app, [100,200,300,400,500])
    original = module.get_account_db
    class ChangingConnection:
        def __init__(self, connection):
            self.connection = connection
        def __enter__(self):
            self.connection.__enter__(); return self
        def __exit__(self, *args):
            return self.connection.__exit__(*args)
        def execute(self, statement, parameters=()):
            cursor = self.connection.execute(statement, parameters)
            if 'FROM stocks WHERE' in statement:
                with closing(sqlite3.connect(app.config['DATABASE'])) as writer:
                    with writer:
                        writer.execute("UPDATE stocks SET company_name='Changed' WHERE symbol='ACME'")
                        writer.execute("UPDATE stock_quotes SET price_cents=999 WHERE symbol='ACME'")
            return cursor
    monkeypatch.setattr(module, 'get_account_db', lambda **kwargs: ChangingConnection(original(**kwargs)))
    with closing(sqlite3.connect(app.config['DATABASE'])) as keeper:
        keeper.execute('PRAGMA journal_mode=WAL')
        keeper.execute('SELECT symbol FROM stocks').fetchall()
        with app.app_context():
            result = module.load_trend('ACME')
    assert result['company_name'] == 'Acme Practice Company'
    assert [r['price_cents'] for r in result['analysis']['samples']] == [100,200,300,400,500]
    with closing(sqlite3.connect(app.config['DATABASE'])) as check:
        assert check.execute("SELECT company_name FROM stocks WHERE symbol='ACME'").fetchone()[0] == 'Changed'


def test_bundled_data_keeps_all_old_samples_and_adds_only_approved_six():
    records = json.loads((Path(__file__).resolve().parents[1]/'data/sample_quotes.json').read_text())
    expected = set()
    for symbol, prices in [('ACME',[11600,11800,12000,12300,12500]),
                           ('BRAVO',[8400,8300,8200,8100,8000]),('CEDAR',[5000]*5)]:
        expected.update((symbol,row['price_cents'],row['recorded_at']) for row in samples(prices))
    assert len(records) == 15
    assert {(r['symbol'],r['price_cents'],r['recorded_at']) for r in records} == expected


def test_backfill_preserves_existing_records_and_newer_quotes(app, user_id):
    for symbol, prices in [('ACME',[12000,12300,12500]),('BRAVO',[8200,8100,8000]),('CEDAR',[5000]*3)]:
        for day, price in enumerate(prices,start=3):
            quote(app,symbol,price,f'2026-01-{day:02d}T12:00:00Z')
    quote(app,price=13000,at='2026-02-01T12:00:00Z')
    for command in ('init-trading','init-leaderboard'):
        assert app.test_cli_runner().invoke(args=[command]).exit_code == 0
    execute_sql(app, 'INSERT INTO leaderboard_members(user_id) VALUES (?)', (user_id,))
    before = all_tables(app)
    market = importlib.import_module('market')
    with app.app_context():
        latest = market.load_market('ACME')['quote']
    result = app.test_cli_runner().invoke(args=['load-sample-quotes'])
    assert result.exit_code == 0, result.output
    after = all_tables(app)
    assert len(after['stock_quotes']) == 16
    for name in before:
        if name == 'stock_quotes':
            assert set(before[name]) <= set(after[name])
        else:
            assert after[name] == before[name]
    with app.app_context():
        assert market.load_market('ACME')['quote'] == latest
    assert app.test_cli_runner().invoke(args=['load-sample-quotes']).exit_code == 0
    assert all_tables(app) == after


def test_conflicting_old_sample_rolls_back_whole_backfill(app, initialized_db):
    quote(app,'CEDAR',123,'2026-01-02T12:00:00Z')
    before = all_tables(app)
    assert app.test_cli_runner().invoke(args=['load-sample-quotes']).exit_code != 0
    assert all_tables(app) == before
