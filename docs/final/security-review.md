# Local classroom security review

Reviewed during completion of specification 0012. This is a focused code/test review, not a penetration test or production certification.

## Controls checked

| Area | Existing behavior and evidence |
| --- | --- |
| Identity | Every private request resolves the signed session ID against storage. User IDs supplied in forms do not select the account. Account and ownership tests cover this. |
| Passwords | PBKDF2-SHA256 with 1,000,000 iterations and random salt; no plaintext password column. Test/demo fixtures retain actual hashing. |
| Forms | Random CSRF tokens, format checks, constant-time comparison, 16 KiB request limit including unknown-length bodies. |
| Trade integrity | Timed signed intents bind account, stock, side and quote. The current quote is checked after taking a writer reservation. A stored nonce receipt makes replay idempotent. Cash, holding, transaction, cost and receipt commit together. |
| Data privacy | Private history and holdings use current account ID. Public board reads only consenting accounts and emits limited fields. New explanations/evaluation do not read portfolios. |
| Injection/HTML | SQL values use parameters. Dynamic SQL in history/valuation consists of fixed application fragments, not raw user input. Jinja escapes stored company text. No untrusted `safe` filter was introduced. Evaluation HTML escapes JSON and IDs. |
| Storage | Read-only views refuse missing/incompatible databases. Setup commands are explicit and non-destructive. Demo storage is newly allocated outside main storage. |

## Findings fixed

`python app.py` previously enabled debug mode. It now binds `127.0.0.1:5051` with debug off. The existing HTTP error renderer already receives wrapped unexpected 500 errors in normal mode; it now gives a fixed friendly 500 message. A test raises an exception containing private-looking diagnostic text and confirms that the response omits it.

Every response now declares `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`. HTML keeps `Cache-Control: no-store`. The 405 response retains its Allow header. Styles, forms and navigation still work because these additions do not block the app's own resources.

The Week 14 focused run passed **295 checks**, including authentication, existing security, trading and the new response/startup checks. The [completion verification record](../lessons/0012-0016-verification.md) holds the final complete-suite evidence.

## Remaining limits

This local classroom release has no password recovery, MFA, login throttling, server-side session revocation or public hosting configuration. Cookies use HttpOnly and SameSite=Lax, but Secure is false for loopback HTTP. A public deployment needs a separate design and review, including HTTPS, secret management, abuse defenses and an appropriate production server.

Server logs may contain developer diagnostics for an unexpected error. They are not the safe public error page and must not be shared indiscriminately. Evaluation reports contain only the chosen synthetic dataset and fixed explanations. Phrase checks are limited tests of these templates; they are not a general-purpose safety classifier.

Manual accessibility observations cover keyboard focus, skip navigation and selected phone/desktop pages. No screen-reader certification or classmate feedback is claimed.
