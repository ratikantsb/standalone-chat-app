import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from accounts import app


def test_account_landing_ignores_room_mode():
    with TestClient(app) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert "<h1>Local accounts</h1>" in page.text
        assert client.get("/?mode=live").text == page.text
        assert "<form" not in page.text and "<script" not in page.text
        assert not hasattr(app.state, "room")


@pytest.mark.parametrize("method,path", [
    ("POST", "/message/send/"),
    ("GET", "/message/fetch-new/"),
    ("GET", "/message/fetch-new/?after=0"),
    ("GET", "/missing"),
])
def test_room_requests_are_unroutable(method, path):
    with TestClient(app) as client:
        response = client.request(method, path, json={"message": "probe"} if method == "POST" else None)
        assert response.status_code == 404
        assert response.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("headers", [{}, {"Origin": "http://127.0.0.1:8000"}])
def test_no_anonymous_room_socket(headers):
    with TestClient(app) as client, pytest.raises(WebSocketDisconnect) as denied:
        with client.websocket_connect("/ws", headers=headers):
            pytest.fail("Unexpected room connection")
    assert denied.value.code == 1000
