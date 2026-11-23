# TradeSim Foundation Specification

**Status:** Approved — technical verification complete; learner checkpoint pending  
**Increment:** 0001  
**Owner:** TradeSim project team  
**Last updated:** 2026-10-19

## 1. Purpose

TradeSim is an educational, practice-only stock-trading simulator for a 16-week AI Programming class. This first increment delivers a clear, accessible landing page that establishes the product's purpose and safety boundary before accounts, market data, portfolios, or trading workflows are introduced.

## 2. Scope

### In scope

- A Flask application with a `GET /` route.
- A rendered HTML landing page for the TradeSim project.
- A responsive visual presentation suitable for desktop and narrow mobile screens.
- Clear copy that identifies the site as a practice-only stock-trading simulator.
- Clear disclosure that no real money and no real trades are involved.
- A short indication of planned educational capabilities: portfolio tools, mock trading, and educational market insights.

### Out of scope

- User accounts, authentication, sessions, or password storage.
- Persistent storage, SQLite schema, migrations, or seed data.
- Stock quotes, external market-data services, or scheduled data collection.
- Buy or sell forms, order execution, portfolio calculations, transaction history, or leaderboards.
- Personalized financial recommendations or financial advice.
- AI model/API integration.
- Production deployment, analytics, email, payments, or real-money brokerage connectivity.

## 3. Users and user stories

### Learner

As a learner, I want to open TradeSim and immediately understand that it is a safe practice environment, so that I do not mistake it for a real trading service.

### Instructor

As an instructor, I want a small, readable Flask example with a visible working result, so that it can serve as a Week 1 learning checkpoint.

## 4. Functional requirements

| ID | Requirement |
| --- | --- |
| FR-1 | The application shall expose a `GET /` endpoint. |
| FR-2 | A successful `GET /` response shall return HTTP 200 and HTML. |
| FR-3 | The page shall display the project name, `TradeSim`, as its primary heading. |
| FR-4 | The page shall describe TradeSim as a practice-only stock-trading simulator. |
| FR-5 | The page shall explicitly state that real money and real trades are not involved. |
| FR-6 | The page shall present the forthcoming capabilities: portfolio tools, mock trading, and educational market insights. |
| FR-7 | The document shall declare English as its language and include viewport metadata for responsive rendering. |
| FR-8 | The rendered page shall load its styles through Flask's static-file URL generation. |

## 5. Safety and content requirements

| ID | Requirement |
| --- | --- |
| SR-1 | The application shall not submit, route, or simulate any real brokerage order. |
| SR-2 | The landing-page copy shall not contain personalized investment advice, recommendations to buy or sell securities, or performance promises. |
| SR-3 | The practice-only disclaimer shall be visible without requiring interaction, scrolling, or a modal dialog. |

## 6. Quality requirements

| ID | Requirement |
| --- | --- |
| QR-1 | The route and view function shall be small enough for an introductory Flask learner to follow. |
| QR-2 | Templates and static styles shall live in Flask's conventional `templates/` and `static/` directories. |
| QR-3 | The primary content shall use semantic HTML: a `main` landmark and a single level-one heading. |
| QR-4 | The layout shall remain usable at a viewport width of 320 CSS pixels without horizontal scrolling caused by the welcome card. |
| QR-5 | The implementation shall remain compatible with the Flask version pinned in `requirements.txt`. |

## 7. Acceptance criteria

This increment is complete only when all of the following are true:

1. Starting the Flask application and requesting `/` returns HTTP 200.
2. The response includes a single visible `h1` containing `Welcome to TradeSim` (or an equivalent primary heading containing `TradeSim`).
3. The response includes the phrases conveying both "practice-only" and "No real money and no real trades" (case-insensitive, allowing surrounding punctuation).
4. The response identifies portfolio tools, mock trading, and educational market insights as upcoming capabilities.
5. The response includes a stylesheet URL generated from the Flask static endpoint and that stylesheet is retrievable with HTTP 200.
6. Automated pytest coverage verifies requirements 1–5 without reaching an external network service.
7. No tests or application code for later roadmap milestones are introduced as part of this increment.

## 8. Constraints and assumptions

- The project remains a local educational application for this increment.
- Python and Flask are the only runtime dependencies required for the landing page.
- All prices, trades, and account behavior remain intentionally absent until separately specified and approved.
- Future increments must receive their own approved specification before planning, test creation, or implementation begins.

## 9. Verification approach (non-executable)

After this specification is approved, verification will be defined in pytest before any implementation change. At minimum, tests will use Flask's test client to check the landing page status, rendered content, and the referenced static stylesheet. Visual responsiveness will be checked against the CSS layout rules and, if the layout changes, with a browser viewport check.

## 10. Approval record

Approval authorizes the next SDD phase only: an implementation and test plan. It does **not** authorize test or application-code change



s yet.

- Approved by: Project owner
- Date: 2026-10-19
- Notes / requested changes: Approved as written.

## 11. Verification record

**Date:** 2026-10-19

Implementation-stage verification followed the previously defined and run tests. The existing app satisfied the checks, so no application-code changes were needed.

| Check | Result and evidence |
| --- | --- |
| Automated integration tests | `.venv/bin/python -m pytest -q`: **7 passed in 0.06s**. Tests use Flask's local test client. |
| Phone layout, QR-4 | Browser viewport **320 × 568 CSS pixels**; page scroll width **320 pixels**. No horizontal scrolling; text wraps and remains readable. |
| Visible disclaimer, SR-3 | At 320 × 568, the disclaimer occupies vertical positions approximately **264–348 pixels**, entirely within the initial viewport. Visually checked in the browser. |
| Normal browser layout | At **598 × 898**, page width is **598 pixels**, with the disclaimer fully visible. Temporary viewport override was reset. |
| Structure, QR-1–QR-3 | Source review and browser inspection confirm a short route function, conventional template/static folders, a `main` landmark, and one `h1`. |
| Static URL and version, FR-8 / QR-5 | Source uses `url_for('static', filename='style.css')`; stylesheet request passes under the existing environment and pinned Flask dependency. |
| Safety and scope, SR-1 / SR-2 | Reviewed the route, template, and CSS: only a welcome page and static styles; no brokerage integration or advice in the current copy. |

The phrase-list test is a limited check for specific wording; it does not prove arbitrary future text is safe. The pytest tests also do not measure visual layout, so the browser check provides separate evidence. Screen checks apply to the viewport sizes recorded above, not every possible device or zoom setting.

Technical verification is complete. The plan's learner-understanding criterion still requires the student's own explanation; it is not inferred from passing tests. See [the Week 1 lesson](../lessons/0001-foundation-walkthrough.md) for the short checkpoint.
