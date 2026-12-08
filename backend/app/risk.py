"""Estimated collision probability for one close approach, with reasons in plain words.

Public orbit data does not say how accurate it is, so the position errors and object
sizes below are ASSUMPTIONS. The method is the usual two-dimensional one: look at the
encounter along the direction of relative motion, spread each position error as a bell
curve, and add up the chance that the two centres are closer than their combined size.
"""

import numpy as np

# NASA CARA: above 1e-4 calls for action, above 1e-7 for attention.
HIGH = 1e-4
MEDIUM = 1e-7

# Assumed position error (one standard deviation, km): value at epoch + growth per day.
ERROR_ALTITUDE = (0.3, 0.1)  # up/down
ERROR_ALONG = (1.0, 1.0)  # ahead/behind, which drifts fastest
ERROR_SIDE = (0.3, 0.1)  # left/right

ASSUMPTIONS = [
    "Position error up/down and left/right: 0.3 km, plus 0.1 km for each day of data age.",
    "Position error ahead/behind: 1 km, plus 1 km for each day of data age.",
    "Size (radius): ISS 55 m, Tiangong 25 m, Starlink 8 m, rocket bodies 5 m, debris 0.5 m, "
    "anything else 3 m.",
    "High: above 1 in 10,000. Medium: above 1 in 10 million. Low: anything smaller.",
]


def radius_km(record: dict) -> float:
    name = record["OBJECT_NAME"]
    if is_debris(record):
        return 0.0005
    if is_rocket_body(record):
        return 0.005
    if name.startswith("ISS ("):
        return 0.055
    if name.startswith("CSS ("):
        return 0.025
    if name.startswith("STARLINK"):
        return 0.008
    return 0.003


def is_debris(record: dict) -> bool:
    return record.get("OBJECT_TYPE") == "DEBRIS" or record["OBJECT_NAME"].endswith(" DEB")


def is_rocket_body(record: dict) -> bool:
    return record.get("OBJECT_TYPE") == "ROCKET BODY" or record["OBJECT_NAME"].endswith("R/B")


def covariance(r, v, age_days: float):
    """Assumed position uncertainty of one object, in the same frame as r and v."""
    up = r / np.linalg.norm(r)
    side = np.cross(r, v)
    side /= np.linalg.norm(side)
    along = np.cross(side, up)
    axes = np.column_stack([up, along, side])
    sigma = [base + growth * age_days for base, growth in (ERROR_ALTITUDE, ERROR_ALONG, ERROR_SIDE)]
    return axes @ np.diag(np.square(sigma)) @ axes.T


def probability(miss_km: float, cov2, radius: float, scale=1.0):
    """Chance that two centres are within `radius`, in the 2D encounter plane.

    The first axis of `cov2` points along the miss. `scale` (number or array)
    multiplies every position error.
    """
    # Midpoint grid over the disc of the combined size.
    rings, spokes = 40, 36
    rho = (np.arange(rings) + 0.5) * radius / rings
    theta = (np.arange(spokes) + 0.5) * 2 * np.pi / spokes
    x = np.outer(rho, np.cos(theta)) - miss_km
    y = np.outer(rho, np.sin(theta))
    area = np.outer(rho, np.ones(spokes)) * (radius / rings) * (2 * np.pi / spokes)

    inverse = np.linalg.inv(cov2)
    distance_sq = inverse[0, 0] * x * x + 2 * inverse[0, 1] * x * y + inverse[1, 1] * y * y
    scale_sq = np.square(np.atleast_1d(scale))[:, None, None]
    density = np.exp(-0.5 * distance_sq / scale_sq) / (
        2 * np.pi * np.sqrt(np.linalg.det(cov2)) * scale_sq
    )
    result = np.minimum((density * area).sum(axis=(1, 2)), 1.0)
    return result if np.ndim(scale) else float(result[0])


def level_of(pc: float) -> str:
    if pc >= HIGH:
        return "high"
    return "medium" if pc >= MEDIUM else "low"


def one_in(pc: float) -> str:
    if pc < 1e-12:
        return "less than 1 in a trillion"
    return f"about 1 in {float(f'{1 / pc:.2g}'):,.0f}"


def assess(target: dict, other: dict, r1, v1, r2, v2, ages) -> dict:
    """`r`, `v`: positions (km) and velocities (km/s) at closest approach.
    `ages`: days between each object's orbit data and the closest approach."""
    relative = r2 - r1
    velocity = v2 - v1
    speed = np.linalg.norm(velocity)
    direction = velocity / speed

    miss_vector = relative - (relative @ direction) * direction
    miss = np.linalg.norm(miss_vector)
    if miss > 1e-9:
        first = miss_vector / miss
    else:
        first = np.cross(direction, r1)
        first /= np.linalg.norm(first)
    plane = np.vstack([first, np.cross(direction, first)])
    cov2 = plane @ (covariance(r1, v1, ages[0]) + covariance(r2, v2, ages[1])) @ plane.T

    radius = radius_km(target) + radius_km(other)
    pc = probability(miss, cov2, radius)
    # The highest value any amount of position error could give for this geometry.
    worst = max(pc, float(probability(miss, cov2, radius, np.logspace(-2, 1, 120)).max()))
    level = level_of(pc)

    error = float(np.sqrt(cov2[0, 0]))
    ratio = miss / error
    band = {
        "high": "above 1 in 10,000",
        "medium": "between 1 in 10 million and 1 in 10,000",
        "low": "below 1 in 10 million",
    }[level]
    reasons = [f"Chance of collision is {one_in(pc)}, which is {band}."]
    if ratio < 1:
        reasons.append(
            f"The {miss:.2f} km gap is smaller than the likely position error "
            f"({error:.1f} km), so a hit cannot be ruled out from this data."
        )
    else:
        reasons.append(
            f"The {miss:.2f} km gap is {ratio:.1f} times the likely position error ({error:.1f} km)."
        )
    reasons.append(f"Combined size of the two objects is about {radius * 1000:.0f} m.")
    oldest = max(ages)
    reasons.append(
        f"Orbit data will be up to {oldest:.1f} days old at that moment"
        + (", so the positions are quite uncertain." if oldest > 2 else ".")
    )
    if worst > 10 * pc:
        reasons.append(
            f"With different position errors the chance could be as high as {one_in(worst)}."
        )
    reasons.append(f"They close at {speed:.1f} km/s" + (
        ", fast enough to destroy both if they hit." if speed > 1 else ", which is slow for orbit."
    ))
    if is_debris(other):
        reasons.append("The other object is debris, so it cannot steer out of the way.")
    elif is_rocket_body(other):
        reasons.append("The other object is a spent rocket body, so it cannot steer out of the way.")

    return {"level": level, "probability": pc, "worst_probability": worst, "reasons": reasons}
