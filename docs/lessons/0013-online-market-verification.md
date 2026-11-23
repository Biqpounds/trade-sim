# Specification 0013 — Execution and verification record

## 2026-11-16 — Approval and preparation

The owner replied “lets continue carefully” to the specification approval request. The specification status was updated and Plan 0013 written before any feature implementation. Prior release verification remains historical.

The main app still uses the original sample-price implementation at this checkpoint. Existing accounts and trades have not been modified. Unrelated assignments and documents in the project folder are outside this task.

Further entries record actual test baselines, implementation decisions, dependency/provider evidence, preservation checks and handoff results as they occur.

## Test baseline before implementation

The original suite passed **647 tests in 28.52s**. Added 45 specification cases before production feature changes. Their red baseline was **23 failures and 22 fixture errors in 0.90s**: the deliberately asserted new provider/storage interfaces are absent, so storage-dependent cases cannot yet arrange their online fixtures. Collection itself succeeds. The packaging acceptance case also correctly fails because the new Python/JavaScript assets are not yet included. These are missing-feature failures; they are not claimed as exercised online behaviour or network evidence.

The first dependency-install attempt could not resolve the package host within the restricted environment. The authorised retry requests network access for installation into the project virtual environment only.

## Implementation checks and corrections

Added the provider boundary, additive storage migration, shared background refresh and read models after validating the initial failing tests. Later tests were defined before receipt/fallback/overnight fixes: **4 failed, 3 passed** in the targeted run. They exposed missing daily fallback, unordered minute acceptance, absent receipt routing and an overly strict overnight coverage requirement. Fixed those behaviours; **57 online cases passed** at that checkpoint.

Additional setup/as-of tests produced **4 failures and 5 passes** before fixes. A UI assertion caught an old “FICTIONAL COMPANY” heading on real-company details; corrected it and added the displayed allocated sale-cost estimate. The original isolated-copy test helpers needed the four new imported modules and explicit sample mode for old sample scenarios; their assertions were preserved. A separate test verifies that the main default is online without creating storage on import. Two initial new-test fixture defects were corrected: the original helper read only five core tables, and a reused signed-in client was incorrectly treated as anonymous.

Earlier full source checkpoint: **714 tests passed in 29.59s**, with no skips or xfails. The independent educational-rule evaluation passed **18/18 scenarios**. Network is mocked in pytest; these checks do not establish Yahoo availability.

## Actual public-provider check

Installed **yfinance 1.2.0** into the project's existing Python **3.9.6** environment; installed **Chart.js 4.5.1** as a local browser asset with its MIT licence. The library selection was validated against this environment, not assumed. Each of the ten allowlisted symbols returned a verified USD observation and daily history through the actual production adapter. See [public provider evidence](0013-provider-smoke.json) for exact observation/retrieval dates, point counts and split metadata. These are point-in-time results, not a guarantee of continuous service.

The system Python build emits urllib3's LibreSSL compatibility warning on yfinance import. Its curl_cffi transport successfully retrieved all ten companies; TLS verification was not disabled. A supported modern Python/OpenSSL environment is preferable for a future environment upgrade, which has not been silently performed here.

## Main database preservation — 2026-11-16

No server was listening on 5051 before upgrade. SQLite's backup API copied the main database into disposable storage; the migration ran twice there. Every original row and all eight original table definitions matched afterward. Integrity and foreign-key checks passed.

The approved main migration then created `instance/backups/before-online-20261116T032147Z-f47fae62.db` and added the online tables and ten companies. Compared each original row against the verified backup and pre-migration fingerprints. Preserved **2 accounts, 2 transactions, 2 receipts, 1 saved sale result, 1 membership, 15 fictional quotes, 3 fictional companies and 0 holdings**. Existing balances, identities and password hashes were compared without putting their contents in this report. Original table definitions were unchanged. SQLite integrity and foreign-key checks passed. The app was started on loopback port 5051 with the debugger off.

Browser trade scenarios use a separate temporary database on 5054 with a prominent synthetic-fixture banner. No acceptance-test trades are performed in the student's main account.

## Browser acceptance and final corrections

Verified the main online catalogue contains all ten companies. Opening it displayed unavailable prices during the first fetch, then populated all ten using Yahoo data. Main storage contained 2,510 daily bars at the first full refresh. Apple showed a completed minute observation from the previous regular session and a separate successful-check timestamp; no claim of a new market observation was made merely because a refresh succeeded.

In a separate disposable browser fixture, bought 2 shares at $100; the estimate and receipt showed $200 spent and $9,800 cash. A controlled later $120 quote produced a $40 (20%) unrealised gain and $10,040 total value. Selling 1 share showed $100 allocated cost and $20 realised gain, leaving $9,920 cash. A later $80 quote produced a $20 unrealised loss on the remaining share. Selling it recorded −$20 (−20%) and restored $10,000 cash. History retained both sale results and the original purchase execution price. The fixture banner explicitly said synthetic prices and isolated account; these were not represented as actual Yahoo observations. The disposable server and its browser tab were stopped afterward.

Checked the real chart at desktop 1280×900 and phone width 375; the page width remained 375 with a 301-pixel chart and no horizontal page overflow. Reduced date tick density after spotting overlapping labels on the narrow screen, then visually rechecked it. All three ranges worked. Enter activated the one-year range and expanded the 64-observation three-month dated table. The main Learn page used five completed exchange trading dates, showed its inputs, calculated a Mixed pattern and retained the explicit non-prediction explanation. No browser console errors were reported in the inspected chart pages. Saved [full main-app view](0013-online-chart.png) and [chart preview](0013-online-chart-preview.png).

Added and validated an observation-age/holdings-total assertion before implementing those labels. A later second-tab test failed because an already-running shared refresh was reported as cached; changed the response to pending so the new tab also waits for the shared result. Refresh completion signatures now include attempt/retry times, so a repeat failure with the same wording still completes visibly. Empty/one-point chart cases and expired-lease recovery also passed. These automated checks cover failure states and ownership; a browser network-disconnection simulation and full screen-reader audit were not performed.

## Fresh environment and final executable-source check

A new temporary virtual environment installed the declared requirements successfully. Its first extracted candidate passed 715 tests in 44.21s. After the final shared-refresh changes, synchronized the changed executable files and tests into that isolated extracted tree and ran the complete suite again: **719 passed in 30.23s**, no skipped/xfail cases. The independent educational evaluation passed **18/18** again. `pip check` reported no broken requirements. [Installed package versions](0013-fresh-environment.json) records the actual fresh environment; key packages were Flask 3.0.3, yfinance 1.2.0, pytest 8.4.2, pandas 2.3.3, numpy 2.0.2 and curl_cffi 0.13.0 on Python 3.9.6.

The main app was restarted with the final code, debugger off, on 127.0.0.1:5051. The six original financial/account tables still matched their pre-upgrade fingerprints after all public-data browser checks. Main-account test trades were not made. The old classroom demo and historical presentation files were preserved.

Final packaging checks below compare the distributed executable files with this tested tree; documentation-only completion entries do not imply another unrecorded test run.
