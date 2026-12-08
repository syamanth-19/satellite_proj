import httpx
from fastapi.testclient import TestClient

from app import main
from app.catalog import Catalog
from tests.test_screening import record


def source(records):
    async def fetch():
        if records is None:
            raise httpx.ConnectError("offline")
        return records

    return fetch


def screen_with(monkeypatch, tmp_path, spacetrack_records):
    active = [record(1)]
    monkeypatch.setattr(main, "catalog", Catalog(tmp_path / "a.json", source(active)))
    monkeypatch.setattr(
        main, "spacetrack_catalog", Catalog(tmp_path / "s.json", source(spacetrack_records))
    )
    monkeypatch.setattr(main, "debris", [Catalog(tmp_path / "d.json", source([record(2)]))])
    response = TestClient(main.app).get("/api/satellites/1/approaches?hours=1")
    assert response.status_code == 200
    return response.json()


def test_uses_the_full_catalog_when_available(monkeypatch, tmp_path):
    extra = [record(3, OBJECT_TYPE="DEBRIS"), record(4)]
    result = screen_with(monkeypatch, tmp_path, extra)
    assert result["full_catalog"] is True
    assert result["objects"] == 3


def test_falls_back_to_debris_groups(monkeypatch, tmp_path):
    result = screen_with(monkeypatch, tmp_path, None)
    assert result["full_catalog"] is False
    assert result["objects"] == 2
