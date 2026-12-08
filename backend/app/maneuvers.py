"""Orbit change detector: when did a satellite's orbit jump?

Drag lowers an orbit smoothly. An engine firing makes a step. For every point in the
history we compare the few orbits before it with the few after it, once the smooth
local trend is removed. Using medians means one bad data point is ignored.

Limits: slow, continuous thrust (electric propulsion) has no step, and very small
firings hide in the noise of public data.
"""

import math
from datetime import datetime
from statistics import median

EARTH_MU = 398600.4418  # km^3/s^2
EARTH_RADIUS_KM = 6378.137
SIDE = 3  # points compared on each side
TREND = 10  # intervals on each side used for the smooth trend
MIN_STEP_KM = 0.2
MIN_STEP_DEG = 0.01
NOISE_FACTOR = 6
MERGE_DAYS = 2.0
DUPLICATE_DAYS = 60 / 86400


def semi_major_axis(mean_motion: float) -> float:
    n = mean_motion * 2 * math.pi / 86400
    return (EARTH_MU / n**2) ** (1 / 3)


def series(records: list[dict]) -> list[dict]:
    """One point per orbit data set, oldest first."""
    points = {}
    for record in records:
        time = datetime.fromisoformat(record["EPOCH"])
        points[time] = {
            "day": time.timestamp() / 86400,
            "time": record["EPOCH"] + "Z",
            "axis": semi_major_axis(record["MEAN_MOTION"]),
            "inclination": record["INCLINATION"],
        }
    # The history can hold the same data set twice, microseconds apart.
    unique = []
    for time in sorted(points):
        if unique and points[time]["day"] - unique[-1]["day"] < DUPLICATE_DAYS:
            unique[-1] = points[time]
        else:
            unique.append(points[time])
    return unique


def steps(points: list[dict], key: str, floor: float) -> list[tuple[int, float]]:
    """Indexes where `key` jumps, with the size of each jump."""
    count = len(points)
    rates = []
    for a, b in zip(points, points[1:]):
        days = b["day"] - a["day"]
        rates.append((b[key] - a[key]) / days if days > 0.02 else 0.0)

    jumps = {}
    for k in range(SIDE, count - SIDE + 1):
        trend = median(rates[max(k - 1 - TREND, 0) : k - 1 + TREND + 1])
        origin = points[k]["day"]
        level = lambda p: p[key] - trend * (p["day"] - origin)
        jumps[k] = median(map(level, points[k : k + SIDE])) - median(map(level, points[k - SIDE : k]))
    if not jumps:
        return []

    middle = median(jumps.values())
    noise = median(abs(value - middle) for value in jumps.values())
    limit = max(floor, NOISE_FACTOR * noise)

    # Keep the biggest jump of each cluster. Ties go to the sharpest single interval.
    sharpness = lambda k: abs(points[k][key] - points[k - 1][key])
    found = []
    candidates = [k for k, value in jumps.items() if abs(value) > limit]
    for k in sorted(candidates, key=lambda k: (-round(abs(jumps[k]), 3), -sharpness(k))):
        # Overlapping windows see the same change. So do close ones going the same way,
        # but an opposite step nearby (up, then back down) is a second change.
        if all(
            abs(k - other) > SIDE
            and (
                jumps[k] * size < 0
                or abs(points[k]["day"] - points[other]["day"]) > MERGE_DAYS
            )
            for other, size in found
        ):
            found.append((k, jumps[k]))
    return sorted(found)


def describe(points, k, kind, change):
    axis = points[k]["axis"]
    speed = math.sqrt(EARTH_MU / axis)  # km/s
    gap = points[k]["day"] - points[k - 1]["day"]
    if kind == "inclination":
        title = f"Orbit tilt changed by {change:+.3f} degrees"
        delta_v = speed * math.radians(abs(change)) * 1000
        why = "Drag and gravity do not tilt an orbit this suddenly."
    else:
        title = f"Orbit {'raised' if change > 0 else 'lowered'} by {abs(change):.2f} km"
        delta_v = speed * abs(change) / (2 * axis) * 1000
        why = (
            "Drag can only lower an orbit, so a rise means an engine fired."
            if change > 0
            else "The drop is much sharper than the usual drift of this orbit."
        )
    reasons = [why, f"Needs a speed change of roughly {delta_v:.2f} m/s."]
    if gap > 3:
        reasons.append(f"There is a {gap:.0f}-day gap in the data here, so this is less certain.")
    return {
        "from": points[k - 1]["time"],
        "to": points[k]["time"],
        "kind": "tilt" if kind == "inclination" else "raise" if change > 0 else "lower",
        "title": title,
        "reasons": reasons,
    }


def detect(records: list[dict]) -> dict:
    points = series(records)
    events = [describe(points, k, "axis", change) for k, change in steps(points, "axis", MIN_STEP_KM)]
    events += [
        describe(points, k, "inclination", change)
        for k, change in steps(points, "inclination", MIN_STEP_DEG)
    ]
    events.sort(key=lambda event: event["to"], reverse=True)
    return {
        "points": len(points),
        "days": points[-1]["day"] - points[0]["day"] if points else 0,
        "events": events,
        "series": [
            {"time": p["time"], "altitude_km": p["axis"] - EARTH_RADIUS_KM} for p in points
        ],
    }
