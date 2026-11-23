# Week 4: accounts and login implementation/test plan

**Specification:** [0004-accounts-and-login.md](../specs/0004-accounts-and-login.md)  
**Date:** 2026-10-19  
**Specification status:** Approved by the project owner through “continue.”  
**Plan status:** Approved; implemented after test validation and authorization; 382 automated cases pass.  
**Checkpoint updated:** 2026-11-01 — deferred browser verification completed; see the execution record and checklist.

This plan preserves Week 4's historical scope. Week 5's separately approved spec supersedes Portfolio's placeholder/display rules; the current combined suite passes 428 cases.

## 1. Goal and boundaries

Build the approved account feature in small, understandable pieces: registration, login, logout, private Portfolio/History placeholders, and one-time starting virtual cash stored in SQLite. The cash display, quotes, trading, and AI are still later weeks.

Keep the current Flask application, five database tables, six main navigation destinations, and blue visual design. Do not introduce a new framework, package, database server, JavaScript application, or schema migration.

The approved starting balance is **1,000,000 integer cents**, meaning **$10,000.00 in virtual USD**. Only registration assigns it. Login and database initialization must never top up an account.

### What is different about this document?

The specification says **what must happen**. This plan describes **where the code will live, how its pieces will communicate, and how we will check them**. Neither document implements a login page by itself.

## 2. Small architecture and file responsibilities

| File | Planned responsibility | Beginner explanation |
| --- | --- | --- |
| `app.py` | Register account/security support; protect the existing Portfolio/History routes; update their descriptions. | The main switchboard connects addresses to the right functions. |
| `auth.py` — new | Account routes, validation helpers, database account operations, current-user lookup, and the login-required wrapper. | The membership desk checks forms and decides which account is using the site. |
| `security.py` — new | Signing-key configuration, CSRF helpers, request-size checks, cookie settings, safe HTTP error pages, and no-store response headers. | Shared safeguards used by the membership desk and other pages. |
| `database.py` — reuse unchanged | Existing path configuration support, SQLite connections, strict schema checks, and teardown. | The existing storage tools open and close the right database safely. |
| `schema.sql` — unchanged | Keep all five table definitions and their constraints. | We already have a place to store account records. |
| `templates/auth/register.html` — new | Registration form, validation explanations, field errors, and practice-only guidance. | What a new member sees and fills in. |
| `templates/auth/login.html` — new | Login form and the generic credential error. | What a returning member sees. |
| `templates/error.html` — new | Shared, non-sensitive messages for expected HTTP errors. | Explain a problem without exposing private information or a traceback. |
| `templates/base.html` | Separate account controls, logout form, and flashed success messages; retain the main navigation and footer. | One shared header means all pages stay consistent. |
| `templates/placeholder.html` | Optional current-account identification on private placeholders. | Show whose page this is without inventing financial data. |
| `static/style.css` | Form controls, errors, account controls, button/input focus, and narrow-screen wrapping. | Make the forms readable and usable with keyboard or small screens. |
| `tests/conftest.py` | Extend temporary storage/configuration fixtures and add opt-in account/client helpers. | Reusable setup creates a disposable practice environment for each test. |
| `tests/helpers.py` — new | Read real form tokens, send test requests, inspect temporary tables, and prepare isolated subprocess copies. | Shared test tools reduce repetition without supplying application features. |
| `tests/test_helpers.py` — new | Check the form reader, request construction, redirect checks, and temporary-data helpers. | Check the measuring tools before relying on their results. |
| `tests/test_auth.py` — new | Validation units and account-flow integration tests. | Check both small rules and the complete form-to-database result. |
| `tests/test_security.py` — new | CSRF, session/key behavior, body limits, safe failures, and data-isolation checks. | Check the safeguards when requests are missing, changed, or invalid. |
| `tests/test_navigation.py` | Update only superseded account-access/header expectations; preserve page structure, notices, and navigation checks. | Existing tests must describe the newly approved behavior accurately. |
| `tests/test_database.py` | Adjust the no-storage page statuses and disposable-import file list; preserve all database rules. | Account imports need more source files, but database behavior must stay the same. |
| `docs/lessons/0004-accounts-walkthrough.md` — later | Explain the implemented code, commands, concepts, limitations, and student exercises. | The lesson follows working, verified code rather than claiming unbuilt features. |
| `docs/lessons/0004-testing-checkpoint.md` — new | Explain the test-first results and a small test-reading exercise before implementation. | Learn why an intentionally failing test can be useful. |
| `README.md`, phase guide, spec, and this plan | Record the actual current stage and, later, verification evidence. | Keep the written project status truthful. |

