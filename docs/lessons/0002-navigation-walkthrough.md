# Week 2: how navigation and shared pages work

TradeSim now has six pages you can visit. Home introduces the project; Stocks, Portfolio, History, Leaderboard, and Learn describe what will be added later. Each unfinished section says “Coming soon.”

The important programming idea this week is reuse: one layout can serve many pages. You also learn how a click becomes a request to Python, and why tests come before implementation in our SDD workflow.

## 1. What changed and why

| File | Purpose |
| --- | --- |
| [app.py](../../app.py) | Defines the six addresses and the Python function for each one. |
| [base.html](../../templates/base.html) | The shared page frame: document metadata, navigation, content area, and footer. |
| [index.html](../../templates/index.html) | Supplies the existing homepage content inside that frame. |
| [placeholder.html](../../templates/placeholder.html) | Supplies the coming-soon page; its heading and description come from Python. |
| [style.css](../../static/style.css) | Arranges navigation and content, including on small screens. |
| [test_navigation.py](../../tests/test_navigation.py) | Checks each page's heading, links, current-page marker, notices, and stylesheet. |

Instead of writing five almost identical placeholder files, we use the same template with different values. This keeps the project small enough to understand.

## 2. Follow a click on Stocks

The Stocks link in the browser points to `/stocks`. Clicking it asks Flask for that address. In `app.py`, this code receives the request:

```python
@app.route("/stocks")
def stocks():
    return render_template(
        "placeholder.html",
        page_title="Stocks",
        description="Stock information using sample data is coming soon. "
        "There are no prices available here yet.",
    )
```

`@app.route("/stocks")` registers the function for that address. `stocks()` runs when the request arrives. `render_template` fills the template with two values: `page_title` and `description`.

The two adjacent quoted strings in `description` are joined automatically by Python. Splitting them across lines makes the source easier to read; the user sees one paragraph.

Flask then returns the finished HTML. The browser displays the Stocks heading, its explanation, and the shared navigation.

## 3. Understand template inheritance

Imagine your school gives you a worksheet design with a school name at the top, a blank work area in the middle, and a page footer. Every subject can use the same design while filling the middle differently.

`base.html` is that design. Its main area contains a named opening:

```html
<main class="page-content">
  {% block content %}{% endblock %}
</main>
```

The placeholder begins with:

```jinja
{% extends "base.html" %}

{% block content %}
  ...page-specific content...
{% endblock %}
```

`extends` means “use this parent layout.” `block content` supplies the contents for its matching opening. This is **template inheritance**. Changing the shared footer in `base.html` updates the footer on every page.

Jinja is the template language Flask uses here. Its two common forms have different jobs:

- `{{ page_title }}` displays a value.
- `{% ... %}` performs a template instruction, such as a block, loop, or condition.

## 4. Understand the navigation loop

In `base.html`, the navigation starts from pairs such as `('stocks', 'Stocks')`. The first value is the Flask endpoint; the second is the label a visitor reads.

By default, a route's **endpoint** is its Python function name. Here, the endpoint `stocks` belongs to `def stocks()`.

```jinja
{{ url_for(endpoint) }}
```

This asks Flask for the address belonging to that function. For `stocks`, Flask returns `/stocks`. We use URL generation so the route definition is the place that controls the address.

The loop creates one ordinary HTML link per pair. No JavaScript is needed to follow those links.

## 5. How the page knows where you are

Flask provides `request.endpoint`, which identifies the function handling the current request. The template compares that name with each link's endpoint:

```jinja
{% if request.endpoint == endpoint %} aria-current="page"{% endif %}
```

On Stocks, only the Stocks link receives `aria-current="page"`. Screen readers can use this attribute to identify the current section. CSS selects that attribute to highlight and underline the link visually.

The underline means visitors do not have to distinguish colors to identify the current page.

## 6. What changed in CSS

- `box-sizing: border-box` makes declared sizes include padding and borders, helping elements fit their available space.
- `display: flex` arranges navigation links in a row.
- `flex-wrap: wrap` lets links continue on another row when the screen is narrow.
- `a:focus-visible` adds a gold outline when a link receives keyboard focus.
- A media query applies more compact spacing at widths of 480px or less.

A **media query** is a CSS condition. It means “apply these styles when this screen-size rule is true.” We used it to keep the navigation and welcome notice readable on a phone.

## 7. What the test results mean

We wrote the plan and tests before changing the application. The first run reported **28 failed, 8 passed**. The new routes returned 404, meaning “not found,” and the new navigation was missing. Those were expected failures for unimplemented requirements; all seven original tests still passed.

After implementation, the same suite reported **36 passed**. The tests did not need to be relaxed to match the code.

The new tests use `@pytest.mark.parametrize`. That tells pytest to run one checking function with several inputs. For example, a page-identity test runs once for each of our six URLs. This avoids copying the same test six times.

`PageInfo` uses Python's built-in HTML parser to collect headings, links, and attributes from the returned page. It helps the tests check page meaning without depending on indentation or attribute order.

These are integration tests: they exercise routes, rendering, and responses together. Browser checks separately confirmed phone/desktop layout and keyboard behavior. Passing tests do not mean the future trading or AI features already work; those features have not been added yet.

## 8. Your practice tasks

1. Open the local preview and click all six navigation links. For each one, check the address, main heading, and underlined current link.
2. Open Portfolio, then open Stocks. Find both route functions in `app.py` and explain how they share a template but display different text.
3. Press Tab to move between links, then Enter to follow the focused link. Look for the gold outline.
4. Run the test suite from the project folder:

   ```bash
   source .venv/bin/activate
   python -m pytest -q
   ```

5. Explain why editing a footer in one shared template is easier than editing the same footer in six separate files.

For your presentation, practice this explanation: “Each navigation link requests a Flask route. The route passes a title and description to a template. That template inherits the shared layout, so every page has consistent navigation and notices. Tests confirm the links and pages work, and browser checks confirm the layout and keyboard controls.”

The next roadmap topic is storing data in SQLite. It will get its own specification before planning, tests, and implementation.
