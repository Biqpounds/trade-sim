"""Spec 0005 checks, defined before the portfolio feature is implemented."""

import importlib
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from flask import g, template_rendered

from helpers import (
    FormPage, TEST_KEY, assert_notices, assert_redirect, clean_environment,
    copy_project, execute_sql, login, logout, read_tables, register,
)


AMOUNTS = [
    (0, "$0.00"), (1, "$0.01"), (105, "$1.05"),
    (1000000, "$10,000.00"), (432100, "$4,321.00"),
    (1234567, "$12,345.67"), (9223372036854775807, "$92,233,720,368,547,758.07"),
]


class PortfolioPage(FormPage):
    """Read the named cash/empty elements and actual holdings table cells."""

    def __init__(self, html):
        self.named_text = {}
        self.capture = None
        self.in_holdings = False
        self.rows = []
        self.row = None
        self.cell = None
        self.caption_parts = []
        self.in_caption = False
        super().__init__(html)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        attributes = dict(attrs)
        identifier = attributes.get("id")
        if identifier in ("cash-value", "holdings-empty"):
            self.capture = (tag, identifier)
            self.named_text[identifier] = []
        if tag == "table" and identifier == "holdings-table":
            self.in_holdings = True
        if self.in_holdings:
            if tag == "tr":
                self.row = []
            if tag in ("th", "td"):
                self.cell = []
            if tag == "caption":
                self.in_caption = True

    def handle_data(self, data):
        super().handle_data(data)
        if self.capture:
            self.named_text[self.capture[1]].append(data)
        if self.cell is not None:
            self.cell.append(data)
        if self.in_caption:
            self.caption_parts.append(data)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if self.capture and tag == self.capture[0]:
            self.capture = None
        if self.in_holdings:
            if tag in ("th", "td") and self.cell is not None:
                self.row.append(" ".join("".join(self.cell).split()))
                self.cell = None
            if tag == "tr" and self.row is not None:
                self.rows.append(self.row)
                self.row = None
            if tag == "caption":
                self.in_caption = False
            if tag == "table":
                self.in_holdings = False

    def named(self, identifier):
        assert identifier in self.named_text, f"Missing portfolio element: {identifier}"
        return " ".join("".join(self.named_text[identifier]).split())


def add_holding(app, user_id, symbol="ACME", shares=3):
    """Arrange saved ownership only in the configured temporary test database."""
    execute_sql(app, "INSERT INTO holdings (user_id, symbol, shares, cost_basis_cents) VALUES (?, ?, ?, ?)",
                (user_id, symbol, shares, 12345))


def test_portfolio_parser_targets_elements_and_preserves_escaped_cell_text():
    page = PortfolioPage('<p>Unrelated $99.00</p><p id="cash-value"><strong>$1.05</strong></p>'
        '<p id="holdings-empty">No <em>practice</em> stocks.</p>'
        '<table id="holdings-table"><caption>Saved holdings</caption>'
        '<tr><th scope="col">Symbol</th><th scope="col">Company</th><th scope="col">Shares</th></tr>'
        '<tr><td>ACME</td><td>A &amp; B</td><td>3</td></tr></table>')
    assert page.named("cash-value") == "$1.05"
    assert page.named("holdings-empty") == "No practice stocks."
    assert page.rows == [["Symbol", "Company", "Shares"], ["ACME", "A & B", "3"]]
    assert "".join(page.caption_parts) == "Saved holdings"
    with pytest.raises(AssertionError):
        PortfolioPage("<p>No cash element</p>").named("cash-value")


@pytest.mark.parametrize("cents,expected", AMOUNTS)
def test_currency_formatter_is_exact_for_all_specification_examples(cents, expected):
    portfolio = importlib.import_module("portfolio")
    assert portfolio.format_usd_cents(cents) == expected


@pytest.mark.parametrize("value", [-1, 2 ** 63, 1.5, "105", None, True, False, []])
def test_currency_formatter_rejects_invalid_internal_values(value):
    portfolio = importlib.import_module("portfolio")
    with pytest.raises(ValueError):
        portfolio.format_usd_cents(value)