Use an `auth` Flask **Blueprint** to group `/register`, `/login`, and `/logout`. A Blueprint is a collection of related routes registered with the existing app, not a second server. Internal endpoint names become `auth.register`, `auth.login`, and `auth.logout`; the browser addresses remain those specified above. [Flask Blueprint documentation](https://flask.palletsprojects.com/en/stable/blueprints/).

Avoid circular imports: `app.py` imports and registers the account/security modules; those modules use Flask's `current_app`, `g`, and `session` rather than importing `app` back. `auth.py` may import `security.py` and `database.py`; neither of those imports `auth.py`.

## 3. Planned helper contracts

Keep helpers as ordinary, short functions. Do not introduce a class hierarchy or a general-purpose authentication framework.

### Account helpers in `auth.py`

- `normalize_username(value)` returns the username with surrounding whitespace removed; it preserves capitalization.
- `valid_username(value)` checks the normalized 3–30 character ASCII rule using an explicit allowed-character pattern, not Unicode-wide `\w`.
- `valid_password(value)` checks the approved character count, nonblank content, and forbidden control characters without changing the input.
- `validate_registration(username, password, confirmation)` returns a dictionary of field errors. It does not access Flask's session, hash a password, or touch SQLite. This makes its rules easy to unit test.
- `get_account_db(read_only=True)` opens only existing configured storage through `database.get_db`, then uses the existing schema-definition checks with `require_all=True`. Translate expected storage errors into a safe HTTP 503. Do not initialize or repair storage here.
- `create_account(username, password)` hashes already-validated input and inserts one user with the starting cash in one committed operation. Return the new ID; it does not log the user in.
- `authenticate(username, password)` returns a verified user ID or no identity. It uses a parameterized lookup and Werkzeug's hash checker, including the unknown-user dummy check.
- `load_logged_in_user()` loads only the ID and username needed for the current request into `g.user`, or leaves it empty. Do not load cash, holdings, or a password hash just to draw the header.
- `login_required(view)` wraps a private view: if no verified current user exists, redirect to login; otherwise run the view. Preserve the original function name with `functools.wraps` so Flask can register its route normally.

Use named constants for the starting cents and `pbkdf2:sha256:1000000` hashing method. A constant is a named value that avoids scattering unexplained numbers through the program.

### Security helpers in `security.py`

- `load_secret_key()` accepts a valid environment setting or generates an in-memory random key when the setting is absent. An explicitly empty/short setting raises a safe configuration error. Do not print the key.
- `csrf_token()` returns the current session's token, creating one from 32 random bytes when needed. A 64-character hexadecimal token is straightforward to validate and compare.
- `validate_csrf()` rejects missing, malformed, or mismatched tokens with HTTP 400. Bound/check the submitted token format, then use `secrets.compare_digest`; malformed Unicode input must produce a normal error, not a Python exception.
- `configure_security(app)` installs the approved configuration, early body-size rejection, shared error handling, template token helper, and HTML cache policy.

The helpers' names are the small internal interfaces our unit tests will target. Route-level tests still verify real browser-facing behavior, so passing helper tests alone is not sufficient.

## 4. Request handling and important design choices

### Registration: one complete record or no record

1. GET renders a form containing a CSRF token and instructions. It does not require a database for a signed-out visitor.
2. POST checks the body limit and CSRF token before credential processing or writes. A signed-in user with a valid token is redirected without creating another account.
3. Normalize the username, validate all fields, and return field errors if necessary. Redisplay only a bounded, HTML-escaped username; clear password fields.
4. Hash the password with Werkzeug using the approved explicit method and a fresh salt. Do not implement password cryptography ourselves.
5. Open existing writable storage and insert username, hash, and 1,000,000 cents together using SQL placeholders. Let SQLite supply the ID and timestamp.
6. Commit before reporting success. Replace the anonymous session state, flash the account-created message, and redirect to login using HTTP 303. The next form receives a fresh token; no user ID is established yet.

Use a database transaction context around the insert. The database's existing unique constraint—not a prior “does this name exist?” query—decides whether the name is available. This avoids relying on a check that can become outdated between two submissions. Recognize a username-uniqueness failure specifically; do not label every `IntegrityError` as a duplicate. Other storage errors roll back and return the safe 503 page.

### Login: verify before creating identity

1. GET displays the login form, including a CSRF token and any registration success message.
2. POST checks the token, then applies username normalization and the approved password validity bounds.
3. Look up the username with a bound SQL parameter. The existing `COLLATE NOCASE` rule supplies ASCII case-insensitive matching.
4. Check the supplied password against the saved hash. For a well-formed unknown username, check against a dummy hash made with the same configured method; generate/cache that dummy lazily, without writing it to the database.
5. Treat malformed/unsupported stored hashes as invalid credentials, including a hash algorithm unsupported by the current Python. Do not crash or grant access.
6. Only after a successful check, clear the session, set its integer user ID, mark it permanent, create a new CSRF token, and redirect to Portfolio with HTTP 303.

Never use `next`, `redirect`, or user IDs from input to choose a destination or identity. Do not update balances or rehash stored passwords as an extra feature in this increment.

### Session lookup and logout

Flask verifies the signed cookie before our route uses it. For requests that need the current user, accept only an actual positive integer ID, not a string, float, or Boolean. Look up that ID from existing storage and keep the request-local result in `g.user`. Clear stale identity when the user no longer exists; distinguish that from unavailable storage.

The logout action is a deliberate exception to database identity lookup: it must validate its CSRF token and clear the session even during a database outage. It never needs to query a user. GET `/logout` remains a 405 without clearing the session. Error rendering must not trigger another database lookup and recursively fail.

Public signed-out requests have no user to load and therefore do not open the database. A private signed-out request redirects to login without opening it either. For a signed-in request, do not trust the cookie's identity as a substitute when a required storage lookup fails.

### Configuration and HTTP safety

Set `SECRET_KEY` from the environment/fallback described in the spec, `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE='Lax'`, `PERMANENT_SESSION_LIFETIME` to 30 minutes, and `SESSION_REFRESH_EACH_REQUEST=True`. Keep the Secure cookie flag false for loopback HTTP and overridable for HTTPS. The signing-key loader runs once during app setup, not once per request.

The installed Flask 3.0.3 session implementation was inspected during planning: it validates the cookie signature age against the configured lifetime and refreshes a permanent session according to the refresh setting. Use that mechanism instead of writing another expiry clock. [Flask session configuration](https://flask.palletsprojects.com/en/stable/config/#PERMANENT_SESSION_LIFETIME).

Set `MAX_CONTENT_LENGTH=16384`. Reject a known oversized request before account actions. Do not depend on configuration options introduced after this project's Flask version.

**Refinement discovered while validating tests:** with the installed Flask 3.0.3/Werkzeug 3.1.8, a length-unknown, terminated URL-encoded stream can be truncated at the configured limit and parsed without returning 413. Configuration alone does not reliably satisfy the approved no-action-on-oversized-body rule. Before form parsing or account actions, a request with no Content-Length and `wsgi.input_terminated` must be checked using a bounded read of at most **16,385 bytes**. Reject an extra byte with 413; make an accepted body available to the form parser again. Never read an unbounded body. Exactly 16,384 bytes must remain allowed. This refines the implementation of the existing requirement; it adds no feature or dependency.

Register safe error responses at application level so routing-generated 405 errors use the shared template too. Preserve the original error status and relevant headers, such as `Allow` on a 405. Use fixed messages rather than rendering exception objects or SQL errors. Add `Cache-Control: no-store` to HTML responses, including redirects and errors.

### Templates and accessibility

Keep exactly six links inside `nav[aria-label="Main navigation"]`. Put Create Account/Log In or Signed in as/Log Out in a separately labeled account region outside that nav. This keeps the main navigation simple and lets tests check each area deliberately.

Registration/login templates extend the base. Use explicit label/input pairs, password input types, the specified autocomplete hints, and field-help/error associations. Show a text error summary with an alert role; do not rely on red coloring alone. Preserve Jinja autoescaping and never repopulate a password field. Extend visible focus styles to buttons and inputs as well as links.

The shared placeholder accepts an optional account name. Only protected Portfolio and History provide one. Their copy must describe future financial displays, not imply that balances or transaction queries are implemented.

## 5. Test setup and isolation

Continue using pytest, Flask's test client, and temporary SQLite files. A test client acts like a small pretend browser: it sends requests and keeps its own cookies without starting a server. Fixtures provide fresh setup for repeated checks. [Flask testing documentation](https://flask.palletsprojects.com/en/stable/testing/).

- Keep the existing `app` fixture's temporary `DATABASE` path. Add a test-only signing key and restore all changed configuration after each test.
- Do **not** initialize storage in every test automatically. Add an opt-in initialized-database fixture so missing-storage and no-side-effect tests remain meaningful.
- Add a form parser/helper that gets a real rendered hidden CSRF field and submits it with the same client's cookies. Do not globally disable CSRF during tests.
- Use a pair of independent `app.test_client()` instances for isolation tests. Two browser tabs are not a suitable stand-in because tabs often share cookies.
- Reuse a real test-only PBKDF2 hash for fixtures where password generation is not the subject. Dedicated registration/hash tests must exercise real hashing, fresh salts, and the full approved iteration count. Do not make the application choose weak hashes in testing mode.
- Use prepared temporary user rows for existing navigation checks that need a signed-in client. Keep separate end-to-end tests that actually register and log in through the forms.
- Exercise storage failures with temporary corrupt/missing files, incompatible schemas, SQLite triggers, and narrowly scoped failure injection. Never damage or rename the student's `instance/tradesim.db`.
- For SQL/balance preservation checks, inspect all five temporary tables before and after the operation, not just the HTTP response.
- For cookie-expiry checks, control the signing library's clock in the test. Check just before and after expiry and check a refreshed cookie; do not sleep for 30 minutes.
- Subprocess checks use disposable project copies, temporary database paths, and deliberately test-only keys. Remove inherited `TRADESIM_SECRET_KEY` from child environments when testing the fallback; do not print credentials, keys, hashes, or cookie values.

For length-unknown request tests, `tests/helpers.py` removes `CONTENT_LENGTH`, sets `wsgi.input_terminated`, and passes a Werkzeug `Request` to the test client. Passing an environment dictionary alone can rebuild the request, infer its length, and lose the streaming flag. The helper tests inspect the received body, length, flag, and cookie to confirm that the intended scenario is actually being exercised.

## 6. Requirement-to-test mapping

The **AC** numbers below refer to the acceptance criteria in specification 0004. Each test's name/docstring will make its purpose visible.

| Test group | Requirements / AC | Planned evidence |
| --- | --- | --- |
| Username rule units | A-REG-1; AC 4–5 | Surrounding whitespace, lengths 2/3/30/31, ASCII letters/digits/underscore, and invalid punctuation/internal spaces/Unicode. Normalization preserves display case. |
| Password rule units | A-REG-2; AC 4 | Lengths 14/15/128/129; Unicode passphrases; leading/trailing spaces preserved; all-whitespace rejected; every forbidden control character rejected; exact confirmation. |
| Forms and navigation | A-UI-1/2, route table; AC 1, 18 | Correct GET pages, labels, input types, autocomplete, hidden tokens, account links, current-page markers, common notices, and no password values. |
| Valid registration | A-REG-3/4; AC 2–3, 6 | One committed user with 1,000,000 cents and timestamp; no other rows changed; 303 to login; still anonymous; no repeated insert on refresh. |
| Invalid registration | A-REG-1/2/4; AC 4 | Parameterized bad/missing inputs return 400, field/summary errors, escaped bounded username, empty password fields, and no new row. |
| Duplicate registration | A-REG-1/4; AC 5 | Exact/case-varied duplicates from separate clients hit the database uniqueness guard; second insert rejected and original record preserved. Verify this insert-failure path, not only an early lookup. |
| Hash integration | A-REG-3; AC 6–7 | Stored prefix has the approved method; real checker accepts only the correct password; two independent registrations with the same password produce different salted results. |
| Login success/failure | A-AUTH-1; AC 7 | Correct credentials and case-varied username work; missing/invalid/unknown/wrong-password failures share status/message; an observed dummy-check call handles an unknown valid name; malformed/unsupported hashes fail closed. |
| No additional cash | A-REG-3, A-DATA-1; AC 8 | Alter a temporary user's balance, then repeat login/logout, initialization, refresh, and duplicate registration; verify that exact balance and all unrelated data survive. |
| Private pages | A-AUTH-2/4, A-UI-1; AC 9–10 | Guests get 302 to login; signed-in clients see only their own current database username; no displayed cash or invented trades; other-user query parameters are ignored. |
| Redirect/account-switch rules | Route table, A-AUTH-1/4; AC 10–11 | Arbitrary external `next`/`redirect` inputs never control Location; signed-in GET/valid POST register/login use specified 302/303 and do not create or switch accounts. |
| Session replacement/logout | A-AUTH-1/2/4; AC 11 | Successful login removes previous session markers and rotates token; logout clears state; GET logout returns 405 without signing out; one client logging out does not affect the other. |
| Identity and cookie validity | A-AUTH-2; AC 12 | String/float/Boolean/nonpositive IDs, missing users, modified signatures, old cookies, and a valid refreshed cookie behave as specified. Username is loaded from SQLite, not a cookie copy. |
| Key configuration and restart | A-AUTH-3; AC 14 | Valid configured key respected, empty/short keys rejected safely, fallback random per startup, no secret file created; account persists across processes; old fallback cookie fails while same-key unexpired cookie works. |
| Cookie contents/options | A-AUTH-2/3; AC 6, 12 | Serialized session has only allowed identity/security metadata; no hash/password/cash. Check HttpOnly, SameSite, lifetime, refresh, and both local HTTP and configured HTTPS Secure settings. |
| CSRF protection | A-SAFE-1; AC 13 | On all three POST routes, missing/wrong/malformed/cross-client tokens return 400 without the requested change; valid token works; replaced-session tokens fail. Check constant-time helper use, not fragile timing measurements. |
| Body/cache/escaping safety | A-SAFE-2; AC 4, 15 | Payload beyond 16 KiB yields 413 before account changes; HTML successes/errors/redirects are no-store; injection-like usernames cannot become markup or SQL; form passwords are not echoed. |
| Expected storage failures | A-DATA-1/2; AC 16 | Missing/uninitialized/corrupt/incompatible/locked storage and non-duplicate insert failure yield safe 503 when storage is needed; test-trigger failure leaves no partial row; raw paths/SQL/errors absent. |
| No implicit storage and outage logout | A-DATA-2; AC 16 | Anonymous public/form GETs and private redirects leave absent storage absent; valid logout clears a session even when database access is deliberately made unavailable. |
| Database and regression suite | A-REGRESSION-1; AC 17 | Preserve schema/constraint/seed/CLI/connection coverage and all unaffected homepage/navigation assertions; document precisely the old assertions replaced. |
| Test isolation | AC 19 | All tests use configured temporary storage; no ambient signing key dependence, network calls, actual browser server, or edits to the student's database are needed by pytest. |
| Learner walkthrough | AC 20 | Documentation and manual exercises explain each implemented part and the stated local-only limitations; do not claim to have assessed the student's understanding automatically. |

For body limits, check both the configured limit and an actual oversized submission. For a missing Content-Length case, construct a WSGI request marked as having a terminated input stream so the test genuinely exercises Flask's bounded stream behavior.

For database locking, hold a lock only on a temporary file and use a test-only short SQLite wait or a narrowly injected locked-database error to keep the suite fast. At least one integration case must exercise a real SQLite registration failure and verify rollback. Do not use flaky elapsed-time comparisons to “prove” login timing resistance.

## 7. Exact changes to older tests

1. **`tests/test_homepage.py`:** retain its seven checks. The homepage's title, educational purpose, notices, stylesheet, and feature boundaries are unchanged.
2. **`tests/test_navigation.py`:** keep the six-destination list. Run page-identity/structure/focus-marker/stylesheet assertions with a temporary signed-in client where the page is private. Add guest redirect checks separately rather than silently following redirects and accepting a login page as a Portfolio page.
3. **Main navigation:** scope the existing six-link expectation to the main navigation region. Verify the separate account area independently. Do not weaken the assertion to “at least one link exists.”
4. **Placeholder copy:** replace the Portfolio “no account” phrase with its approved private-account/Week 5 copy. History must still describe simulated buys/sells and future availability. Preserve the three other placeholder-content checks.
5. **`test_pages_do_not_create_the_configured_database`:** expect 200 on the four public pages and 302 to login on the two private pages; add anonymous `/register` and `/login` GET checks. Keep the assertions that neither the database nor its directory was created.
6. **Disposable import test:** include the new `auth.py` and `security.py` source modules in its copied file list. Keep the absolute-default-path and no-storage-on-import assertions. Sanitize the child environment's signing-key setting so unrelated shell configuration cannot decide the outcome.
7. **Other Week 3 cases:** retain their existing behavior and assertions. No schema definition, fixture seed contract, or CLI success/error rule changes to accommodate authentication.

Changing an obsolete assertion is not the same as removing coverage: each intentional behavior change receives a replacement check linked to the approved specification.

## 8. Test-first execution sequence

### Stage 1 — Plan review (completed)

Record specification approval and finish this plan. The existing suite is a read-only diagnostic baseline, not newly written Week 4 tests. Review the file boundaries and coverage before moving into Testing.

### Stage 2 — Define and validate tests (completed checkpoint)

After plan approval, write the new tests and the specifically listed regression updates **before editing application modules, templates, or CSS**. Keep imports of not-yet-created helpers inside their test functions/fixtures so the test files can be collected before implementation exists.

Run, with the virtual environment active:

```bash
python -m pytest --collect-only -q
python -m pytest -q --tb=short
```

Validate the tests by checking that collection works, their setup uses temporary storage, assertions reflect the spec, and representative failures are caused by absent login/CSRF/validation behavior. A missing future helper can be an expected failure, but syntax errors, wrong fixture wiring, or mistakes in the test must be fixed first.

**Validated does not mean every new test passes before implementation.** A failing test is useful here when it correctly demonstrates a required feature that does not exist yet. Record the actual failing baseline; do not invent a future test count, mark required tests as skipped, or weaken assertions to make the old app pass.

### Stage 3 — Implement only after test validation (completed)

Work through these small pieces, checking their targeted tests as each is added:

1. Pure input rules and security configuration/token helpers.
2. Account storage/hash helpers, with one-time starting cash and safe failures.
3. Registration/login/logout routes, current-user loading, and private-page guard.
4. Forms, account header, updated private placeholders, and safe error pages.
5. Form/error/focus styles and responsive wrapping.
6. Entire regression suite and any fixes required by the approved behavior.

Small helper functions should carry clear docstrings; comments explain important reasons such as why cash is assigned only once. Keep future trading or AI code out of this increment.

### Stage 4 — Browser verification and learner handoff (completed 2026-11-01)

Use a separate loopback preview with a disposable, explicitly initialized database for browser account creation and sign-in demonstrations. Do not create automated demo accounts in the student's main database. Stop that temporary preview when verification ends; preserve needed screenshots before cleaning up its temporary data.

Check registration, wrong-password feedback, successful login, both private pages, logout, and a signed-out private-page request. Use a second isolated browser session to check identity separation where available; pytest's independent-client checks remain mandatory regardless of browser capabilities.

At **320 × 568** and **1280 × 800**, inspect both forms, an error state, and a signed-in header using a 30-character username. Confirm no horizontal page overflow, readable notices, working labels, sensible tab order, visible focus, Enter submission, and a keyboard-usable logout button. Inspect screenshots; restore the normal browser viewport afterward.

After automated and manual checks pass, refresh the existing local preview with the implemented app if needed. Update the lesson, README, spec, and plan with actual evidence and unresolved limitations. If a check cannot be performed, label it unverified rather than counting it as passed.

## 9. Definition of done and student checkpoints

Completion requires all approved acceptance criteria to have appropriate evidence, the complete relevant pytest suite to pass without bypassing security checks, manual form/layout verification, unchanged schema/seed behavior, and the beginner walkthrough. No later-week feature is required to call Week 4 complete.

The future lesson will ask the student to explain and try these small pieces:

1. **Form validation:** why the server checks a username even when the browser already has a required field.
2. **Database write:** why one registration inserts one complete record and why login cannot award more fake money.
3. **Hash checking:** why the database stores a salted hash rather than a readable password.
4. **Session and permission:** why identity can persist across page requests, while a private page still checks permission on every request.
5. **Two-account check:** why independent browser sessions must not show each other's identity.
6. **Test evidence:** explain one happy-path test, one invalid-input test, and one protection test in plain language.

No AI feature is being built this week. A future explanation of this milestone should describe forms, Python functions, SQLite, and session security honestly rather than label ordinary authentication as AI.

## 10. Execution record

| Item | Current evidence |
| --- | --- |
| Specification approval | Project owner replied “continue” to the specification 0004 approval request on 2026-10-19; no changes requested. |
| Existing-app baseline | `.venv/bin/python -m pytest -q` → **129 passed in 2.10s** on 2026-10-19, before new test or application edits. |
| Implementation/test plan | Approved; the stream-limit implementation refinement above records evidence found during test validation. |
| Plan approval | Project owner replied “continue” after plan review; recorded at this checkpoint. |
| Test collection | On 2026-10-26, `.venv/bin/python -m pytest --collect-only -q` → **382 tests collected in 1.36s**, with no collection errors. |
| Full failing baseline | On 2026-10-26, `.venv/bin/python -m pytest -q --tb=no -r N` → **237 failed, 145 passed in 14.04s**. This is the expected pre-implementation result, not a passing Week 4 release. |
| Failure review | Missing account/security modules and routes, unprotected private pages, absent forms/header identity, and missing security settings/headers explain the failing baseline. Test-tool setup problems were corrected before this checkpoint. No required cases are skipped or marked xfail. |
| Focused foundation/tool check | On 2026-10-26, `.venv/bin/python -m pytest tests/test_helpers.py tests/test_homepage.py tests/test_database.py -q -k 'not pages_do_not_create_the_configured_database' --tb=short` → **107 passed, 1 deselected in 5.84s**. The deselected check now expects unbuilt account routes; it remains included in the full failing baseline, not skipped. All 8 helper cases pass in this run. |
| Test isolation | Temporary databases and copied subprocess projects only; helper tests verify the testing tools independently. CSRF remains enabled in the behavioral tests. |
| Implementation authorization | Project owner replied “continue” to the explicit implementation request on 2026-10-26. |
| Application implementation | Added `auth.py`, `security.py`, two account templates, and a safe error template; connected the Blueprint and private guards; extended the shared header, placeholder copy, and CSS. No changes to `database.py`, `schema.sql`, dependencies, or tests during implementation. |
| Focused implementation check | Input rules, key generation, and token helpers: **78 passed, 159 deselected in 0.66s** before application integration. The full run below includes the deselected cases. |
| Full implementation verification | `.venv/bin/python -m pytest -q --tb=short` → **382 passed in 238.50s** on 2026-10-26. No skips or xfails. |
| Preview availability | Loopback-only development preview serves port 5051 with debug/reloader disabled. A read-only GET of `/register` returned **200**. |
| Browser verification limitation | Browser inventory was empty; creating an in-app browser tab returned “Browser is not available: iab.” Opening the preview through the app returned queued, not proof of a visible browser. No screenshots, responsive-layout checks, or manual keyboard checks are claimed. |
| Data protection | Automated tests used temporary storage only. No automated account was created in the default practice database. Its checksum and the schema/database-module checksums were preserved. |
| Learner handoff | [Account walkthrough](../lessons/0004-accounts-walkthrough.md) explains actual file responsibilities, data flow, security limits, and small exercises. Manual acceptance checks remain open. |
| Verification follow-up, 2026-10-26 | Browser inventory still returned no browsers. Read-only live checks returned 200 for Home, Stocks, Leaderboard, Learn, Register, and Login; guest Portfolio/History returned 302 to `/login`. No account was created and no application code was changed by this follow-up. |
| Remaining-check handoff | [Browser checklist](../lessons/0004-browser-checklist.md) provides a human-readable procedure and an unfilled results table. These checks remain pending. |
| Explicit drafting deferral, 2026-10-26 | Owner replied “continue” to the request to leave Week 4 visual checks open and draft [specification 0005](../specs/0005-virtual-cash-and-portfolio.md). This authorizes the draft only, not closure of Week 4 or approval/planning/implementation of Week 5. |
| Browser follow-up, 2026-11-01 | Browser available. Registration/login/error journey, both private pages, guest redirect, labels, Tab/Shift+Tab, visible focus, Enter submission, and keyboard logout passed. Inspected forms/errors and 30-character signed-in nickname at 320 × 568 and 1280 × 800 with no horizontal overflow. [Observations and screenshots](../lessons/0004-browser-checklist.md). |
| Follow-up isolation and closure | All browser accounts in a disposable database; main data unchanged. Temporary server stopped and viewport reset. Week 4 technical verification is complete; student exercises remain for the learner. |

The 382 cases comprise 129 account cases, 108 security cases, 93 database cases, 37 navigation cases, 7 homepage cases, and 8 test-helper cases. Parameterization runs the same rule against several inputs; these are not 382 separate features.

At the test-first checkpoint, application files were unchanged and the account modules did not exist. After authorization, the implementation made the same test suite pass. The [testing checkpoint lesson](../lessons/0004-testing-checkpoint.md) preserves that sequence. The deferred browser checks were completed on 2026-11-01. Passing these checks is not a production-security claim. Week 5 has since been separately approved and completed; no AI feature has been started.
