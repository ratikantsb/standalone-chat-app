from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_home_page():
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/html"
    assert "<h1>Standalone Chat</h1>" in response.text


def test_missing_route_returns_404():
    response = client.get("/missing")

    assert response.status_code == 404
