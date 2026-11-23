"""Spec 0004 safety tests, using only temporary data and test credentials."""

import importlib
import json
import secrets
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import timedelta
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

import pytest
from flask import session
from itsdangerous import TimestampSigner
from werkzeug.exceptions import BadRequest

from helpers import (
    FormPage, TEST_KEY, TEST_PASSWORD, assert_notices, assert_redirect,
    clean_environment, copy_project, execute_sql, get_token,
    login, logout, post_encoded_form, read_tables, register,
)


def cookie_value(app, client):
    cookie = client.get_cookie(app.config["SESSION_COOKIE_NAME"])
    assert cookie is not None, "A session cookie must have been issued"
    return cookie.value


def signed_identity_cookie(app, user_id):
    serializer = app.session_interface.get_signing_serializer(app)
    return serializer.dumps({"user_id": user_id, "_permanent": True, "csrf_token": "a" * 64})


@pytest.mark.parametrize("name,expected", [
    ("SESSION_COOKIE_HTTPONLY", True), ("SESSION_COOKIE_SAMESITE", "Lax"),
    ("SESSION_COOKIE_SECURE", False), ("SESSION_REFRESH_EACH_REQUEST", True),
    ("PERMANENT_SESSION_LIFETIME", timedelta(minutes=30)), ("MAX_CONTENT_LENGTH", 16384),
])
def test_application_has_approved_security_configuration(app, name, expected):
    """A-AUTH-3 / A-SAFE-2: do not override these settings in the fixture."""
    assert app.config[name] == expected


@pytest.mark.parametrize("key", [TEST_KEY, "t" * 32])
def test_secret_key_loader_accepts_configured_key_without_printing_it(monkeypatch, capsys, caplog, key):
    security = importlib.import_module("security")
    monkeypatch.setenv("TRADESIM_SECRET_KEY", key)
    assert security.load_secret_key() == key
    captured = capsys.readouterr()
    assert key not in captured.out + captured.err + caplog.text


