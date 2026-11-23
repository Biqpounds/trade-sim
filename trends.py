"""Explain five saved fictional prices using visible, human-written rules."""
import re
from datetime import datetime

from flask import abort

from auth import STORAGE_ERRORS, get_account_db
from market import UTC_FORMAT
from portfolio import MAX_SQLITE_INTEGER
from valuation import format_percent
from market_storage import online_enabled, SYMBOLS

WINDOW_SIZE = 5
REASONS = {
    'Flat': 'All five selected prices are equal.',
    'Rising': 'None of these four steps decreased, and the latest sample is above the five-sample average.',
    'Falling': 'None of these four steps increased, and the latest sample is below the five-sample average.',
    'Mixed': 'There are both increases and decreases within these five samples.',
}


def analyze_samples(samples):
    """Validate a chronological window, then calculate without changing it."""
    if not isinstance(samples, list) or len(samples) > WINDOW_SIZE:
        raise ValueError('Provide a list of at most five samples.')

    saved = []
    previous_time = None
    for sample in samples:
        if not isinstance(sample, dict):
            raise ValueError('Each sample must contain a price and time.')
        price, timestamp = sample.get('price_cents'), sample.get('recorded_at')
        if type(price) is not int or not 0 < price <= MAX_SQLITE_INTEGER:
            raise ValueError('A sample price must be positive integer cents.')
        if not isinstance(timestamp, str):
            raise ValueError('A sample needs a canonical UTC time.')
        if datetime.strptime(timestamp, UTC_FORMAT).strftime(UTC_FORMAT) != timestamp:
            raise ValueError('A sample needs a canonical UTC time.')
        if previous_time is not None and timestamp <= previous_time:
            raise ValueError('Samples must have distinct times in chronological order.')
        previous_time = timestamp
        saved.append({'price_cents': price, 'recorded_at': timestamp})

    result = {'count': len(saved), 'required': WINDOW_SIZE, 'samples': saved,
              'label': None, 'average_cents': None, 'average_relation': None,
              'price_sum_cents': None, 'price_change_cents': None,
              'percent_change': None, 'reason': None}
    if len(saved) < WINDOW_SIZE:
        return result

    prices = [sample['price_cents'] for sample in saved]
    total = sum(prices)
    changes = [prices[index] - prices[index - 1] for index in range(1, WINDOW_SIZE)]
    # Multiplying both sides by five avoids comparing a rounded average.
    comparison = WINDOW_SIZE * prices[-1] - total
    relation = 'above' if comparison > 0 else 'below' if comparison < 0 else 'equal to'

    if all(change == 0 for change in changes):
        label = 'Flat'
    elif all(change >= 0 for change in changes) and comparison > 0:
        label = 'Rising'
    elif all(change <= 0 for change in changes) and comparison < 0:
        label = 'Falling'
    else:
        label = 'Mixed'

    whole_cents, remainder = divmod(total, WINDOW_SIZE)
    average_cents = whole_cents + (1 if 2 * remainder >= WINDOW_SIZE else 0)
    change = prices[-1] - prices[0]
    percent = format_percent(change, prices[0])
    if change > 0 and percent != '0.00%':
        percent = '+' + percent
    result.update(label=label, average_cents=average_cents, average_relation=relation,
                  price_sum_cents=total, price_change_cents=change,
                  percent_change=percent, reason=REASONS[label])
    return result


def load_trend(symbol):
    """Read a company's latest five quotes from one consistent snapshot."""
    if not isinstance(symbol, str) or not re.fullmatch(r'[A-Z]{1,10}', symbol):
        abort(404)
    try:
        connection = get_account_db(read_only=True)
        with connection:
            connection.execute('BEGIN')
            stock = connection.execute(
                'SELECT symbol, company_name, sector FROM stocks WHERE symbol=?', (symbol,)
            ).fetchone()
            if stock is None:
                abort(404)
            if online_enabled() and symbol in SYMBOLS:
                from market_online import daily_analysis_samples, quote_status
                samples, notice=daily_analysis_samples(connection,symbol)
                return {**dict(stock),'analysis':analyze_samples(samples),'is_online':True,
                        'analysis_notice':notice,'market_status':quote_status(connection,symbol)}
            rows = connection.execute(
                'SELECT price_cents, recorded_at FROM stock_quotes WHERE symbol=? '
                'ORDER BY recorded_at DESC, id DESC LIMIT ?', (symbol, WINDOW_SIZE)
            ).fetchall()
            samples = [dict(row) for row in reversed(rows)]
            return {**dict(stock), 'analysis': analyze_samples(samples)}
    except (*STORAGE_ERRORS, ValueError, TypeError):
        abort(503)
