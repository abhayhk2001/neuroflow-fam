"use client";

import { useTutor } from "../lib/use-tutor";

type Tutor = ReturnType<typeof useTutor>;

export function Controls({ tutor, id }: { tutor: Tutor; id: string }) {
  const { snapshot, phase, signalConnected, voiceConnected, voiceStarting, ready } = tutor;
  const status = !signalConnected ? "Connecting signal"
    : voiceStarting ? "Connecting voice"
    : phase === "playing" ? "Tutor speaking"
    : phase === "scoring" ? "Setting mode"
    : phase === "waiting" ? "Waiting for tutor"
    : phase === "resetting" ? "Resetting lesson"
    : ready ? "Mode set ✓"
    : voiceConnected ? "Setting mode"
    : "Voice disconnected";

  return (
    <section className="controls" id={id} aria-label="Session controls">
      <div className="source-control">
        <label htmlFor="source">Signal source</label>
        <select id="source" value={snapshot?.source ?? "scripted"}
          disabled={!signalConnected || phase !== "idle"}
          onChange={(event) => tutor.control({ type: "source", source: event.target.value === "stew" ? "stew" : "scripted" })}>
          <option value="scripted">Scripted</option>
          <option value="stew">STEW replay</option>
        </select>
      </div>
      <div className="control-feedback" role="status">
        <span className="status-dot" data-connected={voiceConnected} />
        <span>{status}</span>
      </div>
      <div className="control-actions">
        <button disabled={!signalConnected || phase !== "idle"} onClick={() => tutor.control({ type: "reset" })}>Reset</button>
        <button disabled={!signalConnected || !snapshot}
          onClick={() => tutor.control({ type: "stop_signal", enabled: !snapshot?.stopped })}>
          {snapshot?.stopped ? "Resume signal" : "Stop signal"}
        </button>
        {voiceConnected || voiceStarting
          ? <button onClick={tutor.disconnectVoice}>{voiceStarting ? "Cancel" : "End call"}</button>
          : <button className="primary" disabled={!signalConnected} onClick={tutor.connectVoice}>Connect voice</button>}
        <button className={voiceConnected ? "primary next" : "next"} disabled={!ready} onClick={tutor.next}>Next</button>
      </div>
    </section>
  );
}
