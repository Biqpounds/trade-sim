# Plan 0012 — Complete Weeks 12–16

Written 2026-11-02 after the owner's explicit approval of specification 0012, before new tests or implementation. This is an execution plan, not a claim of separate user review.

Execution finished 2026-11-08. See the [completion record](../lessons/0012-0016-verification.md) for measured results, the extracted submission test, and the clean-install/local-HTML visual verification limits. Student study, reflection and submission remain human tasks.

## Order and storage

Capture a read-only digest of all eight main database tables before work. Use pytest temporary databases and a separate demo process for every mutation. Compare the main records after verification. No schema changes are planned. Preserve the normal preview on port 5051; use 5053 for the demo and stop verification-only servers.

For each stage: define tests, run them and inspect expected failures, implement, then rerun the relevant checks. Record actual results in `docs/lessons/0012-0016-verification.md`. A failure caused by broken test setup must be repaired before it counts as a feature baseline.

## Week 12: explain a measured result

Add `insights.py` with a pure `explain_analysis(analysis)` function. It receives the existing result from `trends.analyze_samples`, verifies its facts against those same in-memory samples, and returns summary, explanation, concept, reflection, notice and optional range. No database or network calls. The route loads a trend once and passes its analysis into this function. Jinja renders ordinary escaped text in a new section.

Tests: rising/falling including unchanged steps, mixed with positive/zero/negative totals, flat, rounded average tie, incomplete counts, tiny/large cents, input immutability, corrupt analysis rejection, word limit, fixed non-advice notice, HTML escaping and one snapshot load per request. Existing trend tests cover snapshot consistency and eight-table preservation. Add the new imported module to subprocess-copy helpers.

## Week 13: independently expected examples

Add `data/evaluation_cases.json` with version, unique IDs, samples and independently calculated expected values. Add `evaluation.py`: strict dataset validation, `evaluate_dataset`, a command-line entry point with `--dataset` and required fresh `--output-dir`, and saved `report.json`/`report.html`. A fresh directory avoids overwriting unrelated files. HTML uses escaping. Reports carry method/dataset versions, actual explanations, individual checks and failures. CLI exits 1 on mismatches and 2 on malformed input/output problems. Only ValueError from input validation counts as an expected rejected sample.

Tests: all required scenarios, deliberately wrong expected facts, malformed/duplicate cases, unexpected exceptions, safety/word-limit checks, hostile report text escaped, report content, exit statuses, existing-directory/symlink protection, deterministic outcomes and no main-database dependency. Run the actual command and retain its generated reports.

## Week 14: local safeguards

Keep `security.py` protections and add response headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`. Add a 500 handler using the existing generic error template. Register a status-500 handler, not a catch-all that masks HTTP exceptions. Normal `python app.py` uses loopback:5051 with debug off; explicit `flask --debug` remains available to a developer.

Tests: success/error/static headers, Allow preservation, intentional unexpected view failure under normal non-testing mode, no exception contents in response, and safe startup arguments. Reuse existing account, CSRF, body size, ownership, trade replay/rollback/stale-price tests. Review SQL and public templates. Document specific protections and classroom limits.

## Week 15: navigation and a disposable demo

Add a skip link and focusable main target, clear home actions, and a config-controlled Demo mode notice. Preserve six navigation links. Strengthen wrapping/focus only where needed.

Add `demo.py`. `prepare_demo()` creates its own fresh temporary directory, sets the existing Flask application's DATABASE only in the separate demo process, configures a distinct cookie name and fresh secret, invokes existing setup commands, creates fictional accounts with `create_account`, runs buy/sell through `execute_trade` and signed intents, and opts in only the synthetic comparison account. It accepts no database-path parameter. CLI validates port (5051 forbidden), binds loopback, turns debug/reloader off and reports a readable occupied-port error. Each launch creates new data; no reset/delete endpoint. Explain that its app configuration must be used in a dedicated process, while pytest restores configuration after tests.

Tests: exactly stated cash/holdings/cost/realized/unrealized/return/history, strong hashes and real login, two fresh distinct databases, original records unchanged, separate cookie, demo label absent in normal mode, CSRF rejection, signed trade/replay protections, port checks and normal navigation/skip target. Check actual browser at 320×568 and 1280×800 using synthetic accounts, including registration, login, rejected purchase, successful trade, history, insights, leaderboard join/leave and logout. Preserve screenshots and observation notes. Do not label unperformed screen-reader/peer tests as passed.

## Week 16: learning and handoff

Create five walkthroughs with code references, examples and exercises. Write final report, 12-slide offline HTML presentation, 4–6 minute script, demonstration checklist, teacher Q&A, setup/troubleshooting and reflection prompts. Use existing branding, real screenshots and implemented architecture. Explain all eight tables, request flow, exact money, atomic updates, valuation, fixed rules and evaluation limitations. A local HTML project hub links artifacts and distinguishes main and demo. User-approved HTML output overrides the presentation skill's default destination.

Add a small packaging tool with an explicit allowlist of source/resources/docs. Test exclusion of private/runtime files, manifest hashes, refusal to replace an existing output, and archive contents. Include no account data. Validate local links and required artifacts, inspect/extract the ZIP, and run tests from the extracted source with the available environment. Attempt an isolated dependency install if practical; record whether fresh installation actually succeeded.

## Finish checks

Run the complete suite twice after final code changes; preserve counts/timings. Run evaluation and browser journey. Compare main-table digests before/after. Generate archive after documents contain final measured evidence, verify hashes/links and extracted tests. Keep normal preview available; demo launch is repeatable. Technical completion does not claim the student has studied, rehearsed, supplied genuine reflection, or submitted to school.
