# Week 11 verification — 2026-11-02

## Sequence and actual pytest results

The owner approved specification 0011 with “Approve,” then requested continuation while work was underway. Planning was written before tests; tests ran before implementation. The plan is not claimed to have been separately user-reviewed. The user's original SDD instruction required specification approval and this ordered sequence, not an additional plan-approval pause.

| Checkpoint | Observed result |
| --- | --- |
| New/revised trend, quote and navigation checks before implementation | 61 failed, 61 passed in 0.97s |
| Pure arithmetic/validation after implementation | 38 passed, 26 deselected in 0.09s |
| Initial focused integration run | 121 passed, 1 failed: visible label capitalization |
| Initial full run after label correction | 590 passed, 1 failed: omitted existing homepage feature wording |
| Final full run after copy correction | **591 passed in 24.07s** |

Final command: `.venv/bin/python -m pytest -q --tb=short`. No skips or xfail markers. The original Week 10 suite had 527 cases; Week 11 adds 64 cases. Only the obsolete Learn-placeholder expectation and bundled quote count were deliberately changed; isolated-project copy lists also include the new module. The existing homepage assertions were retained and satisfied with accurate copy.

Snapshot tests use a temporary WAL database. Corrupt-record tests disable constraints only on a disposable test connection to arrange damaged records, then verify safe rejection; application schema/security remain unchanged.

## Browser observations

The temporary preview on port 5052 used a separate database. It contained the three bundled stocks plus clearly fictional MIXED, SPARSE and LARGE test symbols. None of those extra stocks or test amounts was inserted into the main database.

- Followed Learn → Choose a fictional stock → ACME detail → Explain ACME sample pattern. All links worked for a guest.
- ACME showed Rising, $125 latest, $120.40 average, +$9.00 and +7.76%, with five dated inputs and a factual reason.
- BRAVO showed Falling, $80 latest, $82 average, −$4.00 and −4.76%.
- CEDAR showed Flat, $50 latest/average, zero change, and its all-equal explanation.
- MIXED showed Mixed despite a positive +20.00% overall change. Both upward and downward steps were visible.
- SPARSE showed “3 of 5 required samples available,” its three saved prices, and no computed metrics.
- LARGE showed exact maximum stored prices, a long company name, Flat and zero change. Long amounts/names wrapped within the phone layout.
- Learn was the current navigation section on explanation pages. A back link returned to CEDAR's stock page. Tabbing to “Learn about the method” displayed a visible yellow focus outline.
- ACME was visually inspected at 1280 × 800; Mixed, Sparse and Large at 320 × 568. Mixed and Large document-width checks returned 320px for a 320px viewport. No CSS change was required.

Screenshots:

- [ACME desktop](../screenshots/week11-acme-desktop.jpg)
- [Mixed phone](../screenshots/week11-mixed-mobile.jpg)
- [Insufficient samples phone](../screenshots/week11-incomplete-mobile.jpg)
- [Large values phone](../screenshots/week11-large-mobile.jpg)

An interrupted browser connection was restored by resetting its control session; the remaining checks then completed. The viewport override was reset, the test tab closed, and the temporary server stopped. These are observations in one browser, not a complete screen-reader or cross-browser certification.

## Main storage

The owned main preview was stopped before preparation. A fresh verified SQLite backup was saved at `instance/backups/week10-before-week11-20261102-094922613060.db`. Integrity and all eight tables' records were compared against the backup.

The existing `load-sample-quotes` command added exactly six approved older quotes; total quote count is now fifteen. Every pre-existing row in all eight tables was preserved, including all nine earlier quote rows. Latest quote IDs and prices remained unchanged. Integrity and foreign-key checks passed. No account registration, trade, or leaderboard membership action was performed.

The three normal-storage explanation pages returned 200 with their expected labels. The local preview was restarted on port 5051. Its `/learn/ACME` page was verified in the browser with the expected Rising label and exact displayed figures; the tab was retained for the user. [Final preview screenshot](../screenshots/week11-ready-preview.jpg).

## Documentation limits

The detailed lesson and standalone HTML study guide explain the actual function names, arithmetic, architecture, input validation, privacy, and student exercises. Document links and HTML structure are checked locally. Direct local-file viewing was previously blocked by the browser's URL policy, so no browser rendering of the standalone guide is claimed. Application-page screenshots above come from the normal HTTP test preview.

Final local checks confirmed balanced HTML tags, one main heading, unique anchors and valid local link targets, plus resolved Markdown document links. Hash checks confirmed no changes to `auth.py`, `security.py`, `database.py` or the original `schema.sql`.
