import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from main import app

ORIGIN = "http://127.0.0.1:8000"


def test_allowed_origin_can_connect_and_disconnect():
    with TestClient(app) as client:
        with client.websocket_connect("/ws", headers={"Origin": ORIGIN}) as socket:
            socket.close(1000)


@pytest.mark.parametrize("origin", [
    None, "http://127.0.0.1:8001", "https://127.0.0.1:8000",
    "http://localhost:8000", "null", f"{ORIGIN}, {ORIGIN}",
])
def test_reject_origin_before_accept(origin):
    headers = {} if origin is None else {"Origin": origin}
    with TestClient(app) as client, pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws", headers=headers):
            pytest.fail("unexpected upgrade")


def test_repeated_origin_is_rejected():
    with TestClient(app) as client, pytest.raises(WebSocketDisconnect):
        client.headers.update([("Origin", ORIGIN), ("Origin", ORIGIN)])
        with client.websocket_connect("/ws"):
            pytest.fail("unexpected upgrade")


def test_handshake_only_rejects_data():
    with TestClient(app) as client:
        with client.websocket_connect("/ws", headers={"Origin": ORIGIN}) as socket:
            socket.send_text("test")
            assert socket.receive()["code"] == 1008
