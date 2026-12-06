export type Mode = "MODE_A" | "MODE_B" | "MODE_C";
export type Source = "scripted" | "stew";
export type Phase = "idle" | "waiting" | "playing" | "scoring" | "resetting";

export const modes = {
  MODE_A: { letter: "A", name: "Standard", color: "var(--mode-a)", rule: "Full explanation" },
  MODE_B: { letter: "B", name: "Scaffolded", color: "var(--mode-b)", rule: "Up to two short sentences" },
  MODE_C: { letter: "C", name: "Recovery", color: "var(--mode-c)", rule: "One sentence and a comprehension check" },
};

export type Point = { second: number; load: number | null; mode: Mode };
export type Reply = {
  turn: number;
  timestamp: string;
  segment: string;
  mode: Mode;
  text: string;
  sentences: number;
  latency_ms: number | null;
};

export type Snapshot = {
  type: "state";
  turn: number;
  playing: boolean;
  segment: string;
  segment_number: number;
  segment_count: number;
  complete: boolean;
  mode: Mode;
  source: Source;
  replay_subject: number;
  scripted_load: number | null;
  stopped: boolean;
  signal_lost: boolean;
  fam_enabled: boolean;
  offset: number;
  thresholds: { enter_b: number; enter_c: number; exit_b: number; exit_c: number };
  weights: number[][];
  trace: Point[];
  replies: Reply[];
  context: string;
  acknowledged?: boolean;
};

export type Completion = {
  type: "turn_end";
  turn: number;
  text: string;
  duration: number;
  latency_ms: number | null;
  replay_valid: boolean;
};

export type ClockSync = { type: "clock_sync"; client_ms: number; server_ms: number };

export type Command =
  | { type: "playback" | "cancel"; turn: number }
  | { type: "playback_start" | "playback_stop"; turn: number; at_ms: number }
  | { type: "clock_sync"; client_ms: number }
  | Completion
  | { type: "reset" }
  | { type: "source"; source: Source }
  | { type: "fam" | "stop_signal"; enabled: boolean };

export type Scenario = {
  load: number;
  trained_weight: number;
  weights: number[][];
  off: { mode: Mode; threshold: number };
  on: { mode: Mode; threshold: number };
};

export type Compliance = { trials: number; passed: number; target: number; planned: number };
export type Results = {
  stew: { higher: number; total: number; usable: number } | null;
  compliance: Record<"MODE_B" | "MODE_C", Compliance>;
  latency: { trials: number; median: number | null; min: number | null; max: number | null; target: number };
  comparison: { segment: string; MODE_A: string; MODE_C: string } | null;
};

export function endpoint(path: string) {
  return new URL(path, `http://${window.location.hostname}:8000`);
}

export async function request<T>(path: string): Promise<T> {
  const response = await fetch(endpoint(path), { cache: "no-store", signal: AbortSignal.timeout(12000) });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status}).`);
  }
  return response.json();
}
