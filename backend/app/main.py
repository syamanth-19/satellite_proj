import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from . import asteroids, maneuvers, navigation, pictures, reentry, spacetrack, watchlist
from .catalog import Catalog, CatalogUnavailable, download, group_url, search
from .history import History, HistoryUnavailable
from .risk import ASSUMPTIONS
from .screening import screen

BACKEND = Path(__file__).resolve().parent.parent
DATA = BACKEND / "data"
# Used when Space-Track is not available: large debris clouds from known break-ups.
DEBRIS_GROUPS = [
    "fengyun-1c-debris",
    "cosmos-2251-debris",
    "iridium-33-debris",
    "cosmos-1408-debris",
]
MAX_EVENTS = 100

catalog = Catalog(DATA / "active.json")
debris = [
    Catalog(DATA / f"{group}.json", partial(download, group_url(group)))
    for group in DEBRIS_GROUPS
]
ENV_FILE = BACKEND / ".env"
spacetrack_catalog = Catalog(
    DATA / "spacetrack.json",
    partial(spacetrack.download, ENV_FILE),
    max_age=6 * 60 * 60,
    retry=60 * 60,
)
# Re-entry messages. Space-Track allows TIP hourly and the 60-day forecast weekly.
tip_messages = Catalog(
    DATA / "tip.json", partial(spacetrack.query, ENV_FILE, reentry.TIP_PATH),
    max_age=6 * 60 * 60, retry=60 * 60,
)
decay_forecast = Catalog(
    DATA / "decay.json", partial(spacetrack.query, ENV_FILE, reentry.DECAY_PATH),
    max_age=7 * 24 * 60 * 60, retry=24 * 60 * 60,
)
history = History(DATA / "history", ENV_FILE)
navigation_groups = {
    key: Catalog(
        DATA / f"{group}.json", partial(download, group_url(group)),
        max_age=6 * 60 * 60, retry=60 * 60,
    )
    for key, group in navigation.GROUPS.items()
}
asteroid_approaches = Catalog(
    DATA / "asteroids.json", asteroids.download, max_age=6 * 60 * 60, retry=30 * 60,
)
# Screening is CPU heavy, so run one at a time.
screening_lock = asyncio.Lock()
background: set[asyncio.Task] = set()
log = logging.getLogger("uvicorn.error")


async def active_catalog() -> Catalog:
    try:
        await catalog.refresh_if_stale()
    except CatalogUnavailable:
        raise HTTPException(503, "Could not download satellite data from CelesTrak.")
    return catalog


async def screening_objects() -> tuple[dict[int, dict], bool, bool]:
    """Everything to screen against, whether it is the full catalog, and if parts are missing."""
    objects = {record["NORAD_CAT_ID"]: record for record in catalog.records}
    try:
        await spacetrack_catalog.refresh_if_stale()
        extra, full, missing = [spacetrack_catalog], True, False
    except CatalogUnavailable:
        extra, full, missing = debris, False, False
        for group in debris:
            try:
                await group.refresh_if_stale()
            except CatalogUnavailable:
                missing = True
    for source in extra:
        for record in source.records:
            number = record["NORAD_CAT_ID"]
            if number not in objects:
                objects[number] = record
            elif "OBJECT_TYPE" in record:
                objects[number] = {**objects[number], "OBJECT_TYPE": record["OBJECT_TYPE"]}
    return objects, full, missing


async def debris_records() -> tuple[list[dict], bool]:
    """Everything that is not an active satellite: debris, rocket bodies, dead satellites."""
    objects, full, _ = await screening_objects()
    active = {record["NORAD_CAT_ID"] for record in catalog.records}
    return [record for number, record in objects.items() if number not in active], full


async def run_screening(norad_id: int, hours: int, threshold_km: float) -> dict:
    await active_catalog()
    objects, full, missing_debris = await screening_objects()
    target = objects.get(norad_id)
    if not target:
        raise LookupError("Satellite not found.")

    start = datetime.now(timezone.utc)
    async with screening_lock:
        result = await asyncio.to_thread(
            screen, target, list(objects.values()), start, hours, threshold_km
        )
    return {
        **result,
        # The exact orbit data used, so a replay shows the same encounter.
        "target": target,
        "objects": len(objects),
        "full_catalog": full,
        "missing_debris": missing_debris,
    }


watched = watchlist.Watchlist(DATA / "watchlist.json", run_screening)


def in_background(job) -> None:
    task = asyncio.create_task(job)
    background.add(task)
    task.add_done_callback(background.discard)


async def watch_forever() -> None:
    """While the server runs: check watched satellites and extend stored histories."""
    while True:
        try:
            await watched.check_due()
            if numbers := history.stored():
                await active_catalog()
                objects, _, _ = await screening_objects()
                for number in numbers:
                    history.append(number, objects.get(number))
        except Exception as error:
            log.warning("Background check failed: %s", error)
        await asyncio.sleep(5 * 60)


@asynccontextmanager
async def lifespan(_app):
    in_background(watch_forever())
    yield
    for task in list(background):
        task.cancel()


