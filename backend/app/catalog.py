"""Satellite catalog: downloaded from CelesTrak, cached on disk, searched in memory."""

import asyncio
import json
import logging
import time
from pathlib import Path

import httpx


def group_url(group: str) -> str:
    return f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=json"


# CelesTrak updates every 2 hours and blocks clients that download more often.
MAX_AGE_SECONDS = 2 * 60 * 60
# Wait before trying again when a download failed and there is no cache at all.
RETRY_SECONDS = 10 * 60

log = logging.getLogger("uvicorn.error")


async def download(url: str = group_url("active")) -> list[dict]:
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


class CatalogUnavailable(Exception):
    pass


class Catalog:
    def __init__(
        self, cache_file: Path, fetch=download,
        max_age=MAX_AGE_SECONDS, retry=RETRY_SECONDS,
    ):
        self.cache_file = cache_file
        # Remembers a failed download, so restarting the server does not retry at once.
        self.failed_file = cache_file.with_suffix(".failed")
        self.fetch = fetch
        self.max_age = max_age
        self.retry = retry
        self.records: list[dict] = []
        self.updated_at = 0.0
        self.next_attempt = 0.0
        self.lock = asyncio.Lock()

    def _load_cache(self) -> None:
        if self.failed_file.exists():
            self.next_attempt = max(self.next_attempt, self.failed_file.stat().st_mtime + self.retry)
        if self.records or not self.cache_file.exists():
            return
        try:
            self.records = json.loads(self.cache_file.read_text())
        except ValueError:
            log.warning("Ignoring unreadable cache %s", self.cache_file)
            return
        self.updated_at = self.cache_file.stat().st_mtime
        self.next_attempt = max(self.next_attempt, self.updated_at + self.max_age)

    async def refresh_if_stale(self) -> None:
        async with self.lock:
            self._load_cache()
            now = time.time()
            if now >= self.next_attempt:
                try:
                    records = await self.fetch()
                except (httpx.HTTPError, ValueError) as error:
                    log.warning("Catalog download failed: %s", error)
                    wait = max(self.max_age, self.retry) if self.updated_at else self.retry
                    self.next_attempt = now + wait
                    self.failed_file.parent.mkdir(parents=True, exist_ok=True)
                    self.failed_file.touch()
                else:
                    self.records = records
                    self.updated_at = now
                    self.next_attempt = now + self.max_age
                    self.failed_file.unlink(missing_ok=True)
                    self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                    self.cache_file.write_text(json.dumps(records))
            # An empty download is a valid answer; only "never downloaded" is an error.
            if not self.updated_at:
                raise CatalogUnavailable

    def search(self, query: str, limit: int = 20) -> list[dict]:
        return search(self.records, query, limit)


def search(records, query: str, limit: int = 20) -> list[dict]:
    """Match by name or NORAD number. Exact matches first, then prefixes."""
    text = query.strip().upper()
    if not text:
        return []

    ranked = []
    for record in records:
        name = record["OBJECT_NAME"].upper()
        number = str(record["NORAD_CAT_ID"])
        if text in (name, number):
            rank = 0
        elif name.startswith(text):
            rank = 1
        elif text in name or number.startswith(text):
            rank = 2
        else:
            continue
        ranked.append((rank, record["NORAD_CAT_ID"], record))

    ranked.sort(key=lambda item: item[:2])
    return [record for _, _, record in ranked[:limit]]
