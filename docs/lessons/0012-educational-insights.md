# Week 12 — Explain the numbers

## What we built and why

The stock explanation page now has **What does this mean?**. Numbers can be correct but still confusing. This section connects the measured facts to a short explanation, a learning concept and a question you can think about.

Think of the analyzer as a calculator and the insight function as a teacher reading its answer. The teacher must use the same evidence. A second database query might see different prices, so the route loads the trend once and passes its existing analysis to `explain_analysis` in [insights.py](../../insights.py).

## Follow the code

1. `app.py` handles `/learn/<symbol>` and calls `load_trend`.
2. `trends.py` selects and validates up to five samples, then calculates the facts.
3. `explain_analysis` checks that those facts match the same in-memory samples. It does not open a database or call the internet.
4. An `if` handles incomplete data first. Otherwise a dictionary selects the learning concept for the label. The function returns another dictionary of text and range.
5. [trend.html](../../templates/trend.html) prints those fields. Jinja escapes text so a stored company name cannot turn into a script.

The range is `max(prices) - min(prices)`. For 100, 150, 110, 130 and 120 cents, it is 50 cents. The sequence ends 20% above its start but moves in both directions, so its label is Mixed. Range describes this window; it is not a risk rating.

## Concepts

A **pure function** returns a result from its input without changing outside state. **Deterministic** means the same input gives the same result. A **template** is a sentence with a controlled place for a measured value. This rules-first system has no training step or language model. Its transparency makes the explanation inspectable.

The exact comparison matters. Samples 100, 100, 100, 99 and 100 cents have an average of 99.8 cents, displayed as $1.00. The latest price displays the same amount but is still above the exact average. The prose explains that rounding tie.

## Check it yourself

Run `python -m pytest tests/test_insights.py tests/test_trends.py -q`. The stage checkpoint passed 84 checks after 20 new tests first failed for the missing feature. See the [execution record](0012-0016-verification.md).

1. On paper, label 100, 120, 110, 130, 140. Explain why a positive endpoint change does not make every step rise.
2. Open ACME in Learn. Find each number from the summary in the displayed input table.
3. Read the incomplete-data branch and explain why it avoids calculating a five-sample average from only two observations.
