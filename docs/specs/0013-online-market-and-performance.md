# Specification 0013 — Online market prices, charts and investment performance

**Status:** Approved by the owner's instruction “lets continue carefully” on 2026-11-16; implemented and verified in the main application. See the [execution record](../lessons/0013-online-market-verification.md) for evidence and limits.  
**Written:** 2026-11-09, Asia/Shanghai.  
**Request:** Incorporate the teacher's feedback into the main TradeSim project: ten popular companies, yfinance data, online charts, clear buying/selling prices, realised gains/losses, and the changing profit/loss of shares held after purchase.  
**Confirmed preference:** On 2026-11-09 the owner chose **the latest available price for both simulated buying and selling**, rather than separate bid/ask prices.  
**Workflow:** Specification approval, then implementation/test plan, then defined and validated pytest tests, then implementation and verification. This draft does not authorise skipping that sequence. Approval of this specification authorises the subsequent work through handoff without repeated routine approval requests; it does not claim that the later plan or implementation has already been reviewed.

## 1. The result the student should be able to demonstrate

A learner opens the main application, sees ten recognisable real companies and prices retrieved from Yahoo Finance through yfinance, examines a company's price chart, and buys whole shares using virtual cash. On a later visit or price refresh, the portfolio compares the remaining shares' purchase cost with their latest available value. It clearly reports a gain, a loss or no change. Selling records the actual simulated execution price and the realised result of that sale.

Market observations become real provider data; accounts, balances, holdings and orders remain a simulation. TradeSim does not place broker orders. The interface must distinguish a changing market price, a completed trade's execution price and the user's profit.

Keep the existing Flask/Python/SQLite project, account controls and beginner-friendly structure. Integrate the feature into the main app on port 5051. Retain the separate, explicitly fictional classroom demo and deterministic tests.

## 2. Starting position and protection of existing work

The existing application already has exact integer-cent trading, pooled cost allocation, realised and unrealised results, history, optional leaderboard participation, and a five-observation educational explainer. Its three fictional companies and frozen quotes prevent it from showing real market movement after a purchase. The revision extends these components rather than replacing the project.

The current environment uses Python 3.9.6 and does not yet have yfinance installed. Actual dependency compatibility and Yahoo connectivity remain to be verified after approval. The previous 647-test result is historical evidence, not a new result for this feature.

The main database contains existing accounts and completed trades. Requirements:

- Preserve account identities, password hashes, cash, holdings, existing quotes, transactions, sale costs, receipts and membership choices.
- Do not reset balances, silently replace the database, rename old fictional symbols into real companies, or relabel old trades as Yahoo-backed trades.
- Before applying an approved migration to main storage, create a consistent SQLite backup outside submission content. Verify the migration on an isolated copy first. Coordinate the final migration with the local server so active writes are not lost.
- Use an explicit, versioned, transactional and repeatable migration. An incompatible schema must produce an understandable error with the old data preserved.
- Keep old fictional trades readable. The normal market catalogue shows the ten real companies. A clearly labelled legacy area preserves access to old fictional stock records and any remaining holdings.
- In main online mode, disable new trades in legacy fictional symbols. Do not silently sell or convert an existing legacy holding. If such holdings exist, show their frozen sample valuation separately, label any combined account total as containing legacy sample values, and exclude that account from the online-market leaderboard until this limitation is resolved. The separate sample demo retains its existing behaviour.
- A quote refresh must never itself change cash, shares, purchase costs, completed trades or public membership.

## 3. Company catalogue and scope

Use these ten recognisable US-listed companies, with all displayed trading amounts in USD. This is a classroom selection, not a ranking or investment recommendation.

| Symbol | Company |
| --- | --- |
| AAPL | Apple |
| MSFT | Microsoft |
| GOOGL | Alphabet, Class A |
| AMZN | Amazon |
| NVDA | NVIDIA |
| META | Meta Platforms |
| TSLA | Tesla |
| NFLX | Netflix |
| JPM | JPMorgan Chase |
| KO | Coca-Cola |

Seed the fixed catalogue idempotently. Verify each provider symbol and USD currency during integration; do not invent a usable price for an unavailable instrument. A temporary failure for one company must not remove the company or break the other nine.

The Stocks page shows company name, symbol, latest available price, price observation time, last successful check, source and data status. Show the change from the previous completed trading day's close when comparable evidence exists; otherwise show it as unavailable. Label this as market price change, separate from account return.

