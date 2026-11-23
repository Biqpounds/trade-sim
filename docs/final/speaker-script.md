# Speaker script for the 12-slide presentation

Target: roughly 5 minutes at a comfortable pace. This is a suggested script, not evidence that you have rehearsed. Replace the personal reflection prompts with your own true experience.

## 1. TradeSim — 20 seconds

TradeSim is a virtual stock trading platform for learning programming. Users receive fake money, practice buying and selling fictional stocks, and inspect what happens to their portfolio. No money moves outside the application. The project also explains simple price patterns using visible rules.

## 2. The user journey — 25 seconds

A learner creates an account and receives ten thousand virtual dollars once. Stocks shows saved fictional prices. Buying and selling update the portfolio and create permanent history records. The learner can choose to join a leaderboard. Learn explains a selected price window without using private account information.

## 3. Application architecture — 30 seconds

The browser sends an HTTP request to Flask. Flask selects a route in app.py. Shared code checks identity and forms. Feature modules handle trading, valuation or explanations. Database functions read or write SQLite, and Jinja templates turn the result into HTML. Splitting these jobs makes each part easier to explain and test.

## 4. Eight related tables — 30 seconds

Users stores identity and cash. Stocks and stock_quotes store fictional companies and observations. Holdings represents what an account owns now. Transactions preserves successful trades. Trade_receipts prevents a repeated form from creating a duplicate trade. Sale_results saves the purchase cost allocated to each sale. Leaderboard_members records optional participation. Foreign keys connect these records.

## 5. One atomic trade — 30 seconds

A trade checks the signed form, current price, quantity and available cash or shares. SQLite reserves the writer before reading the balance. Then cash, holdings, history and the receipt commit together. If one part fails, all changes roll back. Money is stored in whole cents so stored amounts remain exact.

## 6. The portfolio example — 35 seconds

The demonstration starts with ten thousand dollars, buys three shares at one hundred twenty-five dollars, then sells one after a fictional price becomes one hundred fifty dollars. Cash is nine thousand seven hundred seventy-five dollars. The two remaining shares are worth three hundred dollars. Total value is ten thousand seventy-five dollars. The completed sale made twenty-five dollars; the held shares have a fifty-dollar unrealized gain.

## 7. Explainable rules — 35 seconds

The learning feature uses five observations. It computes their average and compares neighboring prices. All equal means Flat. No decreasing steps with the latest price above the exact average means Rising. The reverse means Falling. Both directions means Mixed. The comparison uses exact integer arithmetic before display rounding. These labels describe observations and do not forecast the next price.

## 8. Educational language — 25 seconds

A separate function turns the measured result into fixed sentences, a learning concept and a reflection question. It uses the same samples already shown on screen. If fewer than five samples exist, it explains the missing evidence. This is a human-written rule system with templates, not a trained machine-learning model or an open-ended chatbot.

## 9. Evaluation evidence — 25 seconds

The evaluation dataset contains eighteen independently specified examples. It covers rising, falling, flat, mixed, pauses, rounding ties, large values, incomplete data and invalid input. The report shows expected and actual answers case by case. Eighteen cases passed. This measures agreement with our classroom rules, not investment performance.

## 10. Reliability and privacy — 25 seconds

Tests cover valid journeys and rejected actions such as insufficient cash, stale prices and repeated forms. Passwords are hashed, forms use CSRF tokens, and private queries use the signed-in account. The leaderboard exposes limited facts only after joining. The app is a local classroom release; public deployment would need more work.

## 11. Live demonstration — 30 seconds plus optional clicks

The separate demo prepares consistent fake accounts in a fresh database on every launch. I can show the portfolio, original trade prices, an unaffordable purchase being rejected, and the explanation panel. Restarting the demo resets its example without resetting my main account. Saved screenshots provide a fallback if a live demonstration is unavailable.

## 12. Learning and limitations — 25 seconds

The project follows specification, planning, tests and implementation. Its limitations include frozen fictional data, a five-observation window and human-written rules. My next learning step is [insert a truthful goal]. The part I can now explain most confidently is [insert your example]. I will describe the AI assistance I received according to the class requirements.
