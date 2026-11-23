# Specification 0010 — Week 10: an optional classroom leaderboard

**Authority:** Owner's request to complete step by step through Week 10 without further replies. Written 2026-11-02 after Week 9's passing checkpoint; not separately user-reviewed.

## Outcome and privacy

Replace the public Leaderboard placeholder with sample-based rankings. Accounts start private and unlisted. A signed-in student may explicitly join or leave. Before joining, clearly explain that their nickname, total virtual value, and return will be visible to anyone who can open this local app. Never publish cash breakdowns, holdings, transactions, IDs, hashes, or credentials. No real-money prizes, external publication, or AI.

## Acceptance rules

1. Explicit `init-leaderboard` adds `leaderboard_members(user_id PRIMARY KEY/FK)`, preserving all existing tables and records. Initialization is repeatable; incompatible definitions cause a safe refusal. No existing account is auto-enrolled and requests never create storage.
2. `GET /leaderboard` is public and read-only. It lists at most the first 50 eligible participating accounts, using one consistent snapshot and Week 9's exact valuation formulas. Missing required database gives 503. A compatible database without the extension shows a setup-pending message with no join form; it does not fabricate rankings.
3. Rank by total virtual value descending (equivalent to return for the common $10,000 start). Equal values share competition ranks (1, 1, 3); ties have a stable nickname order. Show rank, nickname, total virtual value, and two-decimal return. No cash, positions, or sale details in the public result/template context. Use Python integers for aggregate sorting.
4. An opted-in account missing any needed quote is awaiting complete sample prices, not assigned zero or ranked. Explain that all values use frozen fictional samples and this is a learning exercise, not a prediction of investing ability. Show honest empty/no-eligible states.
5. `POST /leaderboard/participation` requires current login and valid CSRF, accepting only join/leave. It changes only that user's membership; posted user IDs or totals are ignored. Join and leave are idempotent, redirect 303, and leave removes the account from later rankings without deleting account/trade data. Invalid actions/tokens and storage errors make no membership or financial changes. GET on the action returns 405.
6. Retain six navigation destinations, active-page identity, no-store, escaping, notices, accessible controls and semantic ranking list/cards that fit narrow/wide viewports. Guest users see login guidance, never an active participation form.
7. Tests precede implementation and cover default privacy, join/leave, forged identity, CSRF/guest access, ordering/ties, missing quotes, current values, immutable unrelated data, safe missing/incompatible storage, aggregate precision, and regressions.
8. Finish the integrated browser journey with temporary accounts/data, including prices → buy → partial/full sell → history → dashboard → join/leave. Inspect 320 × 568 and 1280 × 800, errors and keyboard focus. Restore viewport and stop temporary server. Back up the main database before explicit quote/extension setup, preserve existing account/holding/transaction records, and perform no automated main-account trades or enrollment.
9. Deliver beginner lessons for each week, a consolidated HTML progress/architecture guide in the project folder, updated README/status records, actual test/browser evidence, and a working local preview. Stop at Week 10; AI starts in later weeks.

## Earlier expectation changes

Leaderboard is no longer a placeholder. A guest now needs existing database storage for this data page; missing storage becomes 503 while retaining no-creation checks. The other public-page privacy boundaries remain unchanged.

**Execution:** Completed 2026-11-02 under the authorized continuation through Week 10. Tests were defined and failed before implementation (13 failures), then passed. Final suite after the test-first navigation fix: **527 passed in 24.19s**. The integrated temporary-account browser journey, phone/desktop inspection, verified main-database backup/setup, lessons, HTML guide, and normal loopback preview are complete. See the [plan](../plans/0010-opt-in-leaderboard-plan.md) and [verification record](../lessons/0010-browser-verification.md). The standalone guide's markup and links were checked locally; direct browser viewing was blocked by the browser's local-file policy. No Week 11 implementation.
