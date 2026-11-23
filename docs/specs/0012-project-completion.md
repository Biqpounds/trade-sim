# Specification 0012 — Complete TradeSim, Weeks 12–16

**Status:** Approved by the owner with “approve” on 2026-11-02; implementation and handoff completed 2026-11-08, with verification limits documented in the completion record.  
**Written:** 2026-11-02.  
**Starting checkpoint:** Weeks 1–11 implemented; last full verification was 591 passing tests.  
**Request:** “Continue very fast … finish everything now.”  
**Approval scope:** One approval of this specification authorizes all five stages below. After approval, write the implementation/test plan, define and validate tests, implement each stage in order, and finish the handoff without additional routine approval pauses. Do not claim the plan or code was separately user-reviewed.

## 1. The finished result

Deliver a complete **local classroom project**: working virtual trading, understandable educational insights, evidence that the rules behave correctly, a dependable separate demonstration, and materials the student can use to explain and submit the work.

Keep the existing Python/Flask/SQLite structure and beginner-friendly code. Preserve the approved features and eight database tables. Keep calculations in integer cents and prices clearly fictional. No broker, real money, real orders, external AI service, hosted publication, or required paid account is introduced.

The approved rules-first AI approach continues. The finished project must describe it accurately as human-written, rule-based analysis with templated educational language, not a trained machine-learning model or a forecast. No grading rubric requiring a trained model has been supplied; completion is measured against this specification and the accepted project requirements, not a promised grade.

## 2. Five stages, one approval

| Stage | Deliverable | Why the student needs it |
| --- | --- | --- |
| Week 12 | A “What does this mean?” educational panel | Turn measured facts into a short explanation the student can understand. |
| Week 13 | Evaluation scenarios, command and report | Demonstrate repeatable checks rather than simply claiming the analysis works. |
| Week 14 | Final regression/security review and targeted fixes | Check that new learning features do not break account or trading rules. |
| Week 15 | Accessibility/usability polish and an isolated demo | Make the project readable, navigable and dependable during class. |
| Week 16 | Presentation, final report, study guide and submission archive | Give the student a concrete explanation and runnable handoff. |

Each stage gets an entry in the execution record explaining what changed, why, the relevant programming/AI concepts, and actual verification results. Do not replace the earlier lessons or rewrite their historical test counts.

## 3. Week 12 — Educational insight panel

### C12-1: Location and structure

Extend the existing public `/learn/<symbol>` page with a clearly titled **What does this mean?** section. Retain its five dated inputs, metrics, label, formula and limitations. The new section contains:

1. A brief factual summary of the selected window.
2. A plain-language explanation of the pattern and average relationship.
3. One relevant learning concept and one reflection question.
4. A permanent educational-use/non-advice notice.

Use fixed sentence templates selected by validated analysis facts. Keep the new prose short enough to read comfortably: at most 200 words, excluding the existing input table and formula sections. It must not become an open-ended chatbot or accept free-text prompts.

### C12-2: Evidence and consistency

- Use the same five samples and result that Week 11 already calculated in its read snapshot. Do not fetch a second, potentially different window for the explanation.
- Statements about direction, first/latest prices, percentage change and latest-versus-average comparison must agree with the displayed analysis.
- The explanation may also teach **sample range**, defined exactly as highest selected price minus lowest selected price. If displayed, calculate it from the same five samples in integer cents. Label it a sample range, not a volatility estimate or a risk score.
- Rising/Falling explanations must not imply every step strictly changed; zero-change steps are allowed by the existing rules.
- Mixed explanations must make clear that the steps can rise and fall even if the final price is above the first. Flat means all selected prices are equal, not merely that first and last match.
- Keep comparisons based on unrounded values. Explain a visible rounding tie when necessary without changing the underlying label.
- Fewer than five samples gets an incomplete-data explanation using the real count. Do not show invented average/change/range statistics or an investment conclusion.
- Invalid selected facts retain the safe error behavior; neither the renderer nor the prose generator repairs corrupt data.

