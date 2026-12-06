"use client";

import { useEffect, useRef, useState } from "react";
import { request } from "../lib/protocol";

const channels = ["AF3", "AF4", "T7", "T8"];
const AMPLITUDE_LIMIT = 100;

type ScriptedEegData = {
  subject: number;
  sample_rate: number;
  clips: { target: number; score: number; samples: number[][] }[];
};

export function ScriptedEeg({ target, paused }: { target: number; paused: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [data, setData] = useState<ScriptedEegData | null>(null);
  const [error, setError] = useState("");
  const clip = data?.clips.find((candidate) => candidate.target === target);
  const seconds = clip && data ? clip.samples.length / data.sample_rate : 2;
  const empty = error || (paused ? "Signal paused" : data ? "No matching EEG clip" : "Loading STEW EEG");

  useEffect(() => {
    let cancelled = false;
    request<ScriptedEegData>("/scripted-eeg").then((result) => {
      if (!cancelled) setData(result);
    }).catch((failure: Error) => {
      if (!cancelled) setError(failure.message || "STEW EEG could not be loaded.");
    });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context || !clip || paused) return;
    const { width, height } = canvas;
    const laneHeight = height / channels.length;
    context.clearRect(0, 0, width, height);
    context.strokeStyle = getComputedStyle(canvas).getPropertyValue("--blue").trim();
    context.lineWidth = 3;

    channels.forEach((_, channel) => {
      const center = laneHeight * (channel + 0.5);
      context.beginPath();
      clip.samples.forEach((values, index) => {
        const x = index * width / clip.samples.length;
        const y = center - values[channel] / AMPLITUDE_LIMIT * laneHeight * 0.45;
        if (index === 0) context.moveTo(x, y);
        else context.lineTo(x, y);
      });
      context.stroke();
    });
  }, [clip, paused]);

  return (
    <figure className="panel scripted-eeg">
      <figcaption className="panel-heading">
        <div>
          <h2>Scripted EEG</h2>
          {clip && data && (
            <p>STEW subject {String(data.subject).padStart(2, "0")} · Clip z-score {clip.score.toFixed(2)}</p>
          )}
        </div>
        <div className="trace-reading">
          <span>Scripted load</span>
          <strong>{target.toFixed(2)}</strong>
        </div>
      </figcaption>
      <div className="eeg-display">
        <div className="eeg-channels" aria-hidden="true">
          {channels.map((channel) => <span key={channel}>{channel}</span>)}
        </div>
        <div className="eeg-window">
          {clip && !paused ? (
            <canvas ref={canvasRef} width={2304} height={224} role="img"
              aria-label={`Filtered STEW EEG for channels ${channels.join(", ")} over ${seconds} seconds`} />
          ) : <span className="chart-empty" role={error ? "alert" : "status"}>{empty}</span>}
        </div>
        <div className="eeg-time" aria-hidden="true"><span>0 s</span><span>{seconds / 2} s</span><span>{seconds} s</span></div>
      </div>
    </figure>
  );
}
