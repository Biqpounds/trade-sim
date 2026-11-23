# TradeSim specification 0002: navigation and shared layout

**Status:** Implemented and verified — learner exercise available  
**Roadmap checkpoint:** Week 2  
**Date:** 2026-10-19  
**Prerequisite:** Foundation 0001 has passed technical verification.

## 1. Purpose

Give learners a clear way to move between TradeSim's future sections. This increment adds a shared layout and honest placeholder pages. A placeholder names a section and explains that its feature is coming later; it does not pretend to provide working account, trading, or AI functionality.

This is a specification of the required result. An implementation and pytest plan will follow after approval.

## 2. Scope

### Included

- A common header with the TradeSim name and navigation.
- Six destinations: Home, Stocks, Portfolio, History, Leaderboard, and Learn.
- The existing homepage content within the common layout.
- Five informational placeholder pages.
- A shared practice-only notice, readable layout, and keyboard-operable links.
- A common template so shared navigation is maintained in one place.

### Excluded

- Registration, login, account settings, balances, or stored personal data.
- Database changes, prices, charts, transactions, or ranking calculations.
- Buy/sell forms, working stock controls, AI generation, or external services.
- Website publication or deployment.

## 3. User stories

As a learner, I want to choose a section from any page and see where I am, so that I can explore the project easily.

As a student developer, I want one shared layout, so that I can update the navigation once and have every page use the update.

As a visitor, I want unfinished sections to be clearly identified, so that I understand what is available now.

## 4. Pages and observable behavior

Every listed URL accepts `GET` and returns status 200 with HTML. Home retains a heading containing TradeSim; the other pages use the listed heading. Browser-tab titles identify both the page and TradeSim; Home may use `TradeSim` alone.

| Navigation label | URL | Main heading | Required message |
| --- | --- | --- | --- |
| Home | `/` | Welcome to TradeSim | Preserve the foundation's practice-only description, no-real-money/no-real-trades statement, and forthcoming portfolio tools, mock trading, and educational market insights. |
| Stocks | `/stocks` | Stocks | Stock information using sample data is coming soon; no prices are available here yet. |
| Portfolio | `/portfolio` | Portfolio | Virtual cash and holdings will appear in a future increment; no account exists in this version. |
| History | `/history` | Transaction History | A future page will show simulated buys and sells; there are no transactions in this version. |
| Leaderboard | `/leaderboard` | Leaderboard | Future rankings will compare virtual portfolio results; no rankings are available yet. |
| Learn | `/learn` | Learn | Educational market explanations are planned; this page does not generate insights yet. |

Placeholder wording can vary if it clearly communicates the specified meaning and includes visible “Coming soon” text. It must not present fabricated prices, balances, transactions, rankings, or generated insights as live data.

## 5. Functional requirements

| ID | Requirement |
| --- | --- |
| N-FR-1 | All six routes return their specified page with HTTP 200 and an HTML response type. |
| N-FR-2 | Each page includes a navigation landmark named `Main navigation`, containing the six labeled links in the table's order. |
| N-FR-3 | Each link reaches the corresponding local route, with working links even when JavaScript is disabled. |
| N-FR-4 | Exactly one navigation link on each page identifies the current page using `aria-current="page"` and a visible distinction beyond color alone, such as an underline. |
| N-FR-5 | Each page contains one `main` landmark and one `h1`, with the page identity defined above. |
| N-FR-6 | The five placeholders display their coming-soon state and page-specific description. |
| N-FR-7 | The homepage preserves the foundation content and practice-only boundary. |
| N-FR-8 | Every page visibly states “No real money and no real trades are involved” and “Educational use only; not financial advice.” The home disclaimer remains visible in the initial view at the specified verification sizes. |
| N-FR-9 | A common layout supplies shared header/navigation and footer content to all six pages; shared navigation is not copied into each page. |
| N-FR-10 | Page and stylesheet links are generated through Flask's URL-generation mechanism; the linked stylesheet returns HTTP 200 with CSS. |

## 6. Accessibility and layout requirements

