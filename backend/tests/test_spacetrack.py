import asyncio

import httpx
import pytest

from app import spacetrack

ROW = {
    "OBJECT_NAME": "CZ-4C R/B", "OBJECT_ID": "2015-001B", "OBJECT_TYPE": "ROCKET BODY",
    "EPOCH": "2026-12-08T00:00:00.000000", "CLASSIFICATION_TYPE": "U",
    "MEAN_MOTION": "14.2", "ECCENTRICITY": "0.002", "INCLINATION": "98.1",
    "RA_OF_ASC_NODE": "10.0", "ARG_OF_PERICENTER": "20.0", "MEAN_ANOMALY": "30.0",
    "BSTAR": "0.0001", "MEAN_MOTION_DOT": "0.00000100", "MEAN_MOTION_DDOT": "0",
    "NORAD_CAT_ID": "40000", "EPHEMERIS_TYPE": "0", "ELEMENT_SET_NO": "999",
    "REV_AT_EPOCH": "100",
}


def server(login_reply, rows):
    def handle(request):
        if request.url.path == "/ajaxauth/login":
            return httpx.Response(200, json=login_reply)
        if request.url.path == "/ajaxauth/logout":
            return httpx.Response(200)
        return httpx.Response(200, json=rows)

    return httpx.MockTransport(handle)


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("SPACETRACK_USER", raising=False)
    monkeypatch.delenv("SPACETRACK_PASSWORD", raising=False)
    path = tmp_path / ".env"
    path.write_text("SPACETRACK_USER=a@b.c\nSPACETRACK_PASSWORD=secret\n")
    return path


def test_converts_text_to_numbers_and_skips_broken_rows(env_file):
    broken = {**ROW, "MEAN_MOTION": None}
    records = asyncio.run(spacetrack.download(env_file, server("", [ROW, broken])))

    assert len(records) == 1
    assert records[0]["NORAD_CAT_ID"] == 40000
    assert records[0]["MEAN_MOTION"] == 14.2


def test_refused_login_is_reported_without_the_password(env_file):
    with pytest.raises(ValueError) as error:
        asyncio.run(spacetrack.download(env_file, server({"Login": "Failed"}, [])))
    assert "secret" not in str(error.value)


def test_missing_login(tmp_path, env_file):
    with pytest.raises(ValueError):
        asyncio.run(spacetrack.download(tmp_path / "none"))
