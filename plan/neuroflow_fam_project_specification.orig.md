# Project Specification: NeuroFlow-FAM
**Closed-Loop Bio-Inspired Neuro-Adaptive Voice Agent**  
**Event:** NeuroHack Fall 2026 (NeuroTechX@UIUC) — Theme: *"Rewiring Pathways: Innovative Neuroscience"*  
**Sponsor Integration:** ElevenLabs Conversational AI  
**Research Alignment:** Biologically Plausible AI, Associative Plasticity & Episodic Memory (Dr. Ekaterina Gribkova / UIUC)

---

## 1. Executive Summary & Core Idea
**NeuroFlow-FAM** is a real-time, closed-loop voice AI agent that monitors a listener's cognitive load via passive EEG (or fallback physiological proxies) and dynamically adapts its spoken delivery—pacing, sentence complexity, and chunking—without interrupting the conversation.

Instead of relying on a static, pre-trained machine learning classifier that degrades across users, NeuroFlow-FAM uses a lightweight, biologically plausible **Feature Association Matrix (FAM)** inspired by Dr. Ekaterina Gribkova's **ASIMOV** framework. The FAM learns *online* from each individual user's brain signals, forming lightweight episodic memories of "overload triggers" and driving real-time behavioral modulation via the **ElevenLabs Agents WebSocket API**.

---

## 2. Research Gap & Motivation
1. **The Open-Loop / Text-Only Gap:** State-of-the-art passive-BCI tutoring systems (e.g., *NeuroChat*, Feb 2026) adapt *text* on a screen using fixed engagement thresholds. They do not operate in live spoken dialogue, where paralinguistic pacing directly impacts comprehension.
2. **The Cross-Subject Generalization Failure:** Pre-trained EEG workload classifiers suffer severe accuracy drops across unseen subjects (up to $37.6$ percentage points in LOSO benchmarks on SAM 40) due to inter-individual skull/electrode variance.
3. **The Biological Solution:** Biological brains do not retrain via offline backpropagation; they adapt online via local associative plasticity and episodic memory. Replacing a static classifier with a FAM controller directly solves cross-subject drift while aligning with the hackathon's *"Rewiring Pathways"* theme.

---

## 3. Concrete Proofs & Validation of Core Assumptions

| Core Assumption | Status | Concrete Evidence / Reference |
| :--- | :--- | :--- |
| **Dry-electrode consumer EEG can track cognitive load in real time** | Verified | *NeuroChat* (arXiv:2503.07599v2, Feb 2026) demonstrated live engagement tracking on a dry-electrode Muse headband. |
| **Static cross-subject ML classifiers fail in real-world deployment** | Verified | Leave-One-Subject-Out (LOSO) evaluations on the **SAM 40** dataset show up to a $37.6\%$ accuracy drop across subjects/corpora—justifying online per-user plasticity. |
| **Synthetic voice prosody directly affects human cognitive processing** | Verified | EEG studies (*Frontiers in Psychology*, 2023) proved that flat paralinguistic cues in AI voices degrade listener attention and increase cognitive strain. |
| **Simple associative matrices can drive episodic memory & adaptive control** | Verified | Gribkova, Chowdhary, & Gillette (*Neurocomputing*, Aug 2024; U.S. Patent 63/612,678) proved that a lightweight Feature Association Matrix (FAM) yields episodic memory and approach/avoidance control without deep networks. |
| **ElevenLabs supports live mid-call adaptation without audio interruption** | Verified | ElevenLabs Agents WebSocket (`wss://api.elevenlabs.io/v1/convai/conversation`) supports asynchronous `contextual_update` JSON frames and $\approx 75\text{ ms}$ synthesis latency (`eleven_flash_v2_5`). |

---

## 4. System Architecture

```text
+-----------------------------------------------------------------------+
| 1. INPUT LAYER (1-Click Swappable Source)                             |
| [Live Muse/OpenBCI via BrainFlow] | [SAM 40 / STEW Replay] | [Proxy]  |
+-----------------------------------+-----------------------------------+
                                    | Raw EEG (256 Hz, 2s sliding window)
                                    v
+-----------------------------------------------------------------------+
| 2. SIGNAL PROCESSING & EMG GATING                                     |
| - Listening Gate: Active ONLY while ElevenLabs agent is speaking      |
| - Bandpass Filter (1-40 Hz) + Notch (60 Hz)                           |
| - Welch PSD -> Frontal Theta (4-8 Hz) / Parietal Alpha (8-12 Hz)      |
+-----------------------------------+-----------------------------------+
                                    | Normalized Load L(t) & Delta dL(t)
                                    v
+-----------------------------------------------------------------------+
| 3. FAM ASSOCIATIVE PLASTICITY CONTROLLER (Bio-Inspired Core)          |
| - Context Vector x(t): [Complexity, SpeechRate, ChunkLen, Topic]      |
| - Online Hebbian/Associative Weight Matrix W (5x5)                    |
| - Episodic Memory Buffer: Stores high-overload (x, L) tuples          |
+-----------------------------------+-----------------------------------+
                                    | Discrete Policy State (MODE_A/B/C)
                                    v
+-----------------------------------------------------------------------+
| 4. ELEVENLABS WEBSOCKET BRIDGE & TELEMETRY UI                         |
| - Sends async `contextual_update` to ElevenLabs Agents WebSocket      |
| - Live Dashboard: Theta/Alpha Trace + FAM Heatmap + Active Voice Mode |
+-----------------------------------------------------------------------+
```

---

## 5. Mathematical & Algorithmic Specification

### 5.1 Cognitive Load Estimator
Given a $2\text{ s}$ sliding EEG window (50% overlap, step $= 1\text{ s}$) gated to periods where `agent_speaking == True` (eliminating jaw/EMG speech artifacts):

