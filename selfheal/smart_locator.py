"""A SmartLocator pairs a primary selector with a descriptor of the element's
stable characteristics (tag, key attributes, visible text). When the primary
selector fails, the healing engine uses the descriptor - not the selector - to
re-find the element elsewhere in the DOM.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SmartLocator:
    name: str
    """Human-readable id used in healing logs/reports, e.g. 'username_field'."""

    primary: str
    """CSS selector tried first. In this demo it's deliberately stale for some
    locators, to prove the healing path actually runs against the real page."""

    tag: str | None = None
    """Expected tag name, e.g. 'input'. Used as a hard filter on candidates."""

    attributes: dict[str, str] = field(default_factory=dict)
    """Expected attribute values to score candidates against: id, name, type,
    placeholder, role, href, data-testid, class (space-separated tokens)."""

    text: str | None = None
    """Expected visible text, scored by similarity rather than exact match."""