## 4. Market-data contract

### M13-1: Provider and provenance

- Fetch public company/price information through server-side yfinance. Never send account names, passwords, balances, holdings or transaction history to the provider.
- Each accepted execution quote must have a known symbol, USD currency, positive finite price, a provider observation time and a local retrieval time. Retain its provenance and quote identity.
- Prefer the most recent regular-session one-minute bar close, using a supported recent window such as five days. Describe it as the **latest available price** and identify that it is a bar close. If intraday data is unavailable, a valid most recent completed daily close may be used only with the explicit label **Last available daily close** and its trading date.
- A daily bar's date is not a precise last-trade timestamp. Preserve whether time precision is a date or an intraday timestamp; do not manufacture an exchange-close time.
- Regular-session data is the supported basis. After-hours order execution, bid/ask spreads, order books and broker fills are outside this revision.
- Normalise timestamped observations to UTC and display an explicit timezone. Preserve the exchange trading date for daily chart points. Reject ambiguous times rather than assuming the host computer's timezone.
- Validate external values before saving: empty results, missing required columns, NaN, infinity, boolean prices, zero/negative prices, unsupported currency, impossible/future timestamps, duplicate conflicts and overflow must not become valid quotes. Treat zero volume as possible data rather than automatically an invalid price.
- Convert accepted execution prices using Decimal and round-half-up to integer cents. All account arithmetic continues in integer cents. Browser-supplied prices are never authoritative.
- Reject a malformed refresh for the affected symbol atomically, preserving its last good data. Other independently valid symbols may succeed, with a visible partial-refresh result.

### M13-2: Adjustments and financial meaning

Set yfinance's adjustment options explicitly. Use `auto_adjust=False` for Yahoo Close/OHLC used by this simulation, so dividend-adjusted total-return prices do not become execution prices. Yahoo's historical OHLC may still be split-adjusted; do not describe `auto_adjust=False` as completely unadjusted historical trade prices.

Keep imported chart history separate from immutable execution quotes. A provider revision to historical bars may update the chart cache, but must never change an old trade's stored execution price, allocated sale cost or receipt.

Automatic dividend payments, mergers and fractional split entitlements are outside scope. Retrieve corporate-action evidence for the relevant holding period. If a reported split crosses a holding's purchase/cost period and the app has not accounted for it, flag the holding, withhold misleading current profit/valuation and block further trades in that affected position pending a supported adjustment. Incomplete required corporate-action evidence must not silently establish that no action occurred. An account with no pre-action holding can still start a new position after a validated action. Do not show a mechanical split as an ordinary investment loss.

### M13-3: Refreshing, caching and outages

- Opening Stocks, an online stock detail, or Portfolio requests a refresh when the shared cache is older than 60 seconds. A visible **Refresh prices** control uses the same shared limit. Opening multiple tabs or pressing repeatedly must not multiply provider requests.
- Refresh while an applicable page remains visible at most once every 60 seconds. Pause automatic polling in hidden tabs. Reopening the app later refreshes due data; an always-running scheduler is not required.
- A plain page GET must not execute a trade or alter financial records. Refresh persistence uses an explicit, rate-limited refresh operation. State-changing refresh requests follow the project's CSRF requirements, including the browser path used before login.
- Cache successful observations persistently. Record attempted checks separately from successful checks, so a failed request cannot make old data appear freshly verified. Configure yfinance's own auxiliary cache in an appropriate ignored runtime location.
- Coalesce concurrent requests. Bound provider work with timeouts: a refresh operation must return success, partial completion, pending status or a clear failure within a 20-second request budget. Do not hold a SQLite write transaction while waiting on Yahoo.
- On failure, retain cached prices/charts with a clear age and error status. On first use without data, show unavailable information and disable the affected trades. Never substitute the old fictional prices under a real company's name.
- Respect rate-limit failures with backoff; no immediate retry loop. Show that another attempt is delayed and allow the rest of the app to remain usable.
- Proposed trade eligibility rule: the symbol was successfully checked within five minutes and its latest available observation is no older than seven calendar days. A failed new check does not extend this window. These are simulation policy limits, not guarantees about the provider's data latency.
- Weekends and holidays may legitimately return the previous trading session's price. Show its date and explain the use of that available price. Do not guess market-open status from the local clock or advertise guaranteed real-time exchange pricing.

