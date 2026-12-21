// web/components/lobby.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ApiError, type Lobby as LobbyState } from "../lib/api";
import { BRAND } from "../lib/brand";
import { describeChallenge, formatClock, nameOf, ordinal } from "../lib/format";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, SMALL_BUTTON, SMALL_PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { Game } from "./game";
import { Logo } from "./logo";
import { PointsChip } from "./points-chip";
import { Results } from "./results";
import { Voice } from "./voice";

// What each place wins or loses, or why this one is just for fun
function PointsLine({ lobby }: { lobby: LobbyState }) {
  if (!lobby.points_on) {
    return lobby.points_note ? <p className="mt-3 text-sm text-graphite">{lobby.points_note}</p> : null;
  }
  return (
    <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-graphite">
      <span className="font-medium text-ink">Points in {lobby.field_name}</span>
      {lobby.points_by_place.map((points, index) => (
        <span key={index} className="inline-flex items-center gap-1.5">
          {ordinal(index + 1)}
          <PointsChip points={points} size="sm" />
        </span>
      ))}
    </div>
  );
}

// How often we ask the API "has anything changed?"
const REFRESH_EVERY_MS = 2000;
// The clock turns red when this many seconds are left
const HURRY_SECONDS = 10;

function StatusLine({ finished, live }: { finished: boolean; live: boolean }) {
  if (live) {
    return (
      <p className="inline-flex items-center gap-2 text-sm font-medium text-live">
        <span className="h-2 w-2 animate-pulse rounded-full bg-live" />
        Live now
      </p>
    );
  }
  return <p className="text-sm text-graphite">{finished ? "Final result" : "Waiting room"}</p>;
}

