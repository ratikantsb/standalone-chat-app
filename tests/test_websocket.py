from threading import Event
from uuid import UUID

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
    assert not app.state.connections


def test_registry_cleanup_on_disconnect_and_handler_failure(monkeypatch):
    connections = app.state.connections
    headers = {"Origin": ORIGIN}
    failed = Event()

    async def fail_close(code):
        failed.set()
        raise RuntimeError("forced handler failure")

    with TestClient(app) as client:
        assert not connections
        with pytest.raises(RuntimeError, match="forced handler failure"):
            with client.websocket_connect("/ws", headers=headers) as b:
                (b_id, b_socket), = connections.items()
                with client.websocket_connect("/ws", headers=headers):
                    assert len(connections) == 2
                    assert all(UUID(key).version == 4 for key in connections)
                    assert len({id(socket) for socket in connections.values()}) == 2

                assert connections == {b_id: b_socket}
                monkeypatch.setattr(b_socket, "close", fail_close)
                b.send_text("test")
                assert failed.wait(timeout=2)
        assert not connections
