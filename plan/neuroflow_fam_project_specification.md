# Project Specification: NeuroFlow-FAM

**A voice tutor that adapts to a listener's estimated cognitive load**  
**Event:** NeuroHack Fall 2026 (NeuroTechX@UIUC). Theme:
*"Rewiring Pathways: Innovative Neuroscience"*  
**Sponsor Integration:** ElevenLabs Conversational AI  
**Research Inspiration:** Associative plasticity and the Feature Association
Matrix (Dr. Ekaterina Gribkova, UIUC)

---

## 1. Use Case & Core Idea

A seated student studies a dense topic, such as how an action potential works,
by listening to a voice tutor. The app estimates the student's cognitive load
from EEG while the tutor speaks. When the load rises well above the student's
own baseline, the next reply uses fewer sentences, plainer words and a
comprehension check. When the load settles, fuller explanations return.

**Pitch:** *"A voice tutor that simplifies when your brain signals suggest
you're struggling, before you have to ask."*

| Who | Possible benefit |
| :--- | :--- |
| Students learning dense material (primary) | Delivery adapts without them having to say they are lost |
| Second-language learners (possible) | Plainer sentences when listening gets hard |
| Tutoring and ed-tech developers (possible) | A pattern for feeding a live user signal into a voice agent |
| Adaptive neurotechnology researchers (possible) | A testbed comparing thresholds with a plasticity layer |

**What we do not claim:** better learning outcomes are unproven. This is not a
medical or accessibility tool. The load score is a rough estimate.

**Two layers:**

1. **Core:** a smoothed load score and mode thresholds. It works on its own.
2. **FAM-inspired layer (on/off toggle):** a small matrix that learns which
   delivery features coincide with rising load, and lowers the thresholds before
   a segment with those features.

---

## 2. Motivation

- **Text versus speech:** NeuroChat adapts an LLM's text responses to an EEG
  engagement index. We try the same loop in spoken dialogue, where a listener
  cannot skim or reread.
- **Differences between users:** each user is normalized against their own
  baseline. The FAM layer is not what handles this.
- **Theme:** the optional layer shows local, online, associative learning
  without backpropagation.

---

## 3. Evidence and Its Limits