| ID | Requirement |
| --- | --- |
| N-QR-1 | Documents declare English, include responsive viewport metadata, and give each page a descriptive browser-tab title. |
| N-QR-2 | All navigation links can be reached using Tab and activated using Enter, with a visible focus indicator. |
| N-QR-3 | At 320 × 568 and 1280 × 800 CSS pixels, navigation and page content fit without horizontal scrolling or overlapping text. Vertical scrolling may be used for page content. |
| N-QR-4 | Navigation may wrap into multiple rows on narrow screens; all six destinations remain accessible without a hidden menu. |
| N-QR-5 | The foundation's homepage disclaimer is readable without scrolling at both specified sizes. |

## 7. Technical and educational constraints

- Continue using the project's Python, Flask, Jinja templates, and CSS.
- Use no new runtime dependency for this increment.
- Keep route functions and templates short enough to explain in class.
- Use template inheritance for shared structure: page content fills a named section in a shared layout. Detailed file changes belong to the later plan.
- Use pytest for applicable request/content checks. Browser inspection covers appearance, focus, and viewport behavior.
- Keep tests local and independent of online services.
- Preserve the foundation checks unless an approved requirement explicitly replaces one. This spec retains the homepage content they check.

## 8. Acceptance criteria

1. Visiting each of the six URLs returns the specified page and status 200.
2. Every page exposes six correctly labeled navigation destinations and exactly one current-page marker.
3. Following navigation links takes a visitor to the matching section and lets them return Home.
4. Every placeholder clearly says “Coming soon” and explains its intended future feature.
5. Every page has a single main heading, language/viewport metadata, shared notice, and a working stylesheet.
6. Existing foundation tests and the later approved navigation tests pass.
7. A browser check at both specified sizes finds no horizontal scrolling or overlapping content, and the homepage disclaimer is visible initially.
8. Keyboard navigation shows a focus indicator and activates each destination using Enter.
9. Source review confirms a shared inherited layout and no later-week account, database, trading, or AI implementation.

## 9. How the student will explain this feature

The key concept is **template inheritance**. Think of a shared school worksheet: every page has the same name box and footer, but the questions in the middle change. In TradeSim, the shared layout holds the navigation and common notices; each page supplies its own heading and content.

The second concept is **routing**. A link asks for a URL, and Flask chooses the Python function that returns the corresponding page. The student should be able to trace one click from the navigation link to its route and template.

## 10. Approval record

This draft is ready for review. Approval advances this increment to Planning, followed by Testing and Implementation in the agreed sequence.

- Approved by: Project owner, replying “yes” to proceeding with Week 2.
- Date: 2026-10-19
- Requested changes: None. Continue through Planning, Testing, and Implementation in sequence.

## 11. Verification record

**Date:** 2026-10-19

- The implementation/test plan was written first, followed by 29 new pytest cases before application changes.
- Before implementation: **28 failed, 8 passed**. The failures identified missing routes, navigation, markers, and messages; the original seven tests still passed.
- After implementation: `.venv/bin/python -m pytest -q` → **36 passed in 0.36s** (7 foundation cases + 29 navigation cases).
- Browser checks visited all six pages at **320 × 568** and **1280 × 800**. Page width matched viewport width throughout; headings and navigation stayed in bounds. Visual inspection found readable text and no overlaps.
- At 320 × 568, the home disclaimer ended at approximately **410px**, inside the initial viewport. It was also fully visible at 1280 × 800.
- Tab reached Home, Stocks, Portfolio, History, Leaderboard, and Learn in order. Each displayed a **3px gold focus outline**. Enter activation reached each destination. The current section is underlined as well as highlighted.
- Source review confirmed one shared `base.html`, inherited by the home and placeholder templates. Route and stylesheet URLs use `url_for`; navigation uses regular links and requires no JavaScript. There are no new dependencies.
- The local preview was restarted with the updated routes, refreshed, and returned to Home. A [homepage screenshot](../screenshots/week-02-home.png) records the result.

Automated content checks do not prove layout or every possible wording is correct. Browser evidence covers the recorded sizes. The student's understanding remains a separate exercise in [the Week 2 lesson](../lessons/0002-navigation-walkthrough.md).
