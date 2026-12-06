# NeuroFlow-FAM

**A voice tutor that adapts how it explains dense material to a listener's estimated cognitive load.**

Built for **NeuroHack Fall 2026** (NeuroTechX@UIUC) under the theme *"Rewiring Pathways: Innovative Neuroscience"*, integrating **ElevenLabs Conversational AI** with an EEG cognitive-load estimator and an optional **Feature Association Matrix (FAM)** inspired by associative plasticity research (Dr. Ekaterina Gribkova et al., UIUC).

> **Prototype scope:** Scripted load and STEW EEG replay are open-loop (pre-recorded signals cannot react to the tutor). The cognitive load score is a rough $\theta / \alpha$ estimate, learning outcomes are untested, and this is not a medical or accessibility tool.

---

## Overview

When listening to spoken explanations, a learner cannot skim or reread dense concepts. NeuroFlow-FAM estimates cognitive load from EEG during tutor speech and adjusts the delivery style of the **next** reply before the learner has to ask:

| Mode | Style | Rule |
| :--- | :--- | :--- |
| **A · Standard** | Full explanation | 3–4 complete sentences |
| **B · Scaffolded** | Simplified & paced | At most 2 short sentences, plain words, punctuation for pauses |
| **C · Recovery** | Ground & check | 1 explanatory sentence followed by 1 short comprehension question |

An optional **FAM layer** learns which delivery features (speaking rate, turn length, jargon density, low pause rate, novel glossary terms) coincide with rising load during a turn and lowers the mode thresholds ahead of upcoming segments with similar planned features.

---

## Architecture

```text
Browser (Next.js)                          Backend (FastAPI)
  @elevenlabs/react  <── ElevenLabs WS       GET /signed-url       (keeps API key server-side)
  playback markers   ───── /ws ──────────>   Listening gate + STEW/Scripted signal loop
  turn end & text    ───── /ws ──────────>   Load estimator, ModeScorer (A/B/C), FAM (5×3)
  sendContextualUpdate <── /ws ──────────    Next segment + delivery mode + thresholds + W
```

### Signal & Adaptation Pipeline

