"use client";

import { useCallback, useEffect, useRef, useState } from "react";

type TurnState = Record<string, unknown>;

type TurnResponse = {
  state: TurnState;
  output: string;
  game_over: boolean;
  score: number;
  moves: number;
  error?: string;
};

const STORAGE_KEY = "dungeon:state:v1";
const TRANSCRIPT_KEY = "dungeon:transcript:v1";

export default function Home() {
  const [transcript, setTranscript] = useState<string>("");
  const [command, setCommand] = useState("");
  const [busy, setBusy] = useState(false);
  const [meta, setMeta] = useState<{ score: number; moves: number; gameOver: boolean }>({
    score: 0,
    moves: 0,
    gameOver: false,
  });
  const stateRef = useRef<TurnState | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const bootedRef = useRef(false);

  const append = useCallback((text: string) => {
    setTranscript((prev) => {
      const next = prev + text;
      try {
        localStorage.setItem(TRANSCRIPT_KEY, next);
      } catch {}
      return next;
    });
  }, []);

  const sendTurn = useCallback(
    async (cmd: string) => {
      setBusy(true);
      try {
        const res = await fetch("/api/python", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ state: stateRef.current, command: cmd }),
        });
        const data = (await res.json()) as TurnResponse;
        if (data.error) {
          append(`\n[error: ${data.error}]\n`);
          return;
        }
        stateRef.current = data.state;
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(data.state));
        } catch {}
        append(data.output);
        setMeta({ score: data.score, moves: data.moves, gameOver: data.game_over });
      } catch (e) {
        append(`\n[network error: ${String(e)}]\n`);
      } finally {
        setBusy(false);
        requestAnimationFrame(() => inputRef.current?.focus());
      }
    },
    [append],
  );

  useEffect(() => {
    if (bootedRef.current) return;
    bootedRef.current = true;

    let saved: TurnState | null = null;
    let savedTranscript = "";
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) saved = JSON.parse(raw) as TurnState;
      savedTranscript = localStorage.getItem(TRANSCRIPT_KEY) || "";
    } catch {}

    if (saved) {
      stateRef.current = saved;
      setTranscript(savedTranscript);
      setMeta({
        score: Number(saved.score) || 0,
        moves: Number(saved.moves) || 0,
        gameOver: Boolean(saved.game_over),
      });
    } else {
      void sendTurn("");
    }
  }, [sendTurn]);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [transcript]);

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cmd = command.trim();
    if (!cmd || busy) return;
    append(`\n> ${cmd}\n`);
    setCommand("");
    void sendTurn(cmd);
  };

  const onReset = () => {
    if (!confirm("Start a fresh game? This wipes your current save.")) return;
    try {
      localStorage.removeItem(STORAGE_KEY);
      localStorage.removeItem(TRANSCRIPT_KEY);
    } catch {}
    stateRef.current = null;
    setTranscript("");
    setMeta({ score: 0, moves: 0, gameOver: false });
    void sendTurn("");
  };

  return (
    <div className="min-h-dvh flex flex-col bg-black text-emerald-200 font-mono">
      <header className="flex items-center justify-between border-b border-emerald-900/40 px-4 py-2 text-xs text-emerald-400/70">
        <span>dungeon.brightpathtechnology.io</span>
        <span className="flex gap-4">
          <span>score {meta.score}</span>
          <span>moves {meta.moves}</span>
          {meta.gameOver && <span className="text-amber-400">game over</span>}
          <button
            type="button"
            onClick={onReset}
            className="text-emerald-300 hover:text-emerald-100 underline-offset-2 hover:underline"
          >
            reset
          </button>
        </span>
      </header>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-4 py-3 whitespace-pre-wrap text-sm leading-relaxed"
      >
        {transcript}
        {busy && <span className="text-emerald-500/60">…</span>}
      </div>

      <form onSubmit={onSubmit} className="border-t border-emerald-900/40 px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="text-emerald-500">&gt;</span>
          <input
            ref={inputRef}
            autoFocus
            value={command}
            onChange={(e) => setCommand(e.target.value)}
            disabled={busy}
            spellCheck={false}
            autoComplete="off"
            className="flex-1 bg-transparent outline-none text-emerald-100 placeholder:text-emerald-700"
            placeholder={busy ? "thinking…" : "type a command (e.g. LOOK, OPEN MAILBOX, HELP)"}
          />
        </div>
      </form>
    </div>
  );
}