## 5. Online charts

Each real company's detail page contains an interactive line chart of prices actually downloaded from Yahoo, with **1 month**, **3 months** and **1 year** range controls. One month is the default. These ranges use daily Close observations and do not promise minute-by-minute streaming.

Requirements:

- Fetch chart history through the same validated provider boundary. Cache it independently for 15 minutes and derive shorter ranges consistently from available stored history.
- Show dates, USD axis labels, the selected period, the data source, retrieval status and readable point tooltips. Identify daily history and the historical adjustment basis.
- If a partial current-day bar is included, label it provisional. The previous-day comparison and educational daily-window analysis must use completed sessions.
- Use actual chronological data points. Do not generate random prices, interpolate missing trading sessions into pretend observations, or draw an unrelated embedded chart beside a different execution quote.
- Explain that an intraday latest-price card can differ from the final completed daily point in the chart. Label both so this is not presented as a calculation error.
- Use a pinned, locally served chart library or an equivalently maintainable local renderer. A CDN outage must not prevent cached charts from rendering. Chart.js is a suitable candidate; final dependency selection belongs to the approved implementation plan.
- Include an accessible title/description and a usable dated data table. Keyboard users must be able to change the range and read the values; gain/loss information must not depend on colour alone.
- The chart fits desktop and phone-width screens. Empty, one-point, stale, failed and partially loaded histories have meaningful states.
- All market chart endpoints are read-only with respect to accounts and expose no personal portfolio information. Validate symbols/ranges against allowlists.

## 6. Buying and selling prices

The owner selected the same latest available price for buying and selling. Accordingly:

- Stock details visibly show **Simulated buy price per share** and **Simulated sell price per share**, using the same eligible saved quote. Explain once that this simplified simulator has no spread or fees.
- The trade form displays source, observation time/date, last successful check, price per share, whole-share quantity, estimated total, available cash or owned shares, and the applicable quote status.
- Changing quantity updates the estimated cost/proceeds. Server validation independently calculates the final amounts. The form remains usable without JavaScript.
- For a sell form, show the allocated purchase cost and estimated realised gain/loss when the stored cost is known. Label it as an estimate until the sale succeeds. Use the existing pooled-cost policy and cent allocation; a rounded average displayed to the user must not replace exact stored cost.
- Preserve signed user/symbol/side/quote intents, CSRF, the 15-minute form maximum, cash/share limits, duplicate receipts and atomic execution. Quote freshness can expire sooner than the form.
- If a new execution quote becomes current after the user reviewed the form, reject the old form and show the new price for review. Do not silently execute at a different price. An unchanged provider observation must not create a different quote ID on every refresh.
- Preserve a completed intent's idempotency: a repeat returns the prior receipt even if market prices have since changed. Do not turn receipt replay into a new trade.
- A trade receipt reports quantity, execution price, total, execution time, quote provenance and updated balance. A sale also reports its realised result. These facts remain immutable after refresh.
- No commissions, short selling, fractional shares, limit orders, leverage, external payments or real brokerage connections are introduced.

## 7. Profit and loss while holding and after selling

### P13-1: Portfolio and position details

Extend the existing portfolio rather than adding a second competing calculation engine. For each current position show:

- Company and symbol; whole shares owned.
- First purchase time in the current continuously held position and most recent purchase time, when reconstructable from stored history. A fully sold and later repurchased position begins a new holding period. If history is insufficient, say unavailable rather than invent a date.
- Remaining purchase cost and displayed average cost per share.
- Latest available market price, its observation time/date, and data status.
- Current holding value, unrealised gain/loss in dollars and percent, and a text label **Gain**, **Loss**, **No change** or **Unavailable**.
- Realised gain/loss from completed sales for that symbol, explicitly labelled lifetime realised result so it is not confused with only the current position.

Keep total cash, holdings value, total virtual portfolio value, realised result, unrealised result, combined trading result and return since the original starting cash. Avoid double-counting profit as an additional asset.

### P13-2: Exact formulas

