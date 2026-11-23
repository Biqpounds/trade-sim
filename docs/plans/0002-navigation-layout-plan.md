# Week 2: navigation implementation and test plan

**Spec:** [0002-navigation-layout.md](../specs/0002-navigation-layout.md)  
**Date:** 2026-10-19  
**Status:** Implementation and verification complete.

## 1. Intended result

Six reachable pages share a header, navigation, and practice notice. Five pages are clearly marked “Coming soon.” The current home message remains intact. This is the approved Week 2 feature only.

## 2. Implementation outline

| File | Intended responsibility |
| --- | --- |
| `app.py` | Keep Home and add five short named route functions. Each placeholder route supplies its own heading and explanation. |
| `templates/base.html` | Shared HTML document, page title, six navigation links, main content block, and educational notice. Use Flask-generated URLs and the current endpoint to mark the active link. |
| `templates/index.html` | Extend the shared base and fill its content block with the existing welcome text. |
| `templates/placeholder.html` | Extend the base and display the supplied heading, coming-soon label, and description. Sharing this small template avoids five identical files. |
| `static/style.css` | Preserve the existing blue palette; add a wrapping navigation row, clear current/focused link styling, and a compact phone layout. |
| `tests/test_navigation.py` | Request all six pages, parse the returned HTML, and verify the approved behavior. |
| `docs/lessons/0002-navigation-walkthrough.md` | Explain the code and give a small navigation/keyboard exercise. |

No new runtime or test package is needed. Python's built-in HTML parser can inspect tags and attributes without depending on whitespace or attribute order.

## 3. Test mapping

| Test group | Requirements | Evidence |
| --- | --- | --- |
| Page identity, repeated for six URLs | N-FR-1, N-FR-5, N-QR-1 | HTTP 200, HTML, one main and heading, correct title, English and viewport metadata. |
| Navigation destinations on every page | N-FR-2, N-FR-3 | Labeled navigation with six links in the approved order; requesting each actual link returns the expected page. |
| Current-page marker on every page | N-FR-4 | Exactly one link carries `aria-current="page"`, matching the current URL. |
| Shared notices and stylesheet on every page | N-FR-8, N-FR-10 | Both notices appear; the linked stylesheet uses Flask's static URL and returns CSS. |
| Honest placeholder content | N-FR-6 | Each of the five pages says “Coming soon” and explains its specific future purpose and current absence. |
| Existing seven homepage checks | N-FR-7 | Existing homepage behavior is preserved. |
| Browser and source inspection | N-FR-4, N-FR-8–10, N-QR-2–5 | Shared inheritance, underline for current link, visible keyboard focus, real links, no overflow at 320 × 568 and 1280 × 800, initial home disclaimer visibility. |

These are integration tests because they exercise Flask, templates, and static delivery together. This increment contains no separate business calculation requiring a unit test.

## 4. Strict execution order

1. Record the approved specification and this plan.
2. Write the navigation tests while leaving the application unchanged.
3. Run pytest. Confirm that tests collect and failures describe missing navigation/routes rather than broken test setup. Existing foundation tests should still pass.
4. Record this baseline. Failures for the new feature are expected at this stage.
5. Implement the approved shared layout and routes.
6. Run all pytest checks; fix only relevant defects and rerun affected checks.
7. Restart the local preview if needed. Inspect every page at both specified sizes and exercise navigation with the keyboard.
8. Update verification records and write the beginner lesson. Show the current local app to the student.

## 5. Understanding the checks

A test written before a feature is a target: it describes what should happen. A failing request to `/stocks` proves that the route is missing. After implementation, the same test should pass. We keep the original homepage tests to catch accidental regressions—changes that break something that already worked.

Text tests do not prove visual readability. Browser inspection supplies that evidence. Source review confirms that shared layout code exists once and that links use `url_for`.

## 6. Completion criteria

- All original and new pytest cases pass.
- Six routes and their links work in the browser.
- Navigation fits at both specified sizes; keyboard focus and current-page identification are visible.
- Placeholders accurately identify unfinished features.
- The preview and documentation reflect Week 2's implemented state.
- The student has an explanation and a short exercise; their understanding is not assumed from passing tests.

## 7. Execution record

Before application edits, `.venv/bin/python -m pytest -q --tb=line` collected and ran 36 cases: **28 failed, 8 passed in 0.31s**. All seven foundation tests passed, as did the new check of the existing homepage's identity. The failures showed missing routes (HTTP 404), navigation, current-page markers, placeholder content, and the shared educational notice. There were no test-collection or import errors.

After implementation, `.venv/bin/python -m pytest -q` reported **36 passed in 0.36s**. No test was weakened to accommodate the implementation.

All six pages were checked at 320 × 568 and 1280 × 800. There was no horizontal overflow; Home's disclaimer was visible initially. Tab reached all six navigation links with a visible gold outline, and Enter opened each destination. Source review confirmed shared inheritance and Flask URL generation. The preview was refreshed on the existing local URL.

See [the specification's verification record](../specs/0002-navigation-layout.md#11-verification-record) for evidence, and [the lesson](../lessons/0002-navigation-walkthrough.md) for explanations and student practice.
