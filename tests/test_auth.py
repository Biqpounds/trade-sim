"""Spec 0004 account tests, defined before authentication implementation."""

import importlib
from datetime import datetime

import pytest
from werkzeug.security import check_password_hash

from helpers import (
    FormPage, HASH_METHOD, TEST_PASSWORD, assert_notices, assert_redirect,
    execute_sql, get_token, login, logout, read_tables, register,
)


@pytest.mark.parametrize("raw,expected", [
    ("Student_1", "Student_1"), (" \tStudent_1\n", "Student_1"),
    ("\u2003Student_1\u2003", "Student_1"), (" a b ", "a b"), ("  ", ""),
])
def test_username_normalization_preserves_case_and_internal_text(raw, expected):
    """A-REG-1: remove only surrounding whitespace."""
    auth = importlib.import_module("auth")
    assert auth.normalize_username(raw) == expected


@pytest.mark.parametrize("username,expected", [
    ("", False), ("ab", False), ("abc", True), ("a" * 30, True),
    ("a" * 31, False), ("Student_123", True), ("123", True), ("___", True),
    ("a b", False), ("a-b", False), ("a.b", False), ("École", False),
    ("学生学习", False), ("abc\n", False), ("ab\x00c", False),
])
def test_username_rule_is_ascii_and_has_length_limits(username, expected):
    """A-REG-1: validate the already-normalized username."""
    auth = importlib.import_module("auth")
    assert bool(auth.valid_username(username)) is expected


@pytest.mark.parametrize("password,expected", [
    ("", False), ("a" * 14, False), ("a" * 15, True), ("a" * 128, True),
    ("a" * 129, False), (" " * 20, False), ("\u2003" * 20, False),
    (" " + "a" * 13 + " ", True), ("学" * 15, True), ("🦉" * 15, True),
    ("only lowercase letters", True), ("123456789012345", True),
])
def test_password_rule_allows_passphrases_without_composition_rules(password, expected):
    """A-REG-2: count Unicode characters without trimming passwords."""
    auth = importlib.import_module("auth")
    assert bool(auth.valid_password(password)) is expected


@pytest.mark.parametrize("codepoint", list(range(32)) + [127])
def test_password_rejects_every_forbidden_control_character(codepoint):
    auth = importlib.import_module("auth")
    assert not auth.valid_password("a" * 16 + chr(codepoint))


def test_registration_validation_is_a_pure_field_error_dictionary():
    """A-REG-1/2: this helper works without Flask or database setup."""
    auth = importlib.import_module("auth")
    assert auth.validate_registration("StudentOne", TEST_PASSWORD, TEST_PASSWORD) == {}
    errors = auth.validate_registration("a!", "short", "different")
    assert isinstance(errors, dict)
    assert {"username", "password", "confirm_password"} <= errors.keys()
    assert all(isinstance(message, str) and message for message in errors.values())


@pytest.mark.parametrize("path,names,autocomplete", [
    ("/register", ["username", "password", "confirm_password"], "new-password"),
    ("/login", ["username", "password"], "current-password"),
])
def test_forms_have_labels_password_controls_tokens_and_notices(client, path, names, autocomplete):
    """A-UI-2: semantic HTML can be checked before manual keyboard testing."""
    response = client.get(path)
    assert response.status_code == 200
    assert_notices(response)
    page = FormPage(response.get_data(as_text=True))
    assert len(page.attributes("h1")) == 1
    assert len(page.attributes("main")) == 1
    assert page.attributes("html")[0]["lang"] == "en"
    assert any(form.get("method", "").lower() == "post" for form in page.attributes("form"))
    assert page.field("csrf_token")["type"] == "hidden"
    for name in names:
        field = page.field(name)
        assert field.get("id")
        assert any(label.get("for") == field.get("id") and label["text"].strip()
                   for label in page.labels)
        assert field.get("autocomplete") == ("username" if name == "username" else autocomplete)
        if name != "username":
            assert field.get("type") == "password"
            assert not field.get("value")
        assert "onpaste" not in field
    current = [link for link in page.attributes("a") if link.get("aria-current") == "page"]
    assert len(current) == 1 and current[0].get("href") == path
    assert not page.attributes("script"), "These forms do not require JavaScript"
    if path == "/register":
        assert "nickname" in page.text.lower()
        assert "15" in page.text and "128" in page.text


