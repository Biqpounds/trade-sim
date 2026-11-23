# Four-minute classroom demonstration

Use the separate demo so class practice cannot change your saved main account. This is synthetic data and virtual money only. Launch it in its own terminal with `python demo.py`; open [127.0.0.1:5053](http://127.0.0.1:5053/). Look for **Demo mode** in the header.

Demo-only username: **DemoLearner**. Demo-only password: **classroom demo practice only**. The comparison account is **DemoPeer** with the same intentionally public classroom password. These are fixture credentials, never a recommendation for a personal password.

## Prepared example

The launcher creates both accounts with real password hashes. Through the real trade functions, DemoLearner buys three ACME shares at $125, the demo adds a later fictional $150 quote, then the learner sells one. It does not directly invent cash or sale profits.

| Item | Expected value |
| --- | --- |
| Starting cash | $10,000.00 |
| Cash now | $10,000 − $375 + $150 = **$9,775.00** |
| Shares still owned | **2** |
| Remaining purchase cost | **$250.00** |
| Current holding value | 2 × $150 = **$300.00** |
| Realized gain from sale | $150 − $125 = **$25.00** |
| Unrealized gain on held shares | $300 − $250 = **$50.00** |
| Total value | $9,775 + $300 = **$10,075.00** |
| Return since start | $75 ÷ $10,000 × 100 = **0.75%** |

## Click sequence

1. **Log In → Portfolio.** Explain cash, holdings and the two kinds of gain using the table above. No deposit or real brokerage exists.
2. **History.** Show BUY 3 at $125 and SELL 1 at $150. Execution prices are permanent records. Trade timestamps are the time the demo was launched; the price observations intentionally have fixed January 2026 dates.
3. **Stocks → ACME → Buy with virtual cash.** Enter **10000** shares. Submit and show the insufficient-cash message. Cash remains $9,775 and shares remain two. Use this rejected trade for the prepared presentation so the example stays unchanged.
4. **ACME details → Explain ACME sample pattern.** The demo's latest five prices are $118, $120, $123, $125 and $150. Average = $127.20. Change = $32, or +27.12%. Label = Rising. Read “What does this mean?” and its reflection question. These facts describe samples, not what will happen next.
5. **Leaderboard.** Join to show DemoLearner ranked above DemoPeer ($10,000). Explain that only nickname, total value and return are public. Leave to remove the listing. All account/trade data remains.
6. **Log Out.** Portfolio now requires sign-in.

For extra practice, buy one ACME share at $150: cash becomes $9,625 and shares become three; total stays $10,075 because cash was exchanged for an equally valued holding. Selling one then allocates $133.33 of the $400 pooled cost, showing why whole-cent allocation matters. This changes the prepared gain split. Relaunch before presenting the original example.

## Restart and fallback

Press Ctrl+C in the demo terminal, then run `python demo.py` again. Sign in again: a fresh database and signing key reset the example. Main-app records are untouched. If 5053 is occupied, use `--port 5054` and the corresponding URL; do not kill an unfamiliar process.

If live demonstration fails, use the genuine [portfolio screenshot](../screenshots/final-demo-portfolio.jpg), [history screenshot](../screenshots/final-demo-history.jpg), [insight screenshot](../screenshots/final-insight-desktop.jpg) and [evaluation report](../evaluation/report.html). Describe them as saved verification evidence, not a live session.