- Current holding value = shares remaining × latest eligible market price.
- Unrealised result = current holding value − remaining cost basis.
- Unrealised percentage = unrealised result ÷ remaining cost basis × 100, when the denominator is positive.
- Realised result for a sale = sale proceeds − allocated purchase cost of the sold shares.
- Realised percentage for a sale = realised result ÷ allocated sale cost × 100, when the denominator is positive.
- Combined trading result = known realised result + known unrealised result.
- Total account value = cash + holdings value.
- Return since start = (total account value − $10,000) ÷ $10,000 × 100.

Keep intermediate amounts exact; round display percentages at the end. A zero cost denominator produces an unavailable percentage, not a division error or invented 0%. Missing historical sale cost remains unknown. An unknown component means an aggregate depending on it is unavailable, while independent known figures remain visible.

### P13-3: Profit later after purchase

On a later page visit or successful refresh, use the new quote to recalculate the current holding's value and unrealised result without changing its purchase cost. Show when that valuation was observed. Gains do not become cash while the shares remain held; selling converts the shares to cash and records the realised result.

For cached values outside the trading freshness window, show an explicitly labelled **Last-known valuation** and its age. Do not present it as a current gain/loss. Missing or corporate-action-inconsistent valuations stay unavailable. Refresh affects open-position valuation, not realised results from old sales.

The requested stock-price history charts are included. A reconstructed historical account-equity curve, background daily account snapshots and predictions of future profit are not part of this revision. The delivered “profit later” behaviour is a truthful comparison of stored purchase cost with the latest observed value at the later visit.

### P13-4: History and leaderboard

Keep history filters and pagination. Each sale shows its execution price, proceeds, allocated cost and realised amount/percentage. Purchases show execution cost and do not claim an immediate realised profit. Identify provider-backed versus legacy fictional trades.

Leaderboard valuation uses a consistent saved-quote snapshot, preserves opt-in privacy and displays an as-of/staleness indication. Exclude accounts whose current total cannot be established, including unresolved corporate actions and legacy holdings, with an understandable eligibility message. Never fetch separate potentially changing prices for every participant while ranking them.

## 8. Worked acceptance examples

These are illustrative test prices, not claims about actual AAPL prices. They must run against an isolated fixture provider and test database.

Start with $10,000, buy 10 shares at $100, and use the successive observations below:

| Event / observation | Cash | Shares | Remaining cost | Holdings value | Realised total | Unrealised | Total account value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Buy 10 at $100; value at $100 | $9,000 | 10 | $1,000 | $1,000 | $0 | $0 | $10,000 |
| Later price $120 | $9,000 | 10 | $1,000 | $1,200 | $0 | +$200 | $10,200 |
| Later price $90 | $9,000 | 10 | $1,000 | $900 | $0 | −$100 | $9,900 |
| Price returns to $120; sell 4 | $9,480 | 6 | $600 | $720 | +$80 | +$120 | $10,200 |
| Later price $90; sell remaining 6 | $10,020 | 0 | $0 | $0 | +$20 | $0 | $10,020 |

The fourth row's sale realises +$80, or +20% on its $400 allocated cost. The final sale realises −$60, or −10% on its $600 cost. Combined realised profit after both sales is +$20 and account return is +0.20%. Refreshing after the final sale cannot change those historical results.

Additional acceptance cases cover repeated purchases at different prices, partial-sale cent remainders, unchanged prices, negative results, missing prices/costs, zero denominators and large amounts within/outside storage limits.

## 9. Educational insights with real observations

Preserve the transparent five-sample rules and fixed educational wording. In online mode, analyse the latest five completed daily Close observations from one consistent provider-history snapshot, not five refresh events or a mixture of daily and minute bars. Explain that these are trading-session observations, not necessarily consecutive calendar days.

The label, average, endpoints, percentages, range, chart subset and explanation must agree on that window. Remove blanket “fictional prices” wording from online pages; retain it in the separate sample mode. Display the provider source, interval and adjustment context. Handle corporate-action discontinuities honestly and do not present them as ordinary trend evidence.

Continue to provide educational observations rather than recommendations, forecasts, confidence scores or claimed trained-model intelligence. Existing independent rule-evaluation cases remain synthetic and deterministic.

## 10. Acceptance and verification requirements

The subsequent plan will map these behaviours to concrete pytest unit/integration tests. Before implementation, validate that new tests fail for the intended missing behaviour, rather than because fixtures or imports are accidentally broken.

The feature is complete only when:

