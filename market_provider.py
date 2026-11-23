"""The only Yahoo boundary: external data becomes validated, ordinary Python data."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from market_storage import SYMBOLS, parse_utc, utc_text
from portfolio import MAX_SQLITE_INTEGER


class ProviderError(Exception):
    def __init__(self, message='Market data is temporarily unavailable.', rate_limited=False):
        super().__init__(message)
        self.rate_limited = rate_limited


def price_cents(value):
    """Decimal(str(...)) avoids doing account arithmetic with binary floats."""
    if isinstance(value, bool) or type(value).__name__ == 'bool_':
        raise ValueError('A price cannot be a boolean.')
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount <= 0 or amount > Decimal(MAX_SQLITE_INTEGER) / 100:
            raise ValueError('Invalid price.')
        cents = int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError, OverflowError):
        raise ValueError('Invalid price.') from None
    if not 0 < cents <= MAX_SQLITE_INTEGER:
        raise ValueError('Price is outside supported whole cents.')
    return cents


def valid_date(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError('Use an ISO trading date.')
    return value


def normalise_bundle(symbol, payload, now):
    """Validate the whole affected symbol before persistence changes any records."""
    try:
        if symbol not in SYMBOLS or payload['symbol'] != symbol or payload['currency'] != 'USD':
            raise ValueError('Unexpected symbol or currency.')
        tz_name = payload['exchange_timezone']
        if tz_name != 'America/New_York':
            raise ValueError('Unexpected exchange timezone for the selected US listings.')
        today = now.astimezone(ZoneInfo(tz_name)).date().isoformat()
        quote = payload['quote']
        observed = quote['observed_at']
        if quote['kind'] == 'minute':
            if parse_utc(observed) > now:
                raise ValueError('Future observation.')
            key = observed
        elif quote['kind'] == 'daily':
            valid_date(observed)
            if observed > today:
                raise ValueError('Future daily observation.')
            # Storage key only. UI and provenance retain date-only precision.
            key = observed + 'T00:00:00Z'
        else:
            raise ValueError('Unsupported observation kind.')
        result = {'symbol': symbol, 'currency': 'USD', 'exchange_timezone': tz_name,
                  'quote': {'kind': quote['kind'], 'observed_at': observed,
                            'recorded_at': key, 'price_cents': price_cents(quote['price'])},
                  'bars': None, 'splits': None, 'coverage_start': None, 'coverage_end': None}
        if payload.get('bars') is not None:
            bars, seen = [], set()
            start, end = valid_date(payload['coverage_start']), valid_date(payload['coverage_end'])
            if start > end or end > today or not isinstance(payload['bars'], list) or not payload['bars']:
                raise ValueError('Incomplete history coverage.')
            for row in payload['bars']:
                day = valid_date(row['date'])
                if day in seen or not start <= day <= end or type(row['complete']) is not bool:
                    raise ValueError('Conflicting or malformed daily observations.')
                seen.add(day)
                bars.append({'date': day, 'close_cents': price_cents(row['close']), 'complete': row['complete']})
            splits, seen = [], set()
            if not isinstance(payload.get('splits'), list):
                raise ValueError('Missing corporate-action evidence.')
            for row in payload['splits']:
                day = valid_date(row['date']); ratio = Decimal(str(row['ratio']))
                if day in seen or not start <= day <= end or not ratio.is_finite() or ratio <= 0 or ratio == 1:
                    raise ValueError('Invalid corporate action.')
                seen.add(day); splits.append({'date': day, 'ratio': str(ratio)})
            result.update(bars=sorted(bars, key=lambda row: row['date']),
                          splits=sorted(splits,key=lambda row: row['date']),coverage_start=start,coverage_end=end)
            if quote['kind'] == 'daily' and not any(row['date']==observed and row['complete'] for row in bars):
                raise ValueError('Daily execution needs a completed observation.')
        return result
    except (KeyError, TypeError, InvalidOperation, OverflowError):
        raise ValueError('The provider response is incomplete or malformed.') from None


class YFinanceProvider:
    """Fetch only market data. No user identity or financial record enters this class."""
    def __init__(self, cache_dir):
        import yfinance as yf
        self.yf = yf
        yf.set_tz_cache_location(str(cache_dir))

    def fetch(self, symbol, *, include_history=True, history_start=None, now=None):
        if symbol not in SYMBOLS:
            raise ValueError('Unsupported company.')
        now = now or datetime.now(timezone.utc)
        try:
            ticker = self.yf.Ticker(symbol)
            try:
                minute = ticker.history(period='5d', interval='1m', auto_adjust=False,
                                        back_adjust=False, repair=False, actions=True,
                                        prepost=False, timeout=8, raise_errors=True)
            except Exception as error:
                # Only missing intraday data permits the daily-close fallback.
                # Network and rate-limit failures must not trigger extra requests.
                if type(error).__name__ != 'YFPricesMissingError':
                    raise
                minute = None
            metadata = ticker.get_history_metadata()
            currency = metadata.get('currency')
            tz_name = metadata.get('exchangeTimezoneName')
            if currency != 'USD' or tz_name != 'America/New_York':
                raise ValueError('Provider currency/timezone could not be verified.')
            quote = None
            if minute is not None and not minute.empty:
                if ('Close' not in minute.columns or minute.index.tz is None
                        or not minute.index.is_unique or not minute.index.is_monotonic_increasing):
                    raise ValueError('Incomplete intraday frame.')
                # Yahoo timestamps minute bars at the start. Use only completed bars.
                eligible = [(at, row) for at, row in minute.iterrows()
                            if at.to_pydatetime().astimezone(timezone.utc) + timedelta(minutes=1) <= now]
                if eligible:
                    at, row = eligible[-1]
                    quote = {'price': str(row['Close']), 'kind': 'minute',
                             'observed_at': utc_text(at.to_pydatetime() + timedelta(minutes=1))}
            payload = {'symbol': symbol,'currency':currency,'exchange_timezone':tz_name,'quote':quote,
                       'bars':None,'splits':None,'coverage_start':None,'coverage_end':None}
            if include_history or quote is None:
                today = now.astimezone(ZoneInfo(tz_name)).date()
                requested_start = history_start or (today-timedelta(days=366)).isoformat()
                daily = ticker.history(start=requested_start, end=(today+timedelta(days=1)).isoformat(),
                                       interval='1d',auto_adjust=False,back_adjust=False,repair=False,
                                       actions=True,prepost=False,timeout=8,raise_errors=True)
                md = ticker.get_history_metadata()
                if md.get('currency') != currency or md.get('exchangeTimezoneName') != tz_name:
                    raise ValueError('Inconsistent provider metadata.')
                if (daily.empty or 'Close' not in daily.columns or 'Stock Splits' not in daily.columns
                        or daily.index.tz is None or not daily.index.is_unique or not daily.index.is_monotonic_increasing):
                    raise ValueError('Daily prices or corporate-action evidence are missing.')
                close_epoch = md.get('currentTradingPeriod',{}).get('regular',{}).get('end')
                close_time = datetime.fromtimestamp(close_epoch,timezone.utc) if isinstance(close_epoch,(int,float)) else None
                bars, splits = [], []
                for at,row in daily.iterrows():
                    day = at.to_pydatetime().astimezone(ZoneInfo(tz_name)).date()
                    complete = day < today or bool(close_time and close_time.astimezone(ZoneInfo(tz_name)).date()==day and close_time <= now)
                    bars.append({'date':day.isoformat(),'close':str(row['Close']),'complete':complete})
                    ratio = Decimal(str(row['Stock Splits']))
                    if not ratio.is_finite():
                        raise ValueError('Corporate-action evidence is incomplete.')
                    if ratio != 0:
                        splits.append({'date':day.isoformat(),'ratio':str(ratio)})
                payload.update(bars=bars,splits=splits,coverage_start=requested_start,coverage_end=today.isoformat())
                if quote is None:
                    completed = [row for row in bars if row['complete']]
                    if not completed:
                        raise ValueError('No completed price is available.')
                    latest = completed[-1]
                    payload['quote'] = {'price':latest['close'],'kind':'daily','observed_at':latest['date']}
            normalise_bundle(symbol,payload,now)
            return payload
        except Exception as error:
            limited = 'ratelimit' in type(error).__name__.lower() or 'too many requests' in str(error).lower()
            raise ProviderError('Yahoo temporarily limited requests. Please wait before refreshing.' if limited
                                else 'Yahoo data could not be verified. Cached information was preserved.',limited) from None