@pytest.mark.parametrize("path", ["/", "/stocks", "/leaderboard", "/learn"])
def test_public_pages_offer_account_links(initialized_db, client, path):
    response = client.get(path)
    assert response.status_code == 200
    links = {attrs.get("href") for attrs in FormPage(response.get_data(as_text=True)).attributes("a")}
    assert {"/register", "/login"} <= links


def test_registration_commits_one_account_and_requires_separate_login(app, initialized_db, client):
    """A-REG-3/4: record once, then redirect; registration isn't login."""
    before = read_tables(app)
    response = register(client, username="  Student_One  ")
    assert_redirect(response, "/login")
    assert "no-store" in response.headers.get("Cache-Control", "")
    saved = read_tables(app)
    assert len(saved["users"]) == 1
    user = saved["users"][0]
    assert type(user["id"]) is int and user["id"] > 0
    assert user["username"] == "Student_One"
    assert user["cash_balance_cents"] == 1000000
    assert type(user["cash_balance_cents"]) is int
    datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ")
    assert user["password_hash"].startswith(HASH_METHOD + "$")
    assert len(user["password_hash"].split("$")[1]) >= 16
    assert check_password_hash(user["password_hash"], TEST_PASSWORD)
    assert not check_password_hash(user["password_hash"], "a different valid passphrase")
    assert TEST_PASSWORD not in repr(user)
    for table in before.keys() - {"users"}:
        assert saved[table] == before[table]
    with client.session_transaction() as session:
        assert "user_id" not in session
    page = client.get("/login")
    assert "created" in FormPage(page.get_data(as_text=True)).text.lower()
    client.get("/login")
    assert read_tables(app) == saved
    assert_redirect(client.get("/portfolio"), "/login", 302)


@pytest.mark.parametrize("username,password", [
    ("abc", "a" * 15), ("a" * 30, "学" * 128),
    ("Mixed_Case1", " " + "a" * 13 + " "),
])
def test_registration_accepts_valid_boundaries_and_preserves_password(app, initialized_db, client, username, password):
    assert_redirect(register(client, username, password), "/login")
    user = read_tables(app)["users"][0]
    assert user["username"] == username
    assert check_password_hash(user["password_hash"], password)
    if password != password.strip():
        assert not check_password_hash(user["password_hash"], password.strip())
    assert_redirect(login(client, username.lower(), password), "/portfolio")


def test_registration_ignores_submitted_id_hash_and_cash(app, initialized_db, client):
    """A-REG-3: these values belong to the server, never to editable form data."""
    response = register(client, fields={"id": "99999", "user_id": "99999",
        "cash_balance_cents": "999999999", "password_hash": "client-supplied-hash"})
    assert_redirect(response, "/login")
    user = read_tables(app)["users"][0]
    assert user["id"] != 99999
    assert user["cash_balance_cents"] == 1000000
    assert user["password_hash"].startswith(HASH_METHOD + "$")
    assert check_password_hash(user["password_hash"], TEST_PASSWORD)