def test_loader_distinguishes_empty_holdings_from_missing_user(app, user_id):
    portfolio = importlib.import_module("portfolio")
    before = read_tables(app)
    with app.app_context():
        assert portfolio.load_portfolio(user_id) == {"cash_balance_cents": 1000000, "holdings": []}
        assert portfolio.load_portfolio(999999) is None
    assert read_tables(app) == before


def test_loader_has_minimal_owned_sorted_data_including_nonseed_symbols(app, user_id, create_user):
    portfolio = importlib.import_module("portfolio")
    other_id = create_user("OtherStudent", balance=987654)
    execute_sql(app, "INSERT INTO stocks (symbol, company_name, sector) VALUES (?, ?, ?)",
                ("ORION", "Orion Learning Company", "Education"))
    add_holding(app, user_id, "ORION", 7)
    add_holding(app, user_id, "ACME", 3)
    add_holding(app, other_id, "ACME", 91)
    add_holding(app, other_id, "BRAVO", 22)
    with app.app_context():
        result = portfolio.load_portfolio(user_id)
    assert result == {"cash_balance_cents": 1000000, "holdings": [
        {"symbol": "ACME", "company_name": "Acme Practice Company", "shares": 3},
        {"symbol": "ORION", "company_name": "Orion Learning Company", "shares": 7},
    ]}


@pytest.mark.parametrize("cents,expected", AMOUNTS)
def test_page_shows_actual_saved_cash_with_exact_format(app, signed_client, user_id, cents, expected):
    execute_sql(app, "UPDATE users SET cash_balance_cents = ? WHERE id = ?", (cents, user_id))
    before = read_tables(app)
    response = signed_client.get("/portfolio")
    assert response.status_code == 200
    page = PortfolioPage(response.get_data(as_text=True))
    assert page.named("cash-value") == expected
    assert page.named("holdings-empty") == "You do not own any practice stocks yet."
    assert "Virtual cash (USD)" in page.text and "Holdings" in page.text
    assert "StudentOne" in page.text
    assert "no-store" in response.headers.get("Cache-Control", "")
    assert not page.attributes("table")
    assert_notices(response)
    assert read_tables(app) == before


def test_new_account_journey_displays_starting_cash_without_recredit(app, initialized_db, client):
    assert_redirect(register(client), "/login")
    assert_redirect(login(client), "/portfolio")
    before = read_tables(app)
    page = PortfolioPage(client.get("/portfolio").get_data(as_text=True))
    assert page.named("cash-value") == "$10,000.00"
    assert page.named("holdings-empty") == "You do not own any practice stocks yet."
    client.get("/portfolio")
    assert_redirect(logout(client), "/")
    assert_redirect(login(client), "/portfolio")
    assert read_tables(app) == before


def test_next_request_reads_changed_cash_not_session_or_constant(app, signed_client, user_id):
    assert PortfolioPage(signed_client.get("/portfolio").text).named("cash-value") == "$10,000.00"
    execute_sql(app, "UPDATE users SET cash_balance_cents = ? WHERE id = ?", (105, user_id))
    assert PortfolioPage(signed_client.get("/portfolio").text).named("cash-value") == "$1.05"


def test_independent_clients_show_only_their_owned_quantities(app, create_user):
    first_id = create_user("FirstStudent", balance=105)
    second_id = create_user("SecondStudent", balance=432100)
    add_holding(app, first_id, "ACME", 3)
    add_holding(app, second_id, "ACME", 91)
    add_holding(app, second_id, "BRAVO", 22)
    first, second = app.test_client(), app.test_client()
    for browser, identifier in ((first, first_id), (second, second_id)):
        with browser.session_transaction() as stored:
            stored["user_id"] = identifier
    for browser, own_name, other_name, cash, rows in [
        (first, "FirstStudent", "SecondStudent", "$1.05", [["ACME", "Acme Practice Company", "3"]]),
        (second, "SecondStudent", "FirstStudent", "$4,321.00", [
            ["ACME", "Acme Practice Company", "91"], ["BRAVO", "Bravo Learning Company", "22"]]),
    ]:
        page = PortfolioPage(browser.get("/portfolio", query_string={"user_id": second_id,
            "username": other_name, "cash_balance_cents": 999999, "symbol": "BRAVO", "next": "https://example.invalid"}).text)
        assert own_name in page.text and other_name not in page.text
        assert page.named("cash-value") == cash
        assert page.rows == [["Symbol", "Company", "Shares"]] + rows
        assert "holdings-empty" not in page.named_text
    assert PortfolioPage(first.get("/portfolio").text).named("cash-value") == "$1.05"


