# Plan 0013 — Online market and performance

Written 2026-11-16 after approval of Specification 0013. This plan has not been separately user-reviewed; the specification authorises the following work. No new feature implementation preceded this plan.

## Architecture

Retain Flask routes, Jinja, SQLite and the existing exact-money trade engine. Main application mode becomes `online`; tests and the existing separate demo select `sample` explicitly. No real broker is involved.

Add small modules with separate responsibilities:

- `market_storage.py`: ten-company catalogue, versioned additive schema, explicit migration/backup command and cached record access. Keep the eight original table definitions intact. Add instrument, quote-provenance, daily-bar, action, refresh-state and trade-provenance records. A completed trade still references its original immutable execution quote.
- `market_provider.py`: the only yfinance boundary. Translate provider frames/metadata into a plain validated bundle. Use Decimal cents, timezone-aware timestamps, explicit `auto_adjust=False`, regular sessions and bounded network calls. Distinguish minute bar timestamps from daily observation dates.
- `market_refresh.py`: shared per-symbol refresh leases, persistent attempts/successes/backoff, bounded asynchronous refresh and short atomic persistence. Refresh routes respond promptly; network calls never hold database locks. Request only due symbols, reuse 15-minute daily history, and extend action history when holdings need older evidence.
- `market_online.py`: read models for quote status, chart ranges, online catalogue and holding safeguards. Separate provider history from execution ledger. Corporate actions or incomplete holding evidence suspend affected current results rather than fabricate losses.
- Extend `market.py`, `trading.py`, `valuation.py`, `history.py`, `trends.py` and `leaderboard.py` through these boundaries. Keep the existing sample behaviour and safety checks.
- Serve a pinned local Chart.js bundle plus small plain JavaScript for refresh, chart display and trade estimates. Server-rendered forms, chart data tables and range links remain usable without JavaScript. All financial decisions remain on the server.

The public refresh request uses the existing browser-session CSRF token. Requested symbols and ranges are allowlisted. Market/history endpoints contain public market facts only. Private account IDs always come from the signed-in session.

## Stage 1 — Define tests and validate the missing behaviour

Create tests before adding production modules. Test imports happen inside test functions/fixtures so the full test collection succeeds. Where a new module is absent, assert its required interface with an explicit missing-feature message; this separates the intended baseline from an accidental test import failure.

Use independent fixture values and a controlled UTC clock. A fake provider exposes only market requests, never account objects. No normal pytest test calls Yahoo. Existing fixtures explicitly stay in sample mode, preserving their original feature contract.

Test groups and acceptance mapping:

| Group | Required checks |
| --- | --- |
| Storage / migration | Preserve all existing financial/account rows; ten unique online symbols; repeatability; incompatible schema rollback; version marker; provenance and backup; no implicit account reset. |
| Provider validation | Exact Decimal rounding; invalid/nonfinite/bool/zero/overflow values; currency; aware times; daily precision; chronological bars; duplicate conflict; completed-session selection; split/coverage evidence; explicit request flags. |
| Refresh / status | Success vs attempt timestamps; unchanged observation identity; correction rejection; partial symbol failure; cooldown/backoff; expired leases; coalescing; no database write lock during provider work; stale/empty states; no invented fallback. |
| Online routes / charts | Catalogue, ranges, public data-only JSON, CSRF, malformed symbols/ranges, source/time labels, cached and unavailable display, accessible fallback tables, local assets. |
| Trades / performance | Specification's $100/$120/$90 sequence; live quote binding; stale intents; repeated receipts; invalid quantity/cash/shares; immutable cost/history; partial-sale rounding; later gain/loss; sold-out results; per-sale percentages. |
| Corporate actions / legacy | Do not rename old symbols; block new legacy trades in online mode; detect split across an existing holding; incomplete evidence; new position after split; unavailable totals and leaderboard eligibility. |
| Insights / privacy | Five completed daily observations from one snapshot; no mixing minute/daily quotes; timestamps and adjustment notice; original rules evaluation retained; private ownership and opted-in leaderboard fields. |
| Packaging | Include new Python/JS/vendor/licence assets; exclude runtime databases, backups, cookies, cache and unrelated assignments. |

