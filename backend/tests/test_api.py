from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app import main
from app.fam import scripted_scenario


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


def test_fam_scenario_endpoint_uses_acceptance_fixture():
    with TestClient(main.app) as client:
        result = client.get("/fam-scenario")
    assert result.status_code == 200
    assert result.json() == scripted_scenario()


def test_fam_toggle_moves_thresholds_without_changing_mode_or_weights(monkeypatch):
    session_id = uuid4()
    session = main.Session()
    session.fam.weights[2, 2] = 0.27
    monkeypatch.setitem(main.sessions, session_id, (session, main.monotonic(), None))
    with TestClient(main.app) as client, client.websocket_connect(f"/ws?session_id={session_id}") as ws:
        off = ws.receive_json()
        ws.send_json({"type": "fam", "enabled": True})
        on = ws.receive_json()
        ws.send_json({"type": "fam", "enabled": False})
        restored = ws.receive_json()
    assert on["fam_enabled"]
    assert on["offset"] == pytest.approx(0.108)
    for key, threshold in off["thresholds"].items():
        assert on["thresholds"][key] == pytest.approx(threshold - on["offset"])
    assert restored["thresholds"] == off["thresholds"]
    assert restored["weights"] == on["weights"] == off["weights"]
    assert restored["mode"] == on["mode"] == off["mode"] == "MODE_A"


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
