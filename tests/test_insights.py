"""Week 12: prose must describe the measured facts without inventing advice."""
import copy
import importlib

import pytest

from helpers import FormPage
from trends import analyze_samples


def samples(prices):
    return [{'price_cents': price, 'recorded_at': f'2026-01-{day:02}T12:00:00Z'}
            for day, price in enumerate(prices, 1)]


def explain(prices):
    return importlib.import_module('insights').explain_analysis(analyze_samples(samples(prices)))


@pytest.mark.parametrize('prices,label,relation', [
    ([100, 200, 300, 400, 500], 'Rising', 'above'),
    ([100, 100, 200, 200, 300], 'Rising', 'above'),
    ([500, 400, 300, 200, 100], 'Falling', 'below'),
    ([500, 500, 300, 300, 100], 'Falling', 'below'),
    ([100] * 5, 'Flat', 'equal to'),
    ([100, 150, 110, 130, 120], 'Mixed', 'below'),
    ([100, 150, 80, 120, 100], 'Mixed', 'below'),
    ([100, 150, 80, 120, 90], 'Mixed', 'below'),
    ([1, 2, 3, 4, 5], 'Rising', 'above'),
    ([2**63-5, 2**63-4, 2**63-3, 2**63-2, 2**63-1], 'Rising', 'above'),
])
def test_complete_explanation_is_grounded_short_and_deterministic(prices, label, relation):
    result = explain(prices)
    assert result == explain(prices)
    assert label in result['summary']
    assert relation in result['explanation']
    assert result['range_cents'] == max(prices) - min(prices)
    text = ' '.join(value for value in result.values() if isinstance(value, str))
    assert len(text.split()) <= 200
    assert 'Educational use only; not financial advice.' == result['notice']
    assert result['reflection'].endswith('?')
    assert all(word not in text.lower() for word in ('you should buy', 'you should sell', 'guaranteed', 'predicts', 'safe investment'))


def test_mixed_positive_change_describes_the_path_and_endpoints():
    result = explain([100, 150, 110, 130, 120])
    assert '+20.00%' in result['summary']
    assert 'both increases and decreases' in result['explanation']
    assert 'first and last' in result['concept']


def test_pause_is_not_described_as_strict_growth():
    assert 'Unchanged steps are allowed' in explain([100, 100, 100, 100, 200])['explanation']


def test_rounding_tie_keeps_exact_comparison_visible():
    result = explain([100, 100, 100, 99, 100])
    assert 'above' in result['explanation']
    assert 'rounded' in result['explanation'] and 'look equal' in result['explanation']


@pytest.mark.parametrize('count', range(5))
def test_incomplete_window_does_not_invent_statistics(count):
    result = explain([100] * count)
    assert f'{count} of 5' in result['summary']
    assert result['range_cents'] is None
    assert '%' not in str(result) and '$' not in str(result)
    assert 'incomplete' in result['explanation'].lower()


def test_analysis_is_not_modified_and_corrupt_facts_are_rejected():
    function = importlib.import_module('insights').explain_analysis
    facts = analyze_samples(samples([100, 200, 300, 400, 500]))
    before = copy.deepcopy(facts)
    function(facts)
    assert facts == before
    facts['label'] = 'Falling'
    with pytest.raises(ValueError):
        function(facts)


def test_page_reuses_one_loaded_snapshot_and_escapes_company(client, monkeypatch):
    import app as module
    calls = []
    def load(symbol):
        calls.append(symbol)
        return {'symbol': symbol, 'company_name': '<script>bad()</script>', 'sector': 'Practice',
                'analysis': analyze_samples(samples([100, 150, 110, 130, 120]))}
    monkeypatch.setattr(module, 'load_trend', load)
    response = client.get('/learn/ACME')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert calls == ['ACME']
    assert 'What does this mean?' in FormPage(html).text
    assert 'Reflection question' in html
    assert '<script>bad()' not in html and '&lt;script&gt;' in html
    assert '$0.50' in html  # Selected range: 150 - 100 = 50 cents.
