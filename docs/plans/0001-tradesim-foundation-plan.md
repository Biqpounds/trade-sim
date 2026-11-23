# TradeSim Foundation — Implementation and Test Plan

**Status:** Technical verification complete — learner checkpoint pending  
**Spec:** [0001-tradesim-foundation.md](../specs/0001-tradesim-foundation.md)  
**Increment:** 0001  
**Last updated:** 2026-10-19

## 1. Purpose of this plan

This plan explains how we will verify the approved Week 1 foundation specification before changing application code. The landing-page code already exists, but under the new Spec-Driven Development workflow it is treated as an **unverified baseline**. We will first define and run tests that prove whether it meets the approved specification.

No application feature, template, stylesheet, or test is created by this plan. Those changes belong to the next two phases:

1. **Testing:** write and run the planned pytest tests.
2. **Implementation:** only after the tests exist and have been run, make the smallest necessary code changes to satisfy any failing test.

## 2. What we expect to keep

If the verification tests pass, the existing simple structure should remain:

```text
app.py                    Flask app and home route
templates/index.html      landing-page structure and text
static/style.css          landing-page presentation
tests/                    pytest tests to be added in the Testing phase
```

This keeps Week 1 small and understandable. No accounts, database, stock data, trading forms, or AI integration will be introduced in this increment.

## 3. Test strategy

### 3.1 Test tool and level

We will use **pytest**, a Python testing tool. The tests will use Flask's built-in **test client**, which acts like a tiny pretend browser. It can request a page from the application without starting a real web server or opening a browser window.

These are integration-style route tests: each test checks that Flask, the route, the template, and static file serving work together.

### 3.2 Planned test files

| Planned file | Responsibility |
| --- | --- |
| `requirements-dev.txt` | Lists pytest as a development-only tool, separate from the app's runtime requirement. |
| `tests/conftest.py` | Creates a Flask test client configured for safe testing. |
| `tests/test_homepage.py` | Checks the home route, visible content, safety wording, HTML metadata, and stylesheet response. |

### 3.3 Test rules

- Tests must not make network requests.
- Tests must not create accounts, database files, or later-roadmap features.
- Tests must be independent: each one should pass when run alone or with the complete suite.
- Tests must describe behavior from the approved specification, not internal implementation details that could change later.

## 4. Requirement-to-test mapping

| Spec requirement | Planned test | Expected evidence |
| --- | --- | --- |
| FR-1, FR-2 | `test_homepage_returns_successful_html_response` | `GET /` returns HTTP 200 and an HTML response type. |
| FR-3, QR-3 | `test_homepage_has_one_primary_tradesim_heading` | Response contains one `h1` and its text includes `TradeSim`. |
| FR-4, FR-5, SR-3 | `test_homepage_explains_practice_only_boundary` | Response includes practice-only language and the visible “No real money and no real trades” statement. |
| FR-6 | `test_homepage_describes_upcoming_learning_features` | Response includes portfolio tools, mock trading, and educational market insights. |
| FR-7 | `test_homepage_declares_language_and_viewport` | Response has `lang="en"` and a responsive viewport meta tag. |
| FR-8 | `test_homepage_links_to_retrievable_stylesheet` | HTML includes a Flask static stylesheet URL; requesting that URL returns HTTP 200 and CSS content. |
| SR-1, SR-2 | `test_homepage_uses_safe_educational_language` | Page text does not contain an instruction to buy/sell, a real-trading claim, or a return guarantee. |
| QR-4 | Manual responsive check | At a 320px browser width, the welcome content is readable and does not create page-level horizontal scrolling. |
| QR-5 | Test environment check | Pytest runs against the Flask version already pinned in `requirements.txt`. |

## 5. Planned test details

### A. Homepage response test

**Idea:** Ask the test client for `/`.

**Check:** The server says “success” using status code 200 and says the result is HTML.

**Why it matters:** It proves the first path from browser request to Flask route to template is working.

### B. Primary-heading test

**Idea:** Read the returned HTML and count the opening `h1` tags.

**Check:** There is exactly one main heading, and it identifies TradeSim.

**Why it matters:** A single main heading helps both people and screen readers understand the page topic.

### C. Safety-boundary test

**Idea:** Search the page's text for the practice-only and no-real-money statements.

**Check:** Both messages are present in the initial page response.

**Why it matters:** A user must never mistake TradeSim for a real brokerage application.

### D. Upcoming-capabilities test

