import asyncio
from datetime import datetime, timedelta, timezone

from app.watchlist import Watchlist


def event(number, level, hours=10):
    when = datetime.now(timezone.utc) + timedelta(hours=hours)
    return {"record": {"NORAD_CAT_ID": number}, "level": level, "time": when.isoformat()}


class Screen:
    def __init__(self):
        self.events = []
        self.calls = 0
        self.fail = False

    async def __call__(self, norad_id, hours, threshold_km):
        self.calls += 1
        if self.fail:
            raise RuntimeError("boom")
        return {"events": self.events, "target": {"NORAD_CAT_ID": norad_id}}


def test_keeps_only_risky_events_and_tracks_which_are_new(tmp_path):
    screen = Screen()
    screen.events = [event(2, "medium"), event(3, "low")]
    watched = Watchlist(tmp_path / "w.json", screen)
    watched.add(1, "SAT")
    asyncio.run(watched.check_due())

    [item] = watched.snapshot()
    assert [a["record"]["NORAD_CAT_ID"] for a in item["alerts"]] == [2]
    assert item["alerts"][0]["new"]

    watched.mark_seen()
    screen.events = [event(2, "high", hours=10.05), event(4, "high")]
    asyncio.run(watched.check_due(max_age=0))
    new = {a["record"]["NORAD_CAT_ID"]: a["new"] for a in watched.snapshot()[0]["alerts"]}
    assert new == {2: False, 4: True}


def test_survives_restart_and_does_not_recheck_too_soon(tmp_path):
    screen = Screen()
    first = Watchlist(tmp_path / "w.json", screen)
    first.add(1, "SAT")
    asyncio.run(first.check_due())
    restarted = Watchlist(tmp_path / "w.json", screen)
    asyncio.run(restarted.check_due())

    assert screen.calls == 1
    assert restarted.snapshot()[0]["name"] == "SAT"


def test_a_failed_check_is_reported_and_old_alerts_kept(tmp_path):
    screen = Screen()
    screen.events = [event(2, "high")]
    watched = Watchlist(tmp_path / "w.json", screen)
    watched.add(1, "SAT")
    asyncio.run(watched.check_due())
    screen.fail = True
    asyncio.run(watched.check_due(max_age=0))

    [item] = watched.snapshot()
    assert item["error"]
    assert len(item["alerts"]) == 1
