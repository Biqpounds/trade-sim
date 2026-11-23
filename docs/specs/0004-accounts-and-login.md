# TradeSim specification 0004: Accounts and login

**Status:** Implemented; original 382-case suite passed; deferred browser verification completed 2026-11-01.  
**Roadmap checkpoint:** Week 4  
**Date:** 2026-10-19  
**Prerequisite:** Week 3 SQLite storage is implemented and verified.

**Later increment:** approved [specification 0005](0005-virtual-cash-and-portfolio.md) supersedes only Portfolio's no-financial-display/placeholder rules and registration's display-timing copy. This document preserves Week 4's original scope; the current combined suite has 428 passing cases.

## 1. Purpose and visible result

Let a student create a practice account, sign in, open their own private page, and sign out. TradeSim needs an identity system before it can assign future holdings and transactions to the correct person.

The visible result will be registration and login forms, an account indicator in the header, a logout button, and sign-in protection for Portfolio and History. Those two pages will identify the signed-in student but remain clearly labeled placeholders for their future financial displays.

This is a specification: an agreement about the required behavior, not implemented functionality. The implementation/test plan comes after approval. Pytest tests must then be defined and run, and their expected failures checked, before application changes begin.

### Approved decisions

- Accounts use a username and password, without collecting email addresses or real names.
- Each successful registration receives **$10,000.00 in virtual USD**, exactly once.
- Cash is saved now; displaying the account balance and holdings remains Week 5 work.
- Registration leads to the login page; it does not automatically sign the student in.
- Portfolio and History require login. Home, Stocks, Leaderboard, and Learn remain public.
- This remains a local classroom application, not a public authentication service.

The original HTML roadmap suggested $10,000 as an example. Approval of this specification makes that amount the explicit project rule for new registrations.

## 2. Scope

### Included

- Registration, login, logout, and clear form feedback.
- Validation on the server, even when browser validation is bypassed.
- Salted password hashing using an existing, maintained library.
- Signed login sessions and basic cross-site request forgery (CSRF) protection.
- Access restrictions for Portfolio and History.
- One-time starting virtual cash recorded during account creation.
- Keyboard-friendly, responsive forms using the existing page design.
- Safe handling of missing storage, duplicate names, and unsuccessful sign-ins.
- A beginner walkthrough and isolated unit/integration tests in the following SDD phases.

### Excluded

- Email, email verification, password reset/change, account deletion, or social login.
- Real identities, payments, brokerage connections, or real money.
- A displayed cash balance, holdings calculations, stock prices, buy/sell forms, or trade history records.
- Leaderboard rankings, public user profiles, administrative roles, and AI features.
- A schema migration, new database tables, or resetting existing data.
- Internet deployment, multi-factor authentication, distributed login throttling, compromised-password screening, and a claim of production readiness.

The last group is a limitation, not permission to publish an unfinished login system. Deployment would require a separate security specification and review.

## 3. User stories

1. As a learner, I can create a practice account so future activity can belong to me.
2. As a returning learner, I can sign in with my saved credentials after restarting the application.
3. As a signed-in learner, I can recognize which account I am using and sign out on a shared computer.
4. As a visitor, I am asked to sign in before opening private account pages.
5. As a student developer, I can explain why a password hash, a user ID, and a session have different jobs.

## 4. Browser behavior and routes

The six existing navigation destinations remain available. Authentication controls are a separate account area in the shared header, not replacements for the main navigation.

| Address and method | Signed-out behavior | Signed-in behavior |
| --- | --- | --- |
| `GET /register` | Show a Create Account form; HTTP 200. | Redirect to `/portfolio`; HTTP 302. |
| `POST /register` | Validate and create an account, or show a safe error. | With a valid CSRF token, redirect to `/portfolio` using HTTP 303; do not create another account. |
| `GET /login` | Show a Log In form; HTTP 200. | Redirect to `/portfolio`; HTTP 302. |
| `POST /login` | Check credentials and establish a session, or show a safe error. | With a valid CSRF token, redirect to `/portfolio` using HTTP 303; do not switch accounts. |
| `POST /logout` | With a valid CSRF token, clear the session and redirect home; HTTP 303. | Clear the session and redirect home; HTTP 303. |
| `GET /logout` | HTTP 405; must not change sign-in state. | HTTP 405; must not sign the user out. |
| `GET /portfolio` | Redirect to `/login`; HTTP 302. | Show a private Portfolio placeholder; HTTP 200. |
| `GET /history` | Redirect to `/login`; HTTP 302. | Show a private Transaction History placeholder; HTTP 200. |
| `GET /`, `/stocks`, `/leaderboard`, `/learn` | Retain their public content; HTTP 200. | Retain their public content with the account indicator. |

