// web/components/lobby.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ApiError, type Lobby as LobbyState } from "../lib/api";
import { PRIMARY_BUTTON, SMALL_BUTTON } from "../lib/styles";
import { Logo } from "./logo";

// How often we ask the API "has anything changed?"
const REFRESH_EVERY_MS = 2000;

function formatClock(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}

export function Lobby() {
  const router = useRouter();
  const code = (useSearchParams().get("code") ?? "").toUpperCase();

  const [lobby, setLobby] = useState<LobbyState | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [copied, setCopied] = useState(false);
  // The moment the timer hits zero, on this device's clock
  const [endsAt, setEndsAt] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());

  function show(state: LobbyState) {
    const rightNow = Date.now();
    setLobby(state);
    setNow(rightNow);
    setEndsAt(state.seconds_left === null ? null : rightNow + state.seconds_left * 1000);
  }

  // Join (if needed), then keep the lobby fresh
  useEffect(() => {
    if (!code) {
      return;
    }
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function refresh(first: boolean) {
      try {
        const state = first
          ? await api<LobbyState>("/play/join", { method: "POST", body: { code } })
          : await api<LobbyState>(`/play/${code}`);
        if (cancelled) return;
        show(state);
        setProblem(null);
        if (state.status === "finished") return;
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        // A wrong code or a closed lobby won't fix itself, so stop asking
        if (err instanceof ApiError && err.status >= 400 && err.status < 500) {
          setProblem(err.message);
          return;
        }
        setProblem("Lost the connection. Trying again…");
      }
      timer = setTimeout(() => refresh(false), REFRESH_EVERY_MS);
    }

    refresh(true);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [code, router]);

  // Tick the countdown once a second while the challenge is live
  useEffect(() => {
    if (endsAt === null) {
      return;
    }
    const ticker = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(ticker);
  }, [endsAt]);

  async function handleStart() {
    if (starting) {
      return;
    }
    setStarting(true);
    try {
      show(await api<LobbyState>(`/play/${code}/start`, { method: "POST" }));
      setProblem(null);
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setStarting(false);
    }
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}/play?code=${code}`);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setProblem("Couldn't copy the link. Share the code instead.");
    }
  }

  const secondsLeft = endsAt === null ? null : Math.max(0, Math.ceil((endsAt - now) / 1000));
  const finished = lobby !== null && (lobby.status === "finished" || secondsLeft === 0);
  const live = lobby !== null && lobby.status === "live" && !finished;

  return (
    <>
      <header className="mx-auto flex w-full max-w-xl items-center justify-between px-4 py-5">
        <Link href="/" aria-label="Arena home">
          <Logo />
        </Link>
        <Link href="/" className={SMALL_BUTTON}>
          Leave
        </Link>
      </header>

      <main className="mx-auto w-full max-w-xl flex-1 px-4 pb-16">
        {!code && (
          <p role="alert" className="rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
            This link is missing its join code. Go back and enter the code.
          </p>
        )}

        {problem && (
          <p role="alert" className="mb-4 rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
            {problem}
          </p>
        )}

        {lobby && (
          <>
            <p className="text-sm font-medium text-gold">
              {finished ? "Finished" : live ? "Live now" : "Waiting room"}
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-ink">{lobby.title}</h1>
            <p className="mt-1 text-sm text-muted">
              {lobby.question_count} questions · {formatClock(lobby.duration_seconds)} on the clock · hosted by{" "}
              {lobby.host}
            </p>

            {lobby.status === "draft" && (
              <section className="mt-6 rounded-2xl border border-line bg-panel p-5 text-center sm:p-6">
                <p className="text-sm text-muted">Share this code to invite people</p>
                <p className="mt-2 font-mono text-4xl font-semibold tracking-widest text-accent">
                  {lobby.join_code}
                </p>
                <button type="button" onClick={handleCopy} className={`mt-4 ${SMALL_BUTTON}`}>
                  {copied ? "Link copied" : "Copy invite link"}
                </button>
              </section>
            )}

            {live && secondsLeft !== null && (
              <section className="mt-6 rounded-2xl border border-line bg-panel p-5 text-center sm:p-6">
                <p className="text-sm text-muted">Time left</p>
                <p className="mt-2 font-mono text-5xl font-semibold text-ink" aria-live="off">
                  {formatClock(secondsLeft)}
                </p>
              </section>
            )}

            {finished && (
              <section className="mt-6 rounded-2xl border border-line bg-panel p-5 text-center sm:p-6">
                <p className="text-lg font-semibold text-ink">Time&apos;s up</p>
                <p className="mt-1 text-sm text-muted">This challenge has ended.</p>
              </section>
            )}

            <section className="mt-6">
              <h2 className="text-sm font-semibold text-ink">
                Players <span className="text-muted">({lobby.players.length})</span>
              </h2>
              <ul className="mt-3 flex flex-col gap-2">
                {lobby.players.map((player) => (
                  <li
                    key={player}
                    className="flex items-center justify-between rounded-lg border border-line bg-panel px-4 py-3 text-sm text-ink"
                  >
                    <span className="truncate">{player}</span>
                    {player === lobby.host && (
                      <span className="shrink-0 rounded-md bg-field px-2 py-1 text-xs font-medium text-gold">
                        Host
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </section>

            {lobby.status === "draft" && lobby.is_host && (
              <button
                type="button"
                onClick={handleStart}
                aria-busy={starting}
                className={`mt-6 w-full ${PRIMARY_BUTTON}`}
              >
                {starting ? "Starting…" : "Start challenge"}
              </button>
            )}

            {lobby.status === "draft" && !lobby.is_host && (
              <p role="status" className="mt-6 rounded-lg border border-line bg-field px-3 py-3 text-center text-sm text-muted">
                Waiting for {lobby.host} to start the challenge.
              </p>
            )}
          </>
        )}
      </main>
    </>
  );
}