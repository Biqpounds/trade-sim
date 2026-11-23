# TradeSim: Phase-by-Phase Build Guide

This guide explains how we will build TradeSim without becoming overwhelmed. We will work in **small features**, called **increments**. Each increment follows the same Spec-Driven Development (SDD) cycle before the next one begins.

TradeSim remains a learning project: it uses pretend money, simulated trades, controlled/sample market data, and educational explanations. It will never connect to a broker or give personal financial advice.

## The rule for every feature

We do not jump directly into code. For each feature, we follow this order:

```text
Choose one small goal
        ↓
Write and approve a specification
        ↓
Write and approve a plan
        ↓
Write and run tests
        ↓
Implement only what the tests and spec require
        ↓
Verify, explain, and close the increment
```

Think of it like building a science experiment:

- The **specification** is the experiment question and rules.
- The **plan** is the procedure.
- The **tests** are the measurement tools.
- The **implementation** is the actual experiment.
- The **verification** is checking your result and explaining what it proves.

## Part A: The SDD phases for one TradeSim feature

### Phase 0 — Choose a small goal

**Question:** What is the smallest useful thing we can finish next?

**Example goal:** “Show a navigation bar with links to placeholder pages.”

**Why it matters:** “Build the website” is too large to test or explain. A small goal gives us a clear finish line.

**Good goal:** “A signed-in user can see their virtual cash balance.”

**Too large:** “Build accounts, trading, portfolios, and AI.”

**You should be able to say:** “This increment solves one specific user problem.”

### Phase 1 — Specification

**Question:** What exactly must be true when this feature is finished?

**Output:** A file in `docs/specs/` with a number, such as `0002-navigation.md`.

**The specification includes:**

- The purpose of the feature.
- What is included and what is deliberately not included.
- User stories, such as “As a learner, I want…”
- Functional requirements: what the app must do.
- Safety and privacy requirements.
- Acceptance criteria: observable facts that prove it works.

**Example requirement:** “The page shall show a Portfolio navigation link.”

**Example acceptance criterion:** “Selecting Portfolio returns HTTP 200 and shows a page heading called Portfolio.”

**Why it matters:** The specification prevents accidental feature creep. It tells us what “done” means before we get attached to a design or idea.

**Approval gate:** Normally we wait for your approval before planning. The later instruction to continue step by step through Week 10 authorized those increments without further pauses; their specifications still had to be written first. This does not claim individual review of each document.

### Phase 2 — Planning

**Question:** How will we build and test the approved behavior?

**Output:** A matching file in `docs/plans/`.

**The plan includes:**

- Which files may be created or changed.
- Which parts of the app will communicate with each other.
- A requirement-to-test table.
- A list of tests to write before implementation.
- The smallest expected implementation steps.
- A definition of done.

**Example:** For navigation, the plan may say to create a base template, add routes for each placeholder page, and test each route using Flask’s test client.

**Why it matters:** Planning is like drawing a map before a trip. It helps us spot missing pieces early and keeps the code beginner-friendly.

**Sequence:** The user's SDD instruction explicitly requires specification approval, then a written implementation/test plan, then tests, then implementation after test validation. Do not invent an additional plan-approval requirement. Record whether a plan was separately reviewed; an approved specification permits this sequence within its scope.

### Phase 3 — Testing

**Question:** How can a computer prove the feature behaves as promised?

**Output:** Readable `pytest` tests in `tests/`.

**What pytest is:** Pytest is a Python tool that runs small checking functions. Each test asks a question and uses an `assert` statement to confirm the answer.

```python
response = client.get("/")
assert response.status_code == 200
```

This means: “Use a pretend browser to visit the homepage, then check that the server answered successfully.”

**Test types we will use:**

- **Unit test:** checks one small calculation or function, such as price × shares.
- **Integration test:** checks several parts working together, such as a form, a Flask route, and the database.
- **Manual check:** a human checks visual details that automated tests cannot judge well, such as readability on a phone-size screen.

**Why it matters:** Tests are not punishment for mistakes. They are a safety net that catches mistakes quickly and lets us improve code with confidence.

