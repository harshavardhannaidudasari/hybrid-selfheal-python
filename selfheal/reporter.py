"""Collects healing events + test outcomes during a run and renders both a
machine-readable JSON log and a self-contained HTML report (data inlined, so
it works opened straight from disk).
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .report_template import HTML_TEMPLATE


class Reporter:
    def __init__(self, project_name: str, base_url: str, report_dir: Path):
        self.project_name = project_name
        self.base_url = base_url
        self.report_dir = report_dir
        self.screenshots_dir = report_dir / "screenshots"
        shutil.rmtree(self.screenshots_dir, ignore_errors=True)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)

        self.started_at = datetime.now(timezone.utc)
        self.tests: list[dict] = []
        self.current_test_name: str | None = None
        self._current_events: list[dict] = []

    def start_test(self, name: str) -> None:
        self.current_test_name = name
        self._current_events = []

    def end_test(self, status: str) -> None:
        self.tests.append(
            {
                "name": self.current_test_name,
                "status": status,
                "healingEvents": self._current_events,
            }
        )
        self.current_test_name = None
        self._current_events = []

    def log_event(
        self,
        *,
        locator_name: str,
        primary_selector: str,
        error: str,
        outcome: str,
        healed_selector: str | None,
        confidence: float,
        candidates_considered: int,
        screenshot_before: Path | None,
        screenshot_after: Path | None,
    ) -> None:
        self._current_events.append(
            {
                "locatorName": locator_name,
                "primarySelector": primary_selector,
                "error": error,
                "outcome": outcome,
                "healedSelector": healed_selector,
                "confidence": round(confidence, 4),
                "candidatesConsidered": candidates_considered,
                "screenshotBefore": self._rel(screenshot_before),
                "screenshotAfter": self._rel(screenshot_after),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    def _rel(self, path: Path | None) -> str | None:
        if path is None:
            return None
        return f"screenshots/{path.name}"

    def finalize(self) -> None:
        finished_at = datetime.now(timezone.utc)
        duration = finished_at - self.started_at
        data = {
            "run": {
                "project": self.project_name,
                "baseUrl": self.base_url,
                "startedAt": self.started_at.isoformat(),
                "finishedAt": finished_at.isoformat(),
                "durationSeconds": round(duration.total_seconds(), 2),
            },
            "tests": self.tests,
        }

        (self.report_dir / "healing-report.json").write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

        html = (
            HTML_TEMPLATE.replace("__PROJECT_NAME__", self.project_name)
            .replace("__BASE_URL__", self.base_url)
            .replace("__STARTED_AT__", self.started_at.strftime("%Y-%m-%d %H:%M:%S UTC"))
            .replace("__DURATION__", f"{duration.total_seconds():.1f}s")
            .replace("__REPORT_DATA_JSON__", json.dumps(data))
        )
        (self.report_dir / "index.html").write_text(html, encoding="utf-8")
