"""Tests for approved specification 0001: TradeSim foundation."""

import re


def get_page_text(response):
    """Return the response body as lowercase text for content checks."""
    return response.get_data(as_text=True).lower()


def test_homepage_returns_successful_html_response(client):
    """FR-1 and FR-2: the home route returns a successful HTML page."""
    response = client.get("/")

    assert response.status_code == 200
    assert response.mimetype == "text/html"


def test_homepage_has_one_primary_tradesim_heading(client):
    """FR-3 and QR-3: the page has one primary heading naming TradeSim."""
    response = client.get("/")
    headings = re.findall(r"<h1[^>]*>(.*?)</h1>", response.get_data(as_text=True), re.DOTALL)

    assert len(headings) == 1
    assert "tradesim" in headings[0].lower()


def test_homepage_explains_practice_only_boundary(client):
    """FR-4, FR-5, and SR-3: the safety boundary is visible in page text."""
    response = client.get("/")
    page_text = get_page_text(response)

    assert "practice-only" in page_text
    assert "no real money and no real trades" in page_text


def test_homepage_describes_upcoming_learning_features(client):
    """FR-6: the landing page names the project features still to come."""
    response = client.get("/")
    page_text = get_page_text(response)

    assert "portfolio tools" in page_text
    assert "mock trading" in page_text
    assert "educational market insights" in page_text


def test_homepage_declares_language_and_viewport(client):
    """FR-7: the page declares English and supports narrow screens."""
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert re.search(r'<html[^>]+lang="en"', html)
    assert re.search(r'<meta[^>]+name="viewport"[^>]+width=device-width', html)


def test_homepage_links_to_retrievable_stylesheet(client):
    """FR-8: Flask generates a working URL for the page stylesheet."""
    response = client.get("/")
    html = response.get_data(as_text=True)
    stylesheet_match = re.search(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', html)

    assert stylesheet_match is not None

    stylesheet_response = client.get(stylesheet_match.group(1))
    assert stylesheet_response.status_code == 200
    assert stylesheet_response.mimetype == "text/css"


def test_homepage_uses_safe_educational_language(client):
    """SR-1 and SR-2: the landing copy is not financial advice or a real trade."""
    response = client.get("/")
    page_text = get_page_text(response)
    prohibited_phrases = (
        "buy this stock",
        "sell this stock",
        "guaranteed return",
        "real brokerage order",
    )

    for phrase in prohibited_phrases:
        assert phrase not in page_text
