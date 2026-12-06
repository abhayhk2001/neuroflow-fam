from uuid import uuid4

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import main, sources
from app.fam import scripted_scenario
from app.signal import LoadEstimator


def test_decision_logs_reply_and_survives_reconnect(tmp_path, monkeypatch):
    monkeypatch.setenv("NEUROFLOW_REPLY_LOG", str(tmp_path / "replies.jsonl"))
    with TestClient(main.app) as client:
        url = f"/ws?session_id={uuid4()}"
        with client.websocket_connect(url) as ws:
            state = ws.receive_json()
            turn = state["turn"]
            assert state["mode"] == "MODE_A"
            assert state["scripted_load"] == 1.0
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
            assert state["scripted_load"] == 1.8
            assert state["trace"][-1]["load"] == 1.0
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


def test_scripted_eeg_matches_each_target_to_a_clean_recorded_window(monkeypatch):
    rate = sources.STEW_RATE
    waveform = np.repeat(np.arange(12), rate)[:, None].repeat(4, axis=1)
    artifact = 7 * rate + 8
    waveform[artifact, 2] = 150
    raw_loads = {0: 2.9, 4: 4.55, 10: 1.6}
    monkeypatch.setattr(sources, "replay_recordings", lambda: ((1.0, 2.0), waveform, 0))
    monkeypatch.setattr(LoadEstimator, "raw_load", lambda self, window: raw_loads.get(window[0, 0]))
    monkeypatch.setattr(LoadEstimator, "filter_window", lambda self, window: window)
    monkeypatch.setattr(main, "scripted_eeg_clips", sources.scripted_eeg_clips.__wrapped__)

    with TestClient(main.app) as client:
        response = client.get("/scripted-eeg")

    assert response.status_code == 200
    data = response.json()
    assert data["sample_rate"] == rate
    assert [clip["target"] for clip in data["clips"]] == [1.0, 1.8, 0.3]
    assert [clip["score"] for clip in data["clips"]] == pytest.approx([0.95, 1.775, 0.3])
    for clip, start, match in zip(data["clips"], (0, 1, 4), (0, 4, 10), strict=True):
        expected_samples = waveform[start * rate : (start + 8) * rate].tolist()
        expected_samples[artifact - start * rate][2] = None
        assert clip["samples"] == expected_samples
        assert (clip["match_start"], clip["match_end"]) == ((match - start) * rate, (match - start + 2) * rate)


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
