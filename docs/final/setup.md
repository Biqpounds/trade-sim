# Run and check TradeSim — online revision

The main app uses Yahoo Finance data through yfinance. The separate classroom demo uses fictional samples. Both use virtual money only. The app runs in a browser; it is not a native Android/iOS package.

## 1. Prepare the environment

From the folder containing `app.py`, create a virtual environment if you do not already have one. On macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

For an existing environment, activate it and install the updated requirements; do not recreate your database. On Windows use `py -m venv .venv`, then `.venv\Scripts\activate` in Command Prompt, or run `.venv\Scripts\python.exe` directly.

A virtual environment keeps this project's packages separate from other class projects. `requirements.txt` pins Flask 3.0.3 and yfinance 1.2.0; `requirements-dev.txt` also installs pytest. The tested host uses Python 3.9.6. Chart.js 4.5.1 and its MIT licence are already under `static/vendor`. Other Python/platform combinations have not been certified by these checks.

Internet is required for package installation and current Yahoo refreshes. No API key is required. The cache can still display saved information offline. On this Mac, the old system Python emits an urllib3 LibreSSL warning; Yahoo retrieval succeeded through yfinance's curl_cffi transport without disabling TLS verification. A future Python/OpenSSL upgrade should be tested separately.

## 2. Initialise or upgrade the main database

For an existing installation, stop the main server you started before applying the upgrade. Keep your database and backups. These commands preserve compatible data:

```sh
python -m flask --app app init-db
python -m flask --app app init-online-market
python app.py
```

`init-db` creates missing original tables and fictional catalogue records. `init-online-market` first creates a verified SQLite backup, then adds the online tables, missing trading/leaderboard extensions and ten real companies. It may be repeated without duplicating accounts, changing balances or re-enrolling anyone. Incompatible tables cause an error, not a reset.

Open [Stocks](http://127.0.0.1:5051/stocks). On first use, prices show unavailable while the explicit background refresh requests data. Once completed, each company shows a price and timestamps. Open a company for its chart. Register a practice account or sign in to an existing one; restart changes the default session key, so you may need to log in again.

Main storage is `instance/tradesim.db`; backups are in `instance/backups`, and Yahoo auxiliary caches in `instance/provider-cache`. None belong in a submission ZIP. The app defaults to online mode. An explicit `TRADESIM_MARKET_MODE=sample` is reserved for deliberate sample scenarios; normally leave it unset.

## 3. Run the separate fictional demo

```sh
python demo.py
```

Open [the demo](http://127.0.0.1:5053/) and use the [demo checklist](demo-checklist.md). Each launch allocates fresh temporary storage. It keeps the original sample-company behaviour, needs no Yahoo connection, and has no command to reset your main account. Stop it with Ctrl+C. Do not present its fictional prices as online observations.

## 4. Test and package

```sh
python -m pytest -q
python evaluation.py --output-dir evaluation-local
python package_submission.py --output dist/TradeSim-my-online-submission.zip
```

Use a new output directory/ZIP name each time. The packager refuses replacement and includes a file-hash manifest. Tests use temporary databases and simulated provider responses. The [verification record](../lessons/0013-online-market-verification.md) distinguishes automated results, actual Yahoo retrieval, browser checks and package checks.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Home works but market/storage pages are unavailable | Run both explicit setup commands in this environment. Preserve the old database if schema validation fails. |
| “Price unavailable” or a refresh error | Check internet and timestamps. One company can fail independently. Respect the displayed retry time. No fictional replacement price is used. |
| Prices do not change | The market may be closed, the latest provider observation may be unchanged, or the shared 60-second refresh limit may apply. Check observation time separately from successful-check time. |
| Daily chart and latest card differ | Daily Close and the latest completed minute bar are different observations. Current-day daily points can be provisional. |
| Trade form rejected after a price change | Return to stock details, refresh if needed, then open a new form and review its price. A form lasts at most 15 minutes; the quote's five-minute check limit can expire earlier. |
| Last-known valuation | Saved prices are outside the trading freshness window. A successful refresh is needed before trading. |
| Corporate-action warning | The holding crosses a reported split, or relevant evidence is incomplete. The app withholds unsupported valuation and trades; it does not silently adjust your quantity. |
| Legacy fictional holding | Its frozen sample value remains readable, but online-mode trades and online ranking are disabled for that position/account as explained on screen. |
| Port already in use | Reuse your running app or stop only the server you started. The demo can use another port through `--port`; never use 5051 for the demo. |
| Signed out after restarting | Log in again; your saved account and trades remain intact. |
| Dependency error | Activate the correct environment and install the updated requirements. |

Do not expose this classroom server publicly. Normal startup binds to `127.0.0.1` and disables the debugger. An optional session secret must stay outside source, screenshots and the ZIP.

## Fresh-copy check

Extract the new online ZIP into a fresh directory. Create its virtual environment, install requirements, run pytest and the educational evaluation, then initialise its own new database with the two commands above. Never copy somebody else's account database into a submission. Read the verification record for exactly which extracted-package and installation checks were completed here.
