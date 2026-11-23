# TradeSim’s online-market upgrade — a beginner’s walkthrough

This lesson explains the teacher-requested revision, Specification 0013, added after the original 16-week project. It is not the older Week 13 evaluation lesson. TradeSim is still a browser-based Flask application, not a native Android or iOS app. Its money and trades remain virtual.

## 1. What changed, and why?

The old version had three invented companies and fixed teaching prices. It could calculate profit correctly, but the prices would not change when a real company's market price changed. The main application now shows Apple, Microsoft, Alphabet, Amazon, NVIDIA, Meta, Tesla, Netflix, JPMorgan Chase and Coca-Cola. Python requests their public prices through yfinance.

A company page contains a daily price chart with one-month, three-month and one-year views. Buying and selling both use the same latest available saved price, as you requested. Your portfolio shows what the shares you still own are worth at a later observation. Your sale receipt and History show the result of shares you have sold.

“Latest available” is deliberate. A quote can be delayed, and the latest regular-session observation on a weekend can be Friday's. The observation date tells you when the price was measured. “Last successful check” tells you when TradeSim last retrieved and validated it. Checking today does not turn Friday's observation into today's trade price.

## 2. The application is like a small school shop

Think of the browser as the shop counter: you choose a company and a whole number of shares. Flask is the clerk who receives that request. Python functions check the rules and calculate the result. SQLite is the ledger that remembers your cash, shares and completed transactions. Yahoo Finance supplies public price observations, like a price board outside the shop.

The price board and your receipts have different jobs. The price board can change. A receipt must keep the price you actually paid. That is why chart history, execution quotes and transactions are stored separately.

The flow is:

1. The browser asks Flask to display saved information.
2. On Stocks, an online stock detail or Portfolio, JavaScript requests a refresh when due. The refresh includes the page's CSRF token.
3. A worker briefly reserves that company's refresh slot, then releases the database write lock.
4. `market_provider.py` requests and validates public Yahoo data. No username, password, cash balance or transaction is passed to Yahoo.
5. `market_refresh.py` saves a valid result atomically. One failed company does not erase the other companies' data.
6. The browser checks completion and reloads the updated saved values. Chart.js draws the daily chart locally.
7. A trade uses a separately submitted form. Price refreshes never buy or sell anything.

## 3. Where the code lives

| File | Responsibility | Concept to learn |
| --- | --- | --- |
| `app.py` | Connect page URLs, forms and JSON responses to functions | Routes and request/response |
| `market_storage.py` | Define ten companies, timestamps and the additive migration | Schema, foreign keys, migrations |
| `market_provider.py` | Turn yfinance frames into checked Python dictionaries | External boundaries, validation, Decimal |
| `market_refresh.py` | Share cached data, coordinate refreshes and save them | Caching, concurrency, transactions |
| `market_online.py` | Explain freshness, chart ranges and holding evidence | Read models and explicit states |
| `trading.py` | Check a reviewed quote, cash and shares, then commit a trade | Atomicity and idempotency |
| `valuation.py` | Calculate holding value, gains/losses and percentages | Exact arithmetic and aggregation |
| `history.py` | Read private execution facts for History and receipts | Ownership checks and immutable records |
| `trends.py` / `insights.py` | Describe five completed daily observations | Explainable rules and evaluation |
| `static/market.js` | Refresh the page, draw charts and estimate totals | Browser events and presentation |
| `templates/` | Turn Python data into readable pages | Jinja, reusable HTML and accessibility |

Read one file at a time. Begin with the simple formula functions, then follow their callers. You do not need to memorise every library internals detail to explain your own program honestly.

## 4. Why money uses cents

Computers cannot represent every decimal fraction exactly with ordinary binary floating-point numbers. For the account ledger, $100.25 is stored as the integer 10025. Buying two shares costs `2 × 10025 = 20050` cents. Addition, subtraction and multiplication remain exact.

The provider may return a decimal-looking number with many digits. `price_cents` converts its text through `Decimal`, checks that it is finite and positive, then rounds half up to whole cents. Invalid prices such as zero, a boolean, infinity or NaN are rejected. The browser's chart uses display numbers, but JavaScript cannot decide your account's execution price or final balance.

