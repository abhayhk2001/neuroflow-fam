# EGM-Lite Checklist: NeuroFlow-FAM spec rewrite

Only target:
[neuroflow_fam_project_specification.md](neuroflow_fam_project_specification.md).
No code is written in this task.

Planning assumptions (the user has not answered): 24 hours, no headset
guaranteed, small team. Direction: option B in
[egm_lite_alternatives.md](egm_lite_alternatives.md).

## Tasks

- [x] [Sections 1-2](neuroflow_fam_project_specification.md#L9-L19): make the
  seated voice tutor the use case and list beneficiaries (students first;
  second-language learners, ed-tech developers, researchers as possible).
  State that learning gains are unproven and this is not a medical tool.
  Drop the claim that the FAM solves cross-user drift.
- [x] [Section 3](neuroflow_fam_project_specification.md#L23-L31): correct the
  evidence table.
  - 37.6-point drop: remove. The 34.8-point cross-dataset result is a
    different test and is labeled as such.
  - Frontiers 2023: describe as AI versus human newscasters, not prosody.
  - NeuroChat: 2025, engagement index, no significant short-term learning gain.
  - FAM paper: spatial navigation and one-shot learning; this project's matrix
    is "FAM-inspired". Call 63/612,678 a provisional application number.
  - Dry-electrode and ElevenLabs rows: claim only what the sources show.
- [x] [Section 4](neuroflow_fam_project_specification.md#L37-L65): update the
  diagram to a 5x3 matrix, a core threshold path and an optional FAM layer.
  Sources are STEW replay, scripted load and (stretch) live EEG.
- [x] [Section 5.1](neuroflow_fam_project_specification.md#L71-L79): redefine
  the load estimator.
  - Theta from AF7/AF8 and alpha from TP9/TP10 (temporal, not parietal);
    nearest equivalent channels for STEW.
  - Use the log ratio; read the sampling rate from the source.
  - Baseline: 60 s of listening to easy audio; guard against near-zero spread.
  - Reject blink and jaw artifacts by amplitude; smooth with EMA (0.4).
- [x] [Section 5.2](neuroflow_fam_project_specification.md#L81-L89): make the
  FAM-inspired layer implementable and toggleable.
  - `x(t)`: five features in [0, 1], each with a formula or keyword rule over
    the agent transcript and timing.
  - Indicator: column chosen by the turn's mean load (below 0.8, 0.8-1.5,
    1.5 and above).
  - Load shift: mean of the last third of the turn minus the first third.
  - Readout: lower all four enter and exit thresholds by the same offset,
    `min(0.5, max(0, W[:, overload] · x_planned))`.
  - The stable and mild-strain columns are shown on the heatmap only.
  - Note that the current mode shapes `x(t)`, which confounds the weights.
- [x] [Section 5.3](neuroflow_fam_project_specification.md#L91-L96): modes with
  hysteresis (B enters at 0.8, exits at 0.6; C enters at 1.5, exits at 1.2).
  Modes change wording only: sentence count, plainer words, punctuated pauses,
  comprehension check. Move the episodic buffer to stretch.
- [x] [Section 6](neuroflow_fam_project_specification.md#L100-L111): STEW is
  the replay source (128 Hz, free IEEE login); drop SAM 40 and the webcam/mic
  proxy. Keep the API key on the backend. Require headphones.
- [x] Add failure handling: too few clean windows in a turn keeps the previous
  mode; signal loss over 10 s returns to `MODE_A` and shows a warning; a
  dropped WebSocket reconnects and resends the current mode.
- [x] [Section 7](neuroflow_fam_project_specification.md#L117-L123): replace
  the tests.
  - STEW: median per-subject load is higher in the high-load recording than at
    rest; report how many of 48 subjects agree. No pass mark is assumed.
  - FAM: scripted values are injected as already smoothed. Run three training
    turns, each ramping linearly from 1.2 to 2.2, with `x_dense_jargon = 1`
    and all other features 0. `W[jargon, overload]` should be about 0.29.
    Then run two turns at a constant 0.1 with all features 0, which returns
    the mode to `MODE_A` and leaves the weight about 0.28. A planned jargon
    turn at load 0.6 must give `MODE_B` with FAM on and `MODE_A` with it off.
  - Gating: no estimator updates unless agent audio is playing.
  - ElevenLabs: next reply follows the mode without cutting current audio;
    measure latency, target under 500 ms.
  - Resilience: pulling the source mid-call leaves the call running.
- [x] [Section 8](neuroflow_fam_project_specification.md#L127-L132): reorder.
  Hours 0-4 ElevenLabs spike; 4-10 replay and estimator; 10-14 modes and
  bridge; 14-18 FAM layer; 18-22 dashboard; 22-24 rehearsal. Live EEG and
  speed control are stretch. Replay and scripted demos are labeled as not
  closed-loop.

## Review fixes (all eight accepted)

- [x] Fixed lesson outline tags each segment with features; the app tracks the
  segment and sends next segment, mode and FAM offset at turn end.
- [x] A turn is scored on 3 clean windows, pooled across turns; 3 unscored turns
  return to `MODE_A`; short turns skip the FAM update.
- [x] FAM test uses stated samples (thirds 1.37 and 2.03, mean 1.70), with
  weight tolerance 0.01.
- [x] Decay and clip all 15 weights, learn in one column; mode set at turn end
  from the latest smoothed value; C may drop to A; add a hysteresis test.
- [x] Offline STEW skips the gate with rest as baseline; replay demo keeps the
  gate, takes baseline from rest, then plays high load.
- [x] Test signal loss and a killed socket; resend segment and mode.
- [x] Latency runs from end of user speech to first agent audio; sentence limits
  hold in at least 8 of 10 trials.
- [x] STEW uses AF3/AF4 and T7/T8; reject filtered windows beyond 100 µV;
  baseline spread floor 0.1.

## Review baseline

Not a Git repository. The original spec is saved unchanged as
[neuroflow_fam_project_specification.orig.md](neuroflow_fam_project_specification.orig.md).

- `[⚠️ UNVERIFIED]` Conversation history survives a WebSocket reconnect.

## Deferred tests and unverified risks

- `[⚠️ UNVERIFIED]` Mid-call TTS speed change. Not part of the core plan.
- `[⚠️ UNVERIFIED]` How the client detects that agent audio is playing. Test in
  hours 0-4.
- `[⏳ ACK]` `contextual_update` changes the next reply reliably. Test in
  hours 0-4.
- `[⏳ ACK]` End-to-end latency under 500 ms. Measure in hours 10-14.
- `[⏳ ACK]` Theta/alpha separates load on a few channels. Run the STEW test in
  hours 4-10.

---

### 🔍 Assumption Lifecycle Legend:

- `[⚠️ UNVERIFIED]`: Siloed external contract. Requires indisputable evidence
  to verify.
- `[⏳ ACK]`: Acknowledged assumption. Factual evidence unavailable; risk
  accepted and opaque-box empirical test strictly scheduled.