def test_other_users_holdings_and_catalog_do_not_fill_empty_portfolio(app, signed_client, create_user):
    add_holding(app, create_user("OtherStudent"), "ACME", 9)
    page = PortfolioPage(signed_client.get("/portfolio").text)
    assert page.named("holdings-empty") == "You do not own any practice stocks yet."
    assert not page.attributes("table")
    assert "ACME" not in page.text and "OtherStudent" not in page.text


def test_saved_holdings_table_has_caption_headers_order_and_escaped_names(app, signed_client, user_id):
    execute_sql(app, "INSERT INTO stocks (symbol, company_name, sector) VALUES (?, ?, ?)",
                ("ORION", '<img src=x onerror="bad()"> Practice', "Education"))
    add_holding(app, user_id, "ORION", 7)
    add_holding(app, user_id, "ACME", 3)
    response = signed_client.get("/portfolio")
    page = PortfolioPage(response.text)
    assert page.rows == [["Symbol", "Company", "Shares"],
        ["ACME", "Acme Practice Company", "3"], ["ORION", '<img src=x onerror="bad()"> Practice', "7"]]
    assert "".join(page.caption_parts).strip() == "Your saved practice holdings"
    assert all(cell.get("scope") == "col" for cell in page.attributes("th"))
    assert len(page.attributes("th")) == 3
    assert not page.attributes("img") and not page.attributes("script")
    assert "&lt;img" in response.text
    # Week 9 adds cost-basis cards; the original holdings table stays simple.
    assert "cost basis" not in " ".join(page.rows[0]).lower()


def test_repeated_reads_reinitialization_and_rejected_posts_preserve_all_tables(app, signed_client, user_id):
    add_holding(app, user_id)
    execute_sql(app, "INSERT INTO stock_quotes (symbol, price_cents, recorded_at) VALUES ('ACME', 1234, '2026-01-01T00:00:00Z')")
    execute_sql(app, "INSERT INTO transactions (user_id, symbol, trade_type, shares, price_cents, total_cents) VALUES (?, 'ACME', 'BUY', 1, 500, 500)", (user_id,))
    before = read_tables(app)
    for _ in range(2):
        assert signed_client.get("/portfolio").status_code == 200
    assert signed_client.post("/portfolio", data={"cash_balance_cents": 0}).status_code == 405
    assert signed_client.post("/portfolio", data={"padding": "x" * 16385}).status_code == 413
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    assert read_tables(app) == before


@pytest.mark.parametrize("signed_in", [False, True])
def test_portfolio_post_is_not_a_cash_update_endpoint(app, client, user_id, signed_in):
    if signed_in:
        with client.session_transaction() as stored:
            stored["user_id"] = user_id
    before = read_tables(app)
    response = client.post("/portfolio", data={"user_id": user_id, "cash_balance_cents": 123})
    assert response.status_code == 405 and "GET" in response.headers.get("Allow", "")
    assert read_tables(app) == before


