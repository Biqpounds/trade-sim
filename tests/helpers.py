"""Test-only tools: read forms and inspect disposable databases.

Nothing here supplies an application feature. These helpers let tests describe
requests clearly without repeating HTML parsing and database setup code.
"""

import os
import shutil
import sqlite3
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request


TEST_PASSWORD = "paper clouds over quiet hills"
HASH_METHOD = "pbkdf2:sha256:1000000"
TEST_KEY = "classroom-test-key-not-for-real-use-0004"
TABLES = ("users", "stocks", "stock_quotes", "holdings", "transactions")
PROJECT = Path(__file__).resolve().parents[1]


class FormPage(HTMLParser):
    """Read the HTML facts we test; do not require an extra parser package."""

    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.text_parts = []
        self.labels = []
        self.current_label = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.elements.append((tag, attributes))
        if tag == "label":
            self.current_label = {**attributes, "text": ""}
            self.labels.append(self.current_label)

    def handle_endtag(self, tag):
        if tag == "label":
            self.current_label = None

    def handle_data(self, text):
        self.text_parts.append(text)
        if self.current_label is not None:
            self.current_label["text"] += text

    @property
    def text(self):
        return " ".join(" ".join(self.text_parts).split())

    def attributes(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]

    def field(self, name):
        matches = [attrs for attrs in self.attributes("input") if attrs.get("name") == name]
        assert len(matches) == 1, f"Expected one input named {name}"
        return matches[0]


def get_token(client, path="/login", **options):
    """Use the real form and the same client's cookies, just like a browser."""
    response = client.get(path, **options)
    assert response.status_code == 200, f"GET {path} must show a form before submission"
    field = FormPage(response.get_data(as_text=True)).field("csrf_token")
    assert field.get("type") == "hidden"
    assert field.get("value"), "The form needs a nonempty CSRF token"
    return field["value"]


def register(client, username="StudentOne", password=TEST_PASSWORD, **options):
    data = {
        "username": username,
        "password": password,
        "confirm_password": password,
        "csrf_token": get_token(client, "/register"),
    }
    data.update(options.pop("fields", {}))
    return client.post("/register", data=data, **options)


def login(client, username="StudentOne", password=TEST_PASSWORD, **options):
    return client.post("/login", data={
        "username": username, "password": password,
        "csrf_token": get_token(client, "/login"),
    }, **options)


def logout(client):
    return client.post("/logout", data={"csrf_token": get_token(client, "/portfolio")})


def post_encoded_form(client, path, body, with_length=True):
    """Send a known-length form or a genuinely length-unknown WSGI stream."""
    content_type = "application/x-www-form-urlencoded"
    if with_length:
        return client.post(path, data=body, content_type=content_type)
    with closing(EnvironBuilder(path=path, method="POST", data=body, content_type=content_type)) as builder:
        environ = builder.get_environ()
        environ.pop("CONTENT_LENGTH", None)
        environ["wsgi.input_terminated"] = True
        # Pass a Request, not a dict: rebuilding from a dict can infer a length
        # from BytesIO and discard the streaming flag, defeating this test.
        return client.open(Request(environ))


def assert_redirect(response, path, status=303):
    assert response.status_code == status
    target = urlsplit(response.headers["Location"])
    assert not target.scheme and not target.netloc, "Redirect must stay inside TradeSim"
    assert target.path == path
    assert not target.query and not target.fragment


def assert_notices(response):
    text = FormPage(response.get_data(as_text=True)).text.lower()
    assert "no real money and no real trades are involved" in text
    assert "educational use only; not financial advice" in text


def read_tables(app):
    """Read only the configured, already-created temporary test database."""
    path = Path(app.config["DATABASE"]).resolve()
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        # Table identifiers are fixed test constants, never submitted input.
        return {table: [dict(row) for row in connection.execute(
            f"SELECT * FROM {table} ORDER BY 1"
        )] for table in TABLES}


def execute_sql(app, statement, parameters=()):
    """Arrange a test-only record/failure and close the connection reliably."""
    path = Path(app.config["DATABASE"]).resolve()
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            return connection.execute(statement, parameters).lastrowid


def clean_environment():
    environment = os.environ.copy()
    environment.pop("TRADESIM_SECRET_KEY", None)
    # Older subprocess scenarios deliberately exercise the fictional sample app.
    environment['TRADESIM_MARKET_MODE'] = 'sample'
    return environment


def copy_project(destination):
    """A subprocess import must never fall back to the student's database."""
    destination.mkdir()
    for name in ("app.py", "database.py", "schema.sql", "auth.py", "security.py", "portfolio.py", "market.py", "trading.py", "history.py", "valuation.py", "leaderboard.py", "trends.py", "insights.py", "market_storage.py", "market_provider.py", "market_refresh.py", "market_online.py"):
        source = PROJECT / name
        if source.exists():
            shutil.copy2(source, destination / name)
    for name in ("templates", "static"):
        shutil.copytree(PROJECT / name, destination / name)
    if (PROJECT / "data").exists():
        shutil.copytree(PROJECT / "data", destination / "data")
    return destination
