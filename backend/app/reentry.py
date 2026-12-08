"""Which objects are about to fall back to Earth?

Official predictions come from Space-Track: TIP messages (re-entry within days) and the
60-day decay forecast. We do not compute our own date: that depends on solar activity
and the object's shape, which public data does not give. We only add a list of objects
whose orbit is already very low.
"""

from datetime import datetime, timedelta, timezone

from .screening import altitude_band

EARTH_RADIUS_KM = 6378.137
LOW_PERIGEE_KM = 250
MAX_LOW = 100

TIP_PATH = "/class/tip/INSERT_EPOCH/%3Enow-7/orderby/INSERT_EPOCH%20desc"
DECAY_PATH = "/class/decay/MSG_EPOCH/%3Enow-8/source/60day_msg"


def parse_time(text) -> datetime | None:
    try:
        value = datetime.fromisoformat(str(text).strip())
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def latest_by_object(rows: list[dict]) -> dict[int, dict]:
    """The newest message for each object."""
    newest: dict[int, dict] = {}
    for row in rows:
        try:
            number = int(row["NORAD_CAT_ID"])
        except (KeyError, TypeError, ValueError):
            continue
        if number not in newest or str(row.get("MSG_EPOCH")) > str(newest[number].get("MSG_EPOCH")):
            newest[number] = row
    return newest


def heights(record: dict) -> tuple[float, float]:
    low, high = altitude_band(record)
    return low - EARTH_RADIUS_KM, high - EARTH_RADIUS_KM


def entry(number: int, objects: dict, row: dict | None = None) -> dict:
    record = objects.get(number)
    item = {
        "norad_id": number,
        "name": (record or {}).get("OBJECT_NAME") or (row or {}).get("OBJECT_NAME") or f"Object {number}",
        "type": (record or {}).get("OBJECT_TYPE"),
        "record": record,
        "perigee_km": None,
        "apogee_km": None,
    }
    if record:
        item["perigee_km"], item["apogee_km"] = heights(record)
    return item


def report(objects: dict, tips: list[dict], decays: list[dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    predicted: dict[int, dict] = {}

    for source, rows in (("60-day forecast", decays), ("Tracking message (TIP)", tips)):
        # TIP messages are processed last, so they replace the coarser forecast.
        for number, row in latest_by_object(rows).items():
            when = parse_time(row.get("DECAY_EPOCH"))
            if not when or when < now - timedelta(days=1):
                continue
            try:
                window = float(row["WINDOW"])
            except (KeyError, TypeError, ValueError):
                window = None
            predicted[number] = {
                **entry(number, objects, row),
                "time": when.isoformat(),
                "window_minutes": window,
                "source": source,
            }

    low = []
    for number, record in objects.items():
        if number in predicted:
            continue
        perigee, apogee = heights(record)
        # Round orbits only: a stretched orbit with a low point can survive for years.
        if perigee < LOW_PERIGEE_KM and apogee < 2 * LOW_PERIGEE_KM:
            low.append(entry(number, objects))
    low.sort(key=lambda item: item["perigee_km"])

    return {
        "predicted": sorted(predicted.values(), key=lambda item: item["time"]),
        "low": low[:MAX_LOW],
        "low_total": len(low),
        "low_limit_km": LOW_PERIGEE_KM,
    }