def test_fallback_key_is_random_and_does_not_create_files(monkeypatch, tmp_path):
    security = importlib.import_module("security")
    monkeypatch.delenv("TRADESIM_SECRET_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    first, second = security.load_secret_key(), security.load_secret_key()
    assert isinstance(first, (str, bytes)) and len(first) >= 32
    assert first != second
    assert list(tmp_path.iterdir()) == []


def test_csrf_generator_uses_32_random_bytes_and_reuses_only_current_session(app, monkeypatch):
    security = importlib.import_module("security")
    byte_counts = []
    real_token_hex = secrets.token_hex

    def observed_randomness(count):
        byte_counts.append(count)
        return real_token_hex(count)

    monkeypatch.setattr(secrets, "token_hex", observed_randomness)
    with app.test_request_context():
        first = security.csrf_token()
        assert len(first) == 64 and all(character in "0123456789abcdef" for character in first)
        assert security.csrf_token() == first
        session.clear()
        assert security.csrf_token() != first
    assert byte_counts == [32, 32]


def test_csrf_check_uses_constant_time_comparison(app, monkeypatch):
    security = importlib.import_module("security")
    comparisons = []
    real_compare = secrets.compare_digest

    def observed_compare(left, right):
        comparisons.append(True)
        return real_compare(left, right)

    monkeypatch.setattr(secrets, "compare_digest", observed_compare)
    with app.test_request_context("/login", method="POST", data={"csrf_token": "a" * 64}):
        session["csrf_token"] = "a" * 64
        security.validate_csrf()
    assert comparisons, "Token comparison must use compare_digest"


@pytest.mark.parametrize("submitted", [None, "", "wrong", "b" * 64, "学" * 64, "a" * 65, "a" * 63])
def test_invalid_csrf_helper_inputs_are_safe_400_errors(app, submitted):
    security = importlib.import_module("security")
    data = {} if submitted is None else {"csrf_token": submitted}
    with app.test_request_context("/login", method="POST", data=data):
        session["csrf_token"] = "a" * 64
        with pytest.raises(BadRequest):
            security.validate_csrf()


@pytest.mark.parametrize("path", ["/register", "/login", "/logout"])
@pytest.mark.parametrize("token_kind", ["missing", "wrong", "unicode", "other_browser"])
def test_every_account_post_rejects_bad_tokens_without_requested_changes(app, client, user_id, path, token_kind):
    if path == "/logout":
        with client.session_transaction() as stored:
            stored["user_id"] = user_id
        get_token(client, "/portfolio")
    else:
        get_token(client, path)
    tokens = {"wrong": "0" * 64, "unicode": "学" * 64}
    if token_kind == "other_browser":
        tokens[token_kind] = get_token(app.test_client())
    fields = {"username": "NewStudent" if path == "/register" else "StudentOne",
              "password": TEST_PASSWORD, "confirm_password": TEST_PASSWORD}
    if token_kind != "missing":
        fields["csrf_token"] = tokens[token_kind]
    before = read_tables(app)
    response = client.post(path, data=fields)
    assert response.status_code == 400
    assert "no-store" in response.headers.get("Cache-Control", "")
    assert read_tables(app) == before
    with client.session_transaction() as stored:
        assert stored.get("user_id") == (user_id if path == "/logout" else None)
    text = FormPage(response.get_data(as_text=True)).text.lower()
    assert "form" in text and ("again" in text or "reopen" in text)
    assert_notices(response)


@pytest.mark.parametrize("path,operation", [("/register", "create_account"), ("/login", "authenticate")])
def test_csrf_rejection_precedes_account_operation(app, initialized_db, client, monkeypatch, path, operation):
    auth = importlib.import_module("auth")
    get_token(client, path)

    def must_not_run(*args, **kwargs):
        pytest.fail("Invalid token must be rejected before this account operation")

    monkeypatch.setattr(auth, operation, must_not_run)
    response = client.post(path, data={"username": "StudentOne", "password": TEST_PASSWORD,
                                    "confirm_password": TEST_PASSWORD, "csrf_token": "0" * 64})
    assert response.status_code == 400


@pytest.mark.parametrize("path", ["/register", "/login"])
def test_signed_in_form_redirects_still_require_valid_csrf(app, signed_client, user_id, path):
    get_token(signed_client, "/portfolio")
    before = read_tables(app)
    response = signed_client.post(path, data={"username": "AnotherStudent", "password": TEST_PASSWORD,
                                            "confirm_password": TEST_PASSWORD, "csrf_token": "0" * 64})
    assert response.status_code == 400
    assert read_tables(app) == before
    with signed_client.session_transaction() as stored:
        assert stored["user_id"] == user_id


def test_tokens_rotate_after_registration_login_and_logout(app, initialized_db, client):
    anonymous_token = get_token(client, "/register")
    response = client.post("/register", data={"username": "StudentOne", "password": TEST_PASSWORD,
        "confirm_password": TEST_PASSWORD, "csrf_token": anonymous_token})
    assert_redirect(response, "/login")
    login_token = get_token(client)
    assert login_token != anonymous_token
    assert client.post("/login", data={"username": "StudentOne", "password": TEST_PASSWORD,
                                      "csrf_token": anonymous_token}).status_code == 400
    assert_redirect(client.post("/login", data={"username": "StudentOne", "password": TEST_PASSWORD,
                                               "csrf_token": login_token}), "/portfolio")
    private_token = get_token(client, "/portfolio")
    assert private_token not in (anonymous_token, login_token)
    assert client.post("/logout", data={"csrf_token": login_token}).status_code == 400
    assert_redirect(client.post("/logout", data={"csrf_token": private_token}), "/")
    new_token = get_token(client)
    assert new_token not in (anonymous_token, login_token, private_token)
    assert client.post("/login", data={"username": "StudentOne", "password": TEST_PASSWORD,
                                      "csrf_token": private_token}).status_code == 400


@pytest.mark.parametrize("identity", [None, "1", 1.0, True, False, 0, -1, 999999, 2 ** 100, [], {}])
def test_invalid_or_missing_user_identity_cannot_open_private_pages(app, client, user_id, identity):
    with client.session_transaction() as stored:
        stored["user_id"] = identity
    assert_redirect(client.get("/portfolio"), "/login", 302)
    with client.session_transaction() as stored:
        assert "user_id" not in stored


def test_deleted_user_is_not_authenticated_by_an_old_cookie(app, signed_client, user_id):
    execute_sql(app, "DELETE FROM users WHERE id = ?", (user_id,))
    assert_redirect(signed_client.get("/history"), "/login", 302)
    with signed_client.session_transaction() as stored:
        assert "user_id" not in stored


def test_tampered_signature_is_rejected(app, client, user_id):
    value, signature = signed_identity_cookie(app, user_id).rsplit(".", 1)
    changed = ("a" if signature[0] != "a" else "b") + signature[1:]
    client.set_cookie(app.config["SESSION_COOKIE_NAME"], value + "." + changed)
    assert_redirect(client.get("/portfolio"), "/login", 302)


def test_inactive_cookie_expires_after_thirty_minutes(app, client, user_id, monkeypatch):
    clock = [1800000000]
    monkeypatch.setattr(TimestampSigner, "get_timestamp", lambda self: clock[0])
    original_cookie = signed_identity_cookie(app, user_id)
    clock[0] += 1801
    client.set_cookie(app.config["SESSION_COOKIE_NAME"], original_cookie)
    assert_redirect(client.get("/portfolio"), "/login", 302)


def test_active_request_refreshes_cookie_without_a_real_wait(app, client, user_id, monkeypatch):
    clock = [1800000000]
    monkeypatch.setattr(TimestampSigner, "get_timestamp", lambda self: clock[0])
    original_cookie = signed_identity_cookie(app, user_id)
    client.set_cookie(app.config["SESSION_COOKIE_NAME"], original_cookie)
    clock[0] += 1799
    response = client.get("/portfolio")
    assert response.status_code == 200 and "StudentOne" in response.get_data(as_text=True)
    assert "Set-Cookie" in response.headers
    refreshed = cookie_value(app, client)
    assert refreshed != original_cookie
    clock[0] += 1799
    assert client.get("/portfolio").status_code == 200
    # The original, unrefreshed cookie is now too old even though this client was active.
    client.set_cookie(app.config["SESSION_COOKIE_NAME"], original_cookie)
    assert_redirect(client.get("/portfolio"), "/login", 302)


def test_signed_cookie_contains_no_account_secrets_or_balance(app, client, user_id):
    assert_redirect(login(client), "/portfolio")
    serializer = app.session_interface.get_signing_serializer(app)
    payload = serializer.loads(cookie_value(app, client))
    assert payload["user_id"] == user_id
    assert set(payload) <= {"user_id", "csrf_token", "_permanent", "_flashes"}
    assert TEST_PASSWORD not in repr(payload)
    assert read_tables(app)["users"][0]["password_hash"] not in repr(payload)
    assert "cash_balance_cents" not in payload


@pytest.mark.parametrize("secure", [False, True])
def test_issued_cookie_has_http_only_same_site_and_configurable_secure(app, client, user_id, monkeypatch, secure):
    monkeypatch.setitem(app.config, "SESSION_COOKIE_SECURE", secure)
    base_url = "https://localhost" if secure else "http://localhost"
    token = get_token(client, base_url=base_url)
    response = client.post("/login", base_url=base_url, data={
        "username": "StudentOne", "password": TEST_PASSWORD, "csrf_token": token,
    })
    assert_redirect(response, "/portfolio")
    cookie = SimpleCookie()
    for header in response.headers.getlist("Set-Cookie"):
        cookie.load(header)
    morsel = cookie[app.config["SESSION_COOKIE_NAME"]]
    assert morsel["httponly"]
    assert morsel["samesite"].lower() == "lax"
    assert bool(morsel["secure"]) is secure
    assert morsel["expires"], "An authenticated permanent session needs an expiry"


@pytest.mark.parametrize("path", ["/register", "/login", "/logout"])
@pytest.mark.parametrize("with_length", [True, False])
def test_oversized_account_posts_do_not_change_accounts_or_identity(app, signed_client, user_id, path, with_length):
    token = get_token(signed_client, "/portfolio")
    before = read_tables(app)
    encoded = urlencode({"csrf_token": token, "padding": "x" * 16385}).encode()
    response = post_encoded_form(signed_client, path, encoded, with_length)
    assert response.status_code == 413
    assert "no-store" in response.headers.get("Cache-Control", "")
    assert read_tables(app) == before
    with signed_client.session_transaction() as stored:
        assert stored["user_id"] == user_id
    assert_notices(response)


@pytest.mark.parametrize("with_length", [True, False])
@pytest.mark.parametrize("size", [16383, 16384])
def test_valid_login_at_or_below_body_limit_is_not_rejected(app, client, user_id, size, with_length):
    fields = {"username": "StudentOne", "password": TEST_PASSWORD,
              "csrf_token": get_token(client), "padding": ""}
    fields["padding"] = "x" * (size - len(urlencode(fields).encode()))
    encoded = urlencode(fields).encode()
    assert len(encoded) == size
    before = read_tables(app)
    assert_redirect(post_encoded_form(client, "/login", encoded, with_length), "/portfolio")
    assert read_tables(app) == before


@pytest.mark.parametrize("with_length", [True, False])
@pytest.mark.parametrize("path", ["/register", "/login"])
def test_oversized_anonymous_form_cannot_register_or_login(app, client, user_id, path, with_length):
    before = read_tables(app)
    fields = {"username": "NewStudent" if path == "/register" else "StudentOne",
              "password": TEST_PASSWORD, "confirm_password": TEST_PASSWORD,
              "csrf_token": get_token(client, path), "padding": "x" * 16385}
    response = post_encoded_form(client, path, urlencode(fields).encode(), with_length)
    assert response.status_code == 413
    with client.session_transaction() as stored:
        assert "user_id" not in stored
    assert read_tables(app) == before


@pytest.mark.parametrize("path,status", [
    ("/", 200), ("/stocks", 503), ("/learn", 200), ("/leaderboard", 503),
    ("/register", 200), ("/login", 200), ("/portfolio", 302), ("/history", 302),
    ("/logout", 405), ("/does-not-exist", 404),
])
def test_html_pages_redirects_and_errors_are_not_cached(client, path, status):
    response = client.get(path)
    assert response.status_code == status
    assert response.mimetype == "text/html"
    assert "no-store" in response.headers.get("Cache-Control", "")


def test_successful_post_redirect_and_private_page_are_not_cached(client, user_id):
    response = login(client)
    assert_redirect(response, "/portfolio")
    assert "no-store" in response.headers.get("Cache-Control", "")
    assert "no-store" in client.get("/portfolio").headers.get("Cache-Control", "")


@pytest.mark.parametrize("path", ["/register", "/login"])
@pytest.mark.parametrize("storage", ["missing", "empty", "corrupt", "incompatible"])
def test_storage_failures_are_safe_503_and_do_not_repair_data(app, client, path, storage):
    target = Path(app.config["DATABASE"])
    if storage != "missing":
        target.parent.mkdir()
        if storage == "corrupt":
            target.write_bytes(b"This is intentionally not a SQLite database.")
        elif storage == "empty":
            with closing(sqlite3.connect(target)):
                pass
        else:
            with closing(sqlite3.connect(target)) as connection:
                # Same column names, wrong constraints: SELECT alone cannot detect this.
                connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT, cash_balance_cents INTEGER, created_at TEXT)")
    before = target.read_bytes() if target.exists() else None
    token = get_token(client, path)
    response = client.post(path, data={"username": "StudentOne", "password": TEST_PASSWORD,
                                     "confirm_password": TEST_PASSWORD, "csrf_token": token})
    assert response.status_code == 503
    html = response.get_data(as_text=True)
    assert "python -m flask --app app init-db" in html
    assert str(target) not in html and "Traceback" not in html
    assert TEST_PASSWORD not in html and "SELECT " not in html
    assert_notices(response)
    assert "no-store" in response.headers.get("Cache-Control", "")
    if before is None:
        assert not target.exists() and not target.parent.exists()
    else:
        assert target.read_bytes() == before


