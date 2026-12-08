import asyncio

import httpx
import pytest

from app.catalog import Catalog, CatalogUnavailable

RECORDS = [
    {"OBJECT_NAME": "ISS (ZARYA)", "NORAD_CAT_ID": 25544},
    {"OBJECT_NAME": "SWISSCUBE", "NORAD_CAT_ID": 35932},
    {"OBJECT_NAME": "ISS (NAUKA)", "NORAD_CAT_ID": 49044},
]


class FakeSource:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail

    async def __call__(self):
        self.calls += 1
        if self.fail:
            raise httpx.ConnectError("offline")
        return RECORDS


def names(results):
    return [r["OBJECT_NAME"] for r in results]


def test_search_ranks_prefix_matches_first(tmp_path):
    catalog = Catalog(tmp_path / "c.json", FakeSource())
    asyncio.run(catalog.refresh_if_stale())

    assert names(catalog.search("iss")) == ["ISS (ZARYA)", "ISS (NAUKA)", "SWISSCUBE"]
    assert names(catalog.search("25544")) == ["ISS (ZARYA)"]
    assert catalog.search("   ") == []


def test_downloads_once_and_reuses_disk_cache(tmp_path):
    source = FakeSource()
    first = Catalog(tmp_path / "c.json", source)
    asyncio.run(first.refresh_if_stale())
    asyncio.run(first.refresh_if_stale())
    restarted = Catalog(tmp_path / "c.json", source)
    asyncio.run(restarted.refresh_if_stale())

    assert source.calls == 1
    assert len(restarted.records) == 3


def test_failure_without_cache_does_not_hammer_the_source(tmp_path):
    source = FakeSource(fail=True)
    catalog = Catalog(tmp_path / "c.json", source)
    for _ in range(2):
        with pytest.raises(CatalogUnavailable):
            asyncio.run(catalog.refresh_if_stale())

    assert source.calls == 1
