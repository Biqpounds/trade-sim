# Week 14 — Check failures as carefully as successes

## What we built and why

We reviewed existing protections and improved normal startup and browser response headers. A dependable program must explain a rejected action and preserve its data. A successful trade alone is not enough evidence.

In [security.py](../../security.py), `no_store_html` runs after a response is produced. It keeps HTML out of browser caches and adds headers that stop MIME guessing, refuse framing and omit referral URLs. These are small instructions sent with a response; they are not visible page content.

The existing error function starts with `error.get_response()`. This keeps the correct status and headers, such as which HTTP methods are allowed. It replaces the body with a fixed friendly message. A normal unexpected server error gets status 500 and “Something went wrong,” without exposing the exception text.

## Follow the safeguards

`python app.py` now binds `127.0.0.1:5051` and disables the interactive debugger. Loopback means this computer. Development debugging remains an explicit option in the [setup guide](../final/setup.md).

The existing trade function is like a set of linked notebook entries: cash, holdings and history must all agree. A database **transaction** bundles them. If writing the receipt fails, earlier updates roll back too. A **regression test** checks that a previously working rule still works after a change.

The focused stage passed 295 tests covering authentication, CSRF, body limits, buys, sells, history and new response/startup behavior. Existing tests already check forged account fields, stale quotes, insufficient funds and duplicate submissions, so we reused them instead of adding copies.

## Limits

This is a local classroom release. It does not include public hosting defenses, recovery, MFA or rate limiting. The [review](../final/security-review.md) separates actual controls from missing capabilities. A test suite reduces uncertainty; it cannot prove there are no bugs.

## Practice

1. In the demo, attempt to buy 10,000 ACME shares. Compare cash before and after the rejection.
2. Read `execute_trade` and locate `BEGIN IMMEDIATE` and the receipt lookup. Explain the different jobs of a database lock and a duplicate receipt.
3. Run `python -m pytest tests/test_release_security.py -q`. Explain why a 405 response must retain its Allow header even when the page's text changes.
