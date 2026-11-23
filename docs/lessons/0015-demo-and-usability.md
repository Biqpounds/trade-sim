# Week 15 — Make class demonstration repeatable

## What we built and why

The new [demo.py](../../demo.py) creates a fresh practice database each time it starts. It has no parameter for a user database path. This prevents a “reset demo” action from erasing your real classroom progress.

`tempfile.mkdtemp` asks the operating system for a new temporary folder. The launcher points this dedicated Python process at its new `demo.db`, chooses a separate session-cookie name and generates a fresh signing key. Importing or running the main app does not start the demo. The command is intentionally run in a separate terminal process, because it configures the shared Flask app object for that process.

## Follow the prepared trade

The launcher calls the same setup commands and account creation function as the application. It then gets a signed BUY intent and buys three shares at $125 using `execute_trade`. It adds a later $150 quote only to the demo database, then uses a signed SELL intent to sell one. The resulting cash is $9,775. The two held shares cost $250 and are worth $300. The completed sale gained $25.

The comparison account opts into the leaderboard. The learner starts unlisted so you can demonstrate joining and leaving. Real password hashing and form protections remain active. Demo credentials are intentionally public synthetic fixture details, not secrets suitable for a personal account.

## Usability changes

The first keyboard link now skips repeated navigation and focuses the main content. `tabindex="-1"` lets that target receive programmatic link focus without adding an extra stop to the ordinary Tab order. The link appears when focused. Home offers direct actions for registration, stocks and learning, and Demo mode is clearly labeled.

The stage's demo/navigation checks passed 43 tests. Browser checks at 320×568 and 1280×800 confirmed representative layouts and keyboard navigation. These observations do not replace testing with classmates or a screen reader.

## Practice

1. Run `python demo.py`, follow the [demo checklist](../final/demo-checklist.md), then stop and relaunch. Explain why the prepared numbers return.
2. Press Tab from the top of a page to reveal the skip link; press Enter. Explain who benefits from skipping repeated navigation.
3. Buy one additional ACME share in the demo. Predict cash, shares and total value before submitting. Relaunch before using the original prepared example in class.