export function Lobby() {
  const router = useRouter();
  const code = (useSearchParams().get("code") ?? "").toUpperCase();

  const [lobby, setLobby] = useState<LobbyState | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  // The username being invited right now
  const [inviting, setInviting] = useState<string | null>(null);
  // The moment the timer hits zero, on this device's clock
  const [endsAt, setEndsAt] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());

  function show(state: LobbyState) {
    const rightNow = Date.now();
    setLobby(state);
    setNow(rightNow);
    setEndsAt(state.seconds_left === null ? null : rightNow + state.seconds_left * 1000);
  }

  // Join (if needed), then keep the room fresh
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
        // A wrong code or a closed room won't fix itself, so stop asking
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

  // Tick the countdown while the challenge is live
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

  async function handleInvite(username: string) {
    if (inviting !== null) {
      return;
    }
    setInviting(username);
    try {
      show(await api<LobbyState>(`/play/${code}/invite`, { method: "POST", body: { username } }));
      setProblem(null);
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setInviting(null);
    }
  }

  const secondsLeft = endsAt === null ? null : Math.max(0, Math.ceil((endsAt - now) / 1000));
  const finished = lobby !== null && (lobby.status === "finished" || secondsLeft === 0);
  const live = lobby !== null && lobby.status === "live" && !finished;
  const waiting = lobby !== null && lobby.status === "draft";
  const hostName = lobby ? lobby.host_name || lobby.host : "";
  // The people in the room, for showing photos in the voice call
  const people = lobby ? lobby.players : [];
  const hurry = secondsLeft !== null && secondsLeft <= HURRY_SECONDS;

  return (
    <>
      <header className="safe-top">
        <div className="mx-auto flex h-16 w-full max-w-3xl items-center justify-between px-5 sm:px-8">
          <Link
            href="/"
            aria-label={`${BRAND.name} home`}
            className="rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
          >
            <Logo />
          </Link>
          <Link href="/" className={TEXT_BUTTON}>
            Leave
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-5 pb-20 pt-6 sm:px-8">
        {!code && (
          <p role="alert" className={ALERT}>
            This link isn&apos;t complete. Go back to the home page and open the challenge from there.
          </p>
        )}

        {problem && (
          <p role="alert" className={`mb-6 ${ALERT}`}>
            {problem}
          </p>
        )}

        {code && !lobby && !problem && <p className="text-sm text-graphite">Opening the room…</p>}

        {lobby && (
          <>
            <StatusLine finished={finished} live={live} />
            <h1 dir="auto" className={`${HEADLINE} mt-3 w-fit max-w-full text-balance break-words text-4xl sm:text-5xl`}>
              {lobby.title}
            </h1>
            <p className="mt-4 text-[15px] text-graphite">
              {describeChallenge(lobby.question_count, lobby.duration_seconds)}
              {lobby.level > 0 && `, level ${lobby.level} of 10`}. Hosted by <bdi>{hostName}</bdi>.
            </p>
            {!finished && <PointsLine lobby={lobby} />}

            {waiting && lobby.is_host && (
              <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-5">
                <button type="button" onClick={handleStart} aria-busy={starting} className={BIG_PRIMARY_BUTTON}>
                  {starting ? "Starting…" : "Start challenge"}
                </button>
                <p className="text-sm text-graphite">
                  Everyone gets the same questions and the same clock.
                  {lobby.level > 0 && " None of you has seen them before."}
                </p>
              </div>
            )}

            {waiting && !lobby.is_host && (
              <p role="status" className="mt-8 inline-flex items-center gap-3 text-[15px] text-ink">
                <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-ink" />
                <span>
                  Waiting for <bdi>{hostName}</bdi> to start the challenge.
                </span>
              </p>
            )}

            {waiting && (
              <Voice key="lobby" code={code} people={people} hint="Talk while everyone joins." className="mt-10" />
            )}

            {live && secondsLeft !== null && (
              <>
                <div className="top-safe sticky z-20 -mx-5 mt-8 border-b border-rule bg-paper/95 px-5 pb-4 pt-3 backdrop-blur sm:-mx-8 sm:px-8">
                  <div className="flex items-end justify-between gap-4">
                    <span className="pb-1 text-sm text-graphite">Time left</span>
                    <span
                      className={`font-display text-6xl font-bold leading-[0.85] tabular-nums sm:text-7xl ${
                        hurry ? "text-live" : "text-ink"
                      }`}
                    >
                      {formatClock(secondsLeft)}
                    </span>
                  </div>
                  <div className="mt-3 h-1 overflow-hidden rounded-full bg-line">
                    <div
                      className={`h-full rounded-full transition-[width] duration-300 ${hurry ? "bg-live" : "bg-brand"}`}
                      style={{ width: `${Math.min(100, (secondsLeft / Math.max(1, lobby.duration_seconds)) * 100)}%` }}
                    />
                  </div>
                </div>
                <Game code={code} players={lobby.players} questionCount={lobby.question_count} you={lobby.you} />
              </>
            )}

            {finished && (
              <Results
                code={code}
                you={lobby.you}
                between={<Voice key="results" code={code} people={people} hint="Talk about how it went." />}
              />
            )}

            {waiting && (
              <section aria-labelledby="players-title" className="mt-14">
                <h2 id="players-title" className="text-lg font-semibold text-ink">
                  Players <span className="font-normal text-graphite">{lobby.players.length}</span>
                </h2>
                <ul className="mt-4 border-t border-rule">
                  {lobby.players.map((player) => (
                    <li key={player.username} className="flex items-center gap-4 border-b border-rule py-3">
                      <Avatar name={nameOf(player)} username={player.username} avatarUrl={player.avatar_url} size="md" />
                      <span className="flex min-w-0 flex-1 text-[15px] font-medium text-ink">
                        <span dir="auto" className="min-w-0 truncate">
                          {nameOf(player)}
                        </span>
                        {player.username === lobby.you && (
                          <span className="ms-1 shrink-0 font-normal text-graphite">(you)</span>
                        )}
                      </span>
                      {player.username === lobby.host && <span className="text-sm text-graphite">Host</span>}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {waiting && lobby.is_host && (
              <section aria-labelledby="invite-title" className="mt-14">
                <h2 id="invite-title" className="text-lg font-semibold text-ink">
                  Invite your connections
                </h2>
                {lobby.invitable.length === 0 ? (
                  <p className="mt-3 text-[15px] text-graphite">
                    You don&apos;t have any connections yet.{" "}
                    <Link href="/people" className="font-semibold text-link underline underline-offset-4">
                      Find people
                    </Link>{" "}
                    to connect with, then come back and invite them.
                  </p>
                ) : (
                  <ul className="mt-4 border-t border-rule">
                    {lobby.invitable.map((person) => (
                      <li key={person.username} className="flex items-center gap-4 border-b border-rule py-3">
                        <Avatar name={nameOf(person)} username={person.username} avatarUrl={person.avatar_url} size="md" />
                        <span className="min-w-0 flex-1">
                          <span dir="auto" className="block w-fit max-w-full truncate text-[15px] font-medium text-ink">
                            {nameOf(person)}
                          </span>
                          {person.online ? (
                            <span className="block truncate text-sm text-good">Online now</span>
                          ) : (
                            <span className="block truncate text-sm text-graphite">@{person.username}</span>
                          )}
                        </span>
                        <span className="flex shrink-0 items-center gap-3" aria-busy={inviting === person.username}>
                          {person.state === "joined" && <span className="text-sm font-medium text-ink">Joined</span>}
                          {person.state === "invited" && <span className="text-sm text-graphite">Invited</span>}
                          {person.state === "declined" && <span className="text-sm text-graphite">Declined</span>}
                          {person.state === "none" && (
                            <button
                              type="button"
                              onClick={() => handleInvite(person.username)}
                              className={SMALL_PRIMARY_BUTTON}
                            >
                              Invite
                            </button>
                          )}
                          {person.state === "declined" && (
                            <button type="button" onClick={() => handleInvite(person.username)} className={SMALL_BUTTON}>
                              Invite again
                            </button>
                          )}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            )}

          </>
        )}
      </main>
    </>
  );
}
