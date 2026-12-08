import httpx
from fastapi.testclient import TestClient

from app import pictures
from app.main import app

ITEM = "S2B_MSIL2A_20261208T051219_R019_T43QHV_20261208T071145"
client = TestClient(app)


def test_a_picture_request_is_passed_on_and_retried_once(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(request.url)
        if len(seen) == 1:
            return httpx.Response(500)
        return httpx.Response(200, content=b"png", headers={"content-type": "image/png"})

    monkeypatch.setattr(pictures, "transport", httpx.MockTransport(upstream))
    reply = client.get(f"/api/pictures/crop/78.1,17.1,78.2,17.2.png?item={ITEM}")

    assert reply.status_code == 200 and reply.content == b"png"
    assert len(seen) == 2
    assert seen[1].host == "planetarycomputer.microsoft.com"
    assert seen[1].path.endswith("/bbox/78.1,17.1,78.2,17.2.png")
    assert seen[1].params["item"] == ITEM


def test_only_sentinel_items_and_plain_numbers_are_accepted():
    assert client.get("/api/pictures/crop/78.1,17.1,78.2,17.2.png?item=../x").status_code == 422
    assert client.get(f"/api/pictures/crop/a,b,c,d.png?item={ITEM}").status_code == 422


def test_no_internet_is_explained(monkeypatch):
    def offline(request):
        raise httpx.ConnectError("no route", request=request)

    monkeypatch.setattr(pictures, "transport", httpx.MockTransport(offline))
    reply = client.post("/api/pictures/search", json={})

    assert reply.status_code == 502
    assert "online" in reply.json()["detail"]
