"use client";

import { useEffect, useState } from "react";
import { endpoint, request, Results } from "../lib/protocol";
import { ModeTag } from "./ModeBadge";

export function ResultsPanel({ revision, connected }: { revision?: string; connected: boolean }) {
  const [results, setResults] = useState<Results | null>(null);
  const [error, setError] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    if (!connected) return;
    let cancelled = false;
    request<Results>("/results").then((data) => {
      if (!cancelled) {
        setResults(data);
        setError(false);
      }
    }).catch(() => {
      if (!cancelled) setError(true);
    });
    return () => { cancelled = true; };
  }, [connected, revision, reload]);

  return (
    <section className="results" aria-labelledby="results-title" id="results">
      <div className="panel-heading">
        <div><h2 id="results-title">What we measured</h2><p>STEW recordings and logged ElevenLabs replies</p></div>
        <button onClick={() => setReload((value) => value + 1)} disabled={!connected}>Refresh results</button>
      </div>
      {error && <p className="notice" role="alert">Results could not be loaded from the signal server.</p>}
      <div className="results-grid">
        <div className="evidence">
          <h3>STEW recordings</h3>
          {results?.stew ? (
            <>
              <div className="evidence-stat">{results.stew.higher}<span>/{results.stew.total}</span></div>
              <p>subjects had a higher median load during the task than at rest.</p>
              {/* The analysis CLI generates this figure on the local backend. */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img className="stew-plot" src={endpoint("/results/stew.png").href}
                alt={`Paired plot: ${results.stew.higher} of ${results.stew.total} subjects had a higher median load during the task; ${results.stew.usable} usable pairs.`} />
              <p>{results.stew.usable} of {results.stew.total} pairs had clean windows in both recordings.</p>
            </>
          ) : <p>{results ? "Run the STEW sanity analysis to generate the paired plot." : "The paired plot loads from the signal server."}</p>}
        </div>
        <div className="evidence metrics">
          <div>
            <h3>Mode compliance</h3>
            {(["MODE_B", "MODE_C"] as const).map((mode) => {
              const data = results?.compliance[mode];
              return (
                <div className="metric" key={mode}>
                  <div><ModeTag mode={mode} /><span>{data?.trials ? `${data.passed}/${data.trials} passed` : "Awaiting trials"}</span></div>
                  <div className="meter" role="meter" aria-label={`${mode} compliance passes, target 8 of 10`} aria-valuemin={0} aria-valuemax={10} aria-valuenow={data?.passed ?? 0}>
                    <span style={{ width: `${(data?.passed ?? 0) * 10}%` }} /><i />
                  </div>
                </div>
              );
            })}
            <p>Target 8 passes in 10 replies per mode.</p>
          </div>
          <div>
            <h3>Next to first agent audio</h3>
            {results?.latency.median != null ? (
              <>
                <div className="evidence-stat">{Math.round(results.latency.median)} <span>ms median</span></div>
                <p>{Math.round(results.latency.min!)}–{Math.round(results.latency.max!)} ms across {results.latency.trials} trials.</p>
              </>
            ) : <p>Awaiting measured replies.</p>}
            <p>Target under 500 ms. Excludes voice turn detection.</p>
          </div>
        </div>
      </div>
      {results?.comparison && (
        <div className="comparison">
          <h3>Delivery comparison · {results.comparison.segment}</h3>
          <div className="scenario-grid">
            {(["MODE_A", "MODE_C"] as const).map((mode) => <div key={mode}><ModeTag mode={mode} /><p>{results.comparison![mode]}</p></div>)}
          </div>
        </div>
      )}
    </section>
  );
}
