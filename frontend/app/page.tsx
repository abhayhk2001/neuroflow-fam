"use client";

import { ConversationProvider } from "@elevenlabs/react";
import { Controls } from "../components/Controls";
import { FamHeatmap } from "../components/FamHeatmap";
import { LoadTrace } from "../components/LoadTrace";
import { ModeBadge } from "../components/ModeBadge";
import { ResultsPanel } from "../components/ResultsPanel";
import { Transcript } from "../components/Transcript";
import { useTutor } from "../lib/use-tutor";

function Dashboard() {
  const tutor = useTutor();
  const { snapshot, signalConnected } = tutor;

  return (
    <div className="site">
      <header className="topbar">
        <div className="wrap">
          <a className="brand" href="#workspace" aria-label="NeuroFlow-FAM workspace"><span className="brand-mark" aria-hidden="true" />NeuroFlow<span> / FAM</span></a>
          <nav aria-label="Dashboard"><a href="#workspace">Workspace</a><a href="#results">Results</a></nav>
        </div>
      </header>
      <main className="wrap" id="workspace">
        <div className="intro">
          <div><p>Voice tutor</p><h1>How a neuron fires</h1></div>
          <p>Use headphones for the voice session.</p>
        </div>
        <Controls tutor={tutor} />
        <div className="status-area">
          {tutor.voiceError && <p className="notice" role="alert">{tutor.voiceError}</p>}
          {tutor.signalError && <p className="notice" role="alert">{tutor.signalError}</p>}
          {snapshot?.signal_lost && <p className="notice" role="alert">No signal for 10 seconds. Standard mode restored. The voice call can continue.</p>}
          {snapshot?.source === "stew"
            ? <p>Illustrative STEW subject {String(snapshot.replay_subject).padStart(2, "0")} · stored rest baseline</p>
            : <p>Scripted load changes with each lesson turn.</p>}
        </div>
        <div className="dashboard-grid">
          <LoadTrace state={snapshot} />
          <ModeBadge state={snapshot} />
          <Transcript replies={snapshot?.replies ?? []} />
          <FamHeatmap state={snapshot} connected={signalConnected}
            toggle={(enabled) => tutor.control({ type: "fam", enabled })} />
        </div>
        <ResultsPanel revision={snapshot?.replies.at(-1)?.timestamp} connected={signalConnected} />
        <footer>Scripted and replay signals are open-loop. Learning outcomes are untested.</footer>
      </main>
    </div>
  );
}

export default function Page() {
  return <ConversationProvider><Dashboard /></ConversationProvider>;
}
