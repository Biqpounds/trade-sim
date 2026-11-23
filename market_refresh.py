"""Shared refresh work: claim briefly, fetch without a DB lock, then commit."""
import logging
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from threading import Thread
from zoneinfo import ZoneInfo

from market_provider import ProviderError, YFinanceProvider, normalise_bundle
from market_storage import SOURCE, SYMBOLS, market_now, parse_utc, utc_text


def persist_bundle(connection, symbol, payload, now, lease_token=None):
    data = normalise_bundle(symbol, payload, now)
    quote = data['quote']; stamp = utc_text(now)
    with connection:
        connection.execute('BEGIN IMMEDIATE')
        state = connection.execute('SELECT * FROM market_state WHERE symbol=?',(symbol,)).fetchone()
        if state is None or (lease_token and state['lease_token'] != lease_token):
            raise ValueError('Refresh is no longer current.')
        if state['quote_id']:
            previous = connection.execute('SELECT recorded_at FROM stock_quotes WHERE id=?',(state['quote_id'],)).fetchone()
            if previous and previous['recorded_at'] > quote['recorded_at']:
                raise ValueError('The provider returned an older observation.')
        saved = connection.execute('SELECT id,price_cents FROM stock_quotes WHERE symbol=? AND recorded_at=?',
                                   (symbol,quote['recorded_at'])).fetchone()
        if saved is not None:
            details = connection.execute('SELECT kind,observed_at FROM market_quote_details WHERE quote_id=?',(saved['id'],)).fetchone()
            if saved['price_cents'] != quote['price_cents'] or details is None or tuple(details)!=(quote['kind'],quote['observed_at']):
                raise ValueError('A provider observation conflicts with the immutable saved quote.')
            quote_id = saved['id']
        else:
            record = connection.execute('INSERT INTO stock_quotes(symbol,price_cents,recorded_at) VALUES (?,?,?)',
                                        (symbol,quote['price_cents'],quote['recorded_at']))
            quote_id = record.lastrowid
            connection.execute('INSERT INTO market_quote_details(quote_id,source,currency,kind,observed_at,retrieved_at,exchange_timezone) VALUES (?,?,?,?,?,?,?)',
                               (quote_id,SOURCE,'USD',quote['kind'],quote['observed_at'],stamp,data['exchange_timezone']))
        if data['bars'] is not None:
            connection.execute('DELETE FROM market_daily_bars WHERE symbol=? AND trading_date BETWEEN ? AND ?',
                               (symbol,data['coverage_start'],data['coverage_end']))
            connection.executemany('INSERT INTO market_daily_bars(symbol,trading_date,close_cents,complete) VALUES (?,?,?,?)',
                                   [(symbol,row['date'],row['close_cents'],int(row['complete'])) for row in data['bars']])
            # Preserve previously observed actions; do not silently erase a holding safeguard.
            connection.executemany('INSERT INTO market_actions(symbol,action_date,split_ratio) VALUES (?,?,?) '
                                   'ON CONFLICT(symbol,action_date) DO UPDATE SET split_ratio=excluded.split_ratio',
                                   [(symbol,row['date'],row['ratio']) for row in data['splits']])
            connection.execute('UPDATE market_state SET history_checked_at=?,coverage_start=?,coverage_end=? WHERE symbol=?',
                               (stamp,data['coverage_start'],data['coverage_end'],symbol))
        connection.execute('UPDATE market_state SET quote_id=?,checked_at=?,error=NULL,failure_count=0,retry_after=NULL,lease_until=NULL,lease_token=NULL WHERE symbol=?',
                           (quote_id,stamp,symbol))
    return quote_id


