"""Integration checks for approved spec 0002, written before the feature."""

from html.parser import HTMLParser

import pytest
from flask import url_for


PAGES = [
    ("/", "Home", "Welcome to TradeSim"),
    ("/stocks", "Stocks", "Stocks"),
    ("/portfolio", "Portfolio", "Portfolio"),
    ("/history", "History", "Transaction History"),
    ("/leaderboard", "Leaderboard", "Leaderboard"),
    ("/learn", "Learn", "Learn"),
]


class PageInfo(HTMLParser):
    """Collect the small set of HTML facts these tests need."""

    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.text = []
        self.headings = []
        self.title = ""
        self.navigation = []
        self.links = []
        self.in_navigation = False
        self.current_link = None
        self.text_tag = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.elements.append((tag, attributes))
        if tag == "nav" and attributes.get("aria-label") == "Main navigation":
            self.navigation.append(attributes)
            self.in_navigation = True
        if tag == "a" and self.in_navigation:
            self.current_link = {"text": "", **attributes}
            self.links.append(self.current_link)
        if tag in ("h1", "title"):
            self.text_tag = tag
            if tag == "h1":
                self.headings.append("")

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_navigation = False
        if tag == "a":
            self.current_link = None
        if tag == self.text_tag:
            self.text_tag = None

    def handle_data(self, data):
        self.text.append(data)
        if self.current_link is not None:
            self.current_link["text"] += data
        if self.text_tag == "h1":
            self.headings[-1] += data
        elif self.text_tag == "title":
            self.title += data

    def attributes_for(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]

    def normalized_text(self):
        # Collapse line breaks and extra spaces without changing the meaning.
        return " ".join(" ".join(self.text).split()).lower()


@pytest.mark.parametrize("path,label,heading", PAGES)
def test_page_identity_and_structure(signed_client, path, label, heading):
    """N-FR-1, N-FR-5, N-QR-1: each address returns the right page."""
    response = signed_client.get(path)
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    page = PageInfo(response.get_data(as_text=True))
    assert len(page.attributes_for("main")) == 1
    assert [text.strip() for text in page.headings] == [heading]
    assert "TradeSim" in page.title
    if path != "/":
        assert heading in page.title
    assert page.attributes_for("html")[0].get("lang") == "en"
    assert any(
        meta.get("name") == "viewport"
        and "width=device-width" in meta.get("content", "")
        for meta in page.attributes_for("meta")
    )


@pytest.mark.parametrize("path,label,heading", PAGES)
def test_navigation_links_reach_each_section(signed_client, path, label, heading):
    """N-FR-2/3: the actual links work from every page without JavaScript."""
    page = PageInfo(signed_client.get(path).get_data(as_text=True))
    assert len(page.navigation) == 1
    assert page.navigation[0].get("aria-label") == "Main navigation"
    assert [(link["text"].strip(), link.get("href")) for link in page.links] == [
        (page_label, page_path) for page_path, page_label, _ in PAGES
    ]
    for link, (_, _, expected_heading) in zip(page.links, PAGES):
        response = signed_client.get(link["href"])
        assert response.status_code == 200
        destination = PageInfo(response.get_data(as_text=True))
        assert [text.strip() for text in destination.headings] == [expected_heading]


@pytest.mark.parametrize("path,label,heading", PAGES)
def test_navigation_marks_only_the_current_page(signed_client, path, label, heading):
    """N-FR-4: assistive technology can identify the current section."""
    page = PageInfo(signed_client.get(path).get_data(as_text=True))
    current = [link for link in page.links if "aria-current" in link]
    assert len(current) == 1
    assert current[0]["aria-current"] == "page"
    assert current[0]["href"] == path
    assert current[0]["text"].strip() == label


@pytest.mark.parametrize("path,label,heading", PAGES)
def test_shared_notice_and_working_stylesheet(app, signed_client, path, label, heading):
    """N-FR-8/10: every page carries the notice and loads the shared CSS."""
    page = PageInfo(signed_client.get(path).get_data(as_text=True))
    text = page.normalized_text()
    assert "no real money and no real trades are involved" in text
    assert "educational use only; not financial advice." in text
    stylesheets = [
        link for link in page.attributes_for("link")
        if link.get("rel") == "stylesheet"
    ]
    assert len(stylesheets) == 1
    with app.test_request_context():
        assert stylesheets[0]["href"] == url_for("static", filename="style.css")
    response = signed_client.get(stylesheets[0]["href"])
    assert response.status_code == 200
    assert response.mimetype == "text/css"


def test_learn_introduces_the_approved_rule_based_method(signed_client):
    """T11-1 replaces the historical Learn-placeholder requirement."""
    page = PageInfo(signed_client.get('/learn').get_data(as_text=True))
    text = page.normalized_text()
    assert 'coming soon' not in text
    assert 'moving average' in text and 'rule-based' in text
    assert 'not a trained' in text and 'not predict' in text


def test_portfolio_is_a_private_data_view_not_a_placeholder(signed_client):
    page = PageInfo(signed_client.get("/portfolio").get_data(as_text=True))
    text = page.normalized_text()
    assert "studentone" in text and "virtual cash (usd)" in text
    assert "$10,000.00" in text and "you do not own any practice stocks yet." in text
    assert "does not display financial data" not in text
    assert "cash and holdings display is coming in week 5" not in text


@pytest.mark.parametrize("path", ["/portfolio", "/history"])
def test_private_navigation_requires_login_for_guests(client, path):
    """A-REGRESSION-1: replace anonymous access with explicit redirect checks."""
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


@pytest.mark.parametrize("path", ["/", "/stocks", "/leaderboard", "/learn", "/register", "/login"])
def test_guest_main_navigation_keeps_six_destinations(initialized_db, client, path):
    """A-UI-1: guest links remain available even when two require login."""
    response = client.get(path)
    assert response.status_code == 200
    page = PageInfo(response.get_data(as_text=True))
    assert [(link["text"].strip(), link.get("href")) for link in page.links] == [
        (label, destination) for destination, label, _ in PAGES
    ]
    assert len(page.navigation) == 1
