import asyncio
from datetime import datetime, timezone

import pytest

from app.history import History, HistoryUnavailable
from app.reentry import report
from tests.test_screening import record
from tests.test_spacetrack import ROW


class Query:
    def __init__(self, rows):
        self.rows = rows
        self.calls = 0

    async def __call__(self, env_file, path):
        self.calls += 1
        return self.rows


def test_history_is_downloaded_only_once_and_extended(tmp_path):
    query = Query([ROW])
    history = History(tmp_path, tmp_path / ".env", query)
    asyncio.run(history.get(40000))
    newer = record(40000, EPOCH="2026-12-09T00:00:00.000000")
    records = asyncio.run(History(tmp_path, tmp_path / ".env", query).get(40000, newer))

    assert query.calls == 1
    assert [r["EPOCH"][:10] for r in records] == ["2026-12-08", "2026-12-09"]


def test_failed_history_is_not_retried_at_once(tmp_path):
    query = Query([])
    history = History(tmp_path, tmp_path / ".env", query)
    for _ in range(2):
        with pytest.raises(HistoryUnavailable):
            asyncio.run(history.get(1))
    assert query.calls == 1


def test_reentry_prefers_tip_and_lists_low_orbits():
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    objects = {1: record(1, "FALLING"), 2: record(2, "VERY LOW", MEAN_MOTION=16.3), 3: record(3)}
    decays = [{"NORAD_CAT_ID": "1", "DECAY_EPOCH": "2026-12-30 00:00:00", "MSG_EPOCH": "a"}]
    tips = [
        {"NORAD_CAT_ID": "1", "DECAY_EPOCH": "2026-12-11 05:00:00", "MSG_EPOCH": "b", "WINDOW": "120"},
        {"NORAD_CAT_ID": "9", "DECAY_EPOCH": "2026-12-01 00:00:00", "MSG_EPOCH": "b"},
    ]
    result = report(objects, tips, decays, now)

    [item] = result["predicted"]
    assert item["name"] == "FALLING"
    assert item["time"].startswith("2026-12-11")
    assert item["window_minutes"] == 120
    assert [x["name"] for x in result["low"]] == ["VERY LOW"]
