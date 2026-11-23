# TradeSim

TradeSim is a browser-based educational stock-trading simulator for a 16-week AI Programming class. It uses virtual money and never sends orders to a broker. The main application now displays ten real companies using public Yahoo Finance data through **yfinance**, daily price charts and profit/loss on simulated trades.

Start with the [online-market HTML guide](docs/lessons/0013-online-market-guide.html), the [detailed beginner walkthrough](docs/lessons/0013-online-market-walkthrough.md), and [setup instructions](docs/final/setup.md). The [final project hub](tradesim-final-guide.html) also links the original classroom materials, which are labelled as the earlier fictional-price release.

## What you can do

- Register and sign in; each new account receives $10,000 of virtual cash once.
- Browse AAPL, MSFT, GOOGL, AMZN, NVDA, META, TSLA, NFLX, JPM and KO in USD.
- Read the latest available price, its observation date/time and last successful check.
- Explore daily charts for one month, three months or one year, including an accessible data table.
- Buy or sell whole shares at the same latest reviewed price, without fees or spread.
- See quantity estimates, saved trade receipts and private transaction history.
- Track remaining purchase cost, average cost, changing unrealised gains/losses, realised sale results and total account return.
- Choose whether to join the leaderboard. Only consenting nicknames, total values and returns are public.
- Learn from a transparent five-completed-session rule-based explainer. This is not a trained prediction model or an external AI service.

Quotes may be delayed. Refreshing while a market is closed may return the same observation. The application labels saved data and failures; it does not advertise guaranteed real-time exchange prices. No real money or real trades are involved. Educational use only; not financial advice.

## Start the main app

Use the project's virtual environment. Dependencies tested here: Python 3.9.6, Flask 3.0.3, yfinance 1.2.0 and pytest 8.4.2. Chart.js 4.5.1 is served locally with its licence.

```sh
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m flask --app app init-db
python -m flask --app app init-online-market
python app.py
```

Open [TradeSim on this computer](http://127.0.0.1:5051/stocks). For a new environment and Windows instructions, see [setup](docs/final/setup.md). Internet is needed to install packages and refresh Yahoo data. No API key is required. Cached data remains readable offline.

`init-db` preserves compatible original tables and the three fictional catalogue records. `init-online-market` makes a consistent backup, adds seven online tables and any missing original extensions, and inserts the ten real companies. It preserves existing accounts, balances, holdings, prices, trades and membership. Run setup explicitly; importing or opening the app never resets the database. Existing fictional records are accessible in the labelled legacy area; new legacy trades are disabled in online mode.

## How it is organised

Browser → Flask routes → feature functions → SQLite → HTML/JSON → browser.

The online refresh takes a separate path: explicit CSRF-protected request → shared refresh lease → yfinance validation → saved quote/chart cache. Network waiting occurs outside the database write transaction. Account data never goes to the price provider.

`market_provider.py` handles external data; `market_storage.py` handles the additive migration; `market_refresh.py` coordinates shared refresh work; `market_online.py` explains saved observations. Existing `trading.py`, `valuation.py`, `history.py`, `leaderboard.py`, `trends.py` and `insights.py` keep the account and learning logic. Read the [walkthrough](docs/lessons/0013-online-market-walkthrough.md) for the fifteen tables, formulas, code flow and small student exercises.

Money uses integer cents. A trade atomically updates cash, shares and immutable execution facts. A refresh changes open-position valuation, not purchase cost or old sale results. Unknown prices/cost evidence stay unavailable. A reported split crossing a holding pauses unsupported valuation and trading; automatic dividend payments and split entitlements are outside this version.

## Tests and evidence

```sh
python -m pytest -q
python evaluation.py --output-dir evaluation-local
```

Use a new evaluation output directory each time. The final isolated fresh-environment check on 2026-11-16 passed **719 pytest cases** and **18/18 independent educational-rule scenarios**. Pytest uses disposable databases and mocked provider responses, so it does not require internet or modify the main account database. A separate real-provider check retrieved verified USD data and daily history for **all ten companies**. See the [verification record](docs/lessons/0013-online-market-verification.md) for browser, database, dependency and package evidence, including practical limits.

SDD sequence: the owner approved [Specification 0013](docs/specs/0013-online-market-and-performance.md) by instructing “lets continue carefully”; the [implementation/test plan](docs/plans/0013-online-market-and-performance-plan.md) followed. Tests were defined and missing behaviours validated before implementation. Later tests and fixes are recorded. The earlier [647-test release evidence](docs/lessons/0012-0016-verification.md) remains historical.

## Separate fictional classroom demo

```sh
python demo.py
```

The [demo on port 5053](http://127.0.0.1:5053/) deliberately keeps its invented companies and prepared examples. Each launch uses new temporary storage and does not reset the main database. Follow the [demo checklist](docs/final/demo-checklist.md). This demo is useful offline, but it does not demonstrate Yahoo prices. Normal startup defaults to online mode; the demo explicitly selects sample mode.

## Packaging and account privacy

```sh
python package_submission.py --output dist/TradeSim-my-online-submission.zip
```

Choose a new filename; packaging will not overwrite existing work. The allowlist includes source, tests, teaching documentation and local chart assets, with a SHA-256 manifest. It excludes runtime databases, provider cookies/cache, passwords, backups, the virtual environment and unrelated assignments. The earlier `dist/TradeSim-submission.zip` is the historical fictional-price release.

The main database is `instance/tradesim.db`. Never submit it or its backups. Use a nickname and unique practice password. The default in-memory signing key changes on restart, which signs you out but preserves your account. An optional `TRADESIM_SECRET_KEY` must have at least 32 characters and remain outside source and logs. Sessions expire after 30 minutes of inactivity. The app listens only on loopback with the debugger disabled. This is a local classroom project, not a publicly deployed brokerage or production authentication service.

## Original 16-week learning path

The [project plan](tradesim-project-plan.html), [Week 10 guide](tradesim-week-10-guide.html), [Week 11 guide](tradesim-week-11-guide.html) and [original report](docs/final/report.md) document the gradual build. Those materials describe the earlier frozen-price system unless marked with the online revision. Use the new walkthrough for the teacher-requested changes. Your remaining learning tasks are to trace the code, work the calculations yourself and explain the limits honestly.
