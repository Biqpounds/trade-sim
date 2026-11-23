# Weeks 6–10 — Integrated verification record

Verified on **2026-11-02**, local date. Trade timestamps on screen use UTC, so some appear as 2026-11-01. Screenshots contain only a disposable test account, never a main-account session.

## Automated evidence

Each increment followed specification → plan → tests and failing baseline → implementation → passing checkpoint. The owner authorized sequential work through Week 10 without further replies; these newly written specifications/plans were not individually user-reviewed.

| Increment | Failing baseline before implementation | Full passing checkpoint |
| --- | --- | --- |
| Week 6, sample quotes | 16 failed, 5 passed | 448 passed, 23.72s |
| Week 7, buying | 27 failed | 475 passed, 22.97s |
| Week 8, selling/history | 23 new failures; 1 revised historical assertion also failed | 497 passed, 23.16s |
| Week 9, dashboard | 15 failed | 512 passed, 23.42s |
| Week 10, leaderboard | 13 failed | 524 passed, 23.83s |
| Final navigation regression | 3 failed, 21 deselected | **527 passed, 24.19s** |

The last command was `.venv/bin/python -m pytest -q`. No cases were skipped or marked xfail. Test-fixture corrections and superseded expectations are recorded in the individual plans. Running time varies by computer.

## Observed browser journey

A separate SQLite database and loopback server on port 5052 were used. Real password hashing, sessions, CSRF, signed order intents, and storage validation remained enabled. A 30-character test nickname exercised wrapping.

1. Stocks showed three fictional symbols, sample labels and dated prices. ACME detail showed chronological $120/$123/$125 samples. A guest opening Buy was redirected to Log In.
2. After test-account login, Portfolio showed $10,000 cash and no holdings. Attempting 10,000 ACME shares was rejected for insufficient virtual cash; the displayed balance remained unchanged. Tabbing from quantity to the submit button showed a visible yellow focus outline.
3. Buying three ACME shares at $125 produced $9,625 cash, three shares and $375 remaining cost. Total virtual value remained $10,000.
4. A later $150 sample was inserted **only in the disposable test database**. Attempting to sell four shares was rejected. Selling one produced $9,775 cash, two remaining shares, $250 remaining cost, $25 realized result, $50 unrealized result, $10,075 total value, and 0.75% return.
5. History preserved the BUY price of $125 and SELL price of $150. Its SELL filter displayed only the sale. The saved allocated cost was $125 and realized result +$25.
6. Leaderboard initially showed no participants and an explicit participation explanation. Joining listed the test nickname at rank 1 with $10,075 and 0.75%. Leaving removed it immediately without changing trading records.
7. Selling the remaining two shares removed the holding, raised cash to $10,075, left remaining cost/unrealized result at $0, and showed $75 realized result. History contained exactly the purchase and two sales, newest first.
8. Logout returned to Home. Guest Leaderboard showed login guidance and no active join/leave button.

The browser found a navigation issue: Stocks was not highlighted on its detail/Buy/Sell pages. Three failing regression tests were added before the shared-template fix. Automated markup checks now confirm exactly one current Stocks link for all three routes.

## Layout evidence

| Surface | Viewport checked | Result |
| --- | --- | --- |
| Stocks | 320 × 568 | Readable sample cards, page width equals viewport |
| ACME detail | 1280 × 800 | Price/date history and trade links readable |
| Buy error and keyboard focus | 1280 × 800 | Error clear, focused button visibly outlined |
| Portfolio after partial sale | 320 × 568 and 1280 × 800 | Cards, long nickname, holdings, and allocation readable |
| Filtered History | 320 × 568 | Labels and sale details fit, no page overflow |
| All three History records | 1280 × 800 | Prices, quantities, costs, ordering readable |
| Joined/left Leaderboard | 320 × 568 | Long nickname wraps, membership controls work |
| Guest Leaderboard | 1280 × 800 | Consent explanation and login link readable |

DOM width checks on the phone dashboard, history, and leaderboard each reported 320px document width and 320px viewport width. This was one in-app browser, not a cross-browser or screen-reader certification. Large arithmetic boundaries, concurrent requests, stale forms, rollback, missing-data paths, and pagination are covered by pytest rather than all being repeated manually.

- [Desktop dashboard](../screenshots/week10-dashboard-desktop.jpg)
- [Phone dashboard](../screenshots/week10-dashboard-mobile.jpg)
- [Phone filtered history](../screenshots/week10-history-mobile.jpg)
- [Desktop full history](../screenshots/week10-history-desktop.jpg)
- [Phone leaderboard](../screenshots/week10-leaderboard-mobile.jpg)

## Main database preparation

Before setup, the main database passed its integrity check and contained the original five tables: three fictional catalog stocks and zero users, quotes, holdings, or transactions. Its SHA-256 matched the previous checkpoint: `f5b70da6b6082f16df2376c251790c9accf790fe08ac02c8a9f60305e3ecfe48`.

A SQLite backup was created at `instance/backups/week05-before-week10-20261102-074056242344.db`. Backup integrity and all five original tables' records were compared before proceeding. This directory is ignored by version control; future backups may contain private account data and should not be included in presentation materials.

The explicit commands `load-sample-quotes`, `init-trading`, and `init-leaderboard` then succeeded. Existing catalog/account/holding/transaction rows and any prior quotes were preserved. Integrity and foreign-key checks passed. No main-account trade, registration, or participation was performed. The main dataset has nine frozen quotes and the three empty extension tables.

The foundation files `auth.py`, `security.py`, `database.py`, and `schema.sql` retained their previous hashes. The original five table definitions were not rewritten.

The temporary server on port 5052 was stopped, its testing tab was closed, and the viewport override was reset. The normal preview was restarted on port 5051. Browser checks confirmed ACME $125, BRAVO $80, CEDAR $50 and a guest Portfolio redirect to Log In. The tab was then returned to Stocks and retained with account links available; [the final Stocks screenshot](../screenshots/week10-ready-stocks.jpg) shows this normal preview. No main-account login or registration was performed.

The standalone HTML guide passed local checks for balanced markup, a single main heading, unique anchors, and 40 link targets. Updated Markdown links also resolved. Direct browser viewing of a local HTML file was blocked by browser policy, so a visual browser check of the guide is not claimed. This limitation does not affect the observed application checks above.
