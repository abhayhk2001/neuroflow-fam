"use client";

import { ConversationProvider } from "@elevenlabs/react";
import { Controls } from "../components/Controls";
import { FamHeatmap } from "../components/FamHeatmap";
import { LoadTrace } from "../components/LoadTrace";
import { ModeBadge } from "../components/ModeBadge";
import { ResultsPanel } from "../components/ResultsPanel";
import { ScriptedEeg } from "../components/ScriptedEeg";
import { Transcript } from "../components/Transcript";
import { useTutor } from "../lib/use-tutor";

function Dashboard() {
  const tutor = useTutor();
  const { snapshot, signalConnected } = tutor;
  const voiceActive = tutor.voiceStarting || tutor.voiceConnected;

  return (
    <>
      <header className="topbar">
        <div className="wrap">
          <a className="brand" href="#" aria-label="NeuroFlow-FAM home">NEUROFLOW<span>-FAM</span></a>
          <nav aria-label="Dashboard">
            <a href="#workspace">Live demo</a>
            <a href="#results">Evidence</a>
          </nav>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <div className="intro-copy">
            <h1>Watch the<br /> tutor <span>adapt.</span></h1>
            <p>Follow a lesson on how a neuron fires and see how estimated cognitive load shapes the tutor’s next reply.</p>
          </div>
          <div className="intro-art" aria-hidden="true" />
        </div>
        <Controls tutor={tutor} id="workspace" />
        <div className="status-area">
          {tutor.voiceError && <p className="notice" role="alert">{tutor.voiceError}</p>}
          {tutor.signalError && <p className="notice" role="alert">{tutor.signalError}</p>}
          {snapshot?.signal_lost && <p className="notice" role="alert">No signal for 10 seconds. Standard mode restored. The voice call can continue.</p>}
          {snapshot?.source === "stew"
            ? <p>Replaying STEW subject {String(snapshot.replay_subject).padStart(2, "0")} with a stored rest baseline.</p>
            : <p>{voiceActive ? "Scripted load changes with each lesson turn." : "Connect voice to show the scripted EEG."}</p>}
          <p>Use headphones for the voice session.</p>
        </div>
        {voiceActive && snapshot?.scripted_load != null && (
          <ScriptedEeg target={snapshot.scripted_load} paused={snapshot.stopped || !signalConnected} />
        )}
        <div className="dashboard-grid">
          <LoadTrace state={snapshot} connected={signalConnected} />
          <ModeBadge state={snapshot} />
          <Transcript replies={snapshot?.replies ?? []} />
          <FamHeatmap state={snapshot} connected={signalConnected}
            toggle={(enabled) => tutor.control({ type: "fam", enabled })} />
        </div>
        <ResultsPanel revision={snapshot?.replies.at(-1)?.timestamp} connected={signalConnected} />
        <footer>
          <span className="brand">NEUROFLOW<span>-FAM</span></span>
          <p>Scripted and replay signals are open-loop. Learning outcomes are untested.</p>
        </footer>
      </main>
    </>
  );
}

export default function Page() {
  return <ConversationProvider><Dashboard /></ConversationProvider>;
}
