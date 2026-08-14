"""Dynamic loading test against the-internet.herokuapp.com/dynamic_loading/1.

Element 1 on that page is hidden (display:none) until a "Start" button is
clicked and a 5s loading spinner finishes - a classic case where a stale
locator AND a late-appearing element both need to be handled. Both smart
locators below use deliberately stale primaries.
"""
from __future__ import annotations

from selfheal.healing_engine import find
from selfheal.smart_locator import SmartLocator

START_BUTTON = SmartLocator(
    name="start_button",
    primary="#start-loading-btn",  # stale: the real button has no id
    tag="button",
    text="Start",
)
FINISH_TEXT = SmartLocator(
    name="finish_message",
    primary="#finish-heading",  # stale: the real element has no id
    tag="h4",
    text="Hello World!",
)


def test_dynamic_element_appears_after_loading(page, reporter):
    page.goto("https://the-internet.herokuapp.com/dynamic_loading/1")

    find(page, START_BUTTON, reporter).click()

    finish = find(page, FINISH_TEXT, reporter)
    finish.wait_for(state="visible", timeout=10_000)
    assert finish.text_content().strip() == "Hello World!"
