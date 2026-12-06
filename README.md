# NeuroFlow-FAM

A voice tutor that adjusts how it explains an action potential using a simulated
or replayed estimate of cognitive load. The browser calls ElevenLabs for audio.
The local FastAPI service computes load, chooses the next delivery mode, and
optionally learns feature associations.

## Run locally

Use Python 3.11, `uv`, Node.js 20.9 or newer, and headphones. Run these
commands from the project root in separate terminals.

```sh
uv sync
uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```sh
cd frontend
npm ci
npm run dev
```

Open <http://localhost:3000>. The dashboard can show the STEW results and run the
FAM scenario without a voice session.

## Configure ElevenLabs voice

1. Create a voice agent. Select `eleven_flash_v2_5` for TTS and leave its first
   message blank so the tutor waits for the first instruction.
2. Generate the prompt with `uv run python backend/agent_prompt.py` and paste it
   into the agent’s system prompt. Include the **Agent response** WebSocket
   client event so the dashboard receives reply text.
3. Copy `.env.example` to `.env` at the project root and set
   `ELEVENLABS_API_KEY` and `ELEVENLABS_AGENT_ID`. Restart FastAPI.
4. Click **Connect voice** and allow microphone access. When the dashboard
   displays **Mode set ✓**, press **Next** or say “continue.”

The API key stays on the backend. The demo servers are intended for loopback
use. Completed tutor replies and Next latencies are written to
`results/replies.jsonl`. Set `NEUROFLOW_REPLY_LOG` to a separate local path to
start a fresh set of trials.

## Demo and verification

- With **Scripted** selected, play three tutor replies. The completed turns select
  B, C, and then A for the next reply. The scripted fixture supplies three equal
  scores when playback is brief, so the demo sequence is length-independent.
- Click **Run FAM scenario** to compare the same 0.60 score with FAM off and on.
  The scenario uses the acceptance-test fixture. The FAM toggle affects threshold
  display immediately and applies the next decision at the end of playback.
- Select **Replay: not closed-loop** to use STEW subject 02, the first subject
  with enough clean baseline windows. Put the 48 paired
  recordings in `data/stew/` or `data/stew/STEW Dataset/`. Replay stores its
  baseline from the first minute of the rest recording, and loops the task
  recording. EEG windows must fall within the debounced playback gate.
- Click **Stop signal** to test recovery to A after 10 seconds without samples.
  Click **Resume signal** to resume the same source.
- Collect 10 B and 10 C trials with the agent. Use Next for latency measurement
  from the button’s user message to the first incoming audio chunk. This excludes
  microphone turn detection. The report uses the first ten replies per mode and
  all recorded Next latencies. Check by ear that contextual updates never cut audio.

```sh
uv run pytest
uv run python analysis/stew_sanity.py
uv run python analysis/compliance.py
```

The STEW script writes `results/stew.json` and `results/stew.png`. Select
**Refresh results** to load them. The chart includes pairs with at least one
clean window per condition and reports all 48 subjects as the denominator.

A dropped voice connection requests a fresh signed URL and resends the lesson
segment and mode when the call reconnects. The signal WebSocket also reconnects
and restores the session state while the backend is running.