@pytest.mark.parametrize("path", ["/register", "/login"])
def test_real_sqlite_lock_is_reported_without_changing_data(app, client, user_id, monkeypatch, path):
    token = get_token(client, path)
    before = read_tables(app)
    real_connect = sqlite3.connect

    def short_timeout(*args, **kwargs):
        kwargs.setdefault("timeout", 0.01)
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", short_timeout)
    with closing(real_connect(app.config["DATABASE"], timeout=0.01)) as locked:
        locked.execute("BEGIN EXCLUSIVE")
        try:
            response = client.post(path, data={"username": "NewStudent", "password": TEST_PASSWORD,
                "confirm_password": TEST_PASSWORD, "csrf_token": token})
        finally:
            locked.rollback()
    assert response.status_code == 503
    assert "database is locked" not in response.get_data(as_text=True).lower()
    assert read_tables(app) == before


def test_nonduplicate_insert_failure_rolls_back_partial_registration(app, client, user_id):
    """A-DATA-1: RAISE(FAIL) leaves partial SQL work for our transaction to undo."""
    execute_sql(app, """
        CREATE TRIGGER reject_new_account AFTER INSERT ON users
        BEGIN
            INSERT INTO stocks (symbol, company_name, sector) VALUES ('TEMP', 'Temporary', 'Test');
            SELECT RAISE(FAIL, 'forced-test-only-registration-failure');
        END
    """)
    before = read_tables(app)
    response = register(client, "AnotherStudent")
    assert response.status_code == 503
    text = response.get_data(as_text=True).lower()
    assert "username is unavailable" not in text
    assert "forced-test-only-registration-failure" not in text
    assert read_tables(app) == before
    with client.session_transaction() as stored:
        assert "user_id" not in stored


