"use client";

import { useConversation } from "@elevenlabs/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { ClockSync, Command, Completion, endpoint, Phase, request, Snapshot } from "./protocol";

const PLAYBACK_DEBOUNCE_MS = 700;
const RESPONSE_TIMEOUT_MS = 30000;
const MAX_RECONNECTS = 3;
const MAX_CLOCK_RTT_MS = 100;
// shortcut: wired output guard for the local demo, validate the margin for other devices.
const OUTPUT_GUARD_MS = 150;

type Playback = {
  turn: number;
  started: number;
  gateOpen: boolean;
  timingLost: boolean;
  end?: Completion | { type: "cancel"; turn: number };
};

export function useTutor() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [channel, setChannel] = useState(0);
  const [phase, setPhase] = useState<Phase>("idle");
  const [voiceStarting, setVoiceStarting] = useState(false);
  const [signalError, setSignalError] = useState("");
  const [voiceError, setVoiceError] = useState("");
  const [applied, setApplied] = useState("");

  const socket = useRef<WebSocket | null>(null);
  const clock = useRef<{ lower: number; upper: number } | null>(null);
  const sessionId = useRef("");
  const snapshotRef = useRef<Snapshot | null>(null);
  const playback = useRef<Playback | null>(null);
  const transcript = useRef("");
  const finished = useRef<number | undefined>(undefined);
  const responseTimer = useRef<number | undefined>(undefined);
  const requestTime = useRef<number | null>(null);
  const latency = useRef<number | null>(null);
  const voiceDesired = useRef(false);
  const voiceFetch = useRef(false);
  const reconnectTimer = useRef<number | undefined>(undefined);
  const reconnectAttempts = useRef(0);

  const send = useCallback((command: Command) => {
    if (socket.current?.readyState !== WebSocket.OPEN) return false;
    socket.current.send(JSON.stringify(command));
    return true;
  }, []);

  const clearReplyTimer = useCallback(() => {
    window.clearTimeout(responseTimer.current);
    requestTime.current = null;
  }, []);

  function cancelReply() {
    window.clearTimeout(finished.current);
    transcript.current = "";
    latency.current = null;
    const active = playback.current;
    if (!active || active.end) return;
    active.end = { type: "cancel", turn: active.turn };
    send(active.end);
  }

  const voice = useConversation({
    onConnect: () => {
      setVoiceStarting(false);
      setVoiceError("");
      setApplied("");
      reconnectAttempts.current = 0;
    },
    onError: () => {
      if (voiceDesired.current && reconnectAttempts.current > 0) {
        scheduleReconnect();
        return;
      }
      if (voiceStarting) voiceDesired.current = false;
      setVoiceStarting(false);
      setVoiceError("ElevenLabs reported a voice error. Check microphone permissions and agent settings.");
    },
    onDisconnect: ({ reason }) => {
      clearReplyTimer();
      cancelReply();
      setApplied("");
      setPhase("idle");
      if (voiceDesired.current && reason === "error") {
        scheduleReconnect();
      } else {
        voiceDesired.current = false;
        setVoiceStarting(false);
      }
    },
    onMessage: ({ source, message }) => {
      if (source === "ai") transcript.current = message;
    },
    onAudio: () => {
      if (requestTime.current !== null && latency.current === null) {
        latency.current = performance.now() - requestTime.current;
      }
    },
    onAudioAlignmentPlayback: () => {
      const active = playback.current;
      const bounds = clock.current;
      if (!active || active.end || active.gateOpen || active.timingLost || !bounds) return;
      active.gateOpen = send({
        type: "playback_start",
        turn: active.turn,
        at_ms: performance.now() + bounds.upper + OUTPUT_GUARD_MS,
      });
    },
    onInterruption: () => {
      if (!playback.current || playback.current.end) return;
      cancelReply();
      setPhase("scoring");
    },
    onModeChange: ({ mode }) => {
      window.clearTimeout(finished.current);
      if (mode === "speaking") {
        clearReplyTimer();
        if (!playback.current || playback.current.end?.type === "cancel") {
          if (playback.current && socket.current?.readyState !== WebSocket.OPEN) return;
          const turn = snapshotRef.current?.turn;
          if (turn === undefined) return;
          playback.current = { turn, started: performance.now(), gateOpen: false, timingLost: false };
          send({ type: "playback", turn });
        }
        setPhase("playing");
        return;
      }

      const active = playback.current;
      if (!active || active.end) return;
      const now = performance.now();
      const bounds = clock.current;
      if (active.gateOpen && bounds) {
        if (!send({ type: "playback_stop", turn: active.turn, at_ms: now + bounds.lower - OUTPUT_GUARD_MS })) {
          active.timingLost = true;
        }
      } else {
        active.timingLost = true;
      }
      active.gateOpen = false;
      const duration = (now - active.started) / 1000;
      finished.current = window.setTimeout(() => {
        const completion: Completion = {
          type: "turn_end",
          turn: active.turn,
          text: transcript.current.slice(0, 6000),
          duration: Math.min(600, duration),
          latency_ms: latency.current,
          replay_valid: !active.timingLost,
        };
        active.end = completion;
        transcript.current = "";
        latency.current = null;
        setPhase("scoring");
        send(completion);
      }, PLAYBACK_DEBOUNCE_MS);
    },
  });

  async function openVoice() {
    if (voiceFetch.current || !voiceDesired.current) return;
    voiceFetch.current = true;
    setVoiceStarting(true);
    try {
      if (!navigator.mediaDevices) throw new Error("Open the dashboard on localhost to use your microphone.");
      const { signedUrl } = await request<{ signedUrl: string }>("/signed-url");
      if (voiceDesired.current) voice.startSession({ signedUrl, connectionType: "websocket" });
    } catch (error) {
      if (reconnectAttempts.current > 0 && voiceDesired.current) {
        scheduleReconnect();
      } else {
        voiceDesired.current = false;
        setVoiceStarting(false);
        setVoiceError(error instanceof Error ? error.message : "The voice session could not start.");
      }
    } finally {
      voiceFetch.current = false;
    }
  }

  function scheduleReconnect() {
    if (reconnectTimer.current !== undefined) return;
    if (reconnectAttempts.current >= MAX_RECONNECTS) {
      voiceDesired.current = false;
      setVoiceStarting(false);
      setVoiceError("The voice connection could not be restored. Connect again to continue the lesson.");
      return;
    }
    const attempt = ++reconnectAttempts.current;
    setVoiceStarting(true);
    setVoiceError("Voice connection dropped. Reconnecting…");
    reconnectTimer.current = window.setTimeout(() => {
      reconnectTimer.current = undefined;
      void openVoice();
    }, attempt * 1000);
  }

  const voiceStatus = voice.status;
  const sendUpdate = voice.sendContextualUpdate;
  const context = snapshot?.context;
  const applyKey = channel && snapshot ? `${channel}:${snapshot.turn}:${context}` : "";
  const ready = voiceStatus === "connected" && phase === "idle" && !!applyKey && applied === applyKey;

  useEffect(() => {
    if (!context || !applyKey || voiceStatus !== "connected" || phase !== "idle" || applied === applyKey) return;
    sendUpdate(context);
    setApplied(applyKey);
  }, [applied, applyKey, context, phase, sendUpdate, voiceStatus]);

  useEffect(() => {
    sessionId.current ||= crypto.randomUUID();
    const url = endpoint("/ws");
    url.protocol = "ws:";
    url.searchParams.set("session_id", sessionId.current);
    let reconnect: number | undefined;
    let stopped = false;
    let attempt = 0;
    let generation = 0;

    function connect() {
      const connection = new WebSocket(url);
      socket.current = connection;
      let first = true;
      let requestedAt = -1;

      function syncClock() {
        requestedAt = performance.now();
        send({ type: "clock_sync", client_ms: requestedAt });
      }

      connection.onmessage = (message) => {
        if (stopped || socket.current !== connection) return;
        const event: Snapshot | ClockSync | { type: "error"; message: string } = JSON.parse(message.data);
        if (event.type === "clock_sync") {
          const receivedAt = performance.now();
          if (event.client_ms === requestedAt && receivedAt - requestedAt <= MAX_CLOCK_RTT_MS) {
            clock.current = { lower: event.server_ms - receivedAt, upper: event.server_ms - requestedAt };
          }
          return;
        }
        if (event.type === "error") {
          setSignalError(event.message);
          return;
        }
        const active = playback.current;
        if (active && event.turn !== active.turn) {
          playback.current = null;
          setPhase("idle");
        }
        if (event.acknowledged) {
          if (active?.end?.type === "cancel" && !event.playing) {
            playback.current = null;
            setPhase("idle");
          }
          setPhase((current) => current === "resetting" ? "idle" : current);
        }
        snapshotRef.current = event;
        setSnapshot(event);

        if (first) {
          first = false;
          attempt = 0;
          setChannel(++generation);
          setSignalError("");
          syncClock();
          if (active?.turn === event.turn) {
            if (active.end?.type !== "cancel") send({ type: "playback", turn: active.turn });
            if (active.end) send(active.end);
          }
          setPhase((current) => current === "resetting" ? "idle" : current);
        }
      };

      connection.onclose = () => {
        if (stopped) return;
        socket.current = null;
        clock.current = null;
        if (playback.current) {
          playback.current.gateOpen = false;
          playback.current.timingLost = true;
        }
        setChannel(0);
        setApplied("");
        setSignalError("Signal connection lost. Reconnecting…");
        reconnect = window.setTimeout(connect, Math.min(5000, 500 * 2 ** attempt++));
      };
    }

    connect();
    return () => {
      stopped = true;
      window.clearTimeout(reconnect);
      window.clearTimeout(reconnectTimer.current);
      reconnectTimer.current = undefined;
      window.clearTimeout(finished.current);
      window.clearTimeout(responseTimer.current);
      voiceDesired.current = false;
      socket.current?.close();
    };
  }, [send]);

  function connectVoice() {
    if (!channel) return;
    reconnectAttempts.current = 0;
    voiceDesired.current = true;
    setVoiceError("");
    void openVoice();
  }

  function disconnectVoice() {
    voiceDesired.current = false;
    setVoiceStarting(false);
    setVoiceError("");
    window.clearTimeout(reconnectTimer.current);
    reconnectTimer.current = undefined;
    voice.endSession();
  }

  function next() {
    if (!ready || requestTime.current !== null) return;
    setVoiceError("");
    latency.current = null;
    requestTime.current = performance.now();
    setPhase("waiting");
    voice.sendUserMessage("continue");
    responseTimer.current = window.setTimeout(() => {
      clearReplyTimer();
      setPhase("idle");
      setVoiceError("No tutor audio arrived in 30 seconds. Try Next again.");
    }, RESPONSE_TIMEOUT_MS);
  }

  function control(command: Command) {
    if (command.type === "source" || command.type === "reset") {
      if (phase !== "idle") return;
      if (send(command)) {
        setSignalError("");
        setPhase("resetting");
      }
      return;
    }
    send(command);
  }

  return {
    snapshot, phase, ready, signalConnected: !!channel, signalError, voiceError,
    voiceConnected: voiceStatus === "connected", voiceStarting,
    connectVoice, disconnectVoice, next, control,
  };
}
