import random
from datetime import datetime, timedelta

from app.maneuvers import detect


def history(raise_on_day=None, tilt_on_day=None, outlier_on_day=None, lower_on_day=None):
    """60 days of a decaying orbit with a little noise, two data sets per day."""
    random.seed(1)
    records = []
    for i in range(120):
        day = i / 2
        motion = 15.50 + 0.00008 * day + random.gauss(0, 0.000003)
        if raise_on_day is not None and day >= raise_on_day:
            motion -= 0.0035  # raises the orbit by about 1 km
        if lower_on_day is not None and day >= lower_on_day:
            motion += 0.0035  # and back down again
        if outlier_on_day == day:
            motion -= 0.01
        inclination = 51.63 + random.gauss(0, 0.0002)
        if tilt_on_day is not None and day >= tilt_on_day:
            inclination += 0.05
        epoch = datetime(2026, 9, 1) + timedelta(days=day)
        records.append({
            "EPOCH": epoch.strftime("%Y-%m-%dT%H:%M:%S.000000"),
            "MEAN_MOTION": motion,
            "INCLINATION": inclination,
        })
    return records


def test_quiet_orbit_has_no_events():
    assert detect(history())["events"] == []


def test_finds_a_raise_at_the_right_time_with_the_right_size():
    [found] = detect(history(raise_on_day=30))["events"]
    assert found["kind"] == "raise"
    assert found["to"].startswith("2026-10-01T00")
    assert "by 1.0" in found["title"]


def test_finds_a_tilt_change():
    assert [e["kind"] for e in detect(history(tilt_on_day=20))["events"]] == ["tilt"]


def test_ignores_a_single_bad_data_point():
    assert detect(history(outlier_on_day=25))["events"] == []


def test_one_change_across_a_data_gap_with_duplicate_rows_is_reported_once():
    records = history(raise_on_day=30)
    records = [r for r in records if not "2026-09-28" <= r["EPOCH"][:10] <= "2026-09-30"]
    records += [{**r, "EPOCH": r["EPOCH"][:-6] + "000001"} for r in records]
    [found] = detect(records)["events"]
    assert found["kind"] == "raise"
    assert found["from"] < found["to"]


def test_a_raise_undone_two_days_later_is_two_changes():
    found = detect(history(raise_on_day=30, lower_on_day=32))["events"]
    assert [e["kind"] for e in found] == ["lower", "raise"]  # newest first
