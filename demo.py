"""Launch a fresh classroom demonstration, separate from the main database."""
import argparse
import secrets
import sys
import tempfile
from pathlib import Path

from werkzeug.serving import make_server

from app import app
from auth import create_account, get_account_db
from leaderboard import change_membership
from trading import execute_trade, load_trade_form

# Intentionally public, synthetic classroom credentials. Never reuse elsewhere.
DEMO_PASSWORD = 'classroom demo practice only'


def prepare_demo():
    """Configure this dedicated process to use a newly allocated database only."""
    directory = Path(tempfile.mkdtemp(prefix='tradesim-demo-'))
    app.config.update(DATABASE=str(directory / 'demo.db'), DEMO_MODE=True,
                      MARKET_MODE='sample',
                      SESSION_COOKIE_NAME='tradesim_demo', SECRET_KEY=secrets.token_hex(32), DEBUG=False)
    for command in ('init-db', 'load-sample-quotes', 'init-trading', 'init-leaderboard'):
        result = app.test_cli_runner().invoke(args=[command])
        if result.exit_code != 0:
            raise RuntimeError('The fresh demonstration could not be prepared.')
    with app.app_context():
        learner = create_account('DemoLearner', DEMO_PASSWORD)
        comparison = create_account('DemoPeer', DEMO_PASSWORD)
        form = load_trade_form(learner, 'ACME', 'BUY')
        execute_trade(learner, 'ACME', 'BUY', '3', form['intent'])
        connection = get_account_db(read_only=False)
        with connection:
            connection.execute('INSERT INTO stock_quotes (symbol,price_cents,recorded_at) VALUES (?,?,?)',
                               ('ACME', 15000, '2026-01-06T12:00:00Z'))
        form = load_trade_form(learner, 'ACME', 'SELL')
        execute_trade(learner, 'ACME', 'SELL', '1', form['intent'])
        change_membership(comparison, 'join')
    return app


def demo_port(value):
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError('Choose a numeric demo port, such as 5053.') from None
    if not 1024 <= port <= 65535 or port == 5051:
        raise argparse.ArgumentTypeError('Use port 1024–65535, excluding main-app port 5051.')
    return port


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=demo_port, default=5053)
    args = parser.parse_args(argv)
    try:
        demo_app = prepare_demo()
        server = make_server('127.0.0.1', args.port, demo_app, threaded=True)
    except (OSError, RuntimeError, SystemExit):
        print('Demo could not start. Check local storage and choose another free demo port; no existing process was stopped.', file=sys.stderr)
        return 1
    print(f'Demo mode: http://127.0.0.1:{args.port}/', flush=True)
    print('Use DemoLearner or DemoPeer with the demo-only password in docs/final/demo-checklist.md.', flush=True)
    print('Stop with Ctrl+C. Relaunch for a fresh demonstration. Main account storage is unchanged.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