1. **Signal Sources** (`backend/app/sources.py`):
   - **Scripted:** Emits deterministic per-turn load levels (`[1.0, 1.8, 0.3]` from `backend/demo_timeline.json`) to demonstrate an `A → B → C → A` arc independently of reply duration. An eight-second STEW task excerpt highlights the clean two-second window with the closest z-score against the subject's rest baseline. Gaps mark out-of-range artifact peaks.
   - **STEW Replay:** Uses subject `02` from the 14-channel, 128 Hz [STEW Simultaneous Task EEG Workload Dataset](https://ieee-dataport.org/open-access/stew-simultaneous-task-eeg-workload-dataset) (`AF3`, `AF4`, `T7`, `T8`), calibrated from the first 60 s of rest (`_lo`) and looping the task recording (`_hi`).
2. **Listening Gate & Load Estimator** (`backend/app/signal.py`, `backend/app/session.py`):
   - Scores tutor turns using 2 s windows (1 s step) strictly inside confirmed audio playback intervals (`playback_start` / `playback_stop`, bounded via `/ws` `clock_sync` and a 150 ms output guard, finalized 700 ms after playback stops).
   - Applies a 4th-order Butterworth band-pass filter (`1–40 Hz`), a `60 Hz` notch filter, and `±100 µV` post-filter artifact rejection.
   - Computes Welch power spectral density for frontal theta (`4–8 Hz`) and temporal alpha (`8–12 Hz`), producing $L = \ln(P_{\theta} / (P_{\alpha} + 10^{-12}))$, z-scored against the rest baseline and EMA-smoothed ($s = 0.4 z + 0.6 s_{\text{prev}}$).
3. **Hysteresis & Turn Pooling** (`backend/app/modes.py`):
   - Mode updates once per completed turn when at least 3 clean windows are available; shorter turns pool windows into the next turn and reset to `MODE_A` after 3 unscored turns.
   - Hysteresis prevents mode flicker around thresholds (`enter B ≥ 0.8 - o`, `exit B < 0.6 - o`, `enter C ≥ 1.5 - o`, `exit C < 1.2 - o`).
4. **Optional FAM Layer** (`backend/app/fam.py`):
   - Tracks a `5 × 3` matrix $W$ over 5 normalized turn features (`high_rate`, `long_turn`, `dense_jargon`, `low_pause`, `new_concept`) and 3 load states (`stable`, `mild_strain`, `overload`).
   - Updates locally with 2% decay (`W *= 0.98`, `W[:, j] += 0.15 * x * delta`, clipped to `[-1, 1]`) on turns with $\ge 3$ clean windows, and outputs threshold offset $o = \mathrm{clip}(W_{:, \text{overload}} \cdot x_{\text{planned}}, 0, 0.5)$ for the next segment.
5. **Failure Recovery**:
   - **Signal loss:** 10 s without raw samples restores `MODE_A` and displays a warning while keeping the voice call active.
   - **Reconnects:** Dropped `/ws` or voice connections reconnect and restore session state and the current lesson instruction.

---

## Dashboard

The Next.js dashboard (`http://localhost:3000`) includes:

- **Session Controls:** Switch between **Scripted** and **STEW replay**, **Stop/Resume signal**, **Reset**, **Connect voice**, and **Next**.
- **Load Trace:** STEW starts at a clean stretch and plots z-scores before voice connects. Gaps indicate rejected EEG windows. In Scripted mode, **Connect voice** starts the display of the matched STEW EEG clip for the current segment, and playback plots the scripted target. Both modes show dynamic `Mode A / B / C` bands and threshold lines.
- **Delivery Mode & Tutor Replies:** Current mode, progress across the 7-segment *"How a neuron fires"* lesson outline (`backend/lesson.json`), and transcript history with sentence counts.
- **Feature Associations (FAM):** Live `5 × 3` weight heatmap, on/off toggle, and **Run FAM scenario** button comparing the same `0.60` load turn with FAM off (`MODE_A` at `0.80`) vs. FAM on (`MODE_B` at `0.53`).
- **Evidence Panel:** STEW `X/48` paired rest/task chart, `MODE_B`/`MODE_C` sentence-rule compliance meters, Next-to-first-audio latency summary, and `MODE_A` vs. `MODE_C` side-by-side comparison.

---

## Getting Started

### Prerequisites

- **Python** `3.11` (`>=3.11,<3.12`) and [`uv`](https://docs.astral.sh/uv/)
- **Node.js** `20.9+` and `npm`
- **Headphones** (required for live voice sessions to prevent echo/feedback on the playback gate)

### Run Locally

Run the backend and frontend in separate terminals from the repository root:

```sh
# Terminal 1: FastAPI backend (port 8000)
uv sync
uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```sh
# Terminal 2: Next.js dashboard (port 3000)
cd frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). You can inspect the STEW results and run the FAM scenario without connecting a voice session.

### Configure ElevenLabs Voice

1. Create an ElevenLabs Conversational AI agent using **`eleven_flash_v2_5`** for TTS, and leave its **First message** blank so the tutor waits for the initial lesson instruction.
2. Generate the agent system prompt from the shared lesson outline:
   ```sh
   uv run python backend/agent_prompt.py
   ```
   Paste the output into the agent's system prompt, and enable the **Agent response** WebSocket client event so the dashboard receives transcript text.
3. Copy `.env.example` to `.env` at the project root and set your credentials:
   ```env
   ELEVENLABS_API_KEY=your_api_key
   ELEVENLABS_AGENT_ID=your_agent_id
   ```
   Restart FastAPI after updating `.env`. The API key remains on the backend and is never sent to the browser.
4. Click **Connect voice**, grant microphone access, wait for **Mode set ✓**, and click **Next** (or say *"continue"*).

Completed replies and latencies are logged to `results/replies.jsonl` (override the output path with `NEUROFLOW_REPLY_LOG`).

---

## Demo & Verification

- **Scripted arc:** With **Scripted** selected, play three turns to step through `MODE_A → MODE_B → MODE_C → MODE_A`.
- **FAM scenario:** Click **Run FAM scenario** to compare the `0.60` load turn with FAM off vs. on. Toggling the live **FAM** switch updates thresholds immediately and applies on the next completed turn.
- **STEW replay:** Download the [STEW dataset](https://ieee-dataport.org/open-access/stew-simultaneous-task-eeg-workload-dataset) and place the `subXX_lo.txt` / `subXX_hi.txt` files under `data/stew/` (or `data/stew/STEW Dataset/`), then select **STEW replay**.
- **Signal-loss test:** Click **Stop signal** and confirm `MODE_A` recovery and warning after 10 s; click **Resume signal** to restore.

### Tests & Analysis Scripts

```sh
# Backend unit and API/WebSocket regression suite (16 tests)
uv run pytest

# Frontend TypeScript check
cd frontend && npm run typecheck

# STEW 48-subject theta/alpha sanity check (writes results/stew.json and results/stew.png)
uv run python analysis/stew_sanity.py

# Mode compliance and Next-to-first-audio latency summary from results/replies.jsonl
uv run python analysis/compliance.py
```

In the STEW dataset sanity check across all 48 paired recordings, unnormalized median $\ln(\theta / \alpha)$ load was higher during task than rest in **30 of 48** subjects across **46 usable pairs**.

---

## Project Structure

```text
├── analysis/
│   ├── compliance.py          # Mode compliance & latency summary from reply logs
│   └── stew_sanity.py         # 48-subject STEW rest vs. task sanity check & plot
├── backend/
│   ├── app/
│   │   ├── fam.py             # Feature extraction, FAM matrix updates, scripted scenario
│   │   ├── main.py            # FastAPI endpoints (/signed-url, /fam-scenario, /results, /ws)
│   │   ├── modes.py           # Mode rules, hysteresis thresholds, short-turn pooling
│   │   ├── results.py         # JSONL reply logger and compliance/latency aggregation
│   │   ├── session.py         # Turn lifecycle, playback gating, signal-loss watchdog
│   │   ├── signal.py          # Butterworth/notch filtering, artifact gate, Welch θ/α
│   │   └── sources.py         # ScriptedSource and StewReplaySource
│   ├── tests/                 # Pytest suite (test_api, test_fam, test_gate, test_modes)
│   ├── agent_prompt.py        # Generates the ElevenLabs system prompt from lesson.json
│   ├── demo_timeline.json     # Scripted per-turn cognitive load values
│   └── lesson.json            # 7-segment action potential outline, glossary, x_planned
├── frontend/
│   ├── app/                   # Next.js App Router entry and styles
│   ├── components/            # Controls, LoadTrace, ModeBadge, Transcript, FamHeatmap, ResultsPanel
│   └── lib/                   # WebSocket protocol types and useTutor hook
├── plan/
│   ├── IMPLEMENTATION_PLAN.md
│   └── neuroflow_fam_project_specification.md
├── presentations/             # Demo presentation assets
├── .env.example
└── pyproject.toml
```

---

## Limitations & Planned Extensions

- **Open-loop evaluation:** Both Scripted and STEW replay are open-loop; live closed-loop EEG streaming (e.g., Muse 2 or OpenBCI via BrainFlow) and live speaking-rate modulation are future work.
- **Confounded FAM weights:** Because the active mode shapes the spoken turn features $x$, learned FAM weights reflect the policy interaction rather than causal difficulty alone.
- **Documentation:** See [the project specification](plan/neuroflow_fam_project_specification.md) and [implementation plan](plan/IMPLEMENTATION_PLAN.md) for full algorithmic details and design notes.

---

## License

This project is licensed under the [MIT License](LICENSE).
