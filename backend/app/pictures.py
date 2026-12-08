"""Passes My field's requests on to Microsoft's Planetary Computer.

The browser then only has to reach this computer, which works even when a phone or
a browser cannot reach the picture service itself.
"""

import httpx
from fastapi import APIRouter, HTTPException, Path, Query, Response

UPSTREAM = "https://planetarycomputer.microsoft.com/api"
COLLECTION = "sentinel-2-l2a"
ITEM = r"^S2[A-Z0-9_]+$"
NUMBER = r"-?\d+\.\d+"
BOX = rf"^{NUMBER},{NUMBER},{NUMBER},{NUMBER}$"

router = APIRouter(prefix="/api/pictures")
transport: httpx.AsyncBaseTransport | None = None  # replaced in tests


async def forward(method: str, path: str, **request) -> Response:
    async with httpx.AsyncClient(timeout=40, transport=transport) as client:
        try:
            for _ in range(2):  # the free service sometimes fails once
                reply = await client.request(method, UPSTREAM + path, **request)
                if reply.status_code < 500:
                    break
        except httpx.HTTPError:
            raise HTTPException(502, "This computer could not reach the picture service. Is it online?")
    if reply.is_error:
        raise HTTPException(502, f"The picture service answered {reply.status_code}.")
    return Response(reply.content, media_type=reply.headers.get("content-type"))


@router.post("/search")
async def search(body: dict):
    return await forward("POST", "/stac/v1/search", json={**body, "collections": [COLLECTION]})


@router.post("/statistics")
async def statistics(
    body: dict,
    item: str = Query(pattern=ITEM),
    expression: str = Query(max_length=300),
):
    params = {
        "collection": COLLECTION,
        "item": item,
        "asset_as_band": "true",
        "expression": expression,
    }
    return await forward("POST", "/data/v1/item/statistics", params=params, json=body)


@router.get("/crop/{box}.png")
async def crop(box: str = Path(pattern=BOX), item: str = Query(pattern=ITEM)):
    params = {
        "collection": COLLECTION,
        "item": item,
        "assets": "visual",
        "asset_bidx": "visual|1,2,3",
        "nodata": "0",
    }
    response = await forward("GET", f"/data/v1/item/bbox/{box}.png", params=params)
    response.headers["Cache-Control"] = "public, max-age=86400"  # a past picture never changes
    return response