1. The approved migration preserves existing account/trade records and succeeds repeatably on old and fresh compatible databases.
2. The main catalogue contains the ten chosen companies; sample-mode fixtures remain separate and clearly labelled.
3. Real provider responses are normalised, timestamped and cached correctly. Failure, partial failure, stale data, rate limits and malformed responses have the specified outcomes.
4. Current price and historical chart stores cannot accidentally overwrite immutable execution facts or fabricate fresh observation times.
5. All three chart ranges render correctly with dates, source information, accessible alternatives and mobile layouts.
6. Successful buys/sells, insufficient cash, overselling, invalid shares, forged data, stale intents and duplicate submissions retain their financial invariants.
7. Both upward and downward later price changes produce the acceptance figures, including after partial/full sales. Changes are visible without resetting the account or inventing future prices.
8. Current, cached, unavailable, legacy and corporate-action-affected valuations are distinguishable. Unknown values are never silently zero.
9. Market daily change, position percentage result and overall account return have distinct labels and correct denominators.
10. Record ownership, password handling, CSRF, escaping, response protections and optional leaderboard privacy remain intact.
11. Automated tests use mocked provider data, a controlled clock and temporary databases; the routine suite never requires Yahoo availability or writes the main database. Existing sample-mode tests continue to cover their legitimate behaviour rather than being removed to make online mode pass.
12. A separate real-network smoke check records the actual installed yfinance version, returned symbols, currency and observation/retrieval times. A mocked pass is not evidence that Yahoo connectivity works. Provider access restrictions must be reported, not disguised with fixtures or bypassed.
13. Browser verification covers a real chart, refresh/status states, trade estimates and confirmations, positive and negative test-fixture results, history, leaderboard and keyboard/narrow-screen use. Synthetic evidence is explicitly labelled.
14. Updated setup and beginner lessons explain fetching, caching, timestamps, quote consistency, charts, cost basis and realised/unrealised profit. Include a repeatable gain/loss exercise that does not depend on waiting for the real market to move.
15. Update the main guide, README and project report so they distinguish online mode from the old sample release. Preserve dated earlier verification records and presentation artefacts as historical, with a clear link to the revised explanation rather than silently changing past claims.
16. Produce a new verified submission archive containing source, tests, documentation and required local chart assets, excluding account databases, backups, provider cookies/caches and secrets. Do not overwrite the prior release ZIP.
17. Record actual test outcomes, dependency-install results, network/browser evidence and remaining limitations. Leave the main local preview available after approved integration and verification.

No target test count or live Yahoo success is promised before execution. Completion depends on the behaviour and evidence above, not an inflated count or a guaranteed grade.

## 11. Boundaries and dependencies

This remains a local educational application. The change does not include public hosting, native Android/iOS packages, payment processing, broker access, personalised financial advice, trained ML, account recovery, a full exchange simulator, full corporate-action accounting or guaranteed streaming quotes.

yfinance is an unofficial open-source integration whose maintainers describe research/educational use and link Yahoo's data terms. The revision does not introduce public data redistribution. Library defaults and external availability can change, so pin and document a version that actually works with the project environment. If a supported version requires a Python upgrade, document and validate the environment change rather than silently breaking the existing one.

## 12. References checked for this draft

The project-specific behaviours above are requirements and design decisions; they are not guarantees supplied by Yahoo or a chart library.

- [yfinance project and usage context](https://github.com/ranaroussi/yfinance): provider integration is unofficial; research/educational context and Yahoo data-use references.
- [yfinance download reference](https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html): supported periods/intervals and explicit request options.
- [yfinance history reference](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html): history, corporate actions and provider-history parameters.
- [yfinance price adjustment](https://ranaroussi.github.io/yfinance/advanced/price_adjustment.html): distinction between split-adjusted Close and dividend-adjusted values; important for not confusing a historical chart with an execution ledger.
- [yfinance caching](https://ranaroussi.github.io/yfinance/advanced/caching.html): configurable auxiliary runtime cache; this does not replace the application's price cache.
- [Chart.js integration](https://www.chartjs.org/docs/latest/getting-started/integration.html) and [accessibility](https://www.chartjs.org/docs/latest/general/accessibility.html): local script integration and accessible alternatives to canvas content.

**Approval record:** The owner instructed “lets continue carefully” on 2026-11-16 in response to the specification approval request. Proceed with the implementation/test plan, defined and validated tests, implementation and verification, preserving that order.