HTTP codes are the server's short outcome labels: **200** means a page was returned, **302/303** direct the browser elsewhere, **400** rejects an invalid submission, and **405** refuses that request method. A successful form submission redirects so refreshing the resulting page does not repeat the submission.

All successful sign-ins go to `/portfolio`. User-supplied `next`, `redirect`, `user_id`, or `username` query parameters must not change the redirect destination or whose private page is shown. Returning automatically to a previously requested page is deferred.

## 5. Account creation requirements

### A-REG-1 — Form and username

The registration form has labeled `username`, `password`, and `confirm_password` fields plus a Create Account button. Explain the validation rules beside the fields and say that this is a practice-only account. Recommend a nickname and a unique practice password, not a password used for school, email, or banking.

Before username validation, remove leading and trailing whitespace. The resulting username must contain **3–30 characters**, using only ASCII letters `A–Z`/`a–z`, digits `0–9`, and underscore `_`. Internal spaces and other punctuation are invalid.

Save the accepted capitalization for display. Username uniqueness and login matching are case-insensitive for ASCII letters: `Student_1` and `student_1` refer to the same possible account. The existing database uniqueness constraint remains the final duplicate protection, including when two submissions race to register the same name.

### A-REG-2 — Password rules

Require **15–128 Unicode characters** and an exactly matching confirmation. A password must contain at least one non-whitespace character. Permit spaces, Unicode letters, digits, and symbols; do not require a particular mix of uppercase letters or symbols. Reject control characters U+0000 through U+001F and U+007F, which do not belong in this single-line input.

Do not trim, lowercase, normalize, or silently truncate passwords. Leading/trailing spaces are part of the password. Count characters on the server; browser constraints are an extra usability aid, not the authority. Clear both password fields when redisplaying a failed form.

