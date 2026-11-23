# Week 4: finish the browser checks

**Status:** browser and keyboard checks completed 2026-11-01 using disposable local data.  
**Availability:** unavailable on 2026-10-26; available again for the recorded checks below.  
**Related lesson:** [how the account code works](0004-accounts-walkthrough.md).

## Why this step matters

Automated tests can confirm that a form has labels and that login works. They cannot, by themselves, prove that text is readable on a small screen or that you can see which button the keyboard has selected.

This is a visual/keyboard check of the Week 4 feature. The assistant inspected the actual browser screenshots and operated the forms; this does not claim the student has personally completed the learning exercises. The procedure remains available for practice.

## What has already been checked

The implementation's full pytest run passed all 382 cases. On 2026-10-26, read-only requests also checked the running preview:

| Address | Observed result |
| --- | --- |
| `/`, `/stocks`, `/leaderboard`, `/learn` | 200: page returned |
| `/register`, `/login` | 200: page returned |
| `/portfolio`, `/history`, while signed out | 302: redirect to `/login` |

These requests did not register an account or change saved data. They verify server responses, not visual layout or keyboard behavior.

## 1. Open the preview

Visit [Create Account](http://127.0.0.1:5051/register). The local server must be running. If the link does not load, report that first rather than treating the checks below as failures of the account feature.

Use a nickname and a unique practice password. Never send your password, cookie, form token, or database password hash in your report. A practice account you create in this preview will be saved in your local database; this checklist does not reset or delete it.

## 2. Check the account journey

1. Register a practice account. Check that the next page is Log In with an account-created message, not an already-signed-in Portfolio.
2. Try logging in with an incorrect password. Check for “Invalid username or password.” The password field should be empty after the response.
3. Log in correctly. Check that Portfolio and History identify your account. As of Week 5, Portfolio shows saved cash and holdings; History still explains that its transaction display comes later.
4. Log out, then open Portfolio. Check that you are sent to Log In.

Registration and login have different jobs: registration saves an account once; login proves that you can use an existing account. Logging in again must not award more pretend money.

## 3. Check the keyboard

On both registration and login:

1. Use Tab to move forward and Shift+Tab to move backward through the links, fields, and button.
2. Check that you can see the focused control. Focus is the control the keyboard will act on next.
3. Select a visible field label and check that its matching input receives focus.
4. Submit a completed form using Enter, without clicking its submit button.
5. While signed in, reach Log Out with Tab and activate it with Enter or Space.

For a registration error, use a two-character username and an otherwise valid practice password/confirmation. Check that the error summary explains the problem and links to the username field. No account should be created by this invalid submission.

## 4. Check narrow and wide layouts

Use a responsive browser preview, if available, at **320 × 568** and **1280 × 800**. These dimensions refer to the webpage's viewport, not the outer browser window. If you cannot set exact dimensions, record the sizes as unverified rather than guessing.

At each size, inspect:

- The registration form and login form.
- An invalid-form error message.
- The signed-in header with a 30-character username. One test nickname of that length is `Student_1234567890123456789012`; use it only if available, or choose your own 30-character nickname.
- The notices about pretend money and educational use.

Look for sideways scrolling, cut-off text, overlapping controls, unreadable instructions, or a button you cannot reach. A long page that scrolls downward is normal. Return the browser to its usual size afterward.

## 5. Record only what you observed

| Check | Result: pass / fail / not checked | Short observation |
| --- | --- | --- |
| Register → login → Portfolio/History → logout | Pass, 2026-11-01 | Created `PreviewLearner` only in temporary storage; saw the success message on Log In, own identity on both private pages, and guest Portfolio redirect after logout. |
| Incorrect-password and invalid-registration feedback | Pass, 2026-11-01 | Two-character nickname produced a linked error summary; wrong password produced the general login error. Password inputs were empty after responses. |
| Keyboard, labels, visible focus, Enter submission, logout | Pass, 2026-11-01 | Label clicks focused matching inputs; Tab/Shift+Tab moved through form controls; gold 3px focus ring visible. Enter submitted registration/login; Enter and Space activated logout. |
| Both forms, errors, and long username at 320 × 568 | Pass, 2026-11-01 | Inspected full-page screenshots; page width 320 matched viewport width. Notices and fields readable; 30-character signed-in nickname wrapped. |
| Both forms, errors, and long username at 1280 × 800 | Pass, 2026-11-01 | Inspected screenshots and focus; page width 1280 matched viewport width. No overlapping controls or clipped content. |

You can report these results in chat; you do not have to edit this file. If something fails, name the page, what you did, and what happened. A screenshot without credentials can help.

## What happens afterward?

The observations above close Week 4's deferred technical verification. [Week 5](0005-portfolio-walkthrough.md) was subsequently approved, planned, tested, implemented, and verified. Read its lesson for the current Portfolio behavior.

**Historical update, 2026-10-26:** the owner authorized drafting specification 0005 while these checks were still open. That permission did not count as a pass or authorize implementation. The table was filled only after actual observations on 2026-11-01.

**Verification setup:** separate loopback server on port 5052 and a temporary initialized database. The default project database was not used for browser test accounts. A prepared nickname initially exceeded the limit; correcting the disposable fixture to 30 characters allowed the intended long-name check. Account validation was unchanged. Two-account isolation is covered by independent pytest clients, not claimed from two tabs sharing cookies.

**Saved evidence:** [mobile login focus](../screenshots/week-04-login-focus-mobile.jpg), [desktop registration focus](../screenshots/week-04-register-focus-desktop.jpg), and [long signed-in nickname](../screenshots/week-05-holdings-mobile.jpg). Additional form/error screenshots were inspected during the run. The temporary viewport override was reset, test tab closed, and test server stopped. The normal preview uses port 5051.
