"""Shared pytest setup for TradeSim tests."""

import os
from unittest.mock import patch

import pytest
from werkzeug.security import generate_password_hash

from helpers import HASH_METHOD, TEST_KEY, TEST_PASSWORD, execute_sql

# Do not let a developer's shell key decide whether tests can import the app.
# Startup configuration (including bad keys) has separate subprocess tests.
with patch.dict(os.environ, {"TRADESIM_SECRET_KEY": TEST_KEY}):
    from app import app as flask_app


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """Keep every test's data separate and restore configuration afterward."""
    monkeypatch.setitem(flask_app.config, "TESTING", True)
    # The original suite verifies the preserved fictional classroom mode.
    monkeypatch.setitem(flask_app.config, "MARKET_MODE", "sample")
    monkeypatch.setitem(flask_app.config, "DATABASE", str(tmp_path / "data" / "tradesim.db"))
    # A test-only key permits fixture cookies even before auth is implemented.
    # Actual startup-key behavior is tested separately in isolated processes.
    monkeypatch.setitem(flask_app.config, "SECRET_KEY", TEST_KEY)
    yield flask_app


@pytest.fixture()
def client(app):
    """Provide a pretend browser that can request Flask routes."""
    return app.test_client()


@pytest.fixture()
def initialized_db(app):
    """Opt in to storage; missing-database tests must NOT request this fixture."""
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    return app


@pytest.fixture(scope="session")
def password_hash():
    """Reuse a real full-strength hash only when hashing isn't being tested."""
    return generate_password_hash(TEST_PASSWORD, method=HASH_METHOD, salt_length=16)


@pytest.fixture()
def create_user(initialized_db, password_hash):
    """Insert a prepared account only in this test's isolated database."""
    def create(username="StudentOne", balance=1000000, stored_hash=None):
        return execute_sql(initialized_db,
            "INSERT INTO users (username, password_hash, cash_balance_cents) VALUES (?, ?, ?)",
            (username, password_hash if stored_hash is None else stored_hash, balance),
        )
    return create


@pytest.fixture()
def user_id(create_user):
    return create_user()


@pytest.fixture()
def signed_client(client, user_id):
    """Arrange identity for page tests; separate tests verify real login."""
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session.permanent = True
    return client
