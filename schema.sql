-- Week 3 storage rules. These tables reserve space for later features.
-- Money is stored as whole cents, and all share quantities are whole numbers.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE
        CHECK (length(trim(username, char(9, 10, 11, 12, 13, 32))) > 0),
    password_hash TEXT NOT NULL
        CHECK (length(trim(password_hash, char(9, 10, 11, 12, 13, 32))) > 0),
    cash_balance_cents INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(cash_balance_cents) = 'integer' AND cash_balance_cents >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
        CHECK (
            strftime('%Y-%m-%dT%H:%M:%SZ', created_at, '+0 seconds') IS NOT NULL
            AND created_at = strftime('%Y-%m-%dT%H:%M:%SZ', created_at, '+0 seconds')
        )
);

CREATE TABLE IF NOT EXISTS stocks (
    symbol TEXT PRIMARY KEY NOT NULL
        CHECK (
            length(symbol) BETWEEN 1 AND 10
            AND symbol NOT GLOB '*[^A-Z]*'
            AND instr(symbol, char(0)) = 0
        ),
    company_name TEXT NOT NULL
        CHECK (length(trim(company_name, char(9, 10, 11, 12, 13, 32))) > 0),
    sector TEXT NOT NULL
        CHECK (length(trim(sector, char(9, 10, 11, 12, 13, 32))) > 0)
);

CREATE TABLE IF NOT EXISTS stock_quotes (
    id INTEGER PRIMARY KEY,
    symbol TEXT NOT NULL REFERENCES stocks(symbol) ON DELETE RESTRICT,
    price_cents INTEGER NOT NULL
        CHECK (typeof(price_cents) = 'integer' AND price_cents > 0),
    recorded_at TEXT NOT NULL
        CHECK (
            strftime('%Y-%m-%dT%H:%M:%SZ', recorded_at, '+0 seconds') IS NOT NULL
            AND recorded_at = strftime('%Y-%m-%dT%H:%M:%SZ', recorded_at, '+0 seconds')
        ),
    UNIQUE (symbol, recorded_at)
);

CREATE TABLE IF NOT EXISTS holdings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    symbol TEXT NOT NULL REFERENCES stocks(symbol) ON DELETE RESTRICT,
    shares INTEGER NOT NULL CHECK (typeof(shares) = 'integer' AND shares > 0),
    cost_basis_cents INTEGER NOT NULL
        CHECK (typeof(cost_basis_cents) = 'integer' AND cost_basis_cents >= 0),
    UNIQUE (user_id, symbol)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    symbol TEXT NOT NULL REFERENCES stocks(symbol) ON DELETE RESTRICT,
    trade_type TEXT NOT NULL CHECK (trade_type IN ('BUY', 'SELL')),
    shares INTEGER NOT NULL CHECK (typeof(shares) = 'integer' AND shares > 0),
    price_cents INTEGER NOT NULL CHECK (typeof(price_cents) = 'integer' AND price_cents > 0),
    total_cents INTEGER NOT NULL
        CHECK (typeof(total_cents) = 'integer' AND total_cents > 0)
        CHECK (total_cents = shares * price_cents),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
        CHECK (
            strftime('%Y-%m-%dT%H:%M:%SZ', created_at, '+0 seconds') IS NOT NULL
            AND created_at = strftime('%Y-%m-%dT%H:%M:%SZ', created_at, '+0 seconds')
        )
);