app = FastAPI(title="Satellite Tracker API", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=10_000)
app.include_router(pictures.router)


Kind = Literal["active", "debris", "all"]


@app.get("/api/satellites")
async def search_satellites(
    q: str = Query("", max_length=80),
    limit: int = Query(20, ge=1, le=100),
    kind: Kind = "active",
):
    await active_catalog()
    records = catalog.records
    if kind != "active":
        others, _ = await debris_records()
        records = others if kind == "debris" else records + others
    return {
        "total": len(records),
        "updated_at": catalog.updated_at,
        "results": search(records, q, limit),
    }


@app.get("/api/catalog")
async def whole_catalog(kind: Literal["active", "debris"] = "active"):
    await active_catalog()
    if kind == "active":
        records, full = catalog.records, True
    else:
        records, full = await debris_records()
    # JSONResponse skips FastAPI's per-field conversion, which is slow for this many.
    return JSONResponse({"records": records, "full_catalog": full})


@app.get("/api/satellites/{norad_id}")
async def one_satellite(norad_id: int):
    await active_catalog()
    record = next((r for r in catalog.records if r["NORAD_CAT_ID"] == norad_id), None)
    if not record:
        objects, _, _ = await screening_objects()
        record = objects.get(norad_id)
    if not record:
        raise HTTPException(404, "Satellite not found.")
    return record


@app.get("/api/satellites/{norad_id}/approaches")
async def close_approaches(
    norad_id: int,
    hours: int = Query(24, ge=1, le=168),
    threshold_km: float = Query(10, gt=0, le=50),
):
    try:
        result = await run_screening(norad_id, hours, threshold_km)
    except LookupError as error:
        raise HTTPException(404, str(error))
    except ValueError as error:
        raise HTTPException(422, str(error))

    return {
        **result,
        "assumptions": ASSUMPTIONS,
        "level_counts": {
            level: sum(event["level"] == level for event in result["events"])
            for level in ("high", "medium", "low")
        },
        "events": result["events"][:MAX_EVENTS],
        "total_events": len(result["events"]),
    }


@app.get("/api/satellites/{norad_id}/changes")
async def orbit_changes(norad_id: int):
    await active_catalog()
    objects, _, _ = await screening_objects()
    try:
        records = await history.get(norad_id, objects.get(norad_id))
    except HistoryUnavailable as error:
        raise HTTPException(503, f"Past orbit data is not available. {error}")
    return maneuvers.detect(records)


@app.get("/api/navigation")
async def navigation_systems():
    await active_catalog()
    groups = {}
    for key, source in navigation_groups.items():
        try:
            await source.refresh_if_stale()
            groups[key] = source.records
        except CatalogUnavailable:
            pass
    return {
        "systems": navigation.build(catalog.records, groups),
        "navic_checked": navigation.NAVIC_CHECKED,
    }


@app.get("/api/asteroids")
async def near_asteroids():
    try:
        await asteroid_approaches.refresh_if_stale()
    except CatalogUnavailable:
        raise HTTPException(503, "Could not get asteroid data from NASA JPL.")
    return {
        "approaches": asteroids.report(asteroid_approaches.records, datetime.now(timezone.utc)),
        "updated_at": asteroid_approaches.updated_at,
    }


@app.get("/api/reentry")
async def reentry_watch():
    await active_catalog()
    objects, full, _ = await screening_objects()
    rows, missing = {}, []
    for label, source in (("tracking messages", tip_messages), ("60-day forecast", decay_forecast)):
        try:
            await source.refresh_if_stale()
        except CatalogUnavailable:
            missing.append(label)
        rows[label] = source.records
    return {
        **reentry.report(objects, rows["tracking messages"], rows["60-day forecast"]),
        "missing": missing,
        "full_catalog": full,
    }


def watchlist_state() -> dict:
    return {
        "items": watched.snapshot(),
        "checking": watched.checking,
        "interval_hours": watchlist.INTERVAL_SECONDS // 3600,
        "days": watchlist.HOURS // 24,
        "threshold_km": watchlist.THRESHOLD_KM,
    }


@app.get("/api/watchlist")
async def get_watchlist():
    return watchlist_state()


@app.put("/api/watchlist/{norad_id}")
async def watch(norad_id: int):
    record = await one_satellite(norad_id)
    try:
        watched.add(norad_id, record["OBJECT_NAME"])
    except ValueError as error:
        raise HTTPException(409, str(error))
    in_background(watched.check_due())
    return watchlist_state()


@app.delete("/api/watchlist/{norad_id}")
async def unwatch(norad_id: int):
    watched.remove(norad_id)
    return watchlist_state()


@app.post("/api/watchlist/seen")
async def mark_seen():
    watched.mark_seen()
    return watchlist_state()


@app.post("/api/watchlist/check")
async def check_now():
    if not watched.checking:
        # Anything checked more than a minute ago is checked again.
        in_background(watched.check_due(max_age=60))
    return {**watchlist_state(), "checking": True}
