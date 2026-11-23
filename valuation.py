"""Exact saved-price portfolio calculations, separate from database writes."""
from flask import abort

from auth import STARTING_CASH_CENTS, STORAGE_ERRORS, get_account_db
from history import sale_storage_exists
from market import latest_quote
from portfolio import MAX_SQLITE_INTEGER, format_usd_cents, load_portfolio
from market_storage import online_enabled, SYMBOLS


def format_value(cents):
    """Display a calculated total; unlike stored cash, totals may be larger."""
    if type(cents) is not int:
        raise ValueError('A calculated amount must contain whole cents.')
    dollars, remainder = divmod(abs(cents), 100)
    return f"{'-' if cents < 0 else ''}${dollars:,}.{remainder:02d}"


def format_percent(numerator, denominator):
    """Round to hundredths of a percent using integer half-up arithmetic."""
    if type(numerator) is not int or type(denominator) is not int or denominator <= 0:
        raise ValueError('A percentage needs integer values and a positive denominator.')
    hundredths = (abs(numerator) * 10000 * 2 + denominator) // (2 * denominator)
    return f"{'-' if numerator < 0 and hundredths else ''}{hundredths//100}.{hundredths%100:02d}%"


def calculate_values(cash, positions, realized):
    """Keep unknown prices unknown, and never round intermediate money."""
    format_usd_cents(cash)
    enriched = []
    for position in positions:
        row = dict(position)
        shares, cost, price = row['shares'], row['cost_basis_cents'], row['price_cents']
        if (type(shares) is not int or not 0 < shares <= MAX_SQLITE_INTEGER
                or type(cost) is not int or not 0 <= cost <= MAX_SQLITE_INTEGER
                or (price is not None and (type(price) is not int or not 0 < price <= MAX_SQLITE_INTEGER))):
            raise ValueError('Inconsistent saved position.')
        row['value_cents'] = shares * price if price is not None else None
        row['gain_cents'] = row['value_cents'] - cost if price is not None else None
        enriched.append(row)
    complete = all(row['value_cents'] is not None for row in enriched)
    cost_basis = sum(row['cost_basis_cents'] for row in enriched)
    holding_value = sum(row['value_cents'] for row in enriched) if complete else None
    total = cash + holding_value if complete else None
    gain = total - STARTING_CASH_CENTS if complete else None
    allocation = []
    if total is not None and total > 0:
        allocation = [{'label':'Virtual cash', 'percent':format_percent(cash,total)}]
        allocation.extend({'label':row['symbol'], 'percent':format_percent(row['value_cents'],total)} for row in enriched)
    return {'positions':enriched, 'cost_basis':cost_basis, 'holdings_value':holding_value,
            'total_value':total, 'unrealized':holding_value-cost_basis if complete else None,
            'realized':realized, 'gain_since_start':gain,
            'return_percent':format_percent(gain,STARTING_CASH_CENTS) if complete else None,
            'allocation':allocation}


def load_dashboard(user_id):
    """Read cash, positions, quotes, and realized results in one snapshot."""
    try:
        connection = get_account_db(read_only=True)
        with connection:
            connection.execute('BEGIN')
            return dashboard_in_snapshot(connection, user_id)
    except (*STORAGE_ERRORS, ValueError):
        abort(503)


def dashboard_in_snapshot(connection, user_id):
    """Also reusable by the leaderboard while it owns a read transaction."""
    saved = load_portfolio(user_id)
    if saved is None:
        return None
    costs = {row['symbol']:row['cost_basis_cents'] for row in connection.execute(
        'SELECT symbol,cost_basis_cents FROM holdings WHERE user_id=?', (user_id,))}
    positions = []
    for holding in saved['holdings']:
        quote = latest_quote(connection, holding['symbol'])
        positions.append({**holding, 'cost_basis_cents':costs[holding['symbol']],
                          'price_cents':quote['price_cents'] if quote else None,
                          'quote_time':quote['recorded_at'] if quote else None})
    has_costs = sale_storage_exists(connection)
    cost_column = 's.cost_basis_cents' if has_costs else 'NULL'
    join = 'LEFT JOIN sale_results s ON s.transaction_id=t.id' if has_costs else ''
    sales = connection.execute('SELECT t.total_cents, ' + cost_column + ' AS cost FROM transactions t '
                               + join + " WHERE t.user_id=? AND t.trade_type='SELL'", (user_id,)).fetchall()
    realized = sum(row['total_cents']-row['cost'] for row in sales) if all(row['cost'] is not None for row in sales) else None
    saved['dashboard'] = calculate_values(saved['cash_balance_cents'], positions, realized)
    if online_enabled():
        enrich_online_dashboard(connection,user_id,saved['dashboard'])
    return saved


def result_label(amount):
    return 'Unavailable' if amount is None else 'Gain' if amount>0 else 'Loss' if amount<0 else 'No change'


def enrich_online_dashboard(connection,user_id,dashboard):
    """Keep the existing arithmetic; add evidence and recompute only affected values."""
    from market_online import holding_context, quote_status
    complete=True; current=True; legacy=False
    for position in dashboard['positions']:
        symbol=position['symbol']; cost=position['cost_basis_cents']
        context=holding_context(connection,user_id,symbol)
        position.update(context)
        position['average_cost_cents']=(2*cost+position['shares'])//(2*position['shares'])
        if symbol not in SYMBOLS:
            legacy=True; current=False; position['market_status']=None
        else:
            status=quote_status(connection,symbol); position['market_status']=status
            current=current and status['eligible'] and not context['reason']
            if context['reason']:
                position['price_cents']=None;position['value_cents']=None;position['gain_cents']=None
        complete=complete and position['value_cents'] is not None
        position['gain_label']=result_label(position['gain_cents'])
        position['gain_percent']=(format_percent(position['gain_cents'],cost)
                                  if position['gain_cents'] is not None and cost>0 else None)
        sales=connection.execute("SELECT t.total_cents,s.cost_basis_cents FROM transactions t LEFT JOIN sale_results s ON s.transaction_id=t.id "
                                 "WHERE t.user_id=? AND t.symbol=? AND t.trade_type='SELL'",(user_id,symbol)).fetchall()
        position['lifetime_realized']=(sum(row['total_cents']-row['cost_basis_cents'] for row in sales)
                                      if all(row['cost_basis_cents'] is not None for row in sales) else None)
    if not complete:
        for key in ('holdings_value','total_value','unrealized','gain_since_start','return_percent'):
            dashboard[key]=None
        dashboard['allocation']=[]
    dashboard['combined_result']=(dashboard['realized']+dashboard['unrealized']
                                  if dashboard['realized'] is not None and dashboard['unrealized'] is not None else None)
    dashboard['has_legacy']=legacy
    dashboard['eligible']=bool(complete and current and not legacy)
    dashboard['valuation_label']=('Unavailable valuation' if not complete else 'Includes legacy sample values' if legacy
                                  else 'Latest available valuation' if current else 'Last-known valuation')