| Assumption | Status | What the source shows |
| :--- | :--- | :--- |
| Consumer EEG can drive live adaptation | Partly supported | [NeuroChat](https://arxiv.org/html/2503.07599v2) (2025) used a Muse headband and an engagement index, beta/(alpha+theta), not cognitive load. Engagement rose; short-term learning did not differ significantly. |
| Theta/alpha on a few channels separates the STEW conditions | Measured | Task scores were higher for 30 of 48 subjects. There were 46 usable rest/task pairs. |
| Cross-dataset transfer is hard | Supported, narrowly | One [workload study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13123318/) reports a 34.8-point gap between within-dataset and cross-dataset accuracy. This is not a cross-subject result. |
| Voice type affects brain response | Weak support | A [2023 study](https://www.frontiersin.org/articles/10.3389/fpsyg.2023.1243078) compared AI and human newscasters. It did not isolate prosody. |
| Associative matrices can support episodic memory | Supported for navigation | [Gribkova, Chowdhary & Gillette](https://experts.illinois.edu/en/publications/cognitive-mapping-and-episodic-memory-emerge-from-simple-associat/) (*Neurocomputing*, 2024) show spatial mapping and one-shot learning in a foraging agent. Our matrix is only inspired by it. 63/612,678 is a provisional application number, not a granted patent. |
| ElevenLabs accepts mid-call context | Measured on the demo agent | B and C each met the wording rule on 10 of 10 attempts. The [acceptance report](DEMO_ACCEPTANCE.md) records the trigger split and latency results. |
| Speaking speed can change mid-call | `[⚠️ UNVERIFIED]` | Only a [session-start speed override](https://elevenlabs.io/docs/agents-platform/customization/personalization/overrides) was found. The core plan changes wording only. |

---

## 4. System Architecture

```text
+------------------------------------------------------------------+
| INPUT: [STEW replay] | [Scripted load] | [Live EEG - stretch]    |
+--------------------------------+---------------------------------+
                                 v
+------------------------------------------------------------------+
| SIGNAL: listening gate, filter, artifact rejection, theta/alpha, |
| baseline z-score, smoothing                                      |
+--------------------------------+---------------------------------+
                                 v
+------------------------------------------------------------------+
| CORE: thresholds with hysteresis -> MODE_A / MODE_B / MODE_C     |
|   ^ threshold offset                                             |
|   +-- OPTIONAL FAM layer: W (5x3), x_planned from lesson outline |
+--------------------------------+---------------------------------+
                                 v
+------------------------------------------------------------------+
| BRIDGE + UI: contextual_update (next segment, mode), load trace, |
| FAM heatmap, mode, source toggle                                 |
+------------------------------------------------------------------+
```

---

## 5. Algorithm

### 5.1 Load estimator

| | Live Muse (stretch) | STEW |
| :--- | :--- | :--- |
| Theta (4-8 Hz) | AF7, AF8 | AF3, AF4 |
| Alpha (8-12 Hz) | TP9, TP10 (temporal, not parietal) | T7, T8 |

1. Take 2 s windows with a 1 s step. Read the sampling rate from the source
   (STEW is 128 Hz; Muse 2 is 256 Hz).
2. **Listening gate:** use only windows that fall wholly within agent audio
   playback.
3. Apply a 4th-order Butterworth band-pass (1-40 Hz) and a mains notch.
4. Reject a window if any used channel exceeds ±100 µV after filtering. This is
   a starting value to tune for blinks and jaw movement.
5. Compute Welch power and `L = ln(P_theta / (P_alpha + eps))`.
6. Normalize: `z = (L - mu0) / max(sigma0, 0.1)`. The baseline is 60 s of the
   agent reading an easy passage.
7. Smooth: `s = 0.4 * z + 0.6 * s_previous`.

**Scoring a turn:** a score needs at least 3 clean windows. If a turn has fewer,
keep the mode and pool its windows with the next turn. After 3 turns without a
score, return to `MODE_A` and clear the pool.

### 5.2 Modes

The mode is set once, when an agent turn ends, from the latest smoothed value
`s`. The offset `o` is 0 when the FAM layer is off.

| Current mode | Next mode |
| :--- | :--- |
| A | C if `s >= 1.5 - o`; else B if `s >= 0.8 - o`; else A |
| B | C if `s >= 1.5 - o`; else A if `s < 0.6 - o`; else B |
| C | C if `s >= 1.2 - o`; else A if `s < 0.6 - o`; else B |

Modes change wording only:

- **`MODE_A` (standard):** full explanations.
- **`MODE_B` (scaffolded):** at most 2 sentences, plainer words, pauses written
  as punctuation.
- **`MODE_C` (recovery):** 1 explanatory sentence, then a short comprehension
  question.

### 5.3 Lesson outline

The app cannot see the agent's next reply in advance, so the lesson follows a
fixed outline. Each segment has an authored feature vector, `x_planned`. The app
tracks the current segment. When a turn ends, it sends the next segment, the
mode and that mode's wording rules in one `contextual_update`.

### 5.4 FAM-inspired layer (optional)

`W` is a 5 x 3 matrix, initially zero. Rows are features; columns are `stable`,
`mild_strain` and `overload`.

Features of the turn just spoken, `x`, each limited to [0, 1]:

| Feature | Rule (starting values) |
| :--- | :--- |
| `high_rate` | `(words_per_minute - 120) / 80` |
| `long_turn` | `words / 80` |
| `dense_jargon` | `(glossary_terms / words) / 0.15` |
| `low_pause` | `1 - (punctuation_marks / sentences) / 2` |
| `new_concept` | 1 if a glossary term appears for the first time, else 0 |

After each turn with at least 3 clean windows of its own:

```text
n      = number of clean smoothed values in the turn
k      = max(1, floor(n / 3))
delta  = mean(last k values) - mean(first k values)
j      = column for the turn mean: < 0.8 stable, < 1.5 mild, else overload
W      = (1 - 0.02) * W                      # all 15 cells
W[:,j] = W[:,j] + 0.15 * x * delta           # selected column only
W      = clip(W, -1, 1)
```

**Readout:** `o = min(0.5, max(0, W[:, overload] . x_planned))`. The same offset
applies to all enter and exit thresholds. The other two columns appear on the
heatmap only.

**Limitation:** the current mode shapes `x`, so learned weights are confounded
with the policy. They are not evidence of cause.

### 5.5 Failure handling

- **Signal loss:** if no raw samples arrive for 10 s (checked regardless of the
  gate), return to `MODE_A` and show a warning. The call continues.
- **Dropped WebSocket:** reconnect, then resend the lesson segment and mode.
  Whether conversation history survives is `[⚠️ UNVERIFIED]`.

---

## 6. Data, Hardware & Stack

- **Replay data:**
  [STEW](https://ieee-dataport.org/open-access/stew-simultaneous-task-eeg-workload-dataset),
  48 subjects, 14-channel Emotiv EPOC, 128 Hz, rest and high-load recordings.
  It needs a free IEEE login, so download it before the event.
- **Replay demo:** baseline from the rest recording, then play the high-load
  recording. The listening gate stays on.
- **Hardware (stretch):** Muse 2 / Muse S or OpenBCI through BrainFlow.
- **Audio:** headphones are required.
- **Backend:** Python 3.11, FastAPI, NumPy, SciPy, `websockets`. The ElevenLabs
  API key stays on the backend.
- **Frontend:** React (Next.js) and Tailwind CSS.
- **Voice:** ElevenLabs Agents WebSocket API with `eleven_flash_v2_5`.
- **Playback detection.** The WebSocket SDK's output alignment marks the
  start, and its listening transition marks the stop. The backend buffers
  replay windows until the reply ends. It scores a window only if a confirmed
  interval covers it in full, including the timing guard. Headphone output
  timing on the presentation machine requires a dress rehearsal.

Replay and scripted demos are **not closed-loop**: the recorded signal cannot
react to the tutor. Label them on screen. Do not present FAM weights learned from
replay as meaningful.

---

## 7. Acceptance Tests

| Test | Procedure | Pass criterion |
| :--- | :--- | :--- |
| STEW sanity check | Offline, gate off. For each subject, compare median unnormalized `L` in the high-load and rest recordings. | Report how many of 48 subjects are higher under load. No pass mark is assumed. |
| Gating | Feed replay while idle, across playback boundaries, and across a pause. | Only windows wholly inside one confirmed playback interval are scored. |
| Hysteresis | Start in A, offset 0. End turns at 0.9, 0.7, 0.5; then at 1.6, 1.3, 1.0, 0.5. | B, B, A; then C, C, B, A. |
| FAM layer | See below. | `MODE_B` with FAM on, `MODE_A` with it off. |
| Short turns | Run 3 turns that together yield fewer than 3 clean windows. | Mode returns to `MODE_A`; `W` is unchanged. |
| Mode compliance | 10 trials each of B and C. | Sentence limit met in at least 8 of 10 per mode; current audio is not cut. |
| Latency | Measure Next-to-first-audio and end-of-speech-to-first-audio with updates on. | Median target under 500 ms per trigger. Report the medians, ranges, sample counts, and timeouts separately. |
| Signal loss | Stop the source mid-call. | Within about 10 s: warning and `MODE_A`; call stays up. |
| Reconnect | Kill the WebSocket. | Reconnects and resends segment and mode. |

**FAM layer test.** Inject values as already smoothed.

1. Run 3 training turns, each with the values 1.27, 1.37, 1.47, 1.60, 1.70,
   1.80, 1.93, 2.03, 2.13. Set `dense_jargon = 1` and other features to 0.
   `W[dense_jargon, overload]` must be 0.29 ± 0.01.
2. Run 2 turns of nine values at 0.1, all features 0. The mode returns to A.
3. Run 1 turn of nine values at 0.6, all features 0, with the next segment
   tagged `dense_jargon = 1`. The weight is about 0.27, so with FAM on the B
   threshold is about 0.53.

---

## 8. 24-Hour Roadmap

Assumes a small team and no guaranteed headset.

| Hours | Work |
| :--- | :--- |
| 0-4 | ElevenLabs spike: connect, send `contextual_update`, detect playback, check mode compliance |
| 4-10 | STEW replay and load estimator; run the STEW sanity check |
| 10-14 | Modes, lesson outline, bridge, failure handling; measure latency |
| 14-18 | FAM layer and its test |
| 18-22 | Dashboard: load trace, heatmap, mode, source toggle |
| 22-24 | Rehearse the 3-minute demo |

**If behind:** cut the FAM layer first. The core loop still demonstrates the use
case.

**Stretch:** live EEG, mid-call speed control, an episodic buffer that recalls
past high-load topics.
