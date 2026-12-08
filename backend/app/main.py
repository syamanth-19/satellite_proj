import asyncio
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .catalog import Catalog, CatalogUnavailable, download, group_url
from .risk import ASSUMPTIONS
from .screening import screen

DATA = Path(__file__).resolve().parent.parent / "data"
# Large debris clouds from known break-ups. Not all debris in orbit.
DEBRIS_GROUPS = [
    "fengyun-1c-debris",
    "cosmos-2251-debris",
    "iridium-33-debris",
    "cosmos-1408-debris",
]
MAX_EVENTS = 100

app = FastAPI(title="Satellite Tracker API")
app.add_middleware(GZipMiddleware, minimum_size=10_000)

catalog = Catalog(DATA / "active.json")
debris = [
    Catalog(DATA / f"{group}.json", partial(download, group_url(group)))
    for group in DEBRIS_GROUPS
]
# Screening is CPU heavy, so run one at a time.
screening_lock = asyncio.Lock()


async def active_catalog() -> Catalog:
    try:
        await catalog.refresh_if_stale()
    except CatalogUnavailable:
        raise HTTPException(503, "Could not download satellite data from CelesTrak.")
    return catalog


@app.get("/api/satellites")
async def search_satellites(
    q: str = Query("", max_length=80),
    limit: int = Query(20, ge=1, le=100),
):
    await active_catalog()
    return {
        "total": len(catalog.records),
        "updated_at": catalog.updated_at,
        "results": catalog.search(q, limit),
    }


@app.get("/api/catalog")
async def full_catalog():
    await active_catalog()
    # JSONResponse skips FastAPI's per-field conversion, which is slow for this many.
    return JSONResponse({"records": catalog.records})


@app.get("/api/satellites/{norad_id}/approaches")
async def close_approaches(
    norad_id: int,
    hours: int = Query(24, ge=1, le=168),
    threshold_km: float = Query(10, gt=0, le=50),
):
    await active_catalog()
    objects = {record["NORAD_CAT_ID"]: record for record in catalog.records}
    missing_debris = False
    for group in debris:
        try:
            await group.refresh_if_stale()
        except CatalogUnavailable:
            missing_debris = True
        for record in group.records:
            objects.setdefault(record["NORAD_CAT_ID"], record)

    target = objects.get(norad_id)
    if not target:
        raise HTTPException(404, "Satellite not found.")

    start = datetime.now(timezone.utc)
    async with screening_lock:
        try:
            result = await asyncio.to_thread(
                screen, target, list(objects.values()), start, hours, threshold_km
            )
        except ValueError as error:
            raise HTTPException(422, str(error))

    return {
        **result,
        # The exact orbit data used, so a replay shows the same encounter.
        "target": target,
        "assumptions": ASSUMPTIONS,
        "level_counts": {
            level: sum(event["level"] == level for event in result["events"])
            for level in ("high", "medium", "low")
        },
        "events": result["events"][:MAX_EVENTS],
        "total_events": len(result["events"]),
        "objects": len(objects),
        "missing_debris": missing_debris,
    }
