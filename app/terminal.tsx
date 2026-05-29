"use client";

import { useEffect, useRef, useState } from "react";
import "@xterm/xterm/css/xterm.css";

type TurnState = Record<string, unknown>;

type TurnResponse = {
  state: TurnState;
  output: string;
  game_over: boolean;
  score: number;
  moves: number;
  error?: string;
};

const STORAGE_STATE = "dungeon:state:v1";
const STORAGE_TRANSCRIPT = "dungeon:transcript:v1";
const STORAGE_HISTORY = "dungeon:history:v1";
const PROMPT = "\x1b[38;5;120m> \x1b[0m";

function toCRLF(text: string) {
  return text.replace(/\r?\n/g, "\r\n");
}

export default function Terminal() {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [meta, setMeta] = useState({ score: 0, moves: 0, gameOver: false });
  const resetRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    let cancelled = false;
    let cleanup: (() => void) | null = null;

    (async () => {
      const [{ Terminal }, { FitAddon }] = await Promise.all([
        import("@xterm/xterm"),
        import("@xterm/addon-fit"),
      ]);
      if (cancelled || !hostRef.current) return;

      const term = new Terminal({
        fontFamily:
          'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace',
        fontSize: 14,
        lineHeight: 1.25,
        cursorBlink: true,
        cursorStyle: "block",
        convertEol: true,
        scrollback: 5000,
        theme: {
          background: "#000000",
          foreground: "#a7f3d0",
          cursor: "#86efac",
          cursorAccent: "#000000",
          selectionBackground: "#064e3b",
          black: "#000000",
          brightBlack: "#374151",
          red: "#fca5a5",
          brightRed: "#fecaca",
          green: "#86efac",
          brightGreen: "#bbf7d0",
          yellow: "#fcd34d",
          brightYellow: "#fde68a",
          blue: "#93c5fd",
          brightBlue: "#bfdbfe",
          magenta: "#f0abfc",
          brightMagenta: "#f5d0fe",
          cyan: "#67e8f9",
          brightCyan: "#a5f3fc",
          white: "#d1d5db",
          brightWhite: "#f9fafb",
        },
      });
      const fit = new FitAddon();
      term.loadAddon(fit);
      term.open(hostRef.current);
      fit.fit();
      term.focus();

      // Game state lives in refs, not React state (no re-render needed)
      let stateJson: TurnState | null = null;
      let transcript = "";
      let history: string[] = [];
      let historyIdx = -1;
      let buffer = "";
      let busy = false;

      try {
        const rawState = localStorage.getItem(STORAGE_STATE);
        const rawHist = localStorage.getItem(STORAGE_HISTORY);
        transcript = localStorage.getItem(STORAGE_TRANSCRIPT) || "";
        if (rawState) stateJson = JSON.parse(rawState);
        if (rawHist) history = JSON.parse(rawHist);
        historyIdx = history.length;
      } catch {}

      const writeOutput = (text: string) => {
        transcript += text;
        try {
          localStorage.setItem(STORAGE_TRANSCRIPT, transcript);
        } catch {}
        term.write(toCRLF(text));
      };

      const sendTurn = async (command: string) => {
        busy = true;
        try {
          const res = await fetch("/api/python", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ state: stateJson, command }),
          });
          const data = (await res.json()) as TurnResponse;
          if (data.error) {
            writeOutput(`\n[error: ${data.error}]\n`);
            return;
          }
          stateJson = data.state;
          try {
            localStorage.setItem(STORAGE_STATE, JSON.stringify(data.state));
          } catch {}
          writeOutput(data.output);
          setMeta({
            score: data.score,
            moves: data.moves,
            gameOver: data.game_over,
          });
        } catch (e) {
          writeOutput(`\n[network error: ${String(e)}]\n`);
        } finally {
          busy = false;
          term.write(PROMPT);
        }
      };

      const redrawInput = (next: string) => {
        // Erase current line back to col 0, write prompt + new buffer.
        term.write("\r\x1b[2K" + PROMPT + next);
        buffer = next;
      };

      // Boot: restore transcript or start a new game
      if (transcript && stateJson) {
        term.write(toCRLF(transcript));
        setMeta({
          score: Number(stateJson.score) || 0,
          moves: Number(stateJson.moves) || 0,
          gameOver: Boolean(stateJson.game_over),
        });
        term.write(PROMPT);
      } else {
        await sendTurn("");
      }

      const disposer = term.onData((data) => {
        if (busy) return;
        for (let i = 0; i < data.length; i++) {
          const ch = data[i];
          const code = ch.charCodeAt(0);

          // Escape sequences (arrow keys come as \x1b[A / B / C / D)
          if (ch === "\x1b" && data[i + 1] === "[") {
            const k = data[i + 2];
            i += 2;
            if (k === "A") {
              // up — older history
              if (history.length === 0) continue;
              historyIdx = Math.max(0, historyIdx - 1);
              redrawInput(history[historyIdx] || "");
            } else if (k === "B") {
              // down — newer history
              if (history.length === 0) continue;
              historyIdx = Math.min(history.length, historyIdx + 1);
              redrawInput(history[historyIdx] || "");
            }
            continue;
          }

          if (code === 13) {
            // Enter
            const cmd = buffer.trim();
            term.write("\r\n");
            if (!cmd) {
              term.write(PROMPT);
              continue;
            }
            transcript += `> ${cmd}\n`;
            try {
              localStorage.setItem(STORAGE_TRANSCRIPT, transcript);
            } catch {}
            history.push(cmd);
            // De-dup consecutive
            if (history.length >= 2 && history[history.length - 1] === history[history.length - 2]) {
              history.pop();
            }
            // Cap history at 200
            if (history.length > 200) history.shift();
            try {
              localStorage.setItem(STORAGE_HISTORY, JSON.stringify(history));
            } catch {}
            historyIdx = history.length;
            buffer = "";
            void sendTurn(cmd);
          } else if (code === 127 || code === 8) {
            // Backspace / DEL
            if (buffer.length > 0) {
              buffer = buffer.slice(0, -1);
              term.write("\b \b");
            }
          } else if (code === 21) {
            // Ctrl-U — clear line
            redrawInput("");
          } else if (code === 3) {
            // Ctrl-C — abandon current input
            term.write("^C\r\n" + PROMPT);
            buffer = "";
          } else if (code >= 32 && code < 127) {
            buffer += ch;
            term.write(ch);
          }
        }
      });

      const onResize = () => {
        try {
          fit.fit();
        } catch {}
      };
      window.addEventListener("resize", onResize);

      resetRef.current = () => {
        try {
          localStorage.removeItem(STORAGE_STATE);
          localStorage.removeItem(STORAGE_TRANSCRIPT);
          localStorage.removeItem(STORAGE_HISTORY);
        } catch {}
        stateJson = null;
        transcript = "";
        history = [];
        historyIdx = 0;
        buffer = "";
        term.reset();
        void sendTurn("");
      };

      cleanup = () => {
        window.removeEventListener("resize", onResize);
        disposer.dispose();
        term.dispose();
      };
    })();

    return () => {
      cancelled = true;
      cleanup?.();
      resetRef.current = null;
    };
  }, []);

  return (
    <div className="min-h-dvh flex flex-col bg-black text-emerald-200">
      <header className="flex items-center justify-between border-b border-emerald-900/40 px-4 py-2 font-mono text-xs text-emerald-400/70">
        <span>dungeon.brightpathtechnology.io</span>
        <span className="flex gap-4">
          <span>score {meta.score}</span>
          <span>moves {meta.moves}</span>
          {meta.gameOver && <span className="text-amber-400">game over</span>}
          <button
            type="button"
            onClick={() => {
              if (!resetRef.current) return;
              if (!confirm("Start a fresh game? This wipes your current save.")) return;
              resetRef.current();
            }}
            className="text-emerald-300 hover:text-emerald-100 underline-offset-2 hover:underline"
          >
            reset
          </button>
        </span>
      </header>
      <div ref={hostRef} className="flex-1 px-2 py-2 overflow-hidden" />
    </div>
  );
}
