"""Small checks of the test tools themselves, not substitutes for app tests."""

from urllib.parse import urlencode

import pytest
from flask import Flask, request

from helpers import FormPage, assert_redirect, execute_sql, get_token, post_encoded_form, read_tables


def test_form_reader_preserves_text_and_finds_label_and_escaped_value():
    page = FormPage('<label for="name">Choose <span>a nickname</span></label>'
                    '<input id="name" name="username" value="&lt;unsafe&gt;">'
                    '<input type="hidden" name="csrf_token" value="test-token">')
    assert page.labels == [{"for": "name", "text": "Choose a nickname"}]
    assert page.field("username")["value"] == "<unsafe>"
    assert page.field("csrf_token")["value"] == "test-token"
    assert not page.attributes("unsafe")


def test_form_reader_rejects_missing_or_ambiguous_inputs():
    with pytest.raises(AssertionError):
        FormPage("<p>No form here</p>").field("csrf_token")
    with pytest.raises(AssertionError):
        FormPage('<input name="csrf_token"><input name="csrf_token">').field("csrf_token")


def test_token_helper_reads_html_and_reuses_client_cookies():
    # This tiny stand-in checks the test tool only. Account tests use TradeSim.
    from flask import make_response
    probe = Flask("test-helper-probe")

    @probe.get("/form")
    def form():
        response = make_response('<input type="hidden" name="csrf_token" value="test-token">')
        response.set_cookie("probe", "present")
        return response

    browser = probe.test_client()
    assert get_token(browser, "/form") == "test-token"
    assert browser.get_cookie("probe").value == "present"


@pytest.mark.parametrize("with_length", [True, False])
def test_stream_fixture_preserves_actual_body_length_and_cookies(with_length):
    """Validate the request shape; don't assume the library rejects a stream."""
    probe = Flask("request-shape-probe")

    @probe.post("/read-form")
    def read_form():
        # This controlled test reads its tiny fixed payload to measure what the
        # helper sent, without Flask's form parser changing or truncating it.
        body = request.environ["wsgi.input"].read(32768)
        return {"content_length": request.content_length, "received": len(body),
                "terminated": request.environ.get("wsgi.input_terminated"),
                "cookie": request.cookies.get("probe")}

    browser = probe.test_client()
    browser.set_cookie("probe", "present")
    encoded = urlencode({"padding": "x" * 16385}).encode()
    response = post_encoded_form(browser, "/read-form", encoded, with_length)
    assert response.status_code == 200
    assert response.json["received"] == len(encoded) > 16384
    assert response.json["content_length"] == (len(encoded) if with_length else None)
    assert response.json["cookie"] == "present"
    if not with_length:
        assert response.json["terminated"] is True


def test_known_length_request_is_rejected_by_flasks_configured_limit():
    probe = Flask("known-size-limit-probe")
    probe.config["MAX_CONTENT_LENGTH"] = 16384

    @probe.post("/read-form")
    def read_form():
        return {"field_count": len(request.form)}

    response = post_encoded_form(probe.test_client(), "/read-form", b"padding=" + b"x" * 16385)
    assert response.status_code == 413


def test_data_helpers_use_the_fixture_database_and_persist_committed_rows(app, initialized_db):
    before = read_tables(app)
    identifier = execute_sql(app,
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        ("HelperStudent", "test-only-not-used-for-login"))
    after = read_tables(app)
    assert after["users"][0]["id"] == identifier
    assert after["users"][0]["username"] == "HelperStudent"
    assert before["users"] == []
    assert before["stocks"] == after["stocks"]


def test_redirect_helper_rejects_external_destinations_and_wrong_status():
    from flask import Response
    assert_redirect(Response(status=303, headers={"Location": "/portfolio"}), "/portfolio")
    with pytest.raises(AssertionError):
        assert_redirect(Response(status=303, headers={"Location": "https://example.invalid/portfolio"}), "/portfolio")
    with pytest.raises(AssertionError):
        assert_redirect(Response(status=200, headers={"Location": "/portfolio"}), "/portfolio")
