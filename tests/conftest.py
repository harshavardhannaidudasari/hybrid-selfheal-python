from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from selfheal.reporter import Reporter

BASE_URL = "https://the-internet.herokuapp.com"
REPORT_DIR = Path(__file__).resolve().parent.parent / "report"


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


@pytest.fixture(scope="session")
def reporter():
    r = Reporter(project_name="hybrid-selfheal-python", base_url=BASE_URL, report_dir=REPORT_DIR)
    yield r
    r.finalize()
    print(f"\nSelf-healing report: {(REPORT_DIR / 'index.html').as_uri()}")


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = context.new_page()
    pg.goto(BASE_URL)
    yield pg
    context.close()


@pytest.fixture(autouse=True)
def _track_test(request, reporter):
    reporter.start_test(request.node.name)
    yield
    rep = getattr(request.node, "rep_call", None)
    status = "passed" if rep is not None and rep.passed else "failed"
    reporter.end_test(status)
