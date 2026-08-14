"""Heuristic self-healing engine.

When a SmartLocator's primary selector fails to resolve, this scans the live
page for every element of the expected tag, scores each one against the
locator's descriptor (attributes + text), and - if a candidate scores above
CONFIDENCE_THRESHOLD - heals onto it and retries. Every attempt (healed or
unresolved) is logged to the Reporter with before/after screenshots so the
final report shows exactly what broke and what fixed it.
"""
from __future__ import annotations

import time

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .similarity import class_overlap, text_similarity
from .smart_locator import SmartLocator

CONFIDENCE_THRESHOLD = 0.35

# One round-trip: scan every element of the candidate tag and pull back just
# the attributes the scorer needs, instead of querying the DOM per-candidate.
_SCAN_JS = """
(tagSelector) => Array.from(document.querySelectorAll(tagSelector)).map((el, i) => ({
    index: i,
    tag: el.tagName.toLowerCase(),
    id: el.id || null,
    name: el.getAttribute('name'),
    dataTestId: el.getAttribute('data-testid'),
    classes: el.className && typeof el.className === 'string' ? el.className.split(/\\s+/).filter(Boolean) : [],
    type: el.getAttribute('type'),
    placeholder: el.getAttribute('placeholder'),
    role: el.getAttribute('role'),
    href: el.getAttribute('href'),
    text: (el.innerText || el.textContent || '').trim().slice(0, 200),
}))
"""


class HealingFailedError(RuntimeError):
    def __init__(self, locator_name: str, best_score: float):
        super().__init__(
            f"Could not heal locator '{locator_name}': best candidate scored "
            f"{best_score:.2f}, below the {CONFIDENCE_THRESHOLD:.2f} confidence threshold"
        )
        self.locator_name = locator_name
        self.best_score = best_score


def _score(candidate: dict, loc: SmartLocator) -> float:
    if loc.tag and candidate["tag"] != loc.tag:
        return 0.0
    score = 0.10  # base credit for matching (or unconstrained) tag

    attrs = loc.attributes
    if attrs.get("id") and candidate["id"] == attrs["id"]:
        score += 0.30
    if attrs.get("data-testid") and candidate["dataTestId"] == attrs["data-testid"]:
        score += 0.30
    if attrs.get("name") and candidate["name"] == attrs["name"]:
        score += 0.25
    if attrs.get("type") and candidate["type"] == attrs["type"]:
        score += 0.15
    if attrs.get("role") and candidate["role"] == attrs["role"]:
        score += 0.10
    if attrs.get("placeholder"):
        score += 0.10 * text_similarity(candidate["placeholder"], attrs["placeholder"])
    if attrs.get("class"):
        score += 0.10 * class_overlap(candidate["classes"], attrs["class"].split())
    if loc.text:
        score += 0.30 * text_similarity(candidate["text"], loc.text)

    return min(score, 1.0)


def _build_selector(candidate: dict, tag_selector: str) -> str:
    """Turn the winning candidate's own attributes into a fresh, working selector."""
    if candidate["id"]:
        return f'#{candidate["id"]}'
    if candidate["dataTestId"]:
        return f'[data-testid="{candidate["dataTestId"]}"]'
    if candidate["name"]:
        return f'{candidate["tag"]}[name="{candidate["name"]}"]'
    if candidate["text"]:
        text = candidate["text"].replace('"', '\\"')
        return f'{candidate["tag"]}:has-text("{text}")'
    return f'{tag_selector}:nth-of-type({candidate["index"] + 1})'


def find(page: Page, loc: SmartLocator, reporter, *, timeout: int = 1500):
    """Return a working Playwright Locator for `loc`, healing it first if the
    primary selector doesn't resolve on the live page. Raises
    HealingFailedError if nothing scores above the confidence threshold.
    """
    primary_locator = page.locator(loc.primary)
    try:
        primary_locator.first.wait_for(state="attached", timeout=timeout)
        return primary_locator
    except PlaywrightTimeoutError as exc:
        error_message = str(exc).splitlines()[0]

    # --- Healing path: the primary selector is stale, find it another way ---
    stamp = f"{reporter.current_test_name}__{loc.name}__{int(time.time() * 1000)}"
    before_path = reporter.screenshots_dir / f"{stamp}__before.png"
    page.screenshot(path=str(before_path), full_page=True)

    tag_selector = loc.tag if loc.tag else "*"
    candidates = page.evaluate(_SCAN_JS, tag_selector)

    scored = sorted(
        ((_score(c, loc), c) for c in candidates),
        key=lambda pair: pair[0],
        reverse=True,
    )
    best_score, best_candidate = scored[0] if scored else (0.0, None)

    if not best_candidate or best_score < CONFIDENCE_THRESHOLD:
        reporter.log_event(
            locator_name=loc.name,
            primary_selector=loc.primary,
            error=error_message,
            outcome="unresolved",
            healed_selector=None,
            confidence=best_score,
            candidates_considered=len(candidates),
            screenshot_before=before_path,
            screenshot_after=None,
        )
        raise HealingFailedError(loc.name, best_score)

    healed_selector = _build_selector(best_candidate, tag_selector)
    healed_locator = page.locator(healed_selector).first
    healed_locator.wait_for(state="attached", timeout=timeout)
    try:
        healed_locator.evaluate(
            "el => { el.style.outline = '3px solid #e11d48'; el.style.outlineOffset = '2px'; }"
        )
    except Exception:
        pass
    after_path = reporter.screenshots_dir / f"{stamp}__after.png"
    page.screenshot(path=str(after_path), full_page=True)

    reporter.log_event(
        locator_name=loc.name,
        primary_selector=loc.primary,
        error=error_message,
        outcome="healed",
        healed_selector=healed_selector,
        confidence=best_score,
        candidates_considered=len(candidates),
        screenshot_before=before_path,
        screenshot_after=after_path,
    )
    return healed_locator
