# NeuroFlow-FAM: Implementation Plan

## Context

This plan covers the NeuroHack Fall 2026 prototype and demo. The local tutor, Scripted and STEW sources, dashboard, and FAM scenario are implemented. The [project specification](neuroflow_fam_project_specification.md) defines the acceptance checks.

The [acceptance report](DEMO_ACCEPTANCE.md) records the completed demo checks and the remaining timing limit.

**Assumptions:** 24 hours, small team, no headset guaranteed. No public judging rubric was found for Fall 2026, so check it at kickoff.

## 1. Priorities

| Tier | Deliverable | Rule |
|---|---|---|
| P0 (must demo) | Voice tutor, scripted load, A/B/C modes, dashboard with load trace and mode | Working end to end by hour 10 |
| P1 (credibility) | STEW replay, STEW X/48 chart, measured compliance and latency | By hour 16 |
| P2 (wow) | FAM layer, heatmap, on/off toggle | Cut first if behind |
| P3 (stretch) | Live Muse through BrainFlow | Only if P0-P2 are rehearsed |

Skip: auth, database, deployment, mobile layout, broad test coverage, mid-call speed control, episodic buffer.

## 2. Demo script (build backward from this)

| Time | On screen | Say |
|---|---|---|
| before the slot | Call connected; first `MODE_A` turn already played | |
| 0:00-0:20 | Dashboard | "A tutor that simplifies before you have to ask." |
| 0:20-1:30 | Three tutor turns, load rises then settles: A → B → C → A | Point at the threshold crossing, then let judges hear the shorter reply |
| 1:30-2:05 | "Run FAM scenario" button: FAM off gives A, FAM on gives B | "Scripted scenario: it learned which feature coincided with rising load." |
| 2:05-2:40 | Results panel: STEW X/48, mode compliance, latency | State the numbers as measured |
| 2:40-3:00 | Limits and next step (live EEG) | "Replay is not closed-loop; learning gains are untested." |

- Cap `MODE_A` replies at 3-4 sentences for the demo so the arc fits.
- Rehearse a one-word answer to the `MODE_C` question.
- Scripted load is a constant level **per turn index** (about 1.0, 1.8, 0.3), not a wall-clock timeline, so the mode does not depend on reply length.
- STEW replay is shown only if time allows, as a second source.

**FAM scenario button:** replays the spec's acceptance test in the UI (3 rising jargon turns to `W` ≈ 0.29, the 2 decay turns, then the 0.6 turn) and shows both outcomes side by side, labeled "scripted scenario". A few live turns will not learn enough to show this. The live FAM toggle also redraws the threshold lines at once for the upcoming segment (display only).

## 3. Architecture

The browser runs the voice session with `@elevenlabs/react`. The backend owns signal processing and decisions.

```text
Browser (Next.js)                        Backend (FastAPI)
  useConversation  <--> ElevenLabs         GET /signed-url   (holds API key)
  playback start/stop  ----- /ws ----->    gate
  turn end + transcript ---------------->  scoring, modes, FAM
  <---------------- load samples, mode, offset, W, update text
  sendContextualUpdate(text)               source: scripted | STEW | live
```

- **Playback detection.** Use the SDK's output alignment callback for start and its listening transition for stop. Bound the clock offset on the signal socket and apply the output guard on both sides of each interval. Score buffered STEW windows only within confirmed intervals. If timing or the connection is lost during a turn, discard its replay evidence.
- **Turn end.** Finalize the reply 700 ms after the listening transition. A resumed playback interval cancels the pending completion.
- **Reply trigger:** the user says "continue". Add a "Next" button that calls `sendUserMessage("continue")` for noisy rooms. It waits for the mode decision and sends the update first. On the voice path, speak only after a "mode set ✓" cue.
- **Prompting:** put all three mode rules and the lesson outline in the agent's system prompt. Each `contextual_update` names the mode, its rules and the next segment, and says it replaces any earlier mode instruction. `sendContextualUpdate` takes only text, so do not rely on one update overwriting another.
- **Order at turn end:** FAM update, readout for the next segment, mode decision, contextual update. Tests use the same order.
- **Reconnect:** fetch a new signed URL (they expire after 15 minutes), then resend segment and mode.

### Layout

```text
backend/
  app/main.py        # /signed-url, /ws
  app/signal.py      # filter, artifact rejection, Welch, L, z, EMA
  app/sources.py     # ScriptedSource, StewReplaySource, (LiveSource)
  app/modes.py       # pure: hysteresis, scoring and pooling
  app/fam.py         # pure: features, update, readout
  app/session.py     # gate, turn lifecycle, signal-loss watchdog
  lesson.json        # segments, x_planned, glossary
  demo_timeline.json # scripted load per turn index
  tests/test_modes.py, test_fam.py, test_gate.py
analysis/
  stew_sanity.py     # X/48 and figure
  compliance.py      # sentence counts from logged replies
frontend/
  app/page.tsx
  components/  LoadTrace, ModeBadge, FamHeatmap, Transcript, Controls, ResultsPanel
data/stew/           # sub01_lo.txt ... sub48_hi.txt
```

**Stack:** Python 3.11 through `uv` (`uv python install 3.11`; the machine default is 3.12), FastAPI, NumPy, SciPy, pytest. Next.js, Tailwind, Recharts.

## 4. Build steps

### Before the clock starts (if rules allow)
- Download STEW with a free IEEE login.
- Create the ElevenLabs agent and key; check the quota. Put the key in `.env`.
- Ask organizers whether a headset is available and whether pre-written code is allowed.

