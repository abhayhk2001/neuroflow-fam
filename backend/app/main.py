import asyncio
import json
import logging
import os
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from .fam import scripted_scenario
from .results import RESULTS, reply_log, save_reply, summarize
from .session import Session
from .sources import ROOT, STEW_RATE, STEW_SUBJECT, ScriptedSource, StewReplaySource, scripted_eeg_clips

load_dotenv(ROOT / ".env")
ORIGINS = {"http://localhost:3000", "http://127.0.0.1:3000"}
app = FastAPI(title="NeuroFlow-FAM")
app.add_middleware(CORSMiddleware, allow_origins=list(ORIGINS), allow_methods=["GET"])
log = logging.getLogger(__name__)


@app.get("/signed-url")
async def signed_url(request: Request) -> JSONResponse:
    origin = request.headers.get("origin")
    if (origin and origin not in ORIGINS) or request.headers.get("sec-fetch-mode") == "no-cors":
        raise HTTPException(403, "This endpoint is for the local tutor dashboard.")

    key = os.environ.get("ELEVENLABS_API_KEY")
    agent = os.environ.get("ELEVENLABS_AGENT_ID")
    if not key or not agent:
        raise HTTPException(503, "Set ELEVENLABS_API_KEY and ELEVENLABS_AGENT_ID in the root .env file.")

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(
                "https://api.elevenlabs.io/v1/convai/conversation/get-signed-url",
                params={"agent_id": agent},
                headers={"xi-api-key": key},
            )
            response.raise_for_status()
            url = response.json()["signed_url"]
            if not isinstance(url, str) or not url.startswith("wss://"):
                raise ValueError("Invalid signed URL")
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(502, "ElevenLabs could not sign the voice session. Check the agent and API key.") from None
    return JSONResponse({"signedUrl": url}, headers={"Cache-Control": "no-store"})


@app.get("/fam-scenario")
def fam_scenario() -> dict:
    return scripted_scenario()


@app.get("/scripted-eeg")
def scripted_eeg() -> dict:
    try:
        clips = scripted_eeg_clips()
    except OSError:
        raise HTTPException(404, f"Add the STEW subject {STEW_SUBJECT:02d} recordings to data/stew.") from None
    except ValueError:
        raise HTTPException(422, "The STEW recordings do not contain usable EEG for the scripted lesson.") from None
    return {"subject": STEW_SUBJECT, "sample_rate": STEW_RATE, "clips": clips}


@app.get("/results")
def results() -> dict:
    stew = RESULTS / "stew.json"
    return {
        **summarize(reply_log()),
        "stew": json.loads(stew.read_text()) if stew.is_file() else None,
    }


@app.get("/results/stew.png")
def stew_figure() -> FileResponse:
    path = RESULTS / "stew.png"
    if not path.is_file():
        raise HTTPException(404, "Run the STEW sanity analysis first.")
    return FileResponse(path, media_type="image/png")


class Begin(BaseModel):
    type: Literal["playback", "cancel"]
    turn: int = Field(gt=0)


class PlaybackBoundary(BaseModel):
    type: Literal["playback_start", "playback_stop"]
    turn: int = Field(gt=0)
    at_ms: float = Field(ge=0, allow_inf_nan=False)


class ClockSync(BaseModel):
    type: Literal["clock_sync"]
    client_ms: float = Field(ge=0, allow_inf_nan=False)


class TurnEnd(BaseModel):
    type: Literal["turn_end"]
    turn: int = Field(gt=0)
    text: str = Field(max_length=6000)
    duration: float = Field(ge=0, le=600)
    latency_ms: float | None = Field(default=None, ge=0, le=60_000)
    replay_valid: bool = False


class Source(BaseModel):
    type: Literal["source"]
    source: Literal["scripted", "stew"]


class Toggle(BaseModel):
    type: Literal["fam", "stop_signal"]
    enabled: bool


class Reset(BaseModel):
    type: Literal["reset"]


COMMAND = TypeAdapter(Annotated[
    Begin | PlaybackBoundary | ClockSync | TurnEnd | Source | Toggle | Reset,
    Field(discriminator="type"),
])
sessions: dict[UUID, tuple[Session, float, WebSocket | None]] = {}


async def handle(session: Session, message: str) -> dict | str | None:
    try:
        command = COMMAND.validate_json(message)
    except ValidationError:
        return "Invalid dashboard command."

    now = monotonic()
    if isinstance(command, ClockSync):
        return {"type": "clock_sync", "client_ms": command.client_ms, "server_ms": now * 1000}
    if isinstance(command, PlaybackBoundary):
        session.mark_playback(command.turn, command.type == "playback_start", command.at_ms / 1000, now)
    elif isinstance(command, Begin):
        if command.type == "playback":
            session.begin(command.turn, now)
        else:
            session.cancel(command.turn)
    elif isinstance(command, TurnEnd):
        reply = session.finish(
            command.turn, command.text, command.duration, command.latency_ms, now,
            replay_valid=command.replay_valid,
        )
        if reply and reply["text"]:
            try:
                save_reply(reply)
            except OSError:
                log.exception("Could not write the reply log")
                return "The reply could not be saved to the results log."
    elif isinstance(command, Toggle):
        if command.type == "fam":
            session.fam_enabled = command.enabled
        else:
            session.stopped = command.enabled
            if command.enabled:
                session.discard_replay()
    else:
        if session.turn:
            return "Wait for tutor playback to finish before resetting the signal."
        kind = command.source if isinstance(command, Source) else session.snapshot()["source"]
        try:
            source = await asyncio.to_thread(StewReplaySource) if kind == "stew" else ScriptedSource()
        except (OSError, ValueError):
            return f"STEW subject {STEW_SUBJECT:02d} is unavailable. Check the recording files in data/stew."
        session.reset(monotonic(), source)
    return None


@app.websocket("/ws")
async def signal_socket(socket: WebSocket, session_id: UUID) -> None:
    origin = socket.headers.get("origin")
    if origin and origin not in ORIGINS:
        await socket.close(code=1008)
        return

    now = monotonic()
    for key, (_, disconnected, connection) in list(sessions.items()):
        if connection is None and now - disconnected > 3600:
            del sessions[key]

    existing = sessions.get(session_id)
    session = existing[0] if existing else Session()
    sessions[session_id] = session, now, socket
    session.discard_replay()
    session.last_tick = now

    await socket.accept()
    incoming = asyncio.create_task(socket.receive_text())
    due = now + 1
    try:
        await socket.send_json(session.snapshot())
        while sessions[session_id][2] is socket:
            done, _ = await asyncio.wait({incoming}, timeout=max(0, due - monotonic()))
            if sessions[session_id][2] is not socket:
                await socket.close(code=1000)
                break
            if done:
                message = incoming.result()
                incoming = asyncio.create_task(socket.receive_text())
                result = await handle(session, message)
                if isinstance(result, dict):
                    await socket.send_json(result)
                else:
                    if result:
                        await socket.send_json({"type": "error", "message": result})
                    await socket.send_json({**session.snapshot(), "acknowledged": True})
            now = monotonic()
            if now >= due:
                due = now + 1
                if session.tick(now):
                    await socket.send_json(session.snapshot())
    except (WebSocketDisconnect, OSError):
        pass
    finally:
        incoming.cancel()
        await asyncio.gather(incoming, return_exceptions=True)
        if sessions[session_id][2] is socket:
            session.discard_replay()
            sessions[session_id] = session, monotonic(), None