@pytest.mark.parametrize("path", ["/", "/stocks", "/learn", "/leaderboard", "/register", "/login", "/portfolio", "/history"])
def test_anonymous_requests_never_create_storage(app, client, path):
    response = client.get(path)
    assert response.status_code == (302 if path in ("/portfolio", "/history") else 503 if path in ("/stocks", "/leaderboard") else 200)
    assert not Path(app.config["DATABASE"]).exists()
    assert not Path(app.config["DATABASE"]).parent.exists()


def test_signed_identity_does_not_bypass_unavailable_storage(app, client):
    with client.session_transaction() as stored:
        stored["user_id"] = 1
    response = client.get("/portfolio")
    assert response.status_code == 503
    assert not Path(app.config["DATABASE"]).exists()
    assert "no-store" in response.headers.get("Cache-Control", "")


def test_logout_works_without_any_database_lookup(app, signed_client, monkeypatch, tmp_path):
    auth = importlib.import_module("auth")
    token = get_token(signed_client, "/portfolio")
    monkeypatch.setitem(app.config, "DATABASE", str(tmp_path / "unavailable" / "missing.db"))

    def forbidden_lookup(*args, **kwargs):
        pytest.fail("Logout must not require a database connection")

    monkeypatch.setattr(auth, "get_account_db", forbidden_lookup)
    assert_redirect(signed_client.post("/logout", data={"csrf_token": token}), "/")
    with signed_client.session_transaction() as stored:
        assert dict(stored) == {}


