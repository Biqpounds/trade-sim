"""Week 6 tests, defined before sample-price implementation."""
import importlib
import json
from pathlib import Path

import pytest
from helpers import FormPage, assert_notices, execute_sql, read_tables


def quote(app, symbol='ACME', price=12500, at='2026-01-05T12:00:00Z'):
    return execute_sql(app, 'INSERT INTO stock_quotes (symbol, price_cents, recorded_at) VALUES (?, ?, ?)',
                       (symbol, price, at))


def test_catalog_and_detail_use_latest_price_and_order_history(app, initialized_db, client):
    quote(app)
    quote(app, price=12000, at='2026-01-03T12:00:00Z')
    before = read_tables(app)
    response = client.get('/stocks')
    assert response.status_code == 200
    assert '$125.00' in response.text and '2026-01-05T12:00:00Z' in response.text
    assert 'Fictional sample data' in response.text and 'not live market prices' in response.text
    assert '/stocks/ACME' in response.text and 'No sample price loaded' in response.text
    detail = client.get('/stocks/ACME')
    assert detail.status_code == 200 and 'Sample price history' in detail.text
    assert detail.text.index('2026-01-03T12:00:00Z', detail.text.index('<tbody>')) < detail.text.index('2026-01-05T12:00:00Z', detail.text.index('<tbody>'))
    assert 'no-store' in detail.headers['Cache-Control']
    assert_notices(detail)
    assert read_tables(app) == before


@pytest.mark.parametrize('symbol', ['UNKNOWN', 'acme', 'A1', 'A%27', 'ABCDEFGHIJK'])
def test_unknown_or_invalid_detail_is_404(initialized_db, client, symbol):
    assert client.get('/stocks/' + symbol).status_code == 404


def test_missing_quotes_and_empty_catalog_are_truthful(app, initialized_db, client):
    assert 'No sample price loaded' in client.get('/stocks/ACME').text
    execute_sql(app, 'DELETE FROM stocks')
    assert 'No fictional stocks saved' in client.get('/stocks').text


def test_public_quotes_require_storage_without_creating_it(app, client):
    assert client.get('/stocks').status_code == 503
    assert not Path(app.config['DATABASE']).exists()


def test_import_is_explicit_idempotent_and_preserves_other_tables(app, user_id):
    before = read_tables(app)
    result = app.test_cli_runner().invoke(args=['load-sample-quotes'])
    assert result.exit_code == 0, result.output
    after = read_tables(app)
    assert len(after['stock_quotes']) == 15
    for table in before:
        if table != 'stock_quotes':
            assert after[table] == before[table]
    assert app.test_cli_runner().invoke(args=['load-sample-quotes']).exit_code == 0
    assert read_tables(app) == after


@pytest.mark.parametrize('change', [
    {'price_cents': True}, {'price_cents': 0}, {'price_cents': 1.5},
    {'price_cents': 2**63}, {'symbol': 'acme'},
    {'recorded_at': '2026-02-30T12:00:00Z'}, {'recorded_at': 'yesterday'},
])
def test_json_validation_rejects_invalid_sample_values(tmp_path, change):
    market = importlib.import_module('market')
    record = {'symbol':'ACME', 'price_cents':100, 'recorded_at':'2026-01-01T12:00:00Z'}
    record.update(change)
    source = tmp_path / 'bad.json'
    source.write_text(json.dumps([record]))
    with pytest.raises(ValueError):
        market.read_sample_quotes(source)


@pytest.mark.parametrize('problem', ['duplicate', 'unknown', 'conflict', 'malformed'])
def test_import_failure_is_atomic(app, initialized_db, tmp_path, monkeypatch, problem):
    market = importlib.import_module('market')
    first = {'symbol':'ACME', 'price_cents':100, 'recorded_at':'2026-01-01T12:00:00Z'}
    second = dict(first, symbol='BRAVO')
    if problem == 'duplicate':
        second = first.copy()
    if problem == 'unknown':
        second['symbol'] = 'UNKNOWN'
    if problem == 'conflict':
        quote(app, symbol='BRAVO', price=200, at=second['recorded_at'])
    source = tmp_path / 'samples.json'
    source.write_text('not json' if problem == 'malformed' else json.dumps([first, second]))
    monkeypatch.setattr(market, 'SAMPLE_PATH', source)
    before = read_tables(app)
    result = app.test_cli_runner().invoke(args=['load-sample-quotes'])
    assert result.exit_code != 0
    assert read_tables(app) == before


def test_catalog_escapes_saved_company_and_does_not_show_private_data(app, signed_client, user_id):
    execute_sql(app, 'UPDATE stocks SET company_name = ? WHERE symbol = ?', ('<script>sample</script>', 'ACME'))
    response = signed_client.get('/stocks')
    assert '&lt;script&gt;sample&lt;/script&gt;' in response.text
    assert '<script>' not in response.text and '$10,000.00' not in response.text


@pytest.mark.parametrize('path', ['/stocks/ACME', '/buy/ACME', '/sell/ACME'])
def test_stock_child_pages_keep_stocks_navigation_current(app, signed_client, path):
    result = app.test_cli_runner().invoke(args=['init-trading'])
    assert result.exit_code == 0
    quote(app)
    page = FormPage(signed_client.get(path).text)
    current = [link.get('href') for link in page.attributes('a') if link.get('aria-current') == 'page']
    assert current == ['/stocks']
