"""Account validation, persistence, and routes for the Week 4 increment."""

import re
import secrets
import sqlite3
from functools import lru_cache, wraps

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import DatabaseSetupError, check_schema, expected_definitions, get_db, schema_statements
from security import csrf_token, validate_csrf


bp = Blueprint("auth", __name__)
STARTING_CASH_CENTS = 1000000
HASH_METHOD = "pbkdf2:sha256:1000000"
STORAGE_ERRORS = (sqlite3.Error, OSError, DatabaseSetupError)


class UsernameUnavailable(Exception):
    """Only the username uniqueness constraint caused this registration failure."""


def normalize_username(value):
    """Remove surrounding whitespace without changing display capitalization."""
    return value.strip()


def valid_username(value):
    """Validate an already-normalized ASCII nickname."""
    return re.fullmatch(r"[A-Za-z0-9_]{3,30}", value) is not None


def valid_password(value):
    """Check characters without changing, trimming, or truncating the password."""
    return (15 <= len(value) <= 128 and bool(value.strip())
            and not any(ord(character) < 32 or ord(character) == 127 for character in value))


def validate_registration(username, password, confirmation):
    """Return field errors without touching a session or database."""
    errors = {}
    if not valid_username(username):
        errors["username"] = "Use 3–30 letters A–Z, digits, or underscores; no internal spaces."
    if not valid_password(password):
        errors["password"] = "Use 15–128 characters, not only spaces, and no control characters."
    if not confirmation or password != confirmation:
        errors["confirm_password"] = "Enter exactly the same password in both fields."
    return errors


def get_account_db(read_only=True):
    """Require existing, compatible storage; never initialize it on a request."""
    try:
        connection = get_db(read_only=read_only)
        check_schema(connection, expected_definitions(schema_statements()), require_all=True)
        return connection
    except STORAGE_ERRORS:
        abort(503)


def create_account(username, password):
    """Insert one already-validated account and its one-time virtual cash."""
    hashed = generate_password_hash(password, method=HASH_METHOD, salt_length=16)
    connection = get_account_db(read_only=False)
    try:
        # Both the account and starting cash commit together or roll back together.
        with connection:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash, cash_balance_cents) VALUES (?, ?, ?)",
                (username, hashed, STARTING_CASH_CENTS),
            )
        return cursor.lastrowid
    except sqlite3.IntegrityError as error:
        # Other constraints or triggers are storage errors, not duplicate names.
        if str(error) == "UNIQUE constraint failed: users.username":
            raise UsernameUnavailable() from None
        abort(503)
    except STORAGE_ERRORS:
        abort(503)


@lru_cache(maxsize=1)
def dummy_password_hash():
    """Prepare comparable password work for unknown names, once per process."""
    return generate_password_hash(secrets.token_hex(32), method=HASH_METHOD, salt_length=16)


def authenticate(username, password):
    """Return a verified ID or None; signing in never writes to the database."""
    if not valid_username(username) or not valid_password(password):
        return None
    try:
        user = get_account_db().execute(
            "SELECT id, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
    except STORAGE_ERRORS:
        abort(503)
    if user is None:
        check_password_hash(dummy_password_hash(), password)
        return None
    stored_hash = user["password_hash"]
    # This increment creates only this exact method. Reject damaged or foreign
    # hash formats before asking the library to perform their instructions.
    pattern = re.escape(HASH_METHOD) + r"\$[A-Za-z0-9]{16,}\$[0-9a-f]{64}"
    if not isinstance(stored_hash, str) or not re.fullmatch(pattern, stored_hash):
        return None
    try:
        return user["id"] if check_password_hash(stored_hash, password) else None
    except (ValueError, TypeError, AttributeError):
        return None


@bp.before_app_request
def load_logged_in_user():
    """Resolve identity afresh, loading only the ID and display name."""
    g.user = None
    # Logout must work during a database outage. Routing errors must also render
    # without doing another lookup that could hide the original error.
    if request.endpoint in ("auth.logout", "static") or request.routing_exception is not None:
        return
    if "user_id" not in session:
        return
    identifier = session["user_id"]
    # bool is an int subclass; SQLite IDs must also fit in a signed 64-bit value.
    if type(identifier) is not int or not 0 < identifier <= 2 ** 63 - 1:
        session.clear()
        return
    try:
        g.user = get_account_db().execute(
            "SELECT id, username FROM users WHERE id = ?", (identifier,)
        ).fetchone()
    except STORAGE_ERRORS:
        abort(503)
    if g.user is None:
        session.clear()


def login_required(view):
    """Require a verified identity before running a private page function."""
    @wraps(view)
    def protected_view(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return protected_view


@bp.route("/register", methods=["GET", "POST"])
def register():
    """Create an account, then ask the student to log in separately."""
    errors = {}
    username = ""
    if request.method == "POST":
        validate_csrf()
        if g.user is not None:
            return redirect(url_for("portfolio"), code=303)
        username = normalize_username(request.form.get("username", ""))
        password = request.form.get("password", "")
        confirmation = request.form.get("confirm_password", "")
        errors = validate_registration(username, password, confirmation)
        if not errors:
            try:
                create_account(username, password)
            except UsernameUnavailable:
                errors["username"] = "That username is unavailable. Choose another."
            else:
                session.clear()
                csrf_token()
                flash("Account created. Log in with your practice username and password.")
                return redirect(url_for("auth.login"), code=303)
    elif g.user is not None:
        return redirect(url_for("portfolio"))
    return render_template("auth/register.html", errors=errors, username=username[:128]), 400 if errors else 200


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Verify credentials before replacing the browser's session identity."""
    error = None
    username = ""
    if request.method == "POST":
        validate_csrf()
        if g.user is not None:
            return redirect(url_for("portfolio"), code=303)
        username = normalize_username(request.form.get("username", ""))
        identifier = authenticate(username, request.form.get("password", ""))
        if identifier is not None:
            session.clear()
            session["user_id"] = identifier
            session.permanent = True
            csrf_token()
            return redirect(url_for("portfolio"), code=303)
        error = "Invalid username or password."
    elif g.user is not None:
        return redirect(url_for("portfolio"))
    return render_template("auth/login.html", error=error, username=username[:128]), 400 if error else 200


@bp.post("/logout")
def logout():
    """Clear this browser's entire session without needing account storage."""
    validate_csrf()
    session.clear()
    return redirect(url_for("home"), code=303)