def test_loader_uses_read_only_bound_query_without_other_financial_reads(app, user_id, monkeypatch):
    portfolio = importlib.import_module("portfolio")
    original = portfolio.get_account_db
    calls, reads, access_modes = [], [], []

    def checked_connection(*args, **kwargs):
        access_modes.append(kwargs.get("read_only"))
        connection = original(*args, **kwargs)

        def authorize(action, table, column, database, source):
            if action == sqlite3.SQLITE_READ:
                reads.append((table, column))
                if table not in {"users", "holdings", "stocks"}:
                    return sqlite3.SQLITE_DENY
            if action in {sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE}:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        connection.set_authorizer(authorize)

        class ObservedConnection:
            def execute(self, sql, parameters=()):
                calls.append((sql, parameters))
                return connection.execute(sql, parameters)
        return ObservedConnection()

    monkeypatch.setattr(portfolio, "get_account_db", checked_connection)
    before = read_tables(app)
    with app.app_context():
        assert portfolio.load_portfolio(user_id)["cash_balance_cents"] == 1000000
    assert access_modes == [True]
    assert len(calls) == 1 and "?" in calls[0][0]
    assert tuple(calls[0][1]) == (user_id,)
    assert not any(column in {"password_hash", "cost_basis_cents"} for _, column in reads)
    assert read_tables(app) == before


@pytest.mark.parametrize("storage", ["missing", "empty", "corrupt", "incompatible"])
def test_unavailable_storage_never_looks_like_zero_or_empty(app, client, tmp_path, storage):
    target = Path(app.config["DATABASE"])
    if storage != "missing":
        target.parent.mkdir()
        if storage == "corrupt":
            target.write_bytes(b"Not a SQLite database: test-only")
        else:
            with closing(sqlite3.connect(target)) as connection:
                if storage == "incompatible":
                    connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, cash_balance_cents INTEGER)")
    before = target.read_bytes() if target.exists() else None
    with client.session_transaction() as stored:
        stored["user_id"] = 1
    response = client.get("/portfolio")
    assert response.status_code == 503
    assert "python -m flask --app app init-db" in response.text
    assert "cash-value" not in response.text and "holdings-empty" not in response.text
    assert str(target) not in response.text and "Traceback" not in response.text
    assert "no-store" in response.headers.get("Cache-Control", "")
    assert_notices(response)
    assert (target.read_bytes() if target.exists() else None) == before
    if storage == "missing":
        assert not target.parent.exists()


def test_query_failure_after_identity_lookup_is_safe(app, signed_client, user_id, monkeypatch):
    portfolio = importlib.import_module("portfolio")

    def broken_connection(**kwargs):
        assert g.user["id"] == user_id, "Identity lookup must have succeeded first"

        class BrokenConnection:
            def execute(self, *args):
                raise sqlite3.OperationalError("private-query-error /private/test-only.db")
        return BrokenConnection()

    monkeypatch.setattr(portfolio, "get_account_db", broken_connection)
    before = read_tables(app)
    response = signed_client.get("/portfolio")
    assert response.status_code == 503
    assert "private-query-error" not in response.text
    assert "cash-value" not in response.text and "holdings-empty" not in response.text
    assert read_tables(app) == before


def test_real_database_lock_returns_safe_error(app, signed_client, monkeypatch):
    before = read_tables(app)
    real_connect = sqlite3.connect

    def fast_connection(*args, **kwargs):
        kwargs.setdefault("timeout", 0.01)
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", fast_connection)
    with closing(real_connect(app.config["DATABASE"])) as locked:
        locked.execute("BEGIN EXCLUSIVE")
        try:
            response = signed_client.get("/portfolio")
        finally:
            locked.rollback()
    assert response.status_code == 503 and "database is locked" not in response.text
    assert read_tables(app) == before


def test_account_disappearing_between_guard_and_loader_clears_identity(app, signed_client, user_id, monkeypatch):
    portfolio = importlib.import_module("portfolio")
    original = portfolio.get_account_db

    def remove_after_guard(**kwargs):
        assert g.user["id"] == user_id
        execute_sql(app, "DELETE FROM users WHERE id = ?", (user_id,))
        return original(**kwargs)

    monkeypatch.setattr(portfolio, "get_account_db", remove_after_guard)
    assert_redirect(signed_client.get("/portfolio"), "/login", 302)
    with signed_client.session_transaction() as stored:
        assert "user_id" not in stored


