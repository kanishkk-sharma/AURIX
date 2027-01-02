from fastapi.testclient import TestClient

from app.main import app


def test_system_status():
    with TestClient(app, base_url="http://localhost") as c:
        body = c.get("/system").json()
    assert body["total_bytes"] > 0 and body["automation"] in (True, False)