### Hours 0-4: ElevenLabs spike (highest risk)
0. In the agent config, set TTS to `eleven_flash_v2_5` and pick the LLM by how well it follows the mode rules.
1. `/signed-url` endpoint and a bare page that holds a call.
2. Confirm `isSpeaking` tracks audible playback.
3. Send a contextual update, say "continue", and check that the reply obeys it.
4. **Decision gate:** if compliance is poor, tighten the system prompt; if still poor, put the instruction in the `sendUserMessage` text.

### Hours 4-10: Core loop first, then STEW
1. `modes.py` with the hysteresis table and the 3-clean-window pooling rule (spec 5.1, 5.2).
2. `ScriptedSource`: emits already-smoothed values at 1 Hz, at the level for the current turn index.
3. `session.py` and `/ws`. **P0 works end to end here.**
4. `signal.py` and `StewReplaySource` (spec 5.1). 128 Hz; zero-based columns AF3=0, T7=4, T8=9, AF4=13. `_lo` is rest and baseline, `_hi` is the task. Loop `_hi` so the 150 s file does not trip the signal-loss warning.
5. `stew_sanity.py`: median unnormalized `L`, high load versus rest, all 48 subjects, gate off.

### Hours 10-14: Bridge and robustness
- `lesson.json`: 6-8 segments, at least two jargon-heavy.
- Signal-loss watchdog (10 s → `MODE_A` plus banner) and reconnect.
- Log every reply, mode and timestamp to a JSONL file; the results panel reads from it.
- Measure two latencies. For Next, start at `sendUserMessage`. For spoken input, start at the last voiced sample on a synchronized waveform. End both at the first agent audio chunk. Report each median, range, sample count and timeouts against the 500 ms target.
- Time a full dry run of the demo script with a stopwatch.

### Hours 14-18: FAM layer
- `fam.py` exactly as spec 5.4, with the on/off toggle.
- `test_fam.py` encodes the spec's three-step test (`W` = 0.29 ± 0.01, then `MODE_B` on and `MODE_A` off). `test_modes.py` encodes the hysteresis sequence and short-turn case.
- Build the "Run FAM scenario" button from the same fixture as `test_fam.py`.

### Hours 18-22: Dashboard (what judges see)
- Large load trace with threshold lines that move with the FAM offset, and bands colored by mode.
- Mode badge, and a sentence count on each tutor reply.
- 5×3 heatmap, source toggle, FAM toggle, Next, Reset, "Stop signal", "Run FAM scenario".
- Source labels: "Scripted", "Replay: not closed-loop", "Weights from scripted or replay data are illustrative".
- Results panel with the STEW chart, compliance and latency.
- Skip the 60 s baseline on stage with a stored baseline, labeled as such.

### Hours 22-24: Rehearse and present
- Rehearse three times and **record a backup video**.
- Rewrite `NeuroFlow-FAM.pptx`. It still has the removed 37.6-point claim, the SAM 40 and webcam proxy, and the claim that FAM adapts per user.
- Freeze code at hour 22.

### Workstreams (if three people)
A: ElevenLabs and bridge. B: signal, STEW and FAM. C: dashboard, lesson content, deck. Agree on the `/ws` message shapes in hour 1 so C can work against fake data.

## 5. Showing results well

| Result | Presentation |
|---|---|
| STEW sanity check | Paired dot plot, one line per subject, headline "X of 48 higher under load" |
| Mode compliance (10 trials each) | Bar against the 8/10 criterion |
| Latency | Median and range, against the 500 ms target |
| Adaptation | Same segment in `MODE_A` and `MODE_C`, side by side |
| FAM effect | Scripted scenario: same load, FAM off versus on |

- **If STEW is weak** (near 24/48): report it. Frame the PoC as the adaptation loop with a swappable estimator, and better estimation as the next step.
- **If replaying one subject:** label it as an illustrative subject and show the 48-subject figure next to it.
- Do not tune thresholds on STEW and then report the same data as validation.

**Likely judge questions:** "Is this really cognitive load?" (a rough theta/alpha estimate; here is the check). "Is it closed-loop?" (only with live EEG). "What does FAM add?" (it lowers thresholds ahead of a segment; weights are confounded with the policy).

## 6. Risks and fallbacks

| Risk | Fallback |
|---|---|
| Venue Wi-Fi or ElevenLabs fails | Phone hotspot, then the backup video |
| Replies ignore the mode | The decision gate at hour 4 |
| Short replies give too few windows | Pooling handles it; lengthen `MODE_B`/`C` sentences if needed |
| Playback detection flickers | Raise the debounce |
| STEW unavailable | Scripted demo only; drop the X/48 claim |
| Behind schedule | Cut P3, then P2 |

## 7. Verification

1. `uv run pytest`: hysteresis, FAM, short turns, gating.
2. `uv run python analysis/stew_sanity.py`: prints X/48 and writes the figure.
3. Run the servers with the commands in [README](../README.md), then run the demo with headphones.
4. Press **Stop signal** in Mode C and verify a warning and Mode A within about 10 s. Drop the signal and voice sockets separately and check context restoration.
5. Run 10 attempts each of B and C, five per trigger, and record both latency measurements. Count missing replies and timeouts in the denominator.
6. Run the FAM API and WebSocket regressions. In the dashboard, verify that the 0.60 scenario shows A at the 0.80 threshold with FAM off and B at about 0.53 with FAM on.
