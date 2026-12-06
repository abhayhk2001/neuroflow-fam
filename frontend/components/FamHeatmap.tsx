"use client";

import { useState } from "react";
import { ModeTag } from "./ModeBadge";
import { request, Scenario, Snapshot } from "../lib/protocol";

const features = ["High rate", "Long turn", "Dense jargon", "Low pause", "New concept"];

function Heatmap({ weights }: { weights?: number[][] }) {
  return (
    <table className="heatmap">
      <thead><tr><th scope="col">Delivery feature</th><th scope="col">Stable</th><th scope="col">Mild strain</th><th scope="col">Overload</th></tr></thead>
      <tbody>
        {features.map((feature, index) => (
          <tr key={feature}>
            <th scope="row">{feature}</th>
            {[0, 1, 2].map((column) => {
              const value = weights?.[index]?.[column] ?? 0;
              const strength = Math.min(72, Math.abs(value) * 200);
              const hue = value < 0 ? "var(--mode-b)" : "var(--mode-a)";
              return <td key={column} style={{ backgroundColor: `color-mix(in srgb, ${hue} ${strength}%, var(--blue-wash))` }}>{value.toFixed(2)}</td>;
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function FamHeatmap({ state, connected, toggle }: {
  state: Snapshot | null; connected: boolean; toggle: (enabled: boolean) => void;
}) {
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    setError("");
    try {
      setScenario(await request<Scenario>("/fam-scenario"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The scenario could not run.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel fam-panel" aria-labelledby="fam-title">
      <div className="panel-heading">
        <div><h2 id="fam-title">Feature associations</h2><p>Illustrative weights from scripted or replay data.</p></div>
        <label className="toggle">
          <input type="checkbox" checked={state?.fam_enabled ?? false} disabled={!connected}
            onChange={(event) => toggle(event.target.checked)} />
          <span className="switch-track" aria-hidden="true" />
          FAM
        </label>
      </div>
      <Heatmap weights={state?.weights} />
      <div className="fam-actions">
        <span>Next threshold offset <strong>{state?.offset.toFixed(2) ?? "0.00"}</strong></span>
        <button disabled={loading || !connected} onClick={run}>{loading ? "Running…" : "Run FAM scenario"}</button>
      </div>
      {error && <p role="alert" className="notice">{error}</p>}
      {scenario && (
        <div className="scenario" aria-live="polite">
          <h3>Scripted scenario</h3>
          <p>Three rising turns raised the jargon–overload weight to {scenario.trained_weight.toFixed(2)}.
            Two stable turns returned both runs to Mode A.</p>
          <div className="scenario-grid">
            {(["off", "on"] as const).map((key) => (
              <div key={key}>
                <div>FAM {key} <ModeTag mode={scenario[key].mode} /></div>
                <p>Load {scenario.load.toFixed(2)} · B threshold {scenario[key].threshold.toFixed(2)}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
