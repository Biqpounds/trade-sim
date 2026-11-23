# Week 16 — Explain, verify and hand over the project

## What we built and why

The [final HTML hub](../../tradesim-final-guide.html) connects the report, slides, script, demonstrations, Q&A and evidence. The presentation is a local HTML document: it can be opened without a hosted slide account and printed using the browser's print command. Keep the accompanying docs/screenshots folders so image links continue to work.

An application is easier to assess when someone else can run it. [package_submission.py](../../package_submission.py) creates a ZIP from an explicit list of allowed root files and resource types. It excludes runtime storage, environment files, hidden folders and source symlinks. A **symlink** points to another location; following one during packaging could unintentionally include unrelated private files.

The manifest records every included path, byte count and SHA-256 digest. A **digest** is a reproducible fingerprint of a file's contents. It can detect an accidental change but does not by itself establish who authored a file. The archive is opened with exclusive creation so an existing file cannot be overwritten.

## How to explain the system

Use the [report](../final/report.md) to trace a browser request through Flask, a feature module, SQLite and a template. Then explain one concrete trade in cents and one five-sample pattern. Showing the evidence is stronger than reciting a list of features.

The SDD record matters too: the specification defines success, the plan chooses an approach, tests first reveal missing behavior, and implementation makes those checks pass. The [verification record](0012-0016-verification.md) includes corrections and limitations. It does not claim that AI-generated work automatically means you understand it.

## Practice before submission

1. Rehearse the [speaker script](../final/speaker-script.md) with a timer. Replace its personal-learning placeholders with truthful statements, and shorten parts you cannot explain clearly.
2. Answer five [teacher questions](../final/teacher-questions.md) without reading. Point to the function or database table that supports each answer.
3. Extract the submission ZIP into a separate folder and follow [setup](../final/setup.md). Complete your school's disclosure/reflection requirements and submit through its official system yourself.

The technical package can be finished while your learning and submission tasks remain. Record what you personally did and what assistance you received rather than claiming testing, feedback or authorship that did not happen.
