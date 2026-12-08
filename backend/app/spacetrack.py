"""The fuller public catalog from Space-Track.org: dead satellites, rocket bodies, debris.

Needs a free account. Put SPACETRACK_USER and SPACETRACK_PASSWORD in backend/.env
(never commit that file). Space-Track allows at most one catalog download per hour and
restricts sharing its data, so read its user agreement before putting this online.
"""

import os
from pathlib import Path

import httpx
from dotenv import dotenv_values

from .screening import to_satrec

BASE = "https://www.space-track.org"
# Everything still in orbit with orbit data from the last 30 days.
QUERY = "/class/gp/decay_date/null-val/epoch/%3Enow-30/orderby/norad_cat_id"

NUMBERS = [
    "MEAN_MOTION", "ECCENTRICITY", "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER",
    "MEAN_ANOMALY", "BSTAR", "MEAN_MOTION_DOT", "MEAN_MOTION_DDOT",
]
INTEGERS = ["NORAD_CAT_ID", "EPHEMERIS_TYPE", "ELEMENT_SET_NO", "REV_AT_EPOCH"]


def credentials(env_file: Path) -> tuple[str, str] | None:
    values = {**dotenv_values(env_file), **os.environ}
    user = values.get("SPACETRACK_USER")
    password = values.get("SPACETRACK_PASSWORD")
    return (user, password) if user and password else None


def normalise(row: dict) -> dict | None:
    """Space-Track sends numbers as text. Returns the same shape as CelesTrak, or None."""
    try:
        record = {
            "OBJECT_NAME": row["OBJECT_NAME"] or "UNKNOWN",
            "OBJECT_ID": row["OBJECT_ID"] or "",
            "OBJECT_TYPE": row["OBJECT_TYPE"] or "UNKNOWN",
            "EPOCH": row["EPOCH"],
            "CLASSIFICATION_TYPE": row["CLASSIFICATION_TYPE"] or "U",
            **{key: float(row[key]) for key in NUMBERS},
            **{key: int(row[key]) for key in INTEGERS},
        }
        to_satrec(record)  # drop anything the orbit model cannot read
    except (KeyError, TypeError, ValueError):
        return None
    return record


async def query(env_file: Path, path: str, transport=None) -> list[dict]:
    """Logs in, runs one query such as "/class/tip/...", logs out."""
    login = credentials(env_file)
    if not login:
        raise ValueError("No Space-Track login in backend/.env")

    async with httpx.AsyncClient(base_url=BASE, timeout=180, transport=transport) as client:
        response = await client.post(
            "/ajaxauth/login", data={"identity": login[0], "password": login[1]}
        )
        response.raise_for_status()
        if "Failed" in response.text:
            raise ValueError("Space-Track refused the login. Check backend/.env")
        try:
            response = await client.get(f"/basicspacedata/query{path}/format/json")
            response.raise_for_status()
            rows = response.json()
        finally:
            await client.get("/ajaxauth/logout")

    if not isinstance(rows, list):
        raise ValueError("Space-Track did not return the expected data")
    return rows


async def download(env_file: Path, transport=None) -> list[dict]:
    rows = await query(env_file, QUERY, transport)
    records = [record for row in rows if (record := normalise(row))]
    if not records:
        raise ValueError("Space-Track returned no usable objects")
    return records
