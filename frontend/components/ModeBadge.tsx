import { Mode, modes, Snapshot } from "../lib/protocol";

export function ModeTag({ mode }: { mode: Mode }) {
  return <span className="mode-tag" style={{ color: modes[mode].color }}>Mode {modes[mode].letter}</span>;
}

export function ModeBadge({ state }: { state: Snapshot | null }) {
  const mode = modes[state?.mode ?? "MODE_A"];

  return (
    <section className="panel mode-panel" aria-labelledby="mode-title">
      <h2 id="mode-title">Delivery mode</h2>
      <div className="mode-main">
        <span className="mode-letter" style={{ color: mode.color, borderColor: mode.color }}>{mode.letter}</span>
        <div>
          <div className="mode-name">{mode.name}</div>
          <p>{mode.rule}</p>
        </div>
      </div>
      <div className="segment">
        <span>{state?.complete ? "Lesson complete" : `Segment ${state?.segment_number ?? "—"} of ${state?.segment_count ?? "—"}`}</span>
        <strong>{state?.segment ?? "Connecting…"}</strong>
      </div>
    </section>
  );
}
