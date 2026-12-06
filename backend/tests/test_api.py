from uuid import uuid4

import httpx
from fastapi.testclient import TestClient

from app import main


def test_decision_logs_reply_and_survives_reconnect(tmp_path, monkeypatch):
    monkeypatch.setenv("NEUROFLOW_REPLY_LOG", str(tmp_path / "replies.jsonl"))
    with TestClient(main.app) as client:
        url = f"/ws?session_id={uuid4()}"
        with client.websocket_connect(url) as ws:
            state = ws.receive_json()
            turn = state["turn"]
            assert state["mode"] == "MODE_A"
            ws.send_json({"type": "clock_sync", "client_ms": 1500})
            clock = ws.receive_json()
            assert clock["type"] == "clock_sync" and clock["client_ms"] == 1500
            assert clock["server_ms"] > 0
            ws.send_json({"type": "playback", "turn": turn})
            assert ws.receive_json()["playing"]
            ws.send_json({
                "type": "turn_end", "turn": turn, "text": "A neuron holds a voltage.",
                "duration": 2, "latency_ms": 320,
            })
            state = ws.receive_json()
            assert state["mode"] == "MODE_B"
            assert state["segment_number"] == 2
            assert "MODE_B" in state["context"]
        with client.websocket_connect(url) as ws:
            resumed = ws.receive_json()
            assert resumed["context"] == state["context"]
        result = client.get("/results").json()
        assert result["latency"]["median"] == 320
        assert result["compliance"]["MODE_B"]["trials"] == 0


def test_signed_url_keeps_key_on_server(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "fixture-key")
    monkeypatch.setenv("ELEVENLABS_AGENT_ID", "fixture-agent")

    def sign(request):
        assert request.url.host == "api.elevenlabs.io"
        assert request.url.params["agent_id"] == "fixture-agent"
        assert request.headers["xi-api-key"] == "fixture-key"
        return httpx.Response(200, json={"signed_url": "wss://voice.example/demo"})

    client_factory = httpx.AsyncClient
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: client_factory(
        transport=httpx.MockTransport(sign), **kwargs,
    ))
    with TestClient(main.app) as client:
        assert client.get("/signed-url", headers={"origin": "https://other.example"}).status_code == 403
        response = client.get("/signed-url", headers={"origin": "http://localhost:3000"})
        assert response.json() == {"signedUrl": "wss://voice.example/demo"}
        assert response.headers["cache-control"] == "no-store"