def test_database_username_is_escaped_when_rendered(app, signed_client, user_id):
    name = "<script>untrusted()</script>"
    execute_sql(app, "UPDATE users SET username = ? WHERE id = ?", (name, user_id))
    response = signed_client.get("/portfolio")
    page = FormPage(response.get_data(as_text=True))
    assert response.status_code == 200 and name in page.text
    assert not page.attributes("script")
    assert "&lt;script&gt;" in response.get_data(as_text=True)


def test_create_account_binds_values_in_sql(app, initialized_db, monkeypatch):
    """A-SAFE-2: inspect the SQL call before SQLite expands its parameters."""
    auth = importlib.import_module("auth")
    calls = []
    with app.app_context():
        real_connection = auth.get_account_db(read_only=False)

        class RecordingConnection:
            def __enter__(self):
                real_connection.__enter__()
                return self

            def __exit__(self, *error):
                return real_connection.__exit__(*error)

            def __getattr__(self, name):
                return getattr(real_connection, name)

            def execute(self, sql, parameters=()):
                if sql.lstrip().upper().startswith("INSERT INTO USERS"):
                    calls.append((sql, parameters))
                return real_connection.execute(sql, parameters)

        monkeypatch.setattr(auth, "get_account_db", lambda **kwargs: RecordingConnection())
        identifier = auth.create_account("ParameterStudent", TEST_PASSWORD)
    assert identifier > 0 and len(calls) == 1
    sql, parameters = calls[0]
    assert "?" in sql and "ParameterStudent" not in sql and TEST_PASSWORD not in sql
    assert "ParameterStudent" in parameters and 1000000 in parameters
    assert read_tables(app)["users"][0]["username"] == "ParameterStudent"