Example teaching content: “The window ends above its first price, but includes both increases and decreases. That is why this classroom rule labels it Mixed. Compare the path with the first-to-last change: they describe different aspects of the same samples.” This explains a measurement rather than recommending an action.

### C12-3: Language and privacy

The insight generator must be deterministic for the same inputs, have no database/network writes, and use no user cash, holdings, history, password, or membership information. Company names and other stored text must remain escaped in HTML.

No buy/sell/hold recommendation, price target, guarantee, prediction, personalized guidance, invented probability, or confidence score. Do not describe a larger sample range as proof that a stock is unsafe or a smaller range as proof that it is safe. The rules describe fictional observations only.

## 4. Week 13 — Evaluation and traceability

### C13-1: Human-authored evaluation set

Create a versioned local JSON evaluation dataset containing at least twelve distinct, named scenarios. Expected results must be written independently of the production calculation function; copying its output into “expected” results is not a valid evaluation.

Cover at least:

- Strictly rising, strictly falling, and flat sequences.
- Rising and falling sequences containing unchanged steps.
- Mixed sequences with positive, negative and zero overall change.
- The rounding example where the displayed newest price and average look equal but their exact comparison differs.
- Small valid cent amounts and large valid integer prices.
- Incomplete and empty histories.
- Invalid zero/negative or malformed input that must be rejected.

Each scenario includes synthetic sample inputs and its expected category or expected unavailable/error outcome. Include explicit expected numeric results where relevant. Use no real account records or external market data.

### C13-2: Repeatable evaluation command and report

Provide a documented local command that runs those scenarios through the analysis and educational explanation functions without needing the main database or a running server.

Its terminal summary and saved JSON/HTML report must show:

- Method/version identifier and evaluation dataset identifier.
- Total scenarios, passed count and failed count.
- Per-case input samples, expected outcome, actual outcome and a useful mismatch description.
- Numeric checks and applicable explanation-content checks.
- The generated explanation for complete/incomplete cases, so the student can trace an output to its evidence.

Exit successfully only if every required check passes. A failed scenario or malformed evaluation dataset must cause a nonzero exit, not be silently skipped. Do not count an exception as a successful rejection unless it is the expected validation error.

The report is the **explicit evaluation log**; opening a public explanation page must not append a database or filesystem log. Keep reports free of credentials, private accounts and machine-specific secrets. No new insight-log table is needed.

Output files must not overwrite a database or an unrelated existing file. Re-running the evaluation should be straightforward using a new output path or a controlled replacement of its own recognized report. Report timestamps may differ; scenario outcomes must be reproducible.

### C13-3: Honest interpretation

Explain that passing these scenarios demonstrates agreement with our stated rules and examples. It is not measured forecasting accuracy, proof that a language model is safe, or evidence of real investing skill. Do not report a made-up accuracy percentage or test count.

## 5. Week 14 — Regression and security checkpoint

### C14-1: Preserve existing protections

Review and test the complete classroom journey: registration, login/logout, public quotes, buy/sell, portfolio, private history, optional leaderboard and educational analysis. Preserve password hashing, session handling, CSRF, input limits, exact money, stale-order checks, duplicate-submission receipts, atomic trades and ownership checks.

Check these practical failure cases with temporary data:

- Forged user identifiers cannot change which account is read or mutated.
- Invalid forms and oversized requests do not change financial records.
- Refreshing a result or replaying one signed order does not create another trade.
- Insufficient cash/shares and stale prices fail without partial updates.
- Missing/corrupt data and unknown pages produce safe errors.
- User-controlled text remains escaped; input is not interpolated into SQL.
- New explanation and evaluation functionality has no access to private account facts.

Reuse existing meaningful tests where they already cover a requirement. Add checks for new behavior or an observed gap; do not manufacture hundreds of duplicate assertions to inflate the count.

### C14-2: Local operating safeguards

The normal documented local startup must not enable the interactive debugger by default or bind to a public network interface. Preserve a deliberate developer-only way to opt into debugging if needed.

