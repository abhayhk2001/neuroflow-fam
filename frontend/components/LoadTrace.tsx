"use client";

import {
  CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { modes, Snapshot } from "../lib/protocol";

export function LoadTrace({ state }: { state: Snapshot | null }) {
  const points = state?.trace ?? [];
  const last = points.at(-1);
  const end = Math.max(30, Math.ceil((last?.second ?? 0) / 10) * 10);
  const start = Math.max(0, end - 90);
  const limits = state?.thresholds ?? { enter_b: 0.8, enter_c: 1.5, exit_b: 0.6, exit_c: 1.2 };
  const visible = points.filter((point) => point.second >= start);
  const low = Math.floor(Math.min(-0.5, ...visible.map((point) => point.load)));
  const high = Math.ceil(Math.max(2, ...visible.map((point) => point.load)));
  const active = state?.mode ?? "MODE_A";
  const b = active === "MODE_A" ? limits.enter_b : limits.exit_b;
  const c = active === "MODE_C" ? limits.exit_c : limits.enter_c;

  return (
    <section className="panel trace-panel" aria-labelledby="trace-title">
      <div className="panel-heading">
        <div>
          <h2 id="trace-title">Load trace</h2>
          <p>Smoothed load score · baseline z-score</p>
        </div>
        <div className="trace-score" aria-label="Latest load score">{last?.load.toFixed(2) ?? "—"}</div>
      </div>
      <div className="chart" role="img" aria-label="Cognitive load chart with standard, scaffolded and recovery thresholds">
        <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 700, height: 250 }}>
          <LineChart data={visible} margin={{ top: 14, right: 20, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#293941" strokeDasharray="2 5" />
            <XAxis dataKey="second" type="number" domain={[start, end]} allowDataOverflow
              tickFormatter={(second) => `${second}s`} tick={{ fill: "#94aab0", fontSize: 11 }} tickLine={false} axisLine={false} />
            <YAxis type="number" domain={[low, high]} width={38}
              tick={{ fill: "#94aab0", fontSize: 11 }} tickLine={false} axisLine={false} />
            <ReferenceArea y1={low} y2={b} fill={modes.MODE_A.color} fillOpacity={0.06} stroke="none" />
            <ReferenceArea y1={b} y2={c} fill={modes.MODE_B.color} fillOpacity={0.09} stroke="none" />
            <ReferenceArea y1={c} y2={high} fill={modes.MODE_C.color} fillOpacity={0.1} stroke="none" />
            <ReferenceLine y={b} stroke={modes.MODE_B.color} strokeDasharray="4 5" />
            <ReferenceLine y={c} stroke={modes.MODE_C.color} strokeDasharray="4 5" />
            <Tooltip labelFormatter={(second) => `${second}s`}
              formatter={(value) => Number(value).toFixed(2)}
              contentStyle={{ background: "#101d22", border: "1px solid #3c555b", borderRadius: 6 }} />
            <Line type="monotone" name="Load" dataKey="load" stroke="#8df1d2" strokeWidth={2.5}
              dot={{ r: 2.5, fill: "#8df1d2", strokeWidth: 0 }} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
        {points.length === 0 && <span className="chart-empty">Waiting for tutor playback</span>}
      </div>
      <div className="trace-legend">
        {Object.entries(modes).map(([key, mode]) => (
          <span key={key}><i style={{ background: mode.color }} />{mode.name}</span>
        ))}
        <span className="trace-thresholds">B {b.toFixed(2)} · C {c.toFixed(2)}</span>
      </div>
    </section>
  );
}
