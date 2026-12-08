"""Asteroids passing near Earth, from NASA JPL's close approach data (free, no key)."""

import math
from datetime import datetime, timezone

import httpx

# Everything within 0.05 au (about 19 times the Moon's distance) in the next 60 days.
URL = (
    "https://ssd-api.jpl.nasa.gov/cad.api"
    "?dist-max=0.05&date-min=now&date-max=%2B60&diameter=true&fullname=true"
)
AU_KM = 149_597_870.7
MOON_KM = 384_400


async def download() -> list[dict]:
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(URL)
        response.raise_for_status()
        body = response.json()
    # JPL leaves out "data" when there is nothing to report.
    return [dict(zip(body["fields"], row)) for row in body.get("data", [])]


def size_range_m(row: dict) -> tuple[float, float] | None:
    """Measured size if there is one; otherwise estimated from how bright it is."""
    if row.get("diameter"):
        metres = float(row["diameter"]) * 1000
        return metres, metres
    if not row.get("h"):
        return None
    # A shiny rock is smaller than a dark one of the same brightness (albedo 0.25 to 0.05).
    small, big = (
        1329 / math.sqrt(albedo) * 10 ** (-float(row["h"]) / 5) * 1000 for albedo in (0.25, 0.05)
    )
    return small, big


def report(rows: list[dict], now: datetime) -> list[dict]:
    """Coming approaches, soonest first."""
    approaches = []
    for row in rows:
        time = datetime.strptime(row["cd"], "%Y-%b-%d %H:%M").replace(tzinfo=timezone.utc)
        if time < now:
            continue
        distance = float(row["dist"]) * AU_KM
        size = size_range_m(row)
        approaches.append(
            {
                "name": (row.get("fullname") or row["des"]).strip().strip("()"),
                "id": row["des"],
                "time": time.isoformat(),
                "distance_km": distance,
                "moon_distances": distance / MOON_KM,
                "speed_km_s": float(row["v_rel"]),
                "size_min_m": size and size[0],
                "size_max_m": size and size[1],
                "measured": bool(row.get("diameter")),
            }
        )
    return sorted(approaches, key=lambda a: a["time"])