@pytest.mark.parametrize("field,value", [
    ("username", None), ("username", ""), ("username", "ab"),
    ("username", "a" * 31), ("username", "two names"), ("username", "École"),
    ("username", "a' OR '1'='1"), ("username", '<img src=x onerror="alert(1)">'),
    ("password", None), ("password", ""), ("password", "a" * 14),
    ("password", "a" * 129), ("password", " " * 20),
    ("password", TEST_PASSWORD + "\n"), ("password", TEST_PASSWORD + "\x00"),
    ("confirm_password", None), ("confirm_password", "wrong confirmation"),
    ("confirm_password", TEST_PASSWORD.upper()),
])
def test_invalid_registration_has_accessible_errors_and_no_side_effects(app, initialized_db, client, field, value):
    before = read_tables(app)
    fields = {"username": "StudentOne", "password": TEST_PASSWORD,
              "confirm_password": TEST_PASSWORD, "csrf_token": get_token(client, "/register")}
    if value is None:
        fields.pop(field)
    else:
        fields[field] = value
        if field == "password":
            fields["confirm_password"] = value
    response = client.post("/register", data=fields)
    assert response.status_code == 400
    assert read_tables(app) == before
    html = response.get_data(as_text=True)
    page = FormPage(html)
    assert any(attrs.get("role") == "alert" for _, attrs in page.elements)
    invalid = page.field(field)
    assert invalid.get("aria-invalid") == "true"
    ids = {attrs.get("id") for _, attrs in page.elements if attrs.get("id")}
    assert invalid.get("aria-describedby", "").split()
    assert set(invalid["aria-describedby"].split()) <= ids
    assert not page.field("password").get("value")
    assert not page.field("confirm_password").get("value")
    assert TEST_PASSWORD not in html
    assert not page.attributes("img") and not page.attributes("script")
    assert len(page.field("username").get("value", "")) <= 128
    with client.session_transaction() as session:
        assert "user_id" not in session
    assert_notices(response)


@pytest.mark.parametrize("duplicate", ["StudentOne", "studentone", "  STUDENTONE  "])
def test_duplicate_usernames_preserve_existing_records(app, client, user_id, duplicate):
    before = read_tables(app)
    response = register(client, duplicate)
    assert response.status_code == 400
    assert "unavailable" in FormPage(response.get_data(as_text=True)).text.lower()
    assert read_tables(app) == before


def test_duplicate_failure_is_handled_at_insert_not_only_precheck(app, client, user_id, monkeypatch):
    """AC 5: observe a real attempted INSERT against the UNIQUE constraint."""
    auth = importlib.import_module("auth")
    original = auth.get_account_db
    attempts = []

    def tracked_connection(*args, **kwargs):
        connection = original(*args, **kwargs)
        connection.set_trace_callback(lambda sql: attempts.append(True)
            if sql.lstrip().upper().startswith("INSERT INTO USERS") else None)
        return connection

    monkeypatch.setattr(auth, "get_account_db", tracked_connection)
    response = register(client, "STUDENTONE")
    assert response.status_code == 400
    assert attempts, "Database uniqueness must handle the conflicting insert"
    assert len(read_tables(app)["users"]) == 1


def test_same_password_gets_independent_salts(app, initialized_db):
    for name in ("FirstStudent", "SecondStudent"):
        assert_redirect(register(app.test_client(), name), "/login")
    users = read_tables(app)["users"]
    hashes = [user["password_hash"] for user in users]
    assert len(set(hashes)) == 2
    assert len({value.split("$")[1] for value in hashes}) == 2
    assert all(check_password_hash(value, TEST_PASSWORD) for value in hashes)


def test_successful_login_normalizes_username_and_replaces_session(app, client, user_id):
    old_token = get_token(client)
    with client.session_transaction() as session:
        session["old_marker"] = "remove me"
    response = client.post("/login", data={
        "username": "  studentONE  ", "password": TEST_PASSWORD, "csrf_token": old_token,
    })
    assert_redirect(response, "/portfolio")
    with client.session_transaction() as session:
        assert session["user_id"] == user_id
        assert type(session["user_id"]) is int
        assert session.permanent
        assert "old_marker" not in session
    assert get_token(client, "/portfolio") != old_token
    assert read_tables(app)["users"][0]["cash_balance_cents"] == 1000000