**Implementation gate:** Run the tests and record their validated results before changing application code. Implementation then proceeds within the approved specification; unrelated feature work needs its own specification.

### Phase 4 — Implementation

**Question:** What is the smallest code change that makes the approved tests pass?

**Output:** Application changes in the appropriate Python, HTML, CSS, or database files.

**Implementation rules:**

- Change only files connected to a failed or required test.
- Keep functions short and name them clearly.
- Add comments only when they explain an important “why.”
- Do not add future features “while we are here.”
- Run all tests again after every meaningful change.

**Example:** If a test says `/portfolio` should work and it does not, we add only the route and template needed for `/portfolio`—not a database or buy form.

**Why it matters:** This turns the specification into working software without guessing.

### Phase 5 — Verification and explanation

**Question:** Did we meet the specification, and can you explain it?

**Output:** A passing test result, any manual-check result, and a completed status in the spec/plan files.

**Final checklist:**

1. Run `pytest -q` and confirm every relevant test passes.
2. Perform any planned manual check.
3. Confirm no out-of-scope feature was added.
4. Link every code change to a spec requirement.
5. Explain the feature in simple language.

**Your explanation should answer:**

- What did we build?
- Why did users need it?
- How does the code work from click to result?
- What database or AI concept is involved, if any?
- How did the tests prove it works?

Only then do we close the increment and begin a new specification.

## Part B: Major TradeSim project phases

The table below groups the 16-week roadmap into five bigger sections. Each bullet inside a major phase will still receive its own SDD increment and approval cycle.

| Major phase | Approx. weeks | Goal | Main learning ideas | Evidence of success |
| --- | --- | --- | --- | --- |
| 1. Web foundation | 1–2 | Build a clear, navigable Flask site. | Routes, templates, HTML, CSS, responsive design. | A visitor can open every basic page and understand TradeSim’s purpose. |
| 2. Data and identity | 3–5 | Store users and starting virtual cash safely. | SQLite, tables, IDs, password hashing, sessions. | Two users can sign in and see only their own virtual balance. |
| 3. Simulated trading | 6–10 | Use controlled quotes to buy/sell with fake money and see results. | Data structures, form validation, calculations, database transactions, SQL sorting. | A trade updates cash, holdings, history, P/L, and leaderboard correctly. |
| 4. Educational AI | 11–13 | Explain simple price patterns without giving advice. | Moving averages, rules, input/output design, evaluation, guardrails. | The app gives traceable, safe explanations for known sample data. |
| 5. Quality and presentation | 14–16 | Make the project dependable, clear, and presentation-ready. | Automated tests, security basics, accessibility, documentation, communication. | A reliable demo and a clear explanation of every major system part. |

### Major Phase 1 — Web foundation (Weeks 1–2)

**What we build:** The landing page, shared page layout, navigation, and placeholder pages.

**Why first:** Before data and user accounts, people need a way to move around the website and understand its purpose.

**Key idea:** Flask routes connect addresses such as `/` or `/stocks` to Python functions. Templates turn those functions’ data into pages.

**Planned increments:**

1. `0001-tradesim-foundation` — current landing-page foundation.
2. `0002-navigation-layout` — shared layout and placeholder pages.

### Major Phase 2 — Data and identity (Weeks 3–5)

**What we build:** A local SQLite database, account registration, secure login, starting cash, and an empty portfolio view.

**Why next:** Trading must be connected to a particular user and saved after the app restarts.

**Key idea:** A database is organized like related spreadsheets. A table stores one kind of thing; an ID lets the app connect a holding or transaction back to its owner.

**Likely increments:**

1. Database schema and controlled stock seed data.
2. Registration, password hashing, login, and logout.
3. Starting cash and a private portfolio shell.

### Major Phase 3 — Simulated trading (Weeks 6–10)

**What we build:** Controlled quote display, buy simulation, sell simulation, transaction history, profit/loss dashboard, and opt-in leaderboard.

**Why next:** This is TradeSim’s main learning activity—but it only works safely after users and saved data exist.