def refresh_symbol(app, symbol, provider=None):
    """One symbol's failure cannot corrupt other symbols or any account records."""
    if symbol not in SYMBOLS:
        raise ValueError('Unsupported company.')
    with app.app_context():
        from database import get_db
        connection = get_db(); now=market_now(); stamp=utc_text(now)
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            row=connection.execute('SELECT * FROM market_state WHERE symbol=?',(symbol,)).fetchone()
            if row is None:
                return {'symbol':symbol,'status':'failed','message':'Online market setup is required.'}
            if row['lease_until'] and row['lease_until'] > stamp:
                return {'symbol':symbol,'status':'pending'}
            if ((row['retry_after'] and row['retry_after'] > stamp)
                    or (row['attempted_at'] and now-parse_utc(row['attempted_at']) < timedelta(seconds=60))
                    or (row['checked_at'] and now-parse_utc(row['checked_at']) < timedelta(seconds=60))):
                return {'symbol':symbol,'status':'cached'}
            token=secrets.token_hex(16)
            connection.execute('UPDATE market_state SET attempted_at=?,lease_until=?,lease_token=? WHERE symbol=?',
                               (stamp,utc_text(now+timedelta(minutes=2)),token,symbol))
        try:
            today=now.astimezone(ZoneInfo('America/New_York')).date()
            # Pass only a public history range to Yahoo, never an account identifier.
            earliest=connection.execute("SELECT MIN(t.created_at) FROM transactions t JOIN holdings h ON h.user_id=t.user_id AND h.symbol=t.symbol WHERE t.symbol=? AND t.trade_type='BUY'",(symbol,)).fetchone()[0]
            start=(today-timedelta(days=366)).isoformat()
            if earliest and earliest[:10] < start:
                start=earliest[:4]+'-01-01'
            include_history=(not row['history_checked_at'] or now-parse_utc(row['history_checked_at'])>=timedelta(minutes=15)
                             or not row['coverage_start'] or row['coverage_start']>start
                             or not row['coverage_end'] or row['coverage_end']<today.isoformat())
            if provider is None:
                provider=app.config.get('MARKET_PROVIDER') or YFinanceProvider(Path(app.config['DATABASE']).parent/'provider-cache')
            payload=provider.fetch(symbol,include_history=include_history,history_start=start,now=now)
            # Sample time was validated against the call's start; actual successful check is now.
            persist_bundle(connection,symbol,payload,market_now(),token)
            return {'symbol':symbol,'status':'updated'}
        except Exception as error:
            limited=isinstance(error,ProviderError) and error.rate_limited
            message=('Yahoo temporarily limited requests. Waiting before retrying.' if limited
                     else 'Price refresh failed. Last-known data was preserved.')
            failed_at=market_now(); count=row['failure_count']+1
            delay=min(1800,(300 if limited else 60)*2**min(count-1,5))
            with connection:
                connection.execute('UPDATE market_state SET error=?,failure_count=?,retry_after=?,lease_until=NULL,lease_token=NULL '
                                   'WHERE symbol=? AND lease_token=?',
                                   (message,count,utc_text(failed_at+timedelta(seconds=delay)),symbol,token))
            logging.getLogger(__name__).warning('Market refresh failed for %s (%s)',symbol,type(error).__name__)
            return {'symbol':symbol,'status':'failed','message':message}


def request_refresh(app, symbols=None, background=True):
    """Return promptly; leases coalesce work across browser tabs and processes."""
    requested=list(symbols or sorted(SYMBOLS))
    if not requested or len(requested)>10 or any(symbol not in SYMBOLS for symbol in requested):
        raise ValueError('Unsupported companies.')
    # Avoid spawning ten new threads for a repeated page request while work is pending.
    with app.app_context():
        from database import get_db
        now=market_now(); stamp=utc_text(now)
        states={r['symbol']:dict(r) for r in get_db(read_only=True).execute('SELECT * FROM market_state')}
        due=[]
        for symbol in requested:
            row=states.get(symbol,{})
            if row.get('lease_until') and row['lease_until']>stamp: continue
            if row.get('retry_after') and row['retry_after']>stamp: continue
            if row.get('attempted_at') and now-parse_utc(row['attempted_at'])<timedelta(seconds=60): continue
            if row.get('checked_at') and now-parse_utc(row['checked_at'])<timedelta(seconds=60): continue
            due.append(symbol)
    if not due:
        if any(states.get(symbol,{}).get('lease_until') and states[symbol]['lease_until']>stamp for symbol in requested):
            return {'status':'pending','message':'A shared price check is already running. Waiting for its result.'}
        return {'status':'cached','message':'Using saved data. Refreshes share a 60-second limit.'}
    def work():
        with ThreadPoolExecutor(max_workers=3,thread_name_prefix='tradesim-market') as pool:
            return list(pool.map(lambda symbol: refresh_symbol(app,symbol),due))
    if not background:
        return {'status':'complete','results':work()}
    Thread(target=work,name='tradesim-refresh',daemon=True).start()
    return {'status':'pending','message':'Checking Yahoo Finance. This page will show the result shortly.'}