@pytest.mark.parametrize("fields", [
    {}, {"username": "StudentOne"}, {"password": TEST_PASSWORD},
    {"username": "StudentOne", "password": "wrong but long enough"},
    {"username": "UnknownStudent", "password": TEST_PASSWORD},
    {"username": "a!", "password": TEST_PASSWORD},
    {"username": "a" * 31, "password": TEST_PASSWORD},
    {"username": "StudentOne", "password": "a" * 129},
    {"username": "StudentOne", "password": "short"},
    {"username": "StudentOne", "password": TEST_PASSWORD + "\x7f"},
])
def test_bad_credentials_share_one_error_and_preserve_data(app, client, user_id, fields):
    before = read_tables(app)
    response = client.post("/login", data={**fields, "csrf_token": get_token(client)})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    page = FormPage(html)
    assert "invalid username or password" in page.text.lower()
    assert not page.field("password").get("value")
    assert TEST_PASSWORD not in html
    assert read_tables(app) == before
    with client.session_transaction() as session:
        assert "user_id" not in session


@pytest.mark.parametrize("stored_hash", [
    "not-a-password-hash", "unsupported:999$salt$hash", "pbkdf2:sha256:bad$salt$hash",
    "scrypt:32768:8:1$salt$hash",
])
def test_malformed_or_unsupported_hash_never_authenticates(app, client, create_user, stored_hash):
    create_user(stored_hash=stored_hash)
    before = read_tables(app)
    response = login(client)
    assert response.status_code == 400
    assert "invalid username or password" in response.get_data(as_text=True).lower()
    assert stored_hash not in response.get_data(as_text=True)
    with client.session_transaction() as session:
        assert "user_id" not in session
    assert read_tables(app) == before


def test_unknown_valid_username_still_performs_password_check(app, initialized_db, monkeypatch):
    """A-AUTH-1: observe work, not an unreliable wall-clock timing threshold."""
    auth = importlib.import_module("auth")
    checked_methods = []
    real_check = check_password_hash

    def observed_check(stored_hash, password):
        checked_methods.append(stored_hash.split("$")[0])
        return real_check(stored_hash, password)

    monkeypatch.setattr(auth, "check_password_hash", observed_check)
    with app.app_context():
        assert auth.authenticate("UnknownStudent", TEST_PASSWORD) is None
    assert checked_methods == [HASH_METHOD]
    assert read_tables(app)["users"] == []


def test_empty_history_shows_current_identity_without_account_balances(app, signed_client, create_user):
    other_id = create_user("OtherStudent", balance=2345678)
    response = signed_client.get("/history", query_string={"user_id": other_id, "username": "OtherStudent"})
    assert response.status_code == 200
    page = FormPage(response.get_data(as_text=True))
    assert "StudentOne" in page.text and "OtherStudent" not in page.text
    assert "no matching practice trades" in page.text.lower()
    assert "no account" not in page.text.lower()
    assert "$10,000" not in page.text and "1000000" not in page.text
    assert not page.attributes("table")
    assert_notices(response)


def test_portfolio_shows_only_current_account_financial_data(app, signed_client, create_user):
    other_id = create_user("OtherStudent", balance=2345678)
    response = signed_client.get("/portfolio", query_string={"user_id": other_id, "username": "OtherStudent"})
    assert response.status_code == 200
    page = FormPage(response.get_data(as_text=True))
    assert "StudentOne" in page.text and "OtherStudent" not in page.text
    assert "$10,000.00" in page.text and "$23,456.78" not in page.text
    assert "no account" not in page.text.lower()
    assert_notices(response)


def test_header_uses_current_database_name_and_has_post_logout(app, signed_client, user_id):
    execute_sql(app, "UPDATE users SET username = ? WHERE id = ?", ("UpdatedStudent", user_id))
    page = FormPage(signed_client.get("/").get_data(as_text=True))
    assert "Signed in as" in page.text and "UpdatedStudent" in page.text
    assert "StudentOne" not in page.text
    links = {attrs.get("href") for attrs in page.attributes("a")}
    assert "/register" not in links and "/login" not in links and "/logout" not in links
    assert any(form.get("action") == "/logout" and form.get("method", "").lower() == "post"
               for form in page.attributes("form"))
    assert page.field("csrf_token").get("value")