def test_account_requests_do_not_log_credentials_or_security_values(app, initialized_db, client, capsys, caplog):
    token = get_token(client, "/register")
    assert_redirect(register(client), "/login")
    stored_hash = read_tables(app)["users"][0]["password_hash"]
    assert_redirect(login(client), "/portfolio")
    cookie = cookie_value(app, client)
    assert_redirect(logout(client), "/")
    captured = capsys.readouterr()
    output = captured.out + captured.err + caplog.text
    for value in (TEST_PASSWORD, TEST_KEY, token, stored_hash, cookie):
        assert value not in output


def run_child(project, script, environment, data=None):
    """Capture only test-process results; never use the student's database."""
    return subprocess.run([sys.executable, "-c", script], cwd=project, env=environment,
        input=None if data is None else json.dumps(data), text=True, capture_output=True, timeout=20)


def test_fallback_key_is_created_once_per_process_without_storage(tmp_path):
    project = copy_project(tmp_path / "project")
    script = """
import hashlib, json
from pathlib import Path
from app import app
key = app.config['SECRET_KEY']
assert isinstance(key, (str, bytes)) and len(key) >= 32
encoded = key.encode() if isinstance(key, str) else key
assert not Path(app.config['DATABASE']).exists()
assert not Path(app.config['DATABASE']).parent.exists()
assert app.config['SECRET_KEY'] == key
print(json.dumps({'fingerprint': hashlib.sha256(encoded).hexdigest()}))
"""
    before = {str(path.relative_to(project)) for path in project.rglob("*") if path.is_file()}
    results = [run_child(project, script, clean_environment()) for _ in range(2)]
    assert all(result.returncode == 0 for result in results)
    fingerprints = [json.loads(result.stdout)["fingerprint"] for result in results]
    assert fingerprints[0] != fingerprints[1]
    after = {str(path.relative_to(project)) for path in project.rglob("*")
             if path.is_file() and "__pycache__" not in path.parts}
    assert after == before, "Startup must not write a secret or database file"


@pytest.mark.parametrize("value", ["", "invalid-test-only-key", "x" * 31])
def test_explicit_invalid_key_stops_startup_without_echoing_value(tmp_path, value):
    project = copy_project(tmp_path / "project")
    environment = clean_environment()
    environment["TRADESIM_SECRET_KEY"] = value
    result = run_child(project, "from app import app", environment)
    assert result.returncode != 0
    assert "TRADESIM_SECRET_KEY" in result.stderr
    if value:
        assert value not in result.stdout + result.stderr
    assert not (project / "instance").exists()


@pytest.mark.parametrize("stable_key", [False, True])
def test_account_persists_across_processes_but_cookie_needs_same_key(app, client, user_id, tmp_path, stable_key):
    """AC 14: a saved account and a browser's signed session are different."""
    project = copy_project(tmp_path / "project")
    environment = clean_environment()
    if stable_key:
        environment["TRADESIM_SECRET_KEY"] = TEST_KEY
    script = """
import json, sqlite3, sys
from contextlib import closing
from app import app
data = json.load(sys.stdin)
app.config['DATABASE'] = data['database']
assert app.config['SECRET_KEY']
browser = app.test_client()
browser.set_cookie(app.config['SESSION_COOKIE_NAME'], data['cookie'])
response = browser.get('/portfolio')
with closing(sqlite3.connect(data['database'])) as connection:
    count = connection.execute('SELECT COUNT(*) FROM users WHERE username = ?', ('StudentOne',)).fetchone()[0]
browser.delete_cookie(app.config['SESSION_COOKIE_NAME'])
form = browser.get('/login')
assert form.status_code == 200
with browser.session_transaction() as stored:
    token = stored.get('csrf_token')
assert token
new_login = browser.post('/login', data={'username': 'StudentOne', 'password': data['password'], 'csrf_token': token})
print(json.dumps({'status': response.status_code, 'saved_users': count,
                 'correct_name': 'StudentOne' in response.get_data(as_text=True),
                 'login_status': new_login.status_code, 'login_destination': new_login.headers.get('Location')}))
"""
    result = run_child(project, script, environment, data={
        "database": app.config["DATABASE"], "cookie": signed_identity_cookie(app, user_id),
        "password": TEST_PASSWORD,
    })
    assert result.returncode == 0
    observed = json.loads(result.stdout)
    assert observed["saved_users"] == 1
    assert observed["status"] == (200 if stable_key else 302)
    assert observed["correct_name"] is stable_key
    assert observed["login_status"] == 303 and observed["login_destination"] == "/portfolio"
