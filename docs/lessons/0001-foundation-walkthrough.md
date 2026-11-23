# Week 1: understand the working homepage

**Technical result:** the seven pytest checks pass, and the page fits a 320px-wide phone viewport. The existing implementation needed no correction. Your next learning task is to explain the path from a browser request to the page you see.

## 1. What we built and why

TradeSim currently has one page: a welcome page describing the practice-only simulator and its future features. This gives us a small working example of how a web application works before we add accounts or calculations.

Imagine ordering food at a school cafeteria. Your request goes to a staff member, who prepares the result and hands it back. A browser similarly sends a request to Flask, and Flask sends back a response containing the page.

## 2. Follow one visit through the code

Open [app.py](../../app.py):

```python
from flask import Flask, render_template
```

`import` gives your program tools from another Python package. `Flask` creates the web application. `render_template` fills in an HTML template.

```python
app = Flask(__name__)
```

This creates the application object and stores it in the variable `app`. Python sets `__name__` automatically; Flask uses it to help locate the application's resources, including its templates.

```python
@app.route("/")
def home():
    return render_template("index.html", project_name="TradeSim")
```

Read this as: “When someone visits the homepage `/`, run `home()` and return the filled-in `index.html` page.” The `@app.route` line is a **decorator**: it registers the function below it as the handler for that address.

`project_name="TradeSim"` passes a named value to the template. In [index.html](../../templates/index.html), `{{ project_name }}` is replaced with `TradeSim` before the page reaches the browser. You can find it in both the browser-tab title and the main heading.

The browser then reads the stylesheet link and requests [style.css](../../static/style.css). HTML provides the headings and paragraphs; CSS controls their appearance, including spacing, colors, and text size.

Finally:

```python
if __name__ == "__main__":
    app.run(debug=True)
```

This starts the local development server when you run `python app.py` directly. Importing `app` from a test does not start that server, because the module's name is then `app`, not `__main__`. Debug mode helps during local development and is not a production setting.

## 3. How the tests work

[conftest.py](../../tests/conftest.py) supplies a **fixture**: reusable setup that pytest gives to a test when the test asks for it. The `client` fixture acts like a pretend browser inside Python.

In [test_homepage.py](../../tests/test_homepage.py):

```python
response = client.get("/")
assert response.status_code == 200
```

The first line requests the homepage. The second checks that the response's status code is `200`, meaning success. An **assertion** is a condition the test requires to be true. If it is false, pytest reports a failure.

These are integration tests: they check the route, template, and Flask's response together. We do not yet have separate trading calculations that would need unit tests.

Passing tests tell us that the behaviors they check work. They do not prove every possible behavior. For example, these tests can find the disclaimer in HTML, but they cannot tell whether CSS hides it or pushes it off a phone screen. That is why we also opened the page in a real browser.

## 4. What the phone check showed

We used a viewport measuring 320 pixels wide and 568 pixels tall. A **viewport** is the area of the browser available to display a page.

- Page width: 320 pixels, matching the viewport. There was no sideways scrolling.
- The heading and paragraphs wrapped onto readable lines.
- The disclaimer was fully on screen before scrolling.

The current CSS already handled this size, so there was no reason to rewrite it.

## 5. Your short practice task

From the project folder, run the tests:

```bash
source .venv/bin/activate
python -m pytest -q
```

You should see `7 passed`. Here `-m pytest` runs pytest with the active Python environment, and `-q` asks for a shorter report.

Then start the app:

```bash
python app.py
```

Open `http://127.0.0.1:5000` and keep the terminal running. Press `Control+C` in that terminal when you finish.

Without changing the code, find the route, the template placeholder, and the CSS heading rule. Then answer these questions in your own words:

1. What happens after the browser asks for `/`?
2. Why can the name `TradeSim` appear in two places even though Python supplies it once?
3. What does `assert response.status_code == 200` check?
4. Why did we still need to inspect the page on a small screen after all tests passed?

For your presentation, try: “My homepage request runs a Flask function. The function fills an HTML template, and the browser loads CSS to style it. Tests check the response, while a browser check confirms the layout is readable.”