**Key idea:** A virtual trade must update multiple values together: cash, shares owned, and transaction history. A database transaction makes this all-or-nothing, so partial trades cannot happen.

**Likely increments:**

1. Quote display using sample or delayed data.
2. Buy simulation with balance validation.
3. Sell simulation with share validation and history.
4. Portfolio calculations and P/L dashboard.
5. Leaderboard with privacy rules.

### Major Phase 4 — Educational AI (Weeks 11–13)

**What we build:** A trend classifier, plain-language explanations, output guardrails, and a test set of known market-pattern examples.

**Why after trading:** AI explanations make more sense after the app can display prices and portfolios.

**Key idea:** We start with rules we can show and calculate, for example: “Is the newest price above the average of the last five prices?” A language model, if used later with class approval, would only explain those measured facts in simpler words.

**Safety promise:** The feature will never say “buy this stock,” “sell now,” “you will make money,” or make a personal recommendation.

**Likely increments:**

1. Moving-average and trend-label calculations.
2. Educational explanation templates and visible disclaimer.
3. AI evaluation scenarios, traceability, and limitations screen.

### Major Phase 5 — Quality and presentation (Weeks 14–16)

**What we build:** More automated tests, safe error messages, keyboard/mobile checks, demo data, reset process, documentation, and presentation materials.

**Why last:** A project is strongest when it can be demonstrated reliably and explained clearly, not just when it has many features.

**Key idea:** Quality is part of coding. Tests catch broken rules, accessible design helps more people use the app, and documentation proves that you understand the system.

**Likely increments:**

1. Security, error-handling, and test coverage pass.
2. Accessibility, responsive layout, and polish pass.
3. Demo/reset flow and final-presentation materials.

## What happens right now

As of **2026-11-03**, Weeks 1–16 are implemented under increments `0001` through `0012`. The full suite passes **647 tests**, twice. TradeSim has accounts, sample prices, virtual buying/selling, private history, portfolio calculations, an optional leaderboard, five-sample rules and educational explanations. Storage retains the same eight tables. Evaluation, a separate demo and final learning materials are linked from the [final HTML hub](../tradesim-final-guide.html).

The owner explicitly requested step-by-step completion from the previous checkpoint through Week 10 without further replies. Weeks 6, 7, 8, 9, and 10 each received a specification and plan, a validated failing test baseline, implementation, and a passing checkpoint before the next increment. The documents record execution authorization, not separate user review. The [integrated verification record](lessons/0010-browser-verification.md) lists the observed results, temporary browser-data journey, screenshots, and backup of the main database.

For Week 11, the owner approved [specification 0011](specs/0011-explainable-trends.md); its [plan](plans/0011-explainable-trends-plan.md) was followed by a validated failing test run and then implementation. The [Week 11 verification record](lessons/0011-verification.md) preserves actual results. Its [HTML guide](../tradesim-week-11-guide.html) and [detailed lesson](lessons/0011-trends-walkthrough.md) remain historical checkpoints. Technical verification does not complete the student's learning exercises.

For accelerated completion, the owner approved [specification 0012](specs/0012-project-completion.md), covering Weeks 12–16. [Plan 0012](plans/0012-project-completion-plan.md) preceded each stage's new tests and implementation. Read the [completion verification record](lessons/0012-0016-verification.md), including any verification limits, then use the final lessons and presentation. The owner did not separately review the plan or each code change.

## Vocabulary to learn for the final presentation

| Word | Simple meaning |
| --- | --- |
| Specification | A written agreement describing what a feature must do. |
| Requirement | One specific rule the finished feature must follow. |
| Acceptance criterion | A visible, checkable fact that proves a requirement was met. |
| Test | Code that checks whether the app behaves as expected. |
| Assertion | A statement in a test that must be true. |
| Route | A connection between a web address and a Python function. |
| Template | An HTML page with placeholders filled in by Python. |
| Database | A structured place to store information after the app stops. |
| Integration test | A test that checks several pieces working together. |
| Regression | A bug where something that used to work breaks after a change. |
| Guardrail | A safety rule that prevents a feature from causing harm. |