## 5. Buy, hold, sell: understand the whole calculation

These are **illustrative test prices**, not actual Apple market prices.

| Event | Cash | Shares | Remaining cost | Holding value | Unrealised result | Realised result to date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Start | $10,000 | 0 | $0 | $0 | $0 | $0 |
| Buy 2 at $100 | $9,800 | 2 | $200 | $200 | $0 | $0 |
| Later price $120 | $9,800 | 2 | $200 | $240 | +$40 | $0 |
| Sell 1 at $120 | $9,920 | 1 | $100 | $120 | +$20 | +$20 |
| Later price $80 | $9,920 | 1 | $100 | $80 | −$20 | +$20 |
| Sell last share at $80 | $10,000 | 0 | $0 | $0 | $0 | $0 |

**Unrealised** means the result belongs to shares still held. At $120, two shares are worth $240, which is $40 above their $200 purchase cost. Cash stays $9,800 until a sale occurs. The position's gain is $40 ÷ $200 = 20%, while the whole account's return is $40 ÷ $10,000 = 0.40%. They use different denominators.

**Realised** means a completed sale has locked in its simulated result. Selling one share for $120 with $100 of allocated cost gives $20. The later fall to $80 does not rewrite this earlier sale. Selling the last share loses $20, so the two sales net to zero.

Total account value is cash plus the value of remaining shares. Do not add profit a second time: it is already reflected in cash or the shares' value.

## 6. What if purchases have different prices?

TradeSim uses pooled cost. Buy two shares at $100 and one at $150: three shares cost $350. Sell one at $150. The exact allocated cost is `35000 × 1 // 3 = 11666` cents. The sale earns 15000 − 11666 = 3334 cents. The remaining cost is 23334 cents.

The two remaining shares at $150 are worth 30000 cents, giving 6666 cents unrealised. Together the results are exactly $100.00. The displayed average price is rounded for reading; it never replaces the full stored cost in this calculation. Integer division leaves the rounding cent with the remaining holding, and a final full sale allocates all remaining cost.

A missing historical sale cost means the result is unknown. It does not mean a zero-dollar cost. A zero cost denominator has an unavailable percentage, avoiding division by zero.

## 7. What protects a submitted trade?

The form contains a signed intent binding the account, company, side, quote ID and a random nonce. A nonce is a one-use identifier. Editing the hidden fields does not create a valid new signature. CSRF additionally checks that the form belongs to the browser session.

Inside one database transaction, Python checks the account, the quote's identity and freshness, the quantity, available cash or shares, and storage bounds. It then updates cash and holdings and records the transaction, sale cost if needed, receipt and quote provenance together. All succeed, or all roll back.

If the quote changed since you opened the form, the app asks you to review the new price. It does not silently charge a different price. Repeating an already completed valid intent returns its original receipt instead of trading twice. The receipt page queries by both transaction ID and signed-in user ID; guessing someone else's ID does not reveal their receipt.

## 8. The database now has fifteen tables

The original eight remain: `users`, `stocks`, `stock_quotes`, `holdings`, `transactions`, `trade_receipts`, `sale_results` and `leaderboard_members`. Their definitions and existing rows were preserved; `stocks` gained ten new company rows.

Seven tables extend them:

| Table | Plain-language purpose |
| --- | --- |
| `market_migrations` | Record that upgrade 13 was applied |
| `market_instruments` | Identify the allowed online companies and USD source |
| `market_quote_details` | Record an execution quote's source, precision and retrieval time |
| `market_state` | Point to the current saved quote and track checks, failures and refresh ownership |
| `market_daily_bars` | Cache dated chart closes, separate from immutable execution quotes |
| `market_actions` | Preserve reported stock splits needed to judge comparability |
| `market_trade_details` | Link a completed transaction to its exact quote and cash-after balance |

A migration is an organised change to the database structure. This one first makes a verified backup, validates the existing schema, then adds compatible tables and records inside one transaction. Running it twice does not duplicate companies or reset money. Backup files stay in the ignored `instance/backups` folder and are excluded from submission ZIPs.

