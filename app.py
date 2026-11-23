"""TradeSim's pages, account support, and database command registration."""

import os
from pathlib import Path

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for

from auth import bp as auth_blueprint, login_required
from database import init_app
from market import load_market, load_sample_quotes_command
from history import load_history, load_receipt, signed_money
from portfolio import format_usd_cents, load_portfolio
from security import configure_security, validate_csrf
from trading import TradeError, execute_trade, init_trading_command, load_trade_form
from valuation import format_value, load_dashboard
from leaderboard import change_membership, init_leaderboard_command, load_leaderboard
from trends import load_trend
from insights import explain_analysis
from market_storage import SYMBOLS, init_online_market_command, online_enabled, market_now, utc_text


# Flask uses this object to connect URLs (such as "/") to Python functions.
app = Flask(__name__)

# Configure storage now, but create it only when `flask init-db` is requested.
app.config["DATABASE"] = str(Path(__file__).resolve().parent / "instance" / "tradesim.db")
app.config['MARKET_MODE'] = os.environ.get('TRADESIM_MARKET_MODE', 'online')
if app.config['MARKET_MODE'] not in ('online', 'sample'):
    raise ValueError('TRADESIM_MARKET_MODE must be online or sample.')
init_app(app)
configure_security(app)
app.register_blueprint(auth_blueprint)
app.cli.add_command(load_sample_quotes_command)
app.cli.add_command(init_trading_command)
app.cli.add_command(init_leaderboard_command)
app.cli.add_command(init_online_market_command)
app.jinja_env.filters['money'] = format_usd_cents
app.jinja_env.filters['signed_money'] = signed_money
app.jinja_env.filters['value_money'] = format_value


def online_connection():
    """Show a safe setup error if this database has not received the upgrade."""
    from auth import STORAGE_ERRORS, get_account_db
    from database import check_schema, expected_definitions
    from market_storage import SCHEMAS
    try:
        connection = get_account_db(read_only=True)
        check_schema(connection, expected_definitions(SCHEMAS), require_all=True)
        return connection
    except STORAGE_ERRORS:
        abort(503)


@app.route("/")
def home():
    """Show the landing page for TradeSim."""
    return render_template("index.html", project_name="TradeSim")


@app.route("/stocks")
def stocks():
    """Read saved prices; an explicit browser refresh fetches due market data."""
    return render_template('stocks.html', stocks=load_market(), refresh_market=online_enabled())


@app.route('/stocks/legacy')
def legacy_stocks():
    if not online_enabled():
        abort(404)
    from auth import get_account_db
    connection=online_connection()
    symbols=[r['symbol'] for r in connection.execute('SELECT symbol FROM stocks WHERE symbol NOT IN (SELECT symbol FROM market_instruments) ORDER BY symbol')]
    return render_template('stocks.html',stocks=[load_market(symbol) for symbol in symbols],legacy_catalog=True)


@app.route('/stocks/<symbol>')
def stock_detail(symbol):
    stock=load_market(symbol); chart=None
    if stock['is_online']:
        from auth import get_account_db
        from market_online import chart_data
        try:
            chart=chart_data(get_account_db(read_only=True),symbol,request.args.get('period','1mo'))
        except ValueError:
            abort(400)
    return render_template('stock_detail.html',stock=stock,chart=chart,
                           refresh_market=stock['is_online'],refresh_symbol=symbol if stock['is_online'] else None)


@app.route('/market/<symbol>/history')
def market_history(symbol):
    if not online_enabled() or symbol not in SYMBOLS:
        abort(404)
    from auth import get_account_db
    from market_online import chart_data
    try:
        result=chart_data(online_connection(),symbol,request.args.get('period','1mo'))
    except ValueError:
        abort(400)
    response=jsonify(result);response.headers['Cache-Control']='no-store'
    return response


