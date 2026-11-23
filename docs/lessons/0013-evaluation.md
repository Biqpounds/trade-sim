# Week 13 — Check the rules against independent answers

## What we built and why

[evaluation.py](../../evaluation.py) runs 18 named examples and creates a report. A report is useful because a teacher can see the input, your expected answer, the program's answer and which checks passed. Simply running a function without checking its answer would not establish correctness.

The expectations in [evaluation_cases.json](../../data/evaluation_cases.json) were calculated independently. For example, 100, 200, 300, 400 and 500 cents sum to 1,500; their average is 300, change is 400, percentage is +400.00% and range is 400. These are explicit values in the dataset, not answers copied from the production function during evaluation.

## Follow the code

`validate_dataset` checks the dataset's structure, unique case IDs and required expected fields. Invalid **samples** are intentionally allowed inside a valid dataset so the analyzer's rejection can be tested.

`observe` calls the analyzer. Only its expected `ValueError` becomes the outcome `invalid`. An unrelated programming exception counts as a failure. Valid facts go through the educational generator. `evaluate_dataset` compares each expected field with the observed value and also checks the notice, question, length and a short set of unwanted advice phrases.

The command's `main` function writes JSON for machines and escaped HTML for readers. It creates a new directory exclusively, so an existing database or unrelated report cannot be overwritten. It does not import the Flask application object or open account storage.

## Concepts and limits

An **evaluation case** is a question with an answer key. A **unit test** checks a small behavior; integration tests check the command and saved files together. A **nonzero exit code** tells another program that the command failed. Here, 0 means all checks passed, 1 means mismatched results, and 2 means input/output trouble.

All 18 supplied scenarios passed. That means agreement with these rules and examples. It is not forecasting accuracy. Phrase checks are limited checks of fixed templates, not a universal detector of bad advice.

## Practice

Run `python evaluation.py --output-dir evaluation-practice` using a new directory name. Open its `report.html`. The stage's 15 pytest checks also passed after the missing behavior was demonstrated.

1. Hand-calculate the mixed-positive case and compare every expected field.
2. Copy the dataset to a temporary file and deliberately change one expected average. Run with `--dataset your-copy.json` and a new output directory. Explain the failure, then discard only your temporary copy.
3. Explain why generating the answer key with the same function under test could hide a shared mistake.
