# Week 4: understand the tests before building accounts

**Stage:** Historical pre-implementation testing checkpoint.  
**Verified:** 2026-10-26.  
**Read alongside:** [approved specification](../specs/0004-accounts-and-login.md) and [approved plan](../plans/0004-accounts-and-login-plan.md).

**Update after implementation:** the same 382 cases now pass. This lesson records why they failed before the account feature was built. Use the [account walkthrough](0004-accounts-walkthrough.md) for current behavior and the remaining manual checks.

## 1. What did we build?

At this checkpoint, we wrote automated checks before building the account system. We had **not** added account pages to the website yet. The browser still showed the Week 3 version. These tests do not create accounts in your main database.

Think of the specification as the rules for a school experiment and the tests as its measuring tools. Before performing the experiment, we check that the tools ask the right questions. Then we implement the feature and use those same tools to measure the result.

The important questions include:

- Can a new student register, then log in and log out?
- Does registration save exactly $10,000 of pretend money once, without awarding more at each login?
- Does the database store a password hash rather than the readable password?
- Does each student see only their own identity on private pages?
- Do invalid forms, missing storage, and changed cookies fail safely?

Cash display, trading, and AI remain later milestones.

## 2. Where does the test code live?

| File | What it does |
| --- | --- |
| `tests/test_auth.py` | Checks account input rules, forms, registration, login, logout, and identity separation. |
| `tests/test_security.py` | Checks session rules, form tokens, request limits, safe errors, and secret handling. |
| `tests/conftest.py` | Supplies reusable setup called fixtures: pretend browsers, temporary storage, and test-only accounts. |
| `tests/helpers.py` | Supplies shared test tools, such as reading a hidden form token and inspecting temporary tables. |
| `tests/test_helpers.py` | Checks those tools so a mistake in a measuring tool does not mislead us. |
| Existing homepage, navigation, and database tests | Keep checking earlier work; only expectations deliberately changed by the approved account specification were updated. |

A **unit test** checks one small rule, such as username length. An **integration test** checks several parts together, such as submitting a form and inspecting the saved database record. A test client is a pretend browser inside Python; it does not need a running web server.

## 3. Read one real test, line by line

This example comes from `tests/test_navigation.py`:

```python
@pytest.mark.parametrize("path", ["/portfolio", "/history"])
def test_private_navigation_requires_login_for_guests(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
```

1. `parametrize` repeats the same test for two addresses. We write the rule once and try both examples.
2. `client` is a fixture: pytest supplies a fresh pretend browser that has not logged in.
3. `client.get(path)` asks TradeSim for the page, like entering its address in a browser.
4. `assert` means “this statement must be true.” If it is false, pytest reports a failure.
5. `302` means a redirect: the server tells the browser to visit a different address.
6. `Location` tells us where the redirect goes. We require `/login`, not just any destination.

This follows **Arrange → Act → Assert**: prepare a guest browser, request a private page, and check that login is required.

Before implementation, this test failed because the app returned the placeholder page directly with status 200. That was useful evidence of the access-control work needed. The implemented guard now makes this test pass.

## 4. Why are there failing tests?

The full run before implementation reported:

```text
382 tests collected
237 failed, 145 passed
```

Collection means pytest can find and load all the tests. The expected failures come from missing account routes, missing account/security helpers, and safeguards not yet implemented. Existing behavior and the test-tool checks account for the passing cases.

**A validated test is not the same as a finished feature.** We checked the setup and expected reasons for failure. We still have to implement the feature, get the full suite passing, and inspect the forms in a browser. We did not skip the failing cases or label them as automatically acceptable failures.

Many cases repeat one rule with different inputs. For example, testing several username lengths produces several cases, not several new features. You do not need to memorize 382 tests for your presentation; understand the kinds of rules they check and explain a few examples clearly.

## 5. How do we protect your saved work?

Each relevant test gets a temporary database path. Tests that need accounts create them there. Tests for missing storage deliberately do not initialize a database. Separate pretend browsers keep separate cookies so we can check that identities do not mix.

Passwords and signing keys used in the tests are deliberately test-only examples. Do not reuse them for your own accounts or configuration. Account tests obtain real form tokens rather than switching that safeguard off.

We also checked a subtle measuring problem: a test request claiming to have an unknown size must actually arrive without a size header. The helper tests now verify this. Testing revealed that the installed web libraries need an additional bounded size check for that situation; the plan records it before implementation. This is why we check our test tools too.

## 6. Your small task: predict, run, explain

From the project folder, with the virtual environment active:

```bash
python -m pytest tests/test_helpers.py -q
```

Expected result: **8 passed**. These check the testing tools, not a working account system.

Then predict what happens when a guest opens Portfolio, and run:

```bash
python -m pytest tests/test_navigation.py -q -k private_navigation_requires_login_for_guests
```

Historical result at this checkpoint: **2 failed**, because Portfolio and History returned 200 instead of redirecting with 302. Current result after implementation: **2 passed**. We changed the application to follow the requirement, not the test to accept public access.

Finally, explain these three points in your own words:

1. Why should the same test pass after we add login protection?
2. Why should logging in a second time not add another $10,000?
3. Why do tests use a temporary database instead of your saved project database?

## 7. What happens next?

Implementation authorization was followed by input checks and shared safeguards, account storage and password checking, routes, then forms and styling. The full suite now passes, and the [working-code walkthrough](0004-accounts-walkthrough.md) is available. Browser control was unavailable, so the planned visual/keyboard verification remains open rather than being claimed as complete.

For your presentation, you can already say: “We used Spec-Driven Development. We agreed on the rules, planned the design, wrote tests that demonstrated the missing behavior, and only then moved toward implementation.” This checkpoint teaches software testing, not AI.