@pytest.mark.parametrize("damage", ["negative_cash", "orphan_holding"])
def test_inconsistent_saved_data_is_not_silently_fabricated(app, signed_client, user_id, damage):
    add_holding(app, user_id)
    with closing(sqlite3.connect(app.config["DATABASE"])) as connection:
        with connection:
            if damage == "negative_cash":
                connection.execute("PRAGMA ignore_check_constraints = ON")
                connection.execute("UPDATE users SET cash_balance_cents = -1 WHERE id = ?", (user_id,))
            else:
                # This isolated connection intentionally omits foreign-key enforcement.
                connection.execute("DELETE FROM stocks WHERE symbol = 'ACME'")
    before = read_tables(app)
    response = signed_client.get("/portfolio")
    assert response.status_code == 503
    assert "cash-value" not in response.text and "holdings-empty" not in response.text
    assert read_tables(app) == before


def test_template_cookie_and_logs_do_not_receive_account_secrets(app, signed_client, user_id, caplog, capsys):
    contexts = []
    stored_hash = read_tables(app)["users"][0]["password_hash"]
    execute_sql(app, "UPDATE users SET cash_balance_cents = 987654321 WHERE id = ?", (user_id,))

    def observe(sender, template, context, **extra):
        contexts.append(context)

    with template_rendered.connected_to(observe, app):
        response = signed_client.get("/portfolio")
    assert response.status_code == 200
    assert stored_hash not in repr(contexts)
    with signed_client.session_transaction() as stored:
        assert set(stored) <= {"user_id", "csrf_token", "_permanent", "_flashes"}
        assert "cash_balance_cents" not in stored and "holdings" not in stored
    captured = capsys.readouterr()
    output = captured.out + captured.err + caplog.text
    assert "987654321" not in output and "$9,876,543.21" not in output
    assert stored_hash not in response.text + output


def test_page_boundaries_and_other_pages_remain_unchanged(app, signed_client, user_id):
    add_holding(app, user_id)
    page = PortfolioPage(signed_client.get("/portfolio").text)
    assert page.named("cash-value") == "$10,000.00"
    assert len(page.attributes("h1")) == 1 and len(page.attributes("main")) == 1
    assert not page.attributes("script")
    assert [form.get("action") for form in page.attributes("form")] == ["/logout"]
    assert "coming in week 5" not in page.text.lower()
    assert "does not display financial data" not in page.text.lower()
    assert "sample" in page.text.lower() and "total virtual value" in page.text.lower()
    assert not any(label in page.rows[0] for label in ["Price", "Cost basis", "Market value", "Profit/loss"])
    for path in ("/", "/stocks", "/history", "/leaderboard", "/learn"):
        html = signed_client.get(path).text
        assert "$10,000.00" not in html and 'id="cash-value"' not in html
        assert 'id="holdings-table"' not in html
    guest = app.test_client()
    assert_redirect(guest.get("/portfolio"), "/login", 302)
    registration = FormPage(guest.get("/register").text).text.lower()
    assert "cash display arrives in week 5" not in registration
    assert "portfolio" in registration


def test_saved_portfolio_survives_a_fresh_process(app, signed_client, user_id, tmp_path):
    project = copy_project(tmp_path / "project")
    execute_sql(app, "UPDATE users SET cash_balance_cents = 432100 WHERE id = ?", (user_id,))
    add_holding(app, user_id, "CEDAR", 4)
    before = read_tables(app)
    script = """
import json, sys
from app import app
data = json.load(sys.stdin)
app.config['DATABASE'] = data['database']
browser = app.test_client()
with browser.session_transaction() as stored:
    stored['user_id'] = data['user_id']
response = browser.get('/portfolio')
html = response.get_data(as_text=True)
print(json.dumps({'status': response.status_code, 'cash': '$4,321.00' in html,
                  'holdings': 'CEDAR' in html and 'Cedar Demo Company' in html}))
"""
    environment = clean_environment()
    environment["TRADESIM_SECRET_KEY"] = TEST_KEY
    result = subprocess.run([sys.executable, "-c", script], cwd=project, env=environment,
        input=json.dumps({"database": app.config["DATABASE"], "user_id": user_id}),
        text=True, capture_output=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"status": 200, "cash": True, "holdings": True}
    assert read_tables(app) == before