Run the new tests and record their actual intended failures. Run the existing suite once as a baseline. Correct test mistakes before implementation. Add further focused tests before the corresponding later-stage implementation if a boundary needs more detail.

## Stage 2 — Storage and provider

Implement additive storage and mode selection in isolated tests. The migration validates existing core and extension definitions before committing. Main migration will happen only after isolated-copy validation and a consistent backup.

Install a yfinance release compatible with the current Python environment; record and pin the resolved version. Check actual provider APIs rather than relying on changing defaults. Configure provider auxiliary caches below ignored runtime storage.

Implement validation and persistence. Use immutable quote records for trade intents, mutable daily cache for charts, explicit daily-date precision and separate checked/observed timestamps. Preserve old transaction provenance as fictional.

## Stage 3 — Refresh and online read models

Implement a short request that schedules due refresh work. Shared database leases prevent multiple tabs or processes from refreshing the same symbol simultaneously. Worker exceptions record safe failures and release leases. Use provider timeouts and finite retries/backoff; return pending immediately rather than block a page for a whole ten-symbol run.

Refresh quote data after 60 seconds; refresh daily history after 15 minutes or when evidence coverage needs extending. Eligibility requires success within five minutes and an observation no older than seven days. Failed attempts never extend eligibility. Distinguish last-known values from fresh verification, without claiming guaranteed real-time prices.

## Stage 4 — Trading and results

Integrate quote freshness and provenance inside the existing atomic trade, after duplicate receipt lookup. Preserve the old intent and stale-price checks. Save per-trade provenance with cash, holding, transaction, receipt and sale-cost changes in one transaction.

Extend read models with average cost display, current holding period, amount/percentage results and lifetime realised results per symbol. Never round the stored cost to calculate profit. Mark legacy and uncertain/corporate-action valuations honestly. Rank only complete eligible accounts from one database snapshot.

## Stage 5 — Interface and educational analysis

Update online-mode wording on Home, Stocks, details, trade, portfolio, history, leaderboard and Learn. Keep sample-mode notices. Add refresh/status controls and a last-success indicator.

Add 1-month, 3-month and 1-year daily price charts, keyboard-usable range controls, meaningful empty states and a table alternative. Local assets remove the CDN as a runtime dependency. Use text plus colour for gain/loss. Add quantity estimates without trusting browser calculations.

Reuse existing analysis with five completed daily points, explicitly showing date-based observation precision and historical adjustment context. Keep explanations deterministic and educational.

## Stage 6 — Verification, main integration and handoff

1. Pass relevant focused tests, then the entire suite and independent rule evaluation. Do not alter old checks simply to increase the passing count.
2. Attempt a separate real-provider smoke check for all ten symbols. Record package versions, source/currency and observation/retrieval times. Report any network/provider limitation honestly.
3. Validate migration on an isolated copy of the actual database, comparing all original rows. Stop only the identified main server owned by this project before the final backup/migration. Do not stop unrelated processes or overwrite account data.
4. Apply the approved migration, restart the main app and exercise refresh/chart display with real data if available. Use isolated test accounts/databases for buy/sell/gain/loss demonstrations and browser verification.
5. Check desktop and mobile layouts, keyboard navigation, offline/missing/stale states, history, privacy and charts. Do not claim browser checks that could not run.
6. Write a beginner lesson, updated setup, verification record and current project guide. Preserve older release/presentation evidence as historical.
7. Build a new submission archive, verify its manifest and extracted tests/imports, and retain the old ZIP. Keep backups and private runtime data out of the package.

## Practical limits

Stock splits with existing positions are detected and suspended, not fully accounted automatically. Dividends and fees remain outside the simulation. Daily chart history may be split-adjusted and is never a replacement for execution history. The displayed profit later is based on actual later observations, not forecast profit or invented account history.

The completion record will state what actually ran, including dependency/network failures and any unfinished requirement. Do not describe a mocked network response as a working online feed.

## Execution status — 2026-11-16

Stages 1–6 were completed in sequence. The main database was backed up and migrated after copy verification. The final fresh-environment code passed 719 pytest cases and 18 independent educational examples; all ten companies returned actual Yahoo data. The [execution record](../lessons/0013-online-market-verification.md) distinguishes automated, browser, network, preservation and packaging evidence.
