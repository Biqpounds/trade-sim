"""Shared safeguards for TradeSim's local classroom account forms."""

import os
import re
import secrets
from datetime import timedelta
from io import BytesIO

from flask import abort, render_template, request, session
from werkzeug.exceptions import HTTPException


BODY_LIMIT = 16384
TOKEN_PATTERN = re.compile(r"[0-9a-f]{64}")


def load_secret_key():
    """Keep an explicit key, or generate a process-local key without saving it."""
    configured = os.environ.get("TRADESIM_SECRET_KEY")
    if configured is not None:
        if len(configured) < 32:
            raise ValueError("TRADESIM_SECRET_KEY must contain at least 32 characters.")
        return configured
    return secrets.token_hex(32)


def csrf_token():
    """Reuse a form token only within the current browser session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf():
    """Reject a form that cannot prove it belongs to this browser session."""
    submitted = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    # Check ASCII format first: compare_digest does not accept Unicode strings.
    if (not isinstance(expected, str)
            or not TOKEN_PATTERN.fullmatch(expected)
            or not TOKEN_PATTERN.fullmatch(submitted)
            or not secrets.compare_digest(submitted, expected)):
        abort(400)


def check_body_size():
    """Check the entire bounded body before any account action can happen."""
    length = request.content_length
    if length is not None:
        if length > BODY_LIMIT:
            abort(413)
        return
    if not request.environ.get("wsgi.input_terminated"):
        return

    # This Flask version can silently truncate a length-unknown form. Read one
    # extra byte to distinguish an exactly-full form from an oversized one.
    stream = request.environ["wsgi.input"]
    body = bytearray()
    while len(body) <= BODY_LIMIT:
        chunk = stream.read(BODY_LIMIT + 1 - len(body))
        if not chunk:
            break
        body.extend(chunk)
    if len(body) > BODY_LIMIT:
        abort(413)
    # Replay the accepted bytes so normal Flask form parsing can still use them.
    request.environ["wsgi.input"] = BytesIO(body)
    request.environ["CONTENT_LENGTH"] = str(len(body))
    request.environ.pop("wsgi.input_terminated", None)
    request.__dict__.pop("content_length", None)


def safe_http_error(error):
    """Show fixed messages, never database exceptions or submitted values."""
    messages = {
        400: ("Please reopen the form", "This form could not be accepted. Reopen the form and try again."),
        404: ("Page not found", "That page is not available. Use the navigation to choose a page."),
        405: ("Use the correct form", "This address does not accept that action. Use the site's form button."),
        413: ("Form is too large", "This request exceeds the 16 KiB limit. Reopen the form and try again with less text."),
        500: ("Something went wrong", "This page could not be completed. Please reopen it and try again."),
        503: ("Account storage is unavailable", "We could not safely access account storage. No account action was completed."),
    }
    title, message = messages.get(error.code, ("Request could not be completed", "Please try again later."))
    # Starting from the original response preserves status and headers like Allow.
    response = error.get_response()
    response.set_data(render_template("error.html", page_title=title,
                                     message=message, status=error.code))
    response.content_type = "text/html; charset=utf-8"
    return response


def no_store_html(response):
    """Keep private HTML fresh and apply simple browser response protections."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store"
    return response


def configure_security(app):
    """Install protections once, before account request handlers are registered."""
    app.config.update(
        SECRET_KEY=load_secret_key(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # Loopback HTTP only; set True for HTTPS.
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_REFRESH_EACH_REQUEST=True,
        MAX_CONTENT_LENGTH=BODY_LIMIT,
    )
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.before_request(check_body_size)
    app.after_request(no_store_html)
    app.register_error_handler(HTTPException, safe_http_error)
