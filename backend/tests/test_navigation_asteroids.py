from datetime import datetime, timezone

from app import asteroids, navigation


def record(number, name):
    return {"NORAD_CAT_ID": number, "OBJECT_NAME": name}


def test_systems_are_built_with_what_is_known_about_each_satellite():
    active = [
        record(56759, "NVS-01 (IRNSS-1J)"),
        record(39199, "IRNSS-1A"),
        record(1, "QZS-2 (MICHIBIKI-2)"),
        record(2, "GALILEO TEST"),
        record(3, "STARLINK-1"),
    ]
    systems = navigation.build(active, {"gps": [record(9, "GPS BIII-1  (PRN 04)")]})

    assert [(r["NORAD_CAT_ID"], r["working"]) for r in systems["navic"]] == [(39199, False), (56759, True)]
    assert systems["gps"][0]["working"] is True
    # No Galileo list: fall back to names, without claiming it works.
    assert [(r["NORAD_CAT_ID"], r["working"]) for r in systems["galileo"]] == [(2, None)]
    assert len(systems["qzss"]) == 1 and systems["beidou"] == []


def test_asteroid_rows_become_distances_and_sizes():
    rows = [
        {"des": "2026 AA", "fullname": "(2026 AA)", "cd": "2026-Dec-20 06:30", "dist": "0.00257",
         "v_rel": "12.5", "h": "25.0", "diameter": None},
        {"des": "433", "fullname": "433 Eros", "cd": "2026-Dec-10 00:00", "dist": "0.05",
         "v_rel": "5", "h": "10.4", "diameter": "16.8"},
        {"des": "old", "cd": "2026-Dec-01 00:00", "dist": "0.01", "v_rel": "1", "h": "20"},
    ]
    found = asteroids.report(rows, datetime(2026, 12, 9, tzinfo=timezone.utc))

    assert [a["id"] for a in found] == ["433", "2026 AA"]  # the past one is dropped
    assert found[0]["size_min_m"] == found[0]["size_max_m"] == 16_800 and found[0]["measured"]
    near = found[1]
    assert near["name"] == "2026 AA"
    assert 0.99 < near["moon_distances"] < 1.01
    assert 25 < near["size_min_m"] < 30 and 55 < near["size_max_m"] < 62
