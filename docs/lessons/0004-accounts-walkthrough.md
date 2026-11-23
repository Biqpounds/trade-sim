# Week 4: accounts, login, and private pages

**Implemented:** 2026-10-26.  
**Automated verification:** 382 pytest cases pass.  
**Browser verification update, 2026-11-01:** deferred keyboard/layout checks passed at 320 × 568 and 1280 × 800 using disposable data. See the [recorded observations](0004-browser-checklist.md).

This lesson describes the original Week 4 checkpoint. The [Week 5 lesson](0005-portfolio-walkthrough.md) supersedes its statements that Portfolio's cash/holdings display is still unavailable. History remains a placeholder.

## 1. What you can do now

You can create a practice account, log in, open your private Portfolio and History pages, and log out. The header tells you which account you are using. If you are signed out, opening either private page sends you to Log In.

A new account receives $10,000 of **pretend money**, saved as 1,000,000 cents. The cash is stored now but will not be displayed until Week 5. Portfolio and History still say “Coming soon” because they do not yet show holdings or trades. Stocks, rankings, and AI remain future work.

This is a local classroom project, not a public account service. Use a nickname and a unique practice password. Do not reuse school, email, or banking credentials.

## 2. Try the smallest complete journey

Open [Create Account in the local preview](http://127.0.0.1:5051/register). If the preview is not running, activate the project's virtual environment and run:

```bash
python -m flask --app app run --host 127.0.0.1 --port 5051
```

Keep that terminal running while using the app. Stop your own server with Control+C. Use loopback (`127.0.0.1`), not a public/network address. If port 5051 is already in use, check the existing preview first instead of starting another server on the same port.

For a new setup only, initialize the database before registering:

```bash
python -m flask --app app init-db
```

Repeating initialization preserves existing records; it is not a reset command. If it reports incompatible storage, ask for help rather than deleting the database.

Your first exercise:

1. Create an account with a nickname containing 3–30 ASCII letters, digits, or underscores. Choose your own practice passphrase of 15–128 characters and confirm it exactly.
2. Notice that account creation sends you to Log In. Registration does not automatically log you in.
3. Enter a wrong password once. The message is deliberately general: “Invalid username or password.”
4. Log in correctly. Check your name in the header and on Portfolio, then open History.
5. Choose Log Out. Try Portfolio again; you should be sent to Log In.

Do not share your password or screenshots of stored hashes in your presentation.

## 3. The architecture: each file has one main job

| File | Its job | Everyday comparison |
| --- | --- | --- |
| `app.py` | Connect the application, database commands, account routes, and private-page guards. | A switchboard directing requests. |
| `auth.py` | Validate input, create accounts, check passwords, load the current user, and handle account routes. | A membership desk. |
| `security.py` | Configure signed sessions, check form tokens/body sizes, and render safe error pages. | Shared safety rules for the desk. |
| `database.py` and `schema.sql` | Reuse Week 3's storage connections, checks, tables, and initialization. Neither file changed. | The existing filing system. |
| `templates/auth/` | Display registration and login forms with labels, help, and errors. | The forms a member fills in. |
| `templates/base.html` | Display shared navigation, account controls, and success messages. | The signboard visible in every room. |
| `templates/error.html` | Explain expected errors without exposing private technical details. | A helpful instruction card when something goes wrong. |
| `static/style.css` | Style forms, errors, buttons, wrapping, and keyboard focus. | The visual arrangement of the desk and forms. |

The account routes live in a Flask **Blueprint**. A Blueprint groups related routes; it is not another server. `app.py` registers it once. The account module uses Flask's current request and application context, rather than importing the main app back and creating a circular dependency.

## 4. Follow one registration from click to saved row

```text
Browser requests /register with GET
    → Flask displays the form and its hidden CSRF token
Browser submits the form with POST
    → Check the request size and form token
    → Check the username, password, and confirmation
    → Generate a salted password hash
    → Insert the complete user record in one database transaction
    → Redirect with 303 to /login and show the success message
```

**GET** asks to read a page. **POST** asks the server to perform an action. The redirect after a successful POST means refreshing the next page does not repeat registration.

In `auth.py`, `normalize_username()` removes whitespace at the ends of a username but keeps capitalization. `valid_username()` checks the already-normalized name. The regular expression `[A-Za-z0-9_]{3,30}` means “3 to 30 characters chosen from these listed characters.” It does not allow every writing system or punctuation mark in usernames.

`valid_password()` uses different rules: Unicode and spaces are allowed, but the password cannot be only whitespace, outside 15–128 characters, or contain control characters. It does not trim, lowercase, or truncate passwords. Those changes would alter what the student chose.

`validate_registration()` returns a dictionary of field errors. Because this function does not use a browser, session, or database, a unit test can check it directly.

`create_account()` inserts the username, password hash, and starting cash together. The database generates the ID and creation time. The connection's transaction context commits on success and rolls back on an error. This prevents a partial account from being left behind if part of the operation fails.

The SQL statement uses `?` placeholders and supplies the values separately. That keeps submitted values as data, not executable SQL instructions. The database's unique username constraint is the final duplicate check, even if two people submit the same nickname close together.

## 5. Why the database stores a hash

A password hash is a value computed from the password using deliberately expensive work. It is not a password encrypted so that the app can unlock it later. At login, a library checks the supplied password against the stored hash.

A random **salt** makes the same password produce different stored results for different accounts. The salt does not need to be secret. It helps prevent shared passwords from having identical stored hashes.

We use Werkzeug's established helpers with the approved `pbkdf2:sha256:1000000` method and a 16-character salt. The final number is the iteration count. We do not implement our own cryptography, and the tests do not weaken the hash settings to run faster.

The explicit method is necessary for this project's Python runtime, which lacks the scrypt support used by the library's default. Unsupported or malformed stored formats fail login rather than crashing or granting access. This increment accepts the exact format it creates; importing accounts using another hash format would require separate work.

## 6. Login, sessions, and private pages

`authenticate()` reads the matching username and checks the password. It returns a verified user ID or `None`. Unknown valid usernames still trigger a dummy hash check, reducing an obvious timing difference. Incorrect login messages do not reveal whether the name or the password was wrong.

On success, the login route clears the old session, saves `user_id`, creates a new form token, marks the session permanent, and redirects to Portfolio. **It performs no cash update.** The starting amount exists only in the registration insert.

A **session cookie** is like a signed visitor pass. It contains the user ID and a little security/framework information, not a password, password hash, or balance. Signing detects changes; it does not hide the cookie contents from its holder.

`load_logged_in_user()` validates the ID and reads the current ID/name from SQLite into `g.user`. Flask's `g` holds information for the current request. It is not a global shared account that other browsers can inherit.

The `@login_required` decorator wraps Portfolio and History. A decorator adds a check around an existing function: if there is no verified user, redirect to login; otherwise run the page function. The user cannot choose another account by adding `?user_id=...` to the address.

**Authentication** asks “Who are you?” **Authorization** asks “May you open this page?” Checking a password handles the first; the private-page guard handles the second.

## 7. The other safeguards, in plain language

- **CSRF token:** a hidden, random form value tied to the browser session. The server checks it before an account action. A token from another browser, or from the old session before login, does not work. `secrets.compare_digest()` handles the comparison.
- **Request size:** forms larger than 16,384 bytes receive 413 before an account action. A bounded extra-byte check handles streams whose size was not announced. Reading accepted bytes again lets Flask parse the form normally.
- **Safe output:** Jinja escapes names so text such as an HTML tag is displayed as text rather than executed. Password fields are never repopulated after an error.
- **No-store responses:** HTML pages, redirects, and errors tell the browser not to cache them. The server still checks permission on every new private-page request.
- **Safe storage failures:** missing, incompatible, corrupt, or locked storage returns a 503 explanation when storage is needed. Page visits never automatically create or repair the database.
- **Logout during an outage:** logout checks the form token and clears the session without reading the database. It can still work when storage is unavailable.

These safeguards reduce specific risks. Passing tests is not proof that a classroom application is ready for public deployment.

## 8. What happens when you stop the server?

Accounts stay in the SQLite file. Sessions depend on the signing key as well as the saved account.

If `TRADESIM_SECRET_KEY` is not configured, the app generates a fresh random key in memory when the process starts. Restarting invalidates old session cookies, but you can log in again with the saved account. No key file is created.

A stable environment key lets unexpired sessions survive a restart. If you configure one later, generate at least 32 random bytes using a cryptographic generator and keep it out of source files, chat, screenshots, and logs. Do not choose a memorable phrase. An explicitly empty setting or one shorter than 32 characters stops startup without printing its value.

Authenticated sessions expire after 30 minutes of inactivity. Valid requests refresh that lifetime. Closing a tab is not a reliable logout; use the button. Logout clears this browser's session but cannot revoke a separately copied, still-valid cookie on the server.

Cookies use HttpOnly and SameSite=Lax. Secure is false only for our local HTTP preview and can be set true in Flask configuration for HTTPS. Changing that flag alone does not make this a production service. Public deployment, password recovery, multi-factor authentication, rate limiting, and server-side session revocation are outside this milestone.

## 9. What the test results prove—and do not prove

Before implementation, 382 cases collected: 145 passed and 237 failed because account behavior was missing. After implementation, the unchanged test suite reports **382 passed in 238.50 seconds**. Real password hashing is deliberately costly, so this run takes longer than the earlier homepage checks.

Tests cover input boundaries, registration, password hashes, one-time cash, login/logout, independent clients, expiry, invalid tokens, oversized forms, safe storage errors, and earlier database/navigation behavior. They use temporary databases rather than adding accounts to your saved project database.

Run the full suite with the virtual environment active:

```bash
python -m pytest -q
```

The planned visual and keyboard checks could not be completed on 2026-10-26 because browser automation was unavailable. They remained open until actual inspection on 2026-11-01, when both viewport sizes, forms/errors, long nickname, labels, keyboard focus, Enter submission, and logout passed. A successful HTTP response alone would not have established those results.

## 10. Small learning tasks before Week 5

1. Explain why a second login does not add more pretend money. Find the one place in `auth.py` that assigns `STARTING_CASH_CENTS`.
2. Try a differently capitalized version of an existing nickname when registering. Explain why the database rejects it.
3. Use two separate browser profiles/private sessions for two practice accounts. Check that each shows its own name and that logging out one does not log out the other. Two ordinary tabs usually share cookies.
4. With the server running, use Tab and Shift+Tab through both forms. Check visible focus, labels, error feedback, Enter submission, and keyboard logout. Try narrow and wide windows, including a 30-character username; look for sideways overflow. Record what you actually observe.
5. Explain the journey “form → validation → hash → database → login → session → private page” without reading the code aloud.

You do not need to memorize all the security details. Start by understanding each file's job and one complete account journey. This week teaches web programming and security foundations; it does not add or claim any AI behavior.
