"""Satellites the user wants checked automatically, and the alerts found for them.

Saved in a JSON file, so it survives restarts. Only Medium and High risk approaches
become alerts. An alert is "new" until the user marks it as seen.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

HOURS = 72
THRESHOLD_KM = 10
INTERVAL_SECONDS = 6 * 60 * 60
MAX_WATCHED = 20
# The same encounter can move a little when orbit data is updated.
SAME_EVENT_SECONDS = 600
ALERT_LEVELS = ("high", "medium")

log = logging.getLogger("uvicorn.error")


def same_event(a: dict, b: dict) -> bool:
    if a["record"]["NORAD_CAT_ID"] != b["record"]["NORAD_CAT_ID"]:
        return False
    gap = datetime.fromisoformat(a["time"]) - datetime.fromisoformat(b["time"])
    return abs(gap.total_seconds()) < SAME_EVENT_SECONDS


class Watchlist:
    def __init__(self, file: Path, screen):
        """`screen(norad_id, hours, threshold_km)` is an async close-approach search."""
        self.file = file
        self.screen = screen
        self.items: dict[int, dict] = {}
        self.lock = asyncio.Lock()
        self.checking = False
        if file.exists():
            try:
                saved = json.loads(file.read_text())
                self.items = {item["norad_id"]: item for item in saved}
            except (ValueError, KeyError, TypeError):
                log.warning("Ignoring unreadable watchlist %s", file)

    def save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.file.with_suffix(".tmp")
        temporary.write_text(json.dumps(list(self.items.values())))
        temporary.replace(self.file)

    def add(self, norad_id: int, name: str) -> None:
        if norad_id in self.items:
            return
        if len(self.items) >= MAX_WATCHED:
            raise ValueError(f"You can watch {MAX_WATCHED} satellites. Remove one first.")
        self.items[norad_id] = {
            "norad_id": norad_id, "name": name, "checked_at": None, "error": None, "alerts": [],
        }
        self.save()

    def remove(self, norad_id: int) -> None:
        if self.items.pop(norad_id, None):
            self.save()

    def mark_seen(self) -> None:
        for item in self.items.values():
            for alert in item["alerts"]:
                alert["new"] = False
        self.save()

    def snapshot(self) -> list[dict]:
        """Items with approaches that are still in the future."""
        now = datetime.now(timezone.utc)
        return [
            {**item, "alerts": [a for a in item["alerts"] if datetime.fromisoformat(a["time"]) > now]}
            for item in self.items.values()
        ]

    async def check(self, norad_id: int) -> None:
        try:
            result = await self.screen(norad_id, HOURS, THRESHOLD_KM)
        except Exception as error:  # one failed satellite must not stop the others
            log.warning("Watchlist check of %s failed: %s", norad_id, error)
            if item := self.items.get(norad_id):
                item.update(checked_at=time.time(), error="The last check failed.")
                self.save()
            return

        item = self.items.get(norad_id)
        if not item:  # removed while we were checking
            return
        previous = item["alerts"]
        alerts = []
        for event in result["events"]:
            if event["level"] not in ALERT_LEVELS:
                continue
            old = next((a for a in previous if same_event(a, event)), None)
            alerts.append({**event, "target": result["target"], "new": old["new"] if old else True})
        item.update(
            checked_at=time.time(), error=None, alerts=alerts,
            full_catalog=result.get("full_catalog", False),
        )
        self.save()

    async def check_due(self, max_age: float = INTERVAL_SECONDS) -> None:
        async with self.lock:
            self.checking = True
            try:
                done = set()
                # Loop again to pick up satellites added while checking.
                while due := [
                    number for number, item in self.items.items()
                    if number not in done
                    and (item["checked_at"] is None or time.time() - item["checked_at"] >= max_age)
                ]:
                    await self.check(due[0])
                    done.add(due[0])
            finally:
                self.checking = False