Add and verify suitable response protections for this simple application: no MIME sniffing, no framing by another site, and no referral URL disclosure. Retain HTML no-store behavior and HTTP method/error headers. Do not add a policy that prevents the app's own styles, forms or local navigation from working.

Unexpected server errors in normal non-debug operation must show a generic page with the appropriate failure status, never a traceback, password, secret or raw SQL error. Existing explicit errors retain their intended status. Do not silently turn failures into successful pages.

Write a short security review describing the controls checked, findings fixed, and remaining limits. Public deployment, password recovery, MFA, login throttling, server-side session revocation, external penetration testing and a formal accessibility/security certification remain outside this local classroom release. Do not describe the result as production-secure.

## 6. Week 15 — Usability, accessibility and a separate demo

### C15-1: Clear navigation and keyboard use

- Keep the six existing main navigation destinations and correct current-section markers.
- Add a visible-on-focus skip link to the main content so a keyboard user can bypass repeated navigation.
- Preserve labeled inputs, meaningful button/link text, semantic headings, table captions, readable errors and visible focus.
- Use written signs/labels as well as color for results and status.
- Make the Home/Learn paths clear enough to reach registration, stock exploration and educational explanations without reading implementation instructions in the product UI.
- Verify representative pages at 320 × 568 and 1280 × 800. Long names and large values must wrap or use an intentional contained scroll area, without unintended whole-page horizontal overflow.

Check the actual browser journey and record what was observed. Do not claim classmate feedback or screen-reader testing if it did not happen.

### C15-2: Repeatable isolated demonstration

Provide a documented demo launcher that creates a **fresh separate database** from controlled fixtures and runs only on loopback, on a port distinct from the normal 5051 preview. Clearly identify this as Demo mode in the page header.

Requirements:

1. It must never open, replace, reset, delete, or seed `instance/tradesim.db`, any account backup, or an arbitrary user-supplied database path.
2. Every fresh launch creates a new demo database in a dedicated temporary/ignored location. The reset procedure is stop and relaunch; it does not delete or reuse the student's main records.
3. Prepare fictional demo accounts with real password hashing and clearly documented demo-only sign-in details. These intentionally public classroom credentials must never be presented as suitable for a real account. Do not print or store user credentials or application signing secrets.
4. Keep the real authentication, CSRF, signed-order and database validation code active. Use a separate demo session-cookie name so signing in to the demo does not overwrite the main preview's cookie.
5. Include a coherent trade example: $10,000 start, buy three ACME shares at $125, a later fictional $150 quote, then sell one. The prepared account must show $9,775 cash, two shares, $250 remaining cost, $25 realized gain, $50 unrealized gain, $10,075 total value and 0.75% return.
6. Prepared trades should exercise existing trading rules rather than bypassing validation with inconsistent record edits. Show original execution prices in history and current values in the dashboard.
7. Include a second fictional account so the optional leaderboard can be demonstrated. Any prepared public participation is clearly a synthetic fixture; no real account is enrolled. The main demo learner can still demonstrate joining/leaving.
8. Preserve frozen main-app samples. Any additional changing-price examples exist only in the demo/test databases.
9. Startup errors must be readable. If a port is occupied, do not terminate an unrelated process. No network service or paid API is needed once dependencies are installed.

## 7. Week 16 — Presentation and submission package

### C16-1: Finished learning materials

Deliver the following local artifacts, linked from README and a final HTML project hub:

- A short beginner walkthrough for each of Weeks 12, 13, 14, 15 and 16: what was built, why it exists, how the actual code works, concepts, test evidence and two or three small learning tasks.
- A final project report covering requirements, architecture, all eight database tables and relationships, account flow, atomic trading, valuation, rule-based analysis, evaluation results, testing, limitations and future improvements.
- A browser-readable presentation of approximately 10–12 slides, with a printable layout and a separate 4–6 minute speaker script. Local HTML is acceptable; do not require a hosted slide service or a new account.
- A demonstration checklist with exact startup/sign-in steps, the expected portfolio example, one intentionally rejected trade, history, insights and optional leaderboard participation.
- At least ten likely teacher questions with honest model answers about the code, database, AI method, testing and design decisions.
- A concise setup/troubleshooting guide and a fresh-install checklist using the project requirements files.

