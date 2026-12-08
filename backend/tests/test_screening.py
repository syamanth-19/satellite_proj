from datetime import datetime, timezone

import numpy as np

from app.screening import julian, screen, to_satrec

START = datetime(2026, 12, 8, tzinfo=timezone.utc)


def record(number, name="SAT", **changes):
    return {
        "OBJECT_NAME": name,
        "OBJECT_ID": "2020-001A",
        "EPOCH": "2026-12-08T00:00:00.000000",
        "MEAN_MOTION": 15.2,
        "ECCENTRICITY": 0.001,
        "INCLINATION": 53.0,
        "RA_OF_ASC_NODE": 10.0,
        "ARG_OF_PERICENTER": 20.0,
        "MEAN_ANOMALY": 30.0,
        "EPHEMERIS_TYPE": 0,
        "CLASSIFICATION_TYPE": "U",
        "NORAD_CAT_ID": number,
        "ELEMENT_SET_NO": 999,
        "REV_AT_EPOCH": 1,
        "BSTAR": 0.0001,
        "MEAN_MOTION_DOT": 0.0,
        "MEAN_MOTION_DDOT": 0,
        **changes,
    }


def brute_force(a, b, hours, threshold):
    """Every minimum below the threshold, found by sampling every 0.05 s."""
    offsets = np.arange(0, hours * 3600, 0.05)
    jd, fr = julian(START, offsets)
    _, r1, _ = to_satrec(a).sgp4_array(jd, fr)
    _, r2, _ = to_satrec(b).sgp4_array(jd, fr)
    d = np.linalg.norm(r1 - r2, axis=1)
    i = np.nonzero((d[1:-1] < d[:-2]) & (d[1:-1] <= d[2:]) & (d[1:-1] < threshold))[0] + 1
    return offsets[i], d[i]


def test_matches_brute_force_for_crossing_orbits():
    target = record(1)
    crossing = record(2, INCLINATION=97.0)
    result = screen(target, [target, crossing], START, hours=8, threshold_km=3000)
    times, distances = brute_force(target, crossing, 8, 3000)

    found = sorted(
        ((datetime.fromisoformat(e["time"]) - START).total_seconds(), e["miss_km"])
        for e in result["events"]
    )
    assert len(times) > 0
    assert len(found) == len(times)
    for (when, miss), expected_when, expected_miss in zip(found, times, distances):
        assert abs(when - expected_when) < 1
        assert abs(miss - expected_miss) < 0.5


def test_skips_other_altitudes_and_reports_companions():
    target = record(1)
    docked = record(2, "DOCKED MODULE")
    far_above = record(3, MEAN_MOTION=2.0)
    result = screen(target, [docked, far_above], START, hours=3, threshold_km=10)

    assert result["candidates"] == 1
    assert result["companions"] == ["DOCKED MODULE"]
    assert result["events"] == []
