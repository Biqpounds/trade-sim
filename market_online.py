"""Read-only views of saved market facts, freshness and position evidence."""
import calendar
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from market_storage import SOURCE, SYMBOLS, market_now, parse_utc, utc_text


def observation_date(quote):
    if quote['kind']=='daily':
        return quote['observed_at']
    return parse_utc(quote['observed_at']).astimezone(ZoneInfo('America/New_York')).date().isoformat()


def observation_age(quote, now):
    """Explain age without inventing a time for a date-only observation."""
    if quote['kind'] == 'daily':
        days = (now.astimezone(ZoneInfo('America/New_York')).date()
                - date.fromisoformat(quote['observed_at'])).days
        return f'{days} calendar day(s); date-only observation'
    minutes = max(0, int((now - parse_utc(quote['observed_at'])).total_seconds() // 60))
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    return ', '.join(f'{value} {unit}' + ('' if value == 1 else 's')
                     for value, unit in ((days, 'day'), (hours, 'hour'), (minutes, 'minute')))


def quote_status(connection, symbol):
    state=connection.execute('SELECT * FROM market_state WHERE symbol=?',(symbol,)).fetchone()
    result={'symbol':symbol,'quote':None,'eligible':False,'status':'Unavailable','message':'No verified price yet.',
            'checked_at':None,'attempted_at':None,'error':None,'retry_after':None,'pending':False,'history_checked_at':None}
    if state is None:
        return result
    now=market_now(); stamp=utc_text(now)
    result.update({key:state[key] for key in ('checked_at','attempted_at','error','retry_after','history_checked_at')})
    result['pending']=bool(state['lease_until'] and state['lease_until']>stamp)
    row=connection.execute('SELECT q.id,q.price_cents,q.recorded_at,d.source,d.currency,d.kind,d.observed_at,d.exchange_timezone '
                           'FROM stock_quotes q JOIN market_quote_details d ON d.quote_id=q.id WHERE q.id=?',(state['quote_id'],)).fetchone()
    if row is None:
        return result
    quote=dict(row); day=observation_date(quote)
    today=now.astimezone(ZoneInfo('America/New_York')).date()
    observation_recent=((now-parse_utc(quote['observed_at']))<=timedelta(days=7) if quote['kind']=='minute'
                        else (today-date.fromisoformat(day)).days<=7)
    checked_recent=bool(state['checked_at'] and timedelta(0)<=now-parse_utc(state['checked_at'])<=timedelta(minutes=5))
    action_after_quote=connection.execute('SELECT 1 FROM market_actions WHERE symbol=? AND action_date>? AND action_date<=? LIMIT 1',
                                          (symbol,day,today.isoformat())).fetchone()
    eligible=bool(checked_recent and observation_recent and not action_after_quote)
    message=('Latest available price; provider data may be delayed.' if eligible
             else 'This is a last-known price. Refresh successfully before trading.')
    if action_after_quote:
        message='A reported stock split is newer than this quote. Await a verified post-split price.'
    previous=connection.execute('SELECT close_cents FROM market_daily_bars WHERE symbol=? AND complete=1 AND trading_date<? '
                                'ORDER BY trading_date DESC LIMIT 1',(symbol,day)).fetchone()
    quote.update(eligible=eligible,checked_at=state['checked_at'],status='Recently checked' if eligible else 'Last-known price',
                 age_label=observation_age(quote,now),
                 message=message,previous_close_cents=previous[0] if previous else None,
                 observation_label='Minute bar close (UTC)' if quote['kind']=='minute' else 'Last available daily close (trading date)',
                 trading_date=day)
    result.update(quote=quote,eligible=eligible,status=quote['status'],message=message)
    return result


def holding_context(connection,user_id,symbol):
    """Find a continuous holding period and verify the price/cost basis is comparable."""
    row=connection.execute('SELECT shares FROM holdings WHERE user_id=? AND symbol=?',(user_id,symbol)).fetchone()
    result={'first_purchase_at':None,'last_purchase_at':None,'basis_date':None,'reason':None,'legacy':symbol not in SYMBOLS}
    if result['legacy']:
        result['reason']='Legacy fictional holding uses a frozen sample valuation.'
        return result
    if not row:
        return result
    trades=connection.execute('SELECT t.trade_type,t.shares,t.created_at,d.kind,d.observed_at FROM transactions t '
                              'LEFT JOIN market_trade_details m ON m.transaction_id=t.id '
                              'LEFT JOIN market_quote_details d ON d.quote_id=m.quote_id '
                              'WHERE t.user_id=? AND t.symbol=? ORDER BY t.created_at,t.id',(user_id,symbol)).fetchall()
    quantity=0; reliable=True
    for trade in trades:
        if trade['trade_type']=='BUY':
            if quantity==0:
                result.update(first_purchase_at=trade['created_at'],last_purchase_at=None,basis_date=None)
                reliable=True
            result['last_purchase_at']=trade['created_at']
            if trade['observed_at'] is None:
                reliable=False
            else:
                day=observation_date(trade)
                result['basis_date']=min(result['basis_date'] or day,day)
            quantity+=trade['shares']
        else:
            quantity-=trade['shares']
            if quantity<0: reliable=False
    if quantity!=row['shares'] or not result['first_purchase_at'] or not reliable:
        result['reason']='Purchase history or quote provenance is incomplete; the current result is unavailable.'
        return result
    state=connection.execute('SELECT coverage_start,coverage_end FROM market_state WHERE symbol=?',(symbol,)).fetchone()
    today=market_now().astimezone(ZoneInfo('America/New_York')).date().isoformat()
    quote = quote_status(connection, symbol)['quote']
    # A cached valuation describes its observation date, not today's market.
    # Newer quotes still require action evidence through that newer date.
    required_end = observation_date(quote) if quote else today
    if (not state or not state['coverage_start'] or state['coverage_start']>result['basis_date']
            or not state['coverage_end'] or state['coverage_end']<required_end):
        result['reason']='Corporate-action evidence needs refreshing for this holding period.'
        return result
    split=connection.execute('SELECT action_date FROM market_actions WHERE symbol=? AND action_date>? AND action_date<=? '
                             'ORDER BY action_date LIMIT 1',(symbol,result['basis_date'],today)).fetchone()
    if split:
        result['reason']='A corporate action (stock split on '+split[0]+') needs a supported holding adjustment. Trading and current valuation are paused.'
    return result


def trade_eligibility(connection,user_id,symbol):
    if symbol not in SYMBOLS:
        return 'Legacy fictional stocks are read-only in online mode. Use the separate sample demo to trade them.'
    status=quote_status(connection,symbol)
    if not status['eligible']:
        return status['message']
    return holding_context(connection,user_id,symbol)['reason']


def months_before(day, months):
    index=day.year*12+day.month-1-months
    year,month=divmod(index,12);month+=1
    return date(year,month,min(day.day,calendar.monthrange(year,month)[1]))


def chart_data(connection,symbol,period='1mo'):
    if symbol not in SYMBOLS or period not in ('1mo','3mo','1y'):
        raise ValueError('Choose a supported company and chart range.')
    now=market_now(); today=now.astimezone(ZoneInfo('America/New_York')).date()
    start=months_before(today,{'1mo':1,'3mo':3,'1y':12}[period]).isoformat()
    rows=connection.execute('SELECT trading_date AS date,close_cents,complete FROM market_daily_bars '
                            'WHERE symbol=? AND trading_date>=? AND trading_date<=? ORDER BY trading_date',
                            (symbol,start,today.isoformat())).fetchall()
    state=quote_status(connection,symbol)
    checked=state['history_checked_at']
    return {'symbol':symbol,'currency':'USD','period':period,'source':SOURCE,
            'points':[{'date':r['date'],'close_cents':r['close_cents'],'complete':bool(r['complete'])} for r in rows],
            'checked_at':checked,'stale':not checked or now-parse_utc(checked)>timedelta(minutes=15),
            'adjustment':'Daily Close as returned by Yahoo: split-adjusted, not dividend-adjusted. Execution records stay unchanged.'}


def daily_analysis_samples(connection,symbol):
    rows=connection.execute('SELECT trading_date,close_cents FROM market_daily_bars WHERE symbol=? AND complete=1 '
                            'ORDER BY trading_date DESC LIMIT 5',(symbol,)).fetchall()
    ordered=list(reversed(rows))
    if ordered:
        split=connection.execute('SELECT 1 FROM market_actions WHERE symbol=? AND action_date>? AND action_date<=? LIMIT 1',
                                 (symbol,ordered[0]['trading_date'],ordered[-1]['trading_date'])).fetchone()
        if split:
            return [],'A reported split crosses this window. The classroom pattern is withheld to avoid a misleading comparison.'
    # Midnight is a canonical internal key, never displayed as an exchange event time.
    return [{'price_cents':r['close_cents'],'recorded_at':r['trading_date']+'T00:00:00Z'} for r in ordered],None