The final HTML hub must distinguish the main app from the disposable demo, identify current completion status, and link the source explanations and verification records. Preserve earlier guides as historical checkpoints rather than silently relabeling them as new work.

### C16-2: Architecture and presentation accuracy

Include a readable architecture diagram and database relationship diagram. The diagram must match the implemented modules/tables. Explain the request path from browser to Flask to feature functions to SQLite and back through templates.

Explain clearly:

- Why money is stored in integer cents.
- Why one trade updates several records in a single transaction.
- Why realized and unrealized results differ.
- Why the leaderboard is optional and which fields it exposes.
- How five-sample rules and fixed explanation templates work.
- Why this is not a trained predictive model and why evaluation results do not imply investment performance.

Use actual screenshots and measured test/evaluation results. Do not invent student testing, classmate feedback, model training, deployments, a rehearsal, personal contributions, or grades. Include a place for the student to describe their own learning and any AI assistance according to class rules.

### C16-3: Clean submission archive

Create a clearly named ZIP containing runnable source, templates/styles, fictional datasets, tests, dependency files, specifications/plans, lessons, final report, presentation and relevant verification artifacts.

Exclude `.venv`, caches, `.git`, `.codex`, `.agents`, environment files, signing keys, private databases, `instance/`, backups, temporary demo state and unrelated workspace files. Include an artifact/file manifest so the package can be inspected. Verify the archive by inspecting/extracting it into a temporary location and checking required files and links. Do not place the archive inside itself.

If a fresh dependency installation cannot be exercised because network or runtime access is unavailable, record that limitation instead of claiming a clean-install test passed. Test the extracted source with available dependencies when feasible; do not let it fall back to the working project's database or imports.

## 8. Data preservation and boundaries

No schema migration or main-account demo activity is required by this specification. Main database records must remain unchanged throughout final testing and demonstration preparation. Record a before/after comparison and preserve a verified backup before any unforeseen authorized storage setup; never silently reset data to make a demo work.

Keep secrets and private account data out of screenshots, reports and the archive. Use synthetic fixtures for visual checks. Any later public deployment, external model service, or course requirement for a trained model would require separately defined scope.

## 9. Completion criteria

The remaining technical work is complete only when all of these are true:

1. Specification approved; implementation/test plan written before tests; expected missing behavior validated before implementation.
2. Weeks 12–16 completed in the order above, with actual stage evidence and beginner explanations.
3. The educational panel agrees with its inputs, handles incomplete data honestly, and produces no advice or unsupported claims.
4. The evaluation command/report works, checks the required cases, and reports actual outcomes including nonzero failure behavior.
5. Full pytest suite passes with no required checks skipped or weakened. Run the final suite a second time to check repeatability, as required by the original Week 14 roadmap; record both outcomes.
6. The isolated demo reproduces its stated balances/results, and restarting it provides a fresh demonstration without touching main storage.
7. Browser checks cover navigation, account/trade/history/dashboard/insight/leaderboard journey, errors, keyboard focus and narrow/wide layouts. Report any unavailable verification separately.
8. The final report, slides, script, Q&A, HTML hub and submission archive exist and have been checked for accurate content, required files and working local links.
9. The normal local app and demo startup instructions are usable; leave a verified local preview available and stop temporary verification servers.
10. Record remaining student actions separately: read the lessons, rehearse, supply genuine reflection/peer feedback if required, and submit through the school's system. Do not mark those human tasks complete automatically.

**Approval record:** The owner approved this complete scope on 2026-11-02. Proceed through the plan, validated tests, implementation and verification in order without separate weekly approval pauses. The original drafting checkpoint contained no Week 12–16 implementation.
