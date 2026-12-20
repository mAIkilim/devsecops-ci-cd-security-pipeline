from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_inventory_search():
    assert len(client.get("/items").json()["items"]) == 3
    assert client.get("/items", params={"name": "monitor"}).json() == {
        "items": [{"id": 2, "name": "monitor"}]
    }


def test_sql_injection_input():
    response = client.get("/items", params={"name": "' OR 1=1 --"})
    assert response.status_code == 200
    assert response.json() == {"items": []}


def test_input_limit():
    assert client.get("/items", params={"name": "a" * 101}).status_code == 422


def test_security_headers():
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