The minimum length follows guidance for password-only authentication; this project uses a longer maximum to allow passphrases. This does not implement every production recommendation. [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#implement-proper-password-strength-controls).

### A-REG-3 — Safe storage and one-time cash

A valid submission shall create exactly one `users` row with:

- A generated integer ID and the accepted username.
- A salted password hash, never the original password or confirmation.
- `cash_balance_cents = 1000000`, representing $10,000.00 in virtual USD.
- The existing database-generated UTC creation time.

Use the existing `users` schema unchanged. Its default cash value remains zero; registration must explicitly assign the starting amount. Starting cash is part of the inserted account row, not a separate update that might fail halfway through.

No quotes, holdings, or transaction records are created. A starting credit is not a simulated stock purchase, so it must not be inserted as a BUY transaction. Existing users and stock records remain unchanged.

The same password used by two test accounts shall produce different stored hashes because of random salts. Use Werkzeug's password-hashing/checking helpers, not a custom hashing algorithm. For this runtime, require the explicit method `pbkdf2:sha256:1000000` with a fresh random salt of at least 16 characters. A read-only environment check on 2026-10-19 found that the current Python lacks `hashlib.scrypt`; relying on Werkzeug's default scrypt method would therefore be unsuitable here. PBKDF2 is a supported compatibility choice, not a claim that it is the preferred algorithm for every deployment. [Werkzeug security helpers](https://werkzeug.palletsprojects.com/en/stable/utils/#werkzeug.security.generate_password_hash).

### A-REG-4 — Success and failure

After a committed registration, redirect to `/login` using HTTP 303 and display an account-created message. The student is still signed out. Reloading that destination must not insert another row or award more cash.

Missing/invalid fields or mismatched passwords return the registration form with HTTP 400, helpful errors, and no inserted account. A duplicate username also returns HTTP 400 with a message such as “That username is unavailable. Choose another.” Preserve only a safely escaped, bounded username value in the form, never a password.

The duplicate message intentionally reveals that a nickname is unavailable. This is a stated classroom usability tradeoff, not a guarantee against account enumeration. Other database failures must not be incorrectly reported as duplicate names.

## 6. Login, session, and logout requirements

### A-AUTH-1 — Credential checking

The login form has labeled username/password fields and a Log In button. Normalize the username in the same way as registration. Preserve the password exactly. Missing, malformed, overlong, unknown-user, and incorrect-password submissions return HTTP 400 with the same general message: “Invalid username or password.” They must not create a login session or modify any stored account.

Use the stored password hash to verify credentials. For an unknown, otherwise valid username, perform a comparable dummy password-hash check instead of immediately skipping password work. A malformed/unsupported stored hash must fail closed with the general login error, not authenticate the user. This reduces a basic timing difference; it is not a promise of perfectly identical request timing. Generic failure messages follow [OWASP's authentication error guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-and-error-messages).

Successful login clears previous session data, establishes the verified user ID in a fresh logical session, rotates the CSRF token, and redirects to `/portfolio` with HTTP 303. Signing in never grants more cash or changes holdings/history.

### A-AUTH-2 — Session identity and expiry

Use Flask's signed cookie session. Store the integer `user_id` as the only account identity in it; framework metadata and a CSRF token are allowed. Never store the password, password hash, cash balance, or entire database row in the cookie. Obtain the current username from the database, not from a URL or submitted form.

Validate the current user on requests that carry a user identity. An invalid ID type, nonexistent user, expired cookie, or invalid signature must not grant access. A stale/nonexistent user ID is cleared and treated as signed out. A database outage is different from “wrong password” and follows section 8.

An authenticated session expires after **30 minutes of inactivity**. Requests using a valid signed-in session refresh the cookie lifetime; a cookie whose signature is already too old cannot refresh itself back into a valid login. Explicit logout is the reliable way to leave a shared browser; do not tell students that closing a tab necessarily signs them out.

A signed cookie can be read by its holder; signing detects tampering rather than hiding its content. Clearing it on logout ends this browser's current session, but does not revoke a separately copied valid cookie on the server. Server-side revocation and logout-all-devices are outside this increment.

### A-AUTH-3 — Signing key and cookie configuration

Use a cryptographically random signing key, never a committed fixed key. Allow an explicit `TRADESIM_SECRET_KEY` environment setting; an explicitly supplied empty value or value shorter than 32 characters must cause a clear startup/configuration error without printing the value. Documentation shall recommend generating at least 32 random bytes, not choosing a memorable phrase.

For convenient single-process local learning, if the setting is absent, generate a fresh key in memory at process startup. Do not create a secret file or write a key to logs. With this fallback, restarting the server invalidates old sessions but preserves accounts; students can log in again. A stable configured key permits sessions to survive restarts until expiry. Multi-worker deployment is not supported by this fallback.

Set the session cookie to `HttpOnly` and `SameSite=Lax`. Its `Secure` flag is false for the current loopback HTTP preview and must be configurable to true for HTTPS. The local exception must be documented; ordinary HTTP is not suitable for transmitting real credentials over a network. Use a 30-minute permanent-session lifetime with refresh enabled. Flask documents these cookie protections and signature expiry in its [web security guidance](https://flask.palletsprojects.com/en/stable/web-security/#set-cookie-options).

### A-AUTH-4 — Logout and account isolation

Logout is a CSRF-protected POST button, not a state-changing link. A valid logout clears all session data and redirects home; subsequent requests for Portfolio or History require login. Calling logout while already signed out is harmless when the request has a valid token.

Separate browser sessions must retain separate identities. Signing out browser A must not sign out browser B. A private page must not display another account's name or accept another user's ID through a query string or form field. There are no per-user lookup URLs or administrative bypasses in this increment.

## 7. Form safety and private-page display

### A-SAFE-1 — CSRF protection

Every registration, login, and logout form contains a hidden, unpredictable CSRF token tied to its browser session, generated from at least 32 random bytes. Check submitted tokens using a constant-time comparison before credential checking or database writes. Missing, incorrect, or another browser's token returns HTTP 400 with a friendly instruction to reopen the form and try again.

Invalid tokens must not create accounts, switch users, log a user in, or log a user out. Tokens may be reused within the same session but must change when successful login, registration, or logout replaces/clears that session. SameSite cookies supplement this protection; they do not replace it. Flask does not automatically protect ordinary forms against CSRF. [Flask CSRF discussion](https://flask.palletsprojects.com/en/stable/web-security/#cross-site-request-forgery-csrf).

### A-SAFE-2 — Input, output, and request limits

- Use SQL parameters for all supplied values. Never build SQL by joining a username or password into a query string.
- Keep Jinja's normal HTML escaping. Never mark user-supplied names or error text as trusted HTML.
- Do not log form bodies, passwords, hashes, session cookies, tokens, or signing keys. Do not put these values in URLs or success messages.
- Limit request bodies to **16 KiB (16,384 bytes)**. Oversized requests return a friendly HTTP 413 without creating an account, granting a login, switching users, or logging the current user out.
- Send `Cache-Control: no-store` on HTML responses, including authentication forms, private pages, errors, and redirects. After logout, a new private-page request must fail authentication; browser history is not a substitute for server checks.
- No runtime network service, new package, or JavaScript is required by this feature.

### A-UI-1 — Shared header and placeholders

When signed out, the header shows Create Account and Log In links. When signed in, it shows “Signed in as [username]” and the logout button instead. Keep the six main navigation links and their active-page indication. Account-page links identify their current page accessibly without changing which main destination is active.

Portfolio identifies the signed-in account and states that its virtual cash and holdings display is coming in Week 5. Remove the old claim that no accounts exist. History identifies the same account and explains that the simulated buys/sells display is coming in a later week. Neither page reads or displays financial data in this increment, and neither invents sample activity.

Home, Stocks, Leaderboard, and Learn retain their existing feature boundaries. All pages, including new forms and rendered error pages, retain “No real money and no real trades are involved” and “Educational use only; not financial advice.”

### A-UI-2 — Accessibility

Reuse the existing responsive layout. Every input has an associated visible label; password inputs use the password type. Use appropriate autocomplete values: `username`, `new-password` for registration/confirmation, and `current-password` for login. Allow paste and password managers.

Show errors in an accessible summary and associate field-specific errors with their fields where applicable. Do not communicate errors only by color. Buttons and links must work by keyboard and show a visible focus indicator. At 320-pixel and 1280-pixel viewport widths, forms, long valid usernames, and account controls must remain usable without horizontal page overflow. No custom animation or JavaScript validation is needed.

## 8. Database lifecycle, errors, and earlier requirements

### A-DATA-1 — Preserve Week 3 storage

Use the existing configured database path and connection lifecycle. Keep foreign-key enforcement, parameterized queries, context cleanup, and non-destructive initialization. No automatic database/table creation or seeding occurs on import, form display, form submission, or page visits.

Registration is the only new database-writing operation. Commit a valid registration once; roll back a failed write. Failed registration, login, logout, and private-page reads must not change existing balances or any other saved records. Re-running `init-db` after registration must still preserve accounts and their balances.

### A-DATA-2 — Unavailable storage

With no authenticated identity, public pages and GET registration/login forms must remain usable even if the database is absent. A signed-out request for a private page still redirects to login without requiring a database lookup.

When a request actually needs storage and it is missing, uninitialized, incompatible, corrupt, locked, or unavailable, return a friendly HTTP 503 page rather than a traceback or a misleading successful login. Provide the setup command `python -m flask --app app init-db` for a new setup and tell the student to seek help if initialization reports incompatible storage. Do not show database paths, SQL, hashes, or submitted passwords in the response, and do not rebuild or delete storage.

If storage fails while resolving an existing signed-in identity, fail closed with HTTP 503 rather than using unverified cookie values to show a private page. The logout endpoint must still allow a valid CSRF-protected session clear without depending on database availability.

### A-REGRESSION-1 — Intentional changes to earlier specifications

Approval of this specification replaces these older requirements when this increment is implemented:

- Week 2's anonymous HTTP 200 behavior for Portfolio and History becomes login protection.
- The Portfolio placeholder no longer says that no account exists.
- Week 2's exact six-link header expectation becomes six main navigation links plus separate account controls.
- Week 3's ban on account functionality/starting cash applied to that storage-only increment; registration now adds those approved capabilities without changing its schema or CLI behavior.

The existing 129 passing cases are the last verified baseline, not a promise that every old assertion remains unchanged. The later test plan must identify and replace assertions superseded by this specification while preserving unrelated coverage. No test files change during this drafting stage.

## 9. Acceptance criteria

These describe observable results, not an implementation sequence. Detailed pytest cases and the requirement-to-test mapping belong to the Planning phase.

1. A visitor can reach registration/login from each public page, read the practice-only notice, and submit labeled forms by keyboard.
2. Valid registration stores one user with the accepted display name, a salted hash, 1,000,000 cash cents, and a valid UTC timestamp. Other tables are unchanged.
3. Registration redirects to login without authenticating. Refreshing the destination does not insert another account or add more money.
4. Username/password boundary values follow the stated rules, including ASCII-only usernames, whitespace treatment, password length, and exact confirmation. Invalid submissions add no rows and do not echo passwords.
5. Duplicate names, including differently capitalized versions, are rejected without changing the original account. A duplicate constraint failure during insertion is handled safely.
6. Stored hashes verify the correct password, reject an incorrect one, and differ between two accounts created with the same password. Plaintext passwords are absent from stored rows and cookies.
7. Correct credentials log in and open Portfolio. Wrong, missing, and unknown credentials share the general error and never authenticate; unsupported stored hashes fail closed.
8. Registration, login, logout, repeat sign-in, page refreshes, and `init-db` never reset an existing account's cash or award the starter amount again.
9. Signed-out visitors are redirected from Portfolio and History. Signed-in users see their own username and truthful coming-soon messages, with no cash/holdings display yet.
10. Two independent browser clients remain isolated. Attempts to select another user's ID or control a redirect through input do not change identity or destination.
11. Successful login replaces old session state. Logout clears it, GET logout cannot change it, and signed-in register/login submissions cannot create/switch accounts.
12. Invalid signatures, expired sessions, invalid ID types, and missing users never grant access. The inactivity lifetime and configured cookie protections match section 6.
13. Each state-changing form requires its own browser's valid CSRF token. Missing, wrong, cross-session, and pre-login tokens after successful login are rejected without the requested state change.
14. A configured key is respected; missing configuration uses an in-memory random key; explicitly invalid keys fail safely. Accounts persist across processes while fallback-key sessions do not.
15. Requests exceeding 16 KiB receive HTTP 413 without account writes or sign-in/sign-out changes. HTML responses carry the no-store cache policy, and input is parameterized/escaped.
16. A storage failure during registration leaves no partial account; unavailable storage returns safe HTTP 503 when needed. Public signed-out GETs do not create or require a database. Logout can clear a valid session during a storage outage.
17. Week 3's schema, seeds, CLI persistence, non-destructive initialization, and connection tests remain valid. Only documented navigation/placeholder expectations change.
18. The forms and account controls pass manual keyboard and narrow/wide-screen checks. Notices, headings, field labels, error messages, and focus indicators remain readable.
19. New unit and integration tests use pytest, temporary databases, test-only signing keys, and independent clients. They never register accounts in the student's default practice database. Expiry checks must not require real 30-minute waits.
20. The walkthrough explains the data flow and safety limitations and supplies small exercises the student can perform and describe independently.

## 10. Student explanation: how the future feature will work

### Registering is like joining a school club

The registration form is the membership form. Flask receives its answers, checks the rules, and asks SQLite to save a new member. The database assigns an ID so two records can refer to the same person without repeating their details.

The cash amount is an integer: `1000000` cents divided by `100` is `$10,000.00`. This avoids storing money as approximate floating-point numbers. It is only a score inside the simulator; it cannot be withdrawn or spent outside TradeSim.

### A hash is not an encrypted password you can unlock

A password-hashing function transforms the password using a random **salt** and deliberately costly computation. The salt is not a second secret; it makes accounts with the same password receive different stored results. At login, the library checks the supplied password against the saved result. The app does not retrieve an original password from the database.

Hashes reduce risk if a database is exposed, but weak passwords can still be guessed. We use an established library because designing password cryptography is not a beginner exercise.

### A session is a signed visitor pass

After checking your password, Flask gives the browser a signed cookie containing your user ID. On later requests, Flask checks that signature and looks up the current account. The signature is like a tamper-evident seal, not a locked box: cookie contents must not contain secrets.

**Authentication** asks “Who is this?” **Authorization** asks “May this person open this page?” Login answers the first question; the Portfolio/History restrictions answer the second.

### A CSRF token helps detect an unwanted form submission

A browser automatically sends cookies with some requests. A CSRF token adds a value that the real TradeSim form supplies and the server checks. It helps stop another website from tricking the browser into performing an account action. It is separate from the password and does not prove the student's identity by itself.

### Five events you should eventually explain

1. The browser requests a registration form with GET: it is asking to read a page.
2. It submits fields with POST: it is asking the server to perform an action.
3. Flask checks the form token and input, hashes the password, and commits a user row.
4. Later, a valid login creates a session; private requests use its verified user ID.
5. Logout clears that session, while the saved account remains in SQLite.

## 11. Small learning checkpoints

**Current handoff:** the approved feature and its deferred browser verification are complete. Read the [account walkthrough](../lessons/0004-accounts-walkthrough.md) and try the small practice-account journey. The [browser checklist](../lessons/0004-browser-checklist.md) records observations; the [testing checkpoint lesson](../lessons/0004-testing-checkpoint.md) preserves the earlier failing baseline.

**After implementation, the walkthrough shall guide these tasks:**

1. Create one nickname-based practice account and explain each field's validation rule.
2. Try a duplicate username and an incorrect password; explain why neither changes saved data.
3. Log in, identify the username in Portfolio, log out, and try the private URL again.
4. Use a separate browser profile/private session for a second account and check that identities do not mix. Two tabs in one profile usually share cookies.
5. Restart the local server and log in again; explain the difference between a persistent database account and an expired/replaced session.
6. Explain the fake starting balance, a password hash, a session cookie, and CSRF in your own words without displaying credentials in the final presentation.

AI remains a later milestone. This week teaches web forms, validation, authentication, access control, persistence, and security basics; it does not add or claim any AI behavior.

## 12. Approval and execution record

- Specification approval: **Approved by the project owner through “continue” on 2026-10-19**, responding to the approval request. No changes requested; the $10,000 virtual starting amount is included.
- Implementation/test plan: **Approved through “continue”** — [plan 0004](../plans/0004-accounts-and-login-plan.md).
- New or revised pytest tests: **Defined and validated at the pre-implementation checkpoint, recorded 2026-10-26.** All 382 cases collect; the full run has 145 passes and 237 expected failures.
- Implementation authorization: **Project owner replied “continue” to the explicit implementation request on 2026-10-26.**
- Application implementation: **Completed within the approved Week 4 scope on 2026-10-26.** No schema, dependency, trading, financial-display, or AI changes.
- Automated verification: **382 passed in 238.50 seconds**, using the previously defined suite without changing its tests during implementation.
- Local preview: **GET /register returns HTTP 200 at 127.0.0.1:5051.** The existing practice database was not used for automated account creation and its file checksum was preserved.
- Manual verification: **Completed 2026-11-01.** Initially blocked by unavailable browser tools on 2026-10-26. Later actual browser observations covered criterion 18: both viewport sizes, forms/errors, long nickname, labels, visible keyboard focus, Enter submission, and keyboard logout. See the [checklist](../lessons/0004-browser-checklist.md). Temporary data only; viewport restored and test server stopped.
- Drafting deferral, 2026-10-26: **The project owner authorized drafting [specification 0005](0005-virtual-cash-and-portfolio.md) while these manual checks remain open.** This does not mark criterion 18 passed, close Week 4, approve the next specification, or authorize its implementation.
- Learner material: [Week 4 account walkthrough](../lessons/0004-accounts-walkthrough.md) explains the actual implementation, test evidence, limitations, and exercises.

The specification, plan, tests, and implementation were completed in that order. Browser verification was marked complete only after actual observations, not by the drafting deferral. Week 5 has since been approved and completed under its own specification and plan; it does not change this increment's historical scope.
