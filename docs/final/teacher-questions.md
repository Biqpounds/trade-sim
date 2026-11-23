# Questions to practice answering

Use these as model explanations, then answer in your own words while pointing to the actual code. Do not memorize phrases you cannot demonstrate.

1. **What does Flask do?** It matches a requested URL to a Python function. That function checks permissions, asks feature functions for data, and renders an HTML template. See `app.py`.
2. **Why SQLite?** It stores related records in one local file and supports transactions and constraints. That is suitable for this small classroom app. It is not a claim that the same design serves a large public brokerage.
3. **Why cents instead of decimal dollars?** Integers make stored amounts exact. $125 is 12,500 cents. Display functions add the dollar sign and two decimal digits only at the end.
4. **How does an account get its starting money?** `create_account` inserts the user and 1,000,000 cents together. Viewing the portfolio or logging in never credits another starting balance.
5. **How are passwords stored?** A salted, deliberately slow hash is saved. Login hashes/checks the supplied password through Werkzeug. The app never needs to recover the original password.
6. **What prevents spending the same money twice?** `BEGIN IMMEDIATE` reserves SQLite's writer before balances are read. Validation and all resulting writes form one transaction. A failure rolls everything back.
7. **What if I press Buy twice?** The signed form contains a random nonce. A successful trade stores a receipt for it. Replaying that same intent returns the prior result rather than adding a second transaction. A newly opened form can authorize a new trade.
8. **What if the price changes after opening the form?** The intent contains the reviewed quote ID. The trade compares it with the latest saved quote under the write transaction and rejects a stale form.
9. **What is realized versus unrealized gain?** Realized gain comes from completed sales minus their allocated purchase cost. Unrealized gain is current saved value minus the cost of shares still owned. The demo shows $25 realized and $50 unrealized.
10. **Why save a sale's allocated cost?** A later purchase changes the holding. Without the sale's original cost, old profit could not be calculated reliably. `sale_results` preserves that fact; unknown legacy costs stay unavailable.
11. **What is the AI feature?** A transparent rule system calculates five-sample facts and chooses fixed educational sentences. It is an introductory rules-first approach, with no model training, language-model API or prediction. If the rubric requires trained machine learning, that is an additional requirement to discuss with the teacher.
12. **How is Mixed different from Falling?** Mixed includes at least one upward and one downward step. It can still end above its starting price. Falling has no upward steps and ends below the exact average; unchanged steps are allowed.
13. **Why compare with the exact average?** Rounding can make two displayed amounts look equal. Multiplying the latest price by five and comparing it with the sum preserves the exact relationship without floating-point division.
14. **What do 18 passing evaluation cases prove?** The outputs match the independently specified expected rules and numbers in those cases. They do not prove future-price accuracy, real investment ability or complete coverage of every possible input.
15. **How is leaderboard privacy handled?** Membership is optional. Only nickname, total virtual value and return leave its public loader. Cash breakdown, holdings and history stay on private pages.
16. **What did SDD change about the work?** The owner approved a specification, a plan described the changes and checks, tests first demonstrated missing behavior, then implementation made them pass. The execution records preserve failures and corrections rather than claiming the first attempt was perfect.
17. **How would you improve it next?** Possible separately scoped work includes a larger evaluation dataset, a course-approved trained-model experiment, more accessibility testing and deployment hardening. These are future work, not completed claims.
18. **What help did you receive?** Explain honestly which work the AI assistant generated and what you personally studied, tested or changed. Use your school's disclosure rules. Fill in the reflection section with your own experience.