## 9. Refreshing and failures

The shared refresh limit is once per minute per company. A database lease says “someone is already checking this company”; other tabs reuse that work. The network call happens outside the SQLite write transaction, so waiting for Yahoo does not keep the account ledger locked. Background work lets the HTTP request return pending promptly; the page polls for the outcome.

Daily history is normally checked every 15 minutes. Execution data and history have separate timestamps. A failed attempt records an error without advancing the last successful check. Repeated failures wait longer before retrying; rate limits start with a five-minute delay. Refreshes stop while the page is hidden.

For trading, the last successful check must be within five minutes, and the price observation must be no older than seven calendar days. These are classroom rules, not promises of real-time accuracy. Older saved data can still explain a clearly labelled last-known valuation. Without a verified price, the app shows unavailable rather than inventing a number.

## 10. Charts and stock splits

Chart.js 4.5.1 is stored in `static/vendor`, including its licence. The browser does not need to download a script from a CDN every time. The chart shows actual cached daily closes with dates, USD labels, three ranges and readable tooltips. A dated HTML table provides the same values without relying on the canvas or colour.

A daily close can differ from a later minute observation on the price card. An unfinished current-day daily bar is marked provisional. The previous-day comparison and educational rules use completed sessions.

The provider is called with `auto_adjust=False`. That avoids using dividend-adjusted total-return prices for execution; Yahoo's historical Close can still be split-adjusted. A split changes the number and per-share price of shares, so comparing old unadjusted purchase quantities to a new split price can create a false loss. This version flags a position crossing a reported split and pauses its valuation and trades until supported adjustment work is added. It does not pretend to implement dividends, mergers or fractional split entitlements. Incomplete action evidence also prevents an unsupported comparison.

## 11. What the AI feature actually does

The main online explainer reads the latest five completed daily closes. It calculates their average and first-to-last change, then applies the existing Flat/Rising/Falling/Mixed rules. `insights.py` maps those facts to a controlled educational explanation and reflection question.

This is a human-written rule-based educational system. It is not a trained model, a language-model API, a prediction service or personalised financial advice. You should say that clearly in class. Adding yfinance improves the input data; it does not change the method into machine learning. A split across the chosen window suspends the pattern rather than encouraging a misleading explanation.

## 12. Small tasks for you to demonstrate and explain

1. Open Stocks and name three companies. Explain the difference between observation time and successful-check time.
2. Open Apple, compare the three chart ranges, then expand the dated table. Explain why the price card and a daily chart point can differ.
3. Sign in with your own practice account. Review a one-share buy form, confirm a small virtual trade if you choose, then read the receipt.
4. Open Portfolio. Identify purchase cost, latest price, unrealised result and first purchase time. Refresh later. The result may remain unchanged while the market is closed.
5. Review a sell form. Before confirming, calculate proceeds minus allocated cost on paper. After confirming a virtual sale, compare your answer with the receipt and History.
6. Run the isolated automated example: `python -m pytest -q tests/test_online_market.py -k later_gain_loss`. This checks both positive and negative outcomes without waiting for real market movement or changing your account.
7. Explain why the old receipt stays fixed after a refresh, and why a failed refresh cannot add cash.
8. Explain one limitation: delayed quotes, no fees/spread, no dividend credits, or unsupported split adjustment. State what further work would be needed.

## References and evidence

- [Approved specification](../specs/0013-online-market-and-performance.md) and [implementation/test plan](../plans/0013-online-market-and-performance-plan.md).
- [Actual verification record](0013-online-market-verification.md) and [public provider check](0013-provider-smoke.json).
- [Setup guide](../final/setup.md).
- [yfinance history reference](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html) and [adjustment explanation](https://ranaroussi.github.io/yfinance/advanced/price_adjustment.html).
- [Chart.js integration](https://www.chartjs.org/docs/latest/getting-started/integration.html) and [accessibility guidance](https://www.chartjs.org/docs/latest/general/accessibility.html).