@app.route('/market/status')
def market_status():
    if not online_enabled(): abort(404)
    symbol=request.args.get('symbol')
    if symbol and symbol not in SYMBOLS: abort(400)
    from auth import get_account_db
    from market_online import quote_status
    connection=online_connection()
    with connection:
        connection.execute('BEGIN')
        result=[quote_status(connection,s) for s in ([symbol] if symbol else sorted(SYMBOLS))]
    response=jsonify({'companies':result,'as_of':utc_text(market_now())})
    response.headers['Cache-Control']='no-store'
    return response


@app.route('/market/refresh',methods=['POST'])
def market_refresh():
    if not online_enabled(): abort(404)
    validate_csrf()
    symbol=request.form.get('symbol')
    if symbol and symbol not in SYMBOLS: abort(400)
    online_connection()
    import market_refresh as refresh_service
    result=refresh_service.request_refresh(app,[symbol] if symbol else None)
    if request.accept_mimetypes.best=='application/json':
        response=jsonify(result);response.status_code=202 if result['status']=='pending' else 200
        response.headers['Cache-Control']='no-store'
        return response
    flash(result['message'])
    return redirect(url_for('stock_detail',symbol=symbol) if symbol else url_for('stocks'),code=303)


@app.route('/buy/<symbol>', methods=['GET', 'POST'])
@login_required
def buy(symbol):
    return trade_page(symbol, 'BUY')


@app.route('/sell/<symbol>', methods=['GET', 'POST'])
@login_required
def sell(symbol):
    return trade_page(symbol, 'SELL')


def trade_page(symbol, side):
    """Share form checks while keeping each trade action explicit."""
    error, status = None, 200
    if request.method == 'POST':
        validate_csrf()
        try:
            receipt_id = execute_trade(g.user['id'], symbol, side, request.form.get('shares', ''), request.form.get('intent', ''))
        except TradeError as problem:
            error, status = str(problem), problem.status
        else:
            flash('Practice trade recorded. Your virtual cash and holdings are updated.')
            if online_enabled():
                return redirect(url_for('trade_receipt', transaction_id=receipt_id), code=303)
            return redirect(url_for('portfolio'), code=303)
    return render_template('trade.html', side=side, error=error,
                           trade=load_trade_form(g.user['id'], symbol, side)), status


@app.route("/portfolio")
@login_required
def portfolio():
    """Display the signed-in account's saved facts without changing them."""
    saved = load_dashboard(g.user["id"])
    if saved is None:
        # An account can disappear after the login guard's identity lookup.
        session.clear()
        g.user = None
        return redirect(url_for("auth.login"))
    try:
        cash_display = format_usd_cents(saved["cash_balance_cents"])
    except ValueError:
        abort(503)
    return render_template(
        "portfolio.html",
        cash_display=cash_display,
        holdings=saved["holdings"],
        dashboard=saved['dashboard'],
        account_name=g.user["username"],
        refresh_market=online_enabled(),
    )


@app.route("/history")
@login_required
def history():
    return render_template('history.html', account_name=g.user['username'], history=load_history(
        g.user['id'], request.args.get('side',''), request.args.get('symbol',''), request.args.get('page','1')))


@app.route('/trades/<int:transaction_id>')
@login_required
def trade_receipt(transaction_id):
    return render_template('receipt.html', trade=load_receipt(g.user['id'], transaction_id))


@app.route("/leaderboard")
def leaderboard():
    return render_template('leaderboard.html', board=load_leaderboard(g.user['id'] if g.user else None))


@app.route('/leaderboard/participation', methods=['POST'])
@login_required
def leaderboard_participation():
    validate_csrf()
    change_membership(g.user['id'], request.form.get('action',''))
    flash('Your leaderboard participation choice has been saved.')
    return redirect(url_for('leaderboard'), code=303)


@app.route("/learn")
def learn():
    """Introduce the rules without needing database storage."""
    return render_template('learn.html')


@app.route('/learn/<symbol>')
def trend_detail(symbol):
    """Explain public price observations without accessing a portfolio."""
    stock = load_trend(symbol)
    return render_template('trend.html', stock=stock, insight=explain_analysis(stock['analysis']))


if __name__ == "__main__":
    # Classroom startup stays on this computer without an interactive debugger.
    app.run(host='127.0.0.1', port=5051, debug=False)
