"""Close-approach screening: which objects pass near one satellite in a time window?

1. Drop objects whose altitude range never overlaps the target's.
2. Propagate the rest every STEP seconds and estimate the closest distance in each
   step, assuming straight-line relative motion.
3. Re-sample every promising moment second by second.
4. Estimate the risk of each approach (see risk.py).
"""

import math
from datetime import datetime, timedelta

import numpy as np
from sgp4 import omm
from sgp4.api import Satrec, SatrecArray, jday

from .risk import assess

STEP = 60.0
BATCH = 2000  # objects per batch, to limit memory
CHUNK = 240  # time steps per chunk
EARTH_MU = 398600.4418  # km^3/s^2
# Extra altitude margin: average orbit heights differ from the true ones.
BAND_PAD_KM = 30.0
# Straight-line motion can be off by this much within one coarse step.
COARSE_PAD_KM = 20.0
# Slower than this means docked or flying in formation, not a collision course.
COMPANION_SPEED_KM_S = 0.05


def to_satrec(record: dict) -> Satrec:
    satrec = Satrec()
    omm.initialize(satrec, record)
    return satrec


def altitude_band(record: dict) -> tuple[float, float]:
    """Lowest and highest distance from Earth's centre, in km."""
    n = record["MEAN_MOTION"] * 2 * math.pi / 86400
    a = (EARTH_MU / n**2) ** (1 / 3)
    e = record["ECCENTRICITY"]
    return a * (1 - e), a * (1 + e)


def closest_on_line(dr, dv, half_window):
    """Smallest distance within +/- half_window seconds, and when it happens."""
    speed_sq = np.einsum("...i,...i->...", dv, dv)
    t = -np.einsum("...i,...i->...", dr, dv) / np.maximum(speed_sq, 1e-12)
    t = np.clip(t, -half_window, half_window)
    distance = np.linalg.norm(dr + dv * t[..., None], axis=-1)
    return distance, t


def julian(start: datetime, offsets: np.ndarray):
    jd, fraction = jday(
        start.year, start.month, start.day,
        start.hour, start.minute, start.second + start.microsecond / 1e6,
    )
    return np.full(len(offsets), jd), fraction + offsets / 86400


def refine(target: Satrec, other: Satrec, start: datetime, centre: float, end: float):
    """Sample every second around `centre`. Returns (seconds, miss km, speed km/s)."""
    offsets = np.arange(max(centre - STEP, 0.0), min(centre + STEP, end) + 0.5, 1.0)
    jd, fr = julian(start, offsets)
    _, r1, v1 = target.sgp4_array(jd, fr)
    _, r2, v2 = other.sgp4_array(jd, fr)
    distance, t = closest_on_line(r2 - r1, v2 - v1, 0.5)
    i = int(np.nanargmin(distance))
    return offsets[i] + t[i], float(distance[i]), float(np.linalg.norm(v2[i] - v1[i]))


def risk_at(target: dict, other: dict, start: datetime, when: float) -> dict:
    jd, fr = julian(start, np.array([when]))
    states, ages = [], []
    for record in (target, other):
        satrec = to_satrec(record)
        _, r, v = satrec.sgp4_array(jd, fr)
        states += [r[0], v[0]]
        ages.append(abs((jd[0] - satrec.jdsatepoch) + (fr[0] - satrec.jdsatepochF)))
    return assess(target, other, *states, ages)


def screen(target: dict, others: list[dict], start: datetime, hours: float, threshold_km: float):
    low, high = altitude_band(target)
    margin = threshold_km + BAND_PAD_KM
    candidates = []
    for record in others:
        if record["NORAD_CAT_ID"] == target["NORAD_CAT_ID"]:
            continue
        other_low, other_high = altitude_band(record)
        if other_low <= high + margin and other_high >= low - margin:
            candidates.append(record)

    end = hours * 3600
    steps = int(end // STEP) + 1
    # One extra sample on each side, to detect minima at chunk edges.
    offsets = np.arange(-1, steps + 1) * STEP
    jd, fr = julian(start, offsets)
    target_sat = to_satrec(target)
    errors, target_r, target_v = target_sat.sgp4_array(jd, fr)
    if errors.any():
        raise ValueError("The orbit of this satellite cannot be computed for this period.")

    events = []
    companions = {}
    for first in range(0, len(candidates), BATCH):
        batch = candidates[first : first + BATCH]
        satrecs = [to_satrec(record) for record in batch]
        array = SatrecArray(satrecs)
        for lo in range(1, steps + 1, CHUNK):
            hi = min(lo + CHUNK, steps + 1)
            window = slice(lo - 1, hi + 1)
            error, r, v = array.sgp4(jd[window], fr[window])
            distance, _ = closest_on_line(r - target_r[window], v - target_v[window], STEP / 2)
            distance[(error != 0) | np.isnan(distance)] = np.inf
            if lo == 1:
                distance[:, 0] = np.inf
            if hi == steps + 1:
                distance[:, -1] = np.inf

            middle = distance[:, 1:-1]
            minima = (
                (middle < threshold_km + COARSE_PAD_KM)
                & (middle <= distance[:, :-2])
                & (middle < distance[:, 2:])
            )
            for row, column in zip(*np.nonzero(minima)):
                record = batch[row]
                number = record["NORAD_CAT_ID"]
                centre = float(offsets[lo + column])
                when, miss, speed = refine(target_sat, satrecs[row], start, centre, end)
                if miss > threshold_km:
                    continue
                if speed < COMPANION_SPEED_KM_S:
                    companions[number] = record["OBJECT_NAME"]
                    continue
                events.append((number, when, miss, speed, record))

    # Neighbouring coarse steps can find the same approach twice.
    events.sort(key=lambda event: event[:2])
    unique = []
    for event in events:
        if unique and unique[-1][0] == event[0] and event[1] - unique[-1][1] < STEP:
            continue
        unique.append(event)

    results = [
        {
            "time": (start + timedelta(seconds=float(when))).isoformat(),
            "miss_km": miss,
            "speed_km_s": speed,
            "record": record,
            **risk_at(target, record, start, when),
        }
        for _, when, miss, speed, record in unique
    ]
    # Most risky first.
    results.sort(key=lambda event: (-event["probability"], event["miss_km"]))
    return {
        "candidates": len(candidates),
        "companions": sorted(companions.values()),
        "events": results,
    }