@pytest.mark.parametrize("path", ["/register", "/login"])
def test_signed_in_account_forms_do_not_switch_or_create_users(app, signed_client, create_user, user_id, path):
    create_user("OtherStudent")
    before = read_tables(app)
    assert_redirect(signed_client.get(path), "/portfolio", 302)
    response = signed_client.post(path, data={
        "username": "OtherStudent", "password": TEST_PASSWORD,
        "confirm_password": TEST_PASSWORD, "csrf_token": get_token(signed_client, "/portfolio"),
    })
    assert_redirect(response, "/portfolio")
    assert read_tables(app) == before
    with signed_client.session_transaction() as session:
        assert session["user_id"] == user_id


@pytest.mark.parametrize("target", ["https://example.invalid/steal", "//example.invalid/steal", "/history"])
def test_login_ignores_untrusted_redirect_targets(client, user_id, target):
    response = client.post("/login", query_string={"next": target, "redirect": target}, data={
        "username": "StudentOne", "password": TEST_PASSWORD,
        "csrf_token": get_token(client), "next": target, "redirect": target,
        "user_id": 9999,
    })
    assert_redirect(response, "/portfolio")
    with client.session_transaction() as session:
        assert session["user_id"] == user_id


def test_logout_and_independent_clients_keep_accounts_separate(app, create_user):
    first_id = create_user("FirstStudent")
    second_id = create_user("SecondStudent")
    first, second = app.test_client(), app.test_client()
    assert_redirect(login(first, "FirstStudent"), "/portfolio")
    assert_redirect(login(second, "SecondStudent"), "/portfolio")
    for browser, own, other in [(first, "FirstStudent", "SecondStudent"), (second, "SecondStudent", "FirstStudent")]:
        text = FormPage(browser.get("/portfolio").get_data(as_text=True)).text
        assert own in text and other not in text
    before = read_tables(app)
    assert_redirect(logout(first), "/")
    with first.session_transaction() as session:
        assert dict(session) == {}
    assert_redirect(first.get("/portfolio"), "/login", 302)
    assert_redirect(first.get("/history"), "/login", 302)
    assert second.get("/portfolio").status_code == 200
    with second.session_transaction() as session:
        assert session["user_id"] == second_id and session["user_id"] != first_id
    assert read_tables(app) == before


@pytest.mark.parametrize("signed_in", [False, True])
def test_get_logout_is_405_and_never_changes_identity(app, client, user_id, signed_in):
    if signed_in:
        with client.session_transaction() as session:
            session["user_id"] = user_id
    response = client.get("/logout")
    assert response.status_code == 405
    assert "POST" in response.headers.get("Allow", "")
    with client.session_transaction() as session:
        assert session.get("user_id") == (user_id if signed_in else None)
    assert_notices(response)


def test_logout_is_harmless_for_an_anonymous_client(client):
    response = client.post("/logout", data={"csrf_token": get_token(client)})
    assert_redirect(response, "/")
    with client.session_transaction() as session:
        assert dict(session) == {}


def test_account_actions_and_reinitialization_never_recredit_cash(app, client, user_id):
    execute_sql(app, "UPDATE users SET cash_balance_cents = 432100 WHERE id = ?", (user_id,))
    execute_sql(app, "INSERT INTO holdings (user_id, symbol, shares, cost_basis_cents) VALUES (?, 'ACME', 2, 1000)", (user_id,))
    execute_sql(app, "INSERT INTO transactions (user_id, symbol, trade_type, shares, price_cents, total_cents) VALUES (?, 'ACME', 'BUY', 2, 500, 1000)", (user_id,))
    before = read_tables(app)
    for _ in range(2):
        assert_redirect(login(client), "/portfolio")
        assert client.get("/portfolio").status_code == 200
        assert client.get("/history").status_code == 200
        assert_redirect(logout(client), "/")
    assert register(client, "studentone").status_code == 400
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    assert read_tables(app) == before
