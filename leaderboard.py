"""Optional classroom rankings; accounts stay private until they join."""
import click
from flask import abort
from flask.cli import with_appcontext

from auth import STORAGE_ERRORS, get_account_db
from database import check_schema, expected_definitions, get_db, schema_statements
from valuation import dashboard_in_snapshot

BOARD_SCHEMA = '''CREATE TABLE IF NOT EXISTS leaderboard_members (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE RESTRICT
)'''


def board_storage_exists(connection):
    exists = connection.execute("SELECT 1 FROM sqlite_master WHERE name='leaderboard_members'").fetchone()
    if exists:
        check_schema(connection, expected_definitions([BOARD_SCHEMA]), require_all=True)
    return bool(exists)


@click.command('init-leaderboard')
@with_appcontext
def init_leaderboard_command():
    try:
        connection = get_db()
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            check_schema(connection, expected_definitions(schema_statements()), require_all=True)
            check_schema(connection, expected_definitions([BOARD_SCHEMA]), require_all=False)
            connection.execute(BOARD_SCHEMA)
    except STORAGE_ERRORS:
        raise click.ClickException('Leaderboard setup failed; existing records were preserved.') from None
    click.echo('Leaderboard storage ready. No account was enrolled.')


def change_membership(user_id, action):
    if action not in ('join','leave'):
        abort(400)
    try:
        connection = get_account_db(read_only=False)
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            if not board_storage_exists(connection):
                abort(503)
            if action == 'join':
                connection.execute('INSERT INTO leaderboard_members(user_id) VALUES (?) ON CONFLICT(user_id) DO NOTHING', (user_id,))
            else:
                connection.execute('DELETE FROM leaderboard_members WHERE user_id=?', (user_id,))
    except STORAGE_ERRORS:
        abort(503)


def load_leaderboard(viewer_id=None):
    state = {'ready':False, 'joined':False, 'entries':[], 'waiting':0, 'eligible_count':0, 'own_waiting':False}
    from market_storage import online_enabled, market_now, utc_text
    if online_enabled():
        state['as_of'] = utc_text(market_now())
    try:
        connection = get_account_db(read_only=True)
        with connection:
            connection.execute('BEGIN')
            if not board_storage_exists(connection):
                return state
            state['ready'] = True
            members = connection.execute(
                'SELECT u.id,u.username FROM users u JOIN leaderboard_members m ON m.user_id=u.id ORDER BY u.username').fetchall()
            eligible = []
            for member in members:
                if member['id'] == viewer_id:
                    state['joined'] = True
                dashboard = dashboard_in_snapshot(connection, member['id'])['dashboard']
                if dashboard['total_value'] is None or not dashboard.get('eligible',True):
                    state['waiting'] += 1
                    state['own_waiting'] = state['own_waiting'] or member['id'] == viewer_id
                    continue
                # Only these public fields leave the loader. No cash or positions.
                eligible.append({'username':member['username'], 'total_value':dashboard['total_value'],
                                 'return_percent':dashboard['return_percent']})
            eligible.sort(key=lambda row: (-row['total_value'], row['username'].casefold(), row['username']))
            previous, rank = None, 0
            for index, row in enumerate(eligible, start=1):
                if row['total_value'] != previous:
                    rank = index
                row['rank'] = rank
                previous = row['total_value']
            state['eligible_count'] = len(eligible)
            state['entries'] = eligible[:50]
            return state
    except (*STORAGE_ERRORS, ValueError):
        abort(503)
