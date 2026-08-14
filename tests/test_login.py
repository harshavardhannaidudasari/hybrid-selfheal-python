"""Login form tests against the-internet.herokuapp.com/login.

Every locator below is deliberately given a PRIMARY selector that does not
exist on the real page (simulating an id/class rename after a UI change).
The healing engine has to find each real element using only its descriptor
(tag + stable attributes/text) - proving the healing path runs for real
against the live site, not a mock.
"""
from __future__ import annotations

import pytest

from selfheal.healing_engine import HealingFailedError, find
from selfheal.smart_locator import SmartLocator

USERNAME_FIELD = SmartLocator(
    name="username_field",
    primary="#username_renamed",  # stale: real id is "username"
    tag="input",
    attributes={"name": "username", "type": "text"},
)
PASSWORD_FIELD = SmartLocator(
    name="password_field",
    primary="#password_renamed",  # stale: real id is "password"
    tag="input",
    attributes={"name": "password", "type": "password"},
)
LOGIN_BUTTON = SmartLocator(
    name="login_button",
    primary="#login-submit-btn",  # stale: the real button has no id at all
    tag="button",
    attributes={"type": "submit"},
    text="Login",
)
FLASH_SUCCESS = SmartLocator(
    name="flash_success_message",
    primary="#flash-success",  # stale: real id is "flash"
    tag="div",
    attributes={"class": "flash success"},
    text="You logged into a secure area!",
)
FLASH_ERROR = SmartLocator(
    name="flash_error_message",
    primary="#flash-error",  # stale: real id is "flash"
    tag="div",
    attributes={"class": "flash error"},
    text="Your password is invalid!",
)
NONEXISTENT_LOGOUT_BUTTON = SmartLocator(
    name="logout_button_before_login",
    primary="#logout",
    tag="button",
    text="Logout This Element Does Not Exist Anywhere On This Page",
)


def test_login_with_valid_credentials_heals_stale_locators(page, reporter):
    page.goto("https://the-internet.herokuapp.com/login")
    find(page, USERNAME_FIELD, reporter).fill("tomsmith")
    find(page, PASSWORD_FIELD, reporter).fill("SuperSecretPassword!")
    find(page, LOGIN_BUTTON, reporter).click()

    flash = find(page, FLASH_SUCCESS, reporter)
    assert "You logged into a secure area!" in flash.text_content()


def test_login_with_invalid_password_shows_healed_error_flash(page, reporter):
    page.goto("https://the-internet.herokuapp.com/login")
    find(page, USERNAME_FIELD, reporter).fill("tomsmith")
    find(page, PASSWORD_FIELD, reporter).fill("wrong-password")
    find(page, LOGIN_BUTTON, reporter).click()

    flash = find(page, FLASH_ERROR, reporter)
    assert "invalid" in flash.text_content().lower()


def test_healing_reports_unresolved_when_no_real_match_exists(page, reporter):
    """Not every broken locator can be healed. This proves the engine says so
    honestly instead of guessing: the login page's one real <button> is
    "Login", not "Logout" - close enough to be a candidate, dissimilar enough
    in text to correctly score below the confidence threshold."""
    page.goto("https://the-internet.herokuapp.com/login")
    with pytest.raises(HealingFailedError):
        find(page, NONEXISTENT_LOGOUT_BUTTON, reporter)
