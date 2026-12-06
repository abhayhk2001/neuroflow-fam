"use client";

import { useEffect, useRef, useState } from "react";
import { request } from "../lib/protocol";

const channels = ["AF3", "AF4", "T7", "T8"];
const AMPLITUDE_LIMIT = 100;

type ScriptedEegData = {
  subject: number;
  sample_rate: number;
  clips: {
    target: number;
    score: number;
    match_start: number;
    match_end: number;
    samples: (number | null)[][];
  }[];
};

export function ScriptedEeg({ target, paused }: { target: number; paused: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [data, setData] = useState<ScriptedEegData | null>(null);
  const [error, setError] = useState("");
  const clip = data?.clips.find((candidate) => candidate.target === target);
  const seconds = clip && data ? clip.samples.length / data.sample_rate : 0;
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

    const observer = new ResizeObserver(() => {
      const { clientWidth: width, clientHeight: height } = canvas;
      const pixelRatio = window.devicePixelRatio;
      canvas.width = Math.round(width * pixelRatio);
      canvas.height = Math.round(height * pixelRatio);
      context.scale(pixelRatio, pixelRatio);

      const laneHeight = height / channels.length;
      const sampleWidth = width / clip.samples.length;
      const styles = getComputedStyle(canvas);
      context.fillStyle = styles.getPropertyValue("--blue-panel").trim();
      context.globalAlpha = 0.6;
      context.fillRect(clip.match_start * sampleWidth, 0, (clip.match_end - clip.match_start) * sampleWidth, height);
      context.globalAlpha = 1;
      context.strokeStyle = styles.getPropertyValue("--blue").trim();
      context.lineWidth = 1.25;

      channels.forEach((_, channel) => {
        const center = laneHeight * (channel + 0.5);
        context.beginPath();
        let drawing = false;
        clip.samples.forEach((values, index) => {
          const value = values[channel];
          if (value === null) {
            drawing = false;
            return;
          }
          const x = index * sampleWidth;
          const y = center - value / AMPLITUDE_LIMIT * laneHeight * 0.45;
          if (drawing) context.lineTo(x, y);
          else context.moveTo(x, y);
          drawing = true;
        });
        context.stroke();
      });
    });
    observer.observe(canvas);
    return () => observer.disconnect();
  }, [clip, paused]);

  return (
    <figure className="panel scripted-eeg">
      <figcaption className="panel-heading">
        <div>
          <h2>Scripted EEG</h2>
          {clip && data && (
            <p>STEW subject {String(data.subject).padStart(2, "0")} · Shaded window z-score {clip.score.toFixed(2)}</p>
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
            <canvas ref={canvasRef} role="img"
              aria-label={`Filtered STEW EEG for channels ${channels.join(", ")} over ${seconds} seconds. Shading marks the matched window. Gaps mark rejected artifact peaks.`} />
          ) : <span className="chart-empty" role={error ? "alert" : "status"}>{empty}</span>}
        </div>
        {seconds > 0 && (
          <div className="eeg-time" aria-hidden="true">
            {[0, 0.25, 0.5, 0.75, 1].map((fraction) => <span key={fraction}>{seconds * fraction} s</span>)}
          </div>
        )}
      </div>
    </figure>
  );
}
