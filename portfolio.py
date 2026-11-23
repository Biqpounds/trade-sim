"""Read saved portfolio facts and format virtual cash for Week 5."""

from flask import abort

from auth import STORAGE_ERRORS, get_account_db


MAX_SQLITE_INTEGER = 2 ** 63 - 1


def format_usd_cents(cents):
    """Turn exact whole-number cents into a USD display without using floats."""
    # True and False count as integers in Python, but are not money amounts.
    if type(cents) is not int or not 0 <= cents <= MAX_SQLITE_INTEGER:
        raise ValueError("Cash must be a nonnegative SQLite integer.")
    dollars, remaining_cents = divmod(cents, 100)
    return f"${dollars:,}.{remaining_cents:02d}"


def load_portfolio(user_id):
    """Return one verified user's cash and holdings, or None for a missing user."""
    try:
        # LEFT JOIN keeps the user's row even when that user owns no stocks.
        rows = get_account_db(read_only=True).execute(
            """
            SELECT u.cash_balance_cents, h.symbol, s.company_name, h.shares
            FROM users AS u
            LEFT JOIN holdings AS h ON h.user_id = u.id
            LEFT JOIN stocks AS s ON s.symbol = h.symbol
            WHERE u.id = ?
            ORDER BY h.symbol
            """,
            (user_id,),
        ).fetchall()
    except STORAGE_ERRORS:
        abort(503)

    if not rows:
        return None

    holdings = []
    for row in rows:
        if row["symbol"] is None:
            # The account exists, but the LEFT JOIN found no holding.
            continue
        if (not isinstance(row["company_name"], str)
                or not row["company_name"].strip()
                or type(row["shares"]) is not int
                or not 0 < row["shares"] <= MAX_SQLITE_INTEGER):
            # Damaged saved data is an error, not an empty portfolio.
            abort(503)
        holdings.append({
            "symbol": row["symbol"],
            "company_name": row["company_name"],
            "shares": row["shares"],
        })

    return {"cash_balance_cents": rows[0]["cash_balance_cents"], "holdings": holdings}