**Idea:** Search returned text for the three planned learning features.

**Check:** Portfolio tools, mock trading, and educational market insights are all named.

**Why it matters:** The landing page should explain where the class project is going without falsely claiming those features are already built.

### E. HTML metadata test

**Idea:** Inspect the opening HTML tag and the `<meta name="viewport">` tag.

**Check:** The page declares English and includes a mobile-friendly viewport setting.

**Why it matters:** Metadata is small but important information for browsers and accessibility tools.

### F. Stylesheet test

**Idea:** Find the stylesheet URL in the HTML, then ask the same test client for that URL.

**Check:** The URL uses Flask's static route and returns HTTP 200 CSS.

**Why it matters:** This tests both the template link and Flask static-file delivery.

### G. Safe-language test

**Idea:** Check the landing-page copy against a small list of phrases that must not appear, such as “buy this stock,” “guaranteed return,” or “real brokerage order.”

**Check:** No prohibited phrase appears.

**Why it matters:** This is a simple guardrail against accidentally turning educational copy into financial advice.

### H. Manual mobile check

**Idea:** Open the local page in a browser and narrow it to 320 CSS pixels.

**Check:** Text wraps, content remains visible, and the page does not require horizontal scrolling.

**Why it matters:** Automated text tests cannot fully judge visual layout. A brief manual check teaches an important part of web development.

## 6. Implementation plan after tests are written

The following sequence will happen only after you authorize the Testing phase and the planned tests are created.

1. Add pytest as a development dependency and create the safe Flask test-client fixture.
2. Write the seven automated tests listed above.
3. Run `pytest -q` and record the results.
4. Compare any failure to the approved specification—not to a personal preference.
5. If a test fails, change only the smallest relevant file:
   - `app.py` for route or response behavior;
   - `templates/index.html` for page content or metadata;
   - `static/style.css` for responsive layout.
6. Run the complete test suite again until it passes.
7. Complete the manual 320px browser check.
8. Update the spec's verification record with the final test command and outcome.

## 7. Expected implementation size

The expected code addition is deliberately small:

- One development dependency file.
- One test fixture file.
- One test module with about seven readable tests.
- Zero application changes if the existing baseline already passes.

If an application change is necessary, it should be a short correction directly tied to a failed approved requirement.

## 8. Definition of done

Increment 0001 is ready to close when:

1. Every planned automated test exists and passes with `pytest -q`.
2. The manual 320px check passes.
3. No feature outside the approved specification has been added.
4. Any implementation change is traceable to a specific spec requirement and failing test.
5. The project owner can explain what a route, template, stylesheet, test client, assertion, and HTTP 200 status mean.

## 9. Approval gate

Approve this plan to begin the **Testing** phase. Approval authorizes writing and running pytest tests only; it does not yet authorize changes to `app.py`, templates, or styles.

- Approved by: Project owner
- Date: 2026-10-19
- Notes / requested changes: Approved as written.

## 10. Testing record

**Date:** 2026-10-19  
**Command:** `.venv/bin/python -m pytest -q`  
**Outcome:** `7 passed` in `0.07s`.

The current foundation implementation passed every planned automated check. No application implementation change has been made during the Testing phase.

## 11. Implementation authorization

Authorize the Implementation phase to finalize this increment. Because all tests passed, no change to `app.py`, `templates/index.html`, or `static/style.css` is expected. The Implementation phase will record the completed verification in the approved specification and perform the planned manual narrow-screen check.

- Authorized by: Project owner, through the request to execute the project and the subsequent agreement to continue.
- Date: 2026-10-19
- Notes / requested changes: Continue the existing SDD sequence with the approved foundation first. This record does not approve specifications for later features.

## 12. Implementation and verification outcome

- Existing application code needed no correction after verification.
- Final test run: `.venv/bin/python -m pytest -q` → **7 passed in 0.06s**.
- Browser inspection at **320 × 568**: page width **320**, readable content, and disclaimer fully visible without scrolling.
- Browser inspection at the restored **598 × 898** viewport: no horizontal overflow and disclaimer fully visible.
- No later feature was implemented. The next feature is described in a separate draft specification.
- Detailed evidence and limitations appear in [spec 0001's verification record](../specs/0001-tradesim-foundation.md#11-verification-record).
- Definition-of-done items 1–4 are satisfied. Item 5, the learner's own explanation, remains a learning checkpoint in [the Week 1 walkthrough](../lessons/0001-foundation-walkthrough.md).
