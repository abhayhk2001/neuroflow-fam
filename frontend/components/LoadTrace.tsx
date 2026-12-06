"use client";

import {
  CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { modes, Snapshot } from "../lib/protocol";

export function LoadTrace({ state, connected }: { state: Snapshot | null; connected: boolean }) {
  const points = state?.trace ?? [];
  const last = points.at(-1);
  const end = Math.max(30, Math.ceil((last?.second ?? 0) / 10) * 10);
  const start = Math.max(0, end - 90);
  const limits = state?.thresholds ?? { enter_b: 0.8, enter_c: 1.5, exit_b: 0.6, exit_c: 1.2 };
  const visible = points.filter((point) => point.second >= start);
  const scores = visible.flatMap(({ load }) => load === null ? [] : [load]);
  const latestScore = scores.at(-1);
  const low = Math.floor(Math.min(-0.5, ...scores));
  const high = Math.ceil(Math.max(2, ...scores));
  const active = state?.mode ?? "MODE_A";
  const b = active === "MODE_A" ? limits.enter_b : limits.exit_b;
  const c = active === "MODE_C" ? limits.exit_c : limits.enter_c;
  const replay = state?.source === "stew";
  const empty = !connected ? "Connecting signal"
    : state?.stopped ? "Signal paused"
    : replay ? "Waiting for a clean EEG window" : "Waiting for tutor playback";

  return (
    <section className="panel trace-panel" aria-labelledby="trace-title">
      <div className="panel-heading">
        <div>
          <h2 id="trace-title">Load trace</h2>
          <p>{replay ? "STEW replay load relative to rest (z-score)" : "Scripted load by lesson turn"}</p>
        </div>
        <div className="trace-reading">
          <span>Latest score</span>
          <strong>{latestScore?.toFixed(2) ?? "—"}</strong>
        </div>
      </div>
      <div className="chart" role="img" aria-label="Cognitive load chart with standard, scaffolded and recovery thresholds">
        <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 700, height: 250 }}>
          <LineChart data={visible} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--line)" strokeDasharray="2 5" vertical={false} />
            <XAxis dataKey="second" type="number" domain={[start, end]} allowDataOverflow
              tickFormatter={(second) => `${second}s`} tick={{ fill: "var(--muted)", fontSize: 12 }} tickLine={false} axisLine={false} />
            <YAxis type="number" domain={[low, high]} allowDataOverflow width={42}
              tick={{ fill: "var(--muted)", fontSize: 12 }} tickLine={false} axisLine={false} />
            <ReferenceArea y1={low} y2={b} fill={modes.MODE_A.color} fillOpacity={0.09} stroke="none" />
            <ReferenceArea y1={b} y2={c} fill={modes.MODE_B.color} fillOpacity={0.13} stroke="none" />
            <ReferenceArea y1={c} y2={high} fill={modes.MODE_C.color} fillOpacity={0.07} stroke="none" />
            <ReferenceLine y={b} stroke={modes.MODE_B.color} strokeDasharray="4 5" />
            <ReferenceLine y={c} stroke={modes.MODE_C.color} strokeDasharray="4 5" />
            <Tooltip labelFormatter={(second) => `${second}s`}
              formatter={(value) => Number(value).toFixed(2)}
              contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 }} />
            <Line type={replay ? "monotone" : "stepAfter"} name="Load" dataKey="load" stroke="var(--blue)" strokeWidth={2.5}
              dot={{ r: 2.5, fill: "var(--blue)", strokeWidth: 0 }} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
        {latestScore === undefined && <span className="chart-empty">{empty}</span>}
      </div>
      <div className="trace-legend">
        {Object.entries(modes).map(([key, mode]) => (
          <span key={key}><i style={{ background: mode.color }} aria-hidden="true" />{mode.name}</span>
        ))}
        <span className="trace-thresholds">Thresholds <strong>B {b.toFixed(2)} / C {c.toFixed(2)}</strong></span>
      </div>
    </section>
  );
}
