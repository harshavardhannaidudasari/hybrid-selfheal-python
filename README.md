# Self-Healing Playwright Framework (Python)

[![CI](https://github.com/harshavardhannaidudasari/hybrid-selfheal-python/actions/workflows/ci.yml/badge.svg)](https://github.com/harshavardhannaidudasari/hybrid-selfheal-python/actions/workflows/ci.yml)

A Playwright + pytest framework where every locator is wrapped in a
**self-healing engine**: if a locator's primary selector doesn't resolve
(renamed id, refactored markup, whatever), the engine scans the live page,
scores every same-tag element against a stable descriptor (attributes +
visible text), heals onto the best match if it's confident enough, retries
the action, and logs exactly what broke and how it fixed itself. A generated
HTML report shows every healing attempt with before/after screenshots.

This is **heuristic** self-healing - similarity scoring over live DOM
attributes/text, not an LLM. No API key, no network calls beyond the page
under test, deterministic and fast.

![Self-healing report: summary stats and a healed username_field locator with before/after screenshots](docs/report-preview.jpg)

## How the healing actually works

Every test locator is a `SmartLocator`: a primary CSS selector plus a
descriptor of the element's stable characteristics.

```python
LOGIN_BUTTON = SmartLocator(
    name="login_button",
    primary="#login-submit-btn",   # deliberately stale - the real button has no id
    tag="button",
    attributes={"type": "submit"},
    text="Login",
)
```

`selfheal.healing_engine.find(page, LOGIN_BUTTON, reporter)`:

1. Tries `page.locator(primary)`. If it resolves, done - no healing needed.
2. On timeout: screenshots the page, then in **one** `page.evaluate()` call
   pulls back every element of the expected tag with its id/name/type/
   placeholder/role/class/text.
3. Scores each candidate against the descriptor (tag match required; id/name/
   data-testid/type match add fixed weight; text and placeholder use
   `difflib.SequenceMatcher` similarity; class lists use Jaccard overlap).
4. If the best score clears the confidence threshold (0.35), builds a fresh
   selector from that element's own attributes (`#id`, `[name=...]`,
   `tag:has-text(...)`, ...), re-locates it, highlights it, screenshots it,
   and returns a working `Locator`.
5. If nothing clears the threshold, raises `HealingFailedError` and logs an
   `unresolved` event instead of guessing.

See `selfheal/healing_engine.py` for the exact scoring weights.

## Project layout

```
selfheal/
  smart_locator.py     # SmartLocator dataclass
  similarity.py         # text_similarity() / class_overlap(), no dependencies
  healing_engine.py      # find() - the healing algorithm
  reporter.py            # collects events, writes JSON + renders the HTML report
  report_template.py     # the HTML/CSS/JS report template (data inlined, no fetch)
tests/
  conftest.py             # page/browser/reporter fixtures, pass/fail tracking
  test_login.py            # /login - stale username/password/button/flash locators
  test_dynamic_loading.py  # /dynamic_loading/1 - stale button + late-appearing element
report/                    # generated: index.html, healing-report.json, screenshots/
```

## Target site

[the-internet.herokuapp.com](https://the-internet.herokuapp.com) - a public
Selenium/Appium practice site. Every `SmartLocator.primary` in the tests is
deliberately wrong (renamed id, made-up id) to force the healing path to run
for real against the live page on every test run, not a mock.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate   # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt
playwright install chromium
```

## Running

```bash
pytest tests/ -v
```

Open `report/index.html` afterward (double-click it, or `python -m http.server`
from inside `report/` and browse to it) for the full report: summary stats,
one card per test, and every healing event with its confidence score, the
before/healed selector, the error that triggered healing, and before/after
screenshots (the healed element is outlined in red in the "after" shot).

## What's demonstrated

- **4 tests, 11 healing attempts, 10 healed, 1 correctly reported unresolved.**
- Disambiguation: the username vs. password fields, and the two `<h4>`
  elements on the dynamic-loading page, are told apart purely by attribute/
  text similarity - no ids to lean on for two of them.
- Honesty: `test_healing_reports_unresolved_when_no_real_match_exists` asks
  for a "Logout" button on a page whose only real button says "Login" - the
  engine considers it, correctly scores it too dissimilar, and reports
  `unresolved` instead of clicking the wrong thing.