1. Apply a 4th-order Butterworth bandpass filter ($1\text{--}40\text{ Hz}$) and a $60\text{ Hz}$ notch filter.
2. Compute Power Spectral Density (PSD) via Welch's method for Frontal Theta ($\theta: 4\text{--}8\text{ Hz}$) and Parietal/Occipital Alpha ($\alpha: 8\text{--}12\text{ Hz}$).
3. Compute the instantaneous cognitive load index $L(t)$:
$$L(t) = \frac{P_{\theta,\text{frontal}}(t)}{P_{\alpha,\text{parietal}}(t) + \epsilon}$$
4. Normalize against a 15-second resting baseline ($\mu_0, \sigma_0$):
$$z_L(t) = \frac{L(t) - \mu_0}{\sigma_0}$$

### 5.2 FAM Plasticity Update Rule
Define a $5$-dimensional context feature vector $\mathbf{x}(t) \in [0, 1]^5$ representing the agent's current delivery state (e.g., `high_rate`, `long_turn`, `dense_jargon`, `low_pause`, `new_concept`) and a $3$-dimensional outcome/action vector $\mathbf{y}(t)$ (`stable`, `mild_strain`, `overload`).

After each agent turn, the Feature Association Matrix $W \in \mathbb{R}^{5 \times 3}$ updates online via a bounded Hebbian-decay rule:
$$W_{ij}(t+1) = \text{clip}\Big((1 - \lambda) W_{ij}(t) + \eta \cdot x_i(t) \cdot \Delta z_L(t) \cdot \mathbb{I}_j,\; -1,\; 1\Big)$$
where:
- $\eta = 0.15$ is the online plasticity learning rate,
- $\lambda = 0.02$ is homeostatic decay (preventing weight saturation),
- $\Delta z_L(t) = z_L(t) - z_L(t-1)$ is the load shift induced by the turn.

### 5.3 Episodic Memory & Policy Mapping
- **Episodic Buffer:** Whenever $z_L(t) > 1.5$, store the tuple $(\mathbf{x}(t), \text{topic\_tag}, z_L(t))$ in an associative episodic list. Before generating a new explanation on a matching `topic_tag`, retrieve the episode to pre-emptively lower pacing.
- **Discrete ElevenLabs Modes:**
  - `MODE_A (Standard)`: $z_L(t) < 0.8$ — Natural pacing, full explanations.
  - `MODE_B (Scaffolded)`: $0.8 \le z_L(t) < 1.5$ — Slower delivery, max 2 sentences per turn, explicit pauses.
  - `MODE_C (Recovery)`: $z_L(t) \ge 1.5$ — Very slow, 1-sentence chunk, immediate comprehension check ("Would you like me to break that down?").

---

## 6. Datasets, Hardware & API Requirements

- **Public Datasets (Offline Validation & Demo Replay):**
  - **STEW** (*Simultaneous Task EEG Workload*): 48 subjects, 14-channel Emotiv EPOC.
  - **SAM 40** (Figshare): 40 subjects, 32-channel Emotiv Epoc Flex across induced cognitive stress tasks.
- **Hardware (Optional):**
  - Muse 2 / Muse S or OpenBCI Cyton/Ganglion streamed via **BrainFlow** or **LSL**.
  - **Mandatory Fallback:** 1-click UI toggle between `Live EEG`, `SAM 40 Replay`, and `Webcam/Mic Proxy` (blink rate + speech hesitation).
- **APIs & Stack:**
  - **Backend:** Python 3.11, FastAPI, NumPy, SciPy, BrainFlow, `websockets`.
  - **Frontend:** Next.js / React + Tailwind CSS (renders live EEG trace, $5 \times 3$ FAM heatmap, and ElevenLabs audio stream).
  - **Voice AI:** ElevenLabs Agents WebSocket API (`eleven_flash_v2_5` + built-in low-latency LLM routing).

---

## 7. Verification, Checks & Acceptance Criteria

| Category | Check / Test | Pass Criterion |
| :--- | :--- | :--- |
| **Signal Pipeline** | Feed known high-load vs. resting segments from SAM 40. | $z_L(t)$ rises by $\ge +1.0\sigma$ within $3\text{ s}$ of high-load segment onset. |
| **EMG Gating** | User speaks loudly while wearing EEG. | Load estimator freezes updates during `user_speaking == True`; zero false overload triggers. |
| **FAM Plasticity** | Simulate 3 consecutive turns of `dense_jargon` causing $\Delta z_L > 0$. | Corresponding weight $W_{\text{jargon, overload}}$ visibly increases on dashboard heatmap and pre-emptively triggers `MODE_B` on turn 4. |
| **ElevenLabs Sync** | Send `contextual_update` mid-conversation. | Agent shifts to 1-sentence slow pacing on its *next* utterance without cutting off current audio; latency $< 500\text{ ms}$. |
| **Demo Resilience** | Disconnect Bluetooth / EEG mid-session. | System seamlessly switches to `SAM 40 Replay` via 1-click toggle without crashing the WebSocket call. |

---

## 8. 24-Hour Implementation Roadmap
- **Hours 0–4:** Download SAM 40, build Python EEG replay + bandpass + Theta/Alpha ratio pipeline.
- **Hours 4–8:** Implement NumPy FAM controller + episodic memory buffer; verify weight updates on synthetic load spikes.
- **Hours 8–14:** Build ElevenLabs Agents WebSocket bridge; tune system prompt for strict `MODE_A/B/C` adherence via `contextual_update`.
- **Hours 14–20:** Build React telemetry dashboard (live load trace + FAM heatmap + input source toggle).
- **Hours 20–24:** Integrate live Muse/OpenBCI via BrainFlow, stress-test EMG gating, and rehearse 3-minute pitch demo.