"use client";

import { useConversation } from "@elevenlabs/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Command, Completion, endpoint, Phase, request, Snapshot } from "./protocol";

const PLAYBACK_DEBOUNCE_MS = 700;
const RESPONSE_TIMEOUT_MS = 30000;
const MAX_RECONNECTS = 3;

type Playback = { turn: number; started: number; end?: Completion | { type: "cancel"; turn: number } };

export function useTutor() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [channel, setChannel] = useState(0);
  const [phase, setPhase] = useState<Phase>("idle");
  const [voiceStarting, setVoiceStarting] = useState(false);
  const [signalError, setSignalError] = useState("");
  const [voiceError, setVoiceError] = useState("");
  const [applied, setApplied] = useState("");

  const socket = useRef<WebSocket | null>(null);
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
      window.clearTimeout(finished.current);
      clearReplyTimer();
      transcript.current = "";
      latency.current = null;
      const active = playback.current;
      if (active && !active.end) {
        active.end = { type: "cancel", turn: active.turn };
        send(active.end);
      }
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
    onModeChange: ({ mode }) => {
      window.clearTimeout(finished.current);
      if (mode === "speaking") {
        clearReplyTimer();
        if (!playback.current) {
          const turn = snapshotRef.current?.turn;
          if (turn === undefined) return;
          playback.current = { turn, started: performance.now() };
          send({ type: "playback", turn });
        }
        setPhase("playing");
        return;
      }

      const active = playback.current;
      if (!active || active.end) return;
      const duration = (performance.now() - active.started) / 1000;
      finished.current = window.setTimeout(() => {
        const completion: Completion = {
          type: "turn_end",
          turn: active.turn,
          text: transcript.current.slice(0, 6000),
          duration: Math.min(600, duration),
          latency_ms: latency.current,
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

      connection.onmessage = (message) => {
        const event: Snapshot | { type: "error"; message: string } = JSON.parse(message.data);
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
          if (active?.end?.type === "cancel" && !event.playing) playback.current = null;
          setPhase((current) => current === "resetting" ? "idle" : current);
        }
        snapshotRef.current = event;
        setSnapshot(event);

        if (first) {
          first = false;
          attempt = 0;
          setChannel(++generation);
          setSignalError("");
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
