"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Logo } from "../components/logo";
import { api, type ChallengeSummary } from "../lib/api";
import { PRIMARY_BUTTON, SECONDARY_BUTTON, SMALL_BUTTON } from "../lib/styles";
import { useCurrentUser } from "../lib/use-current-user";

function formatTimer(seconds: number): string {
  if (seconds < 60) {
    return `${seconds} sec`;
  }
  return `${Math.round(seconds / 60)} min`;
}

export default function HomePage() {
  const [user, setUser] = useCurrentUser();
  // null while loading, "error" if the list couldn't be fetched
  const [challenges, setChallenges] = useState<ChallengeSummary[] | null | "error">(null);

  const loggedIn = user !== "loading" && user !== null;
  const userId = loggedIn ? user.id : null;

  useEffect(() => {
    if (!userId) {
      return;
    }
    let cancelled = false;
    api<ChallengeSummary[]>("/challenges/mine")
      .then((list) => {
        if (!cancelled) setChallenges(list);
      })
      .catch(() => {
        if (!cancelled) setChallenges("error");
      });
    return () => {
      cancelled = true;
    };
  }, [userId]);

  async function handleLogout() {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
      setChallenges(null);
    }
  }

  return (
    <>
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-5">
        <Logo />
        {loggedIn && (
          <div className="flex items-center gap-3">
            <span className="hidden text-sm text-muted sm:inline">{user.username}</span>
            <button type="button" onClick={handleLogout} className={SMALL_BUTTON}>
              Log out
            </button>
          </div>
        )}
      </header>

      {user === null && (
        <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center px-4 pb-24 text-center">
          <p className="text-sm font-medium text-gold">Live challenges</p>
          <h1 className="mt-3 max-w-2xl text-balance text-4xl font-semibold tracking-tight text-ink sm:text-5xl">
            Challenge anyone. Prove it live.
          </h1>
          <p className="mt-4 max-w-xl text-base text-muted">
            Create a challenge, invite friends or strangers, race the timer, and see who tops the ranking.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/signup" className={PRIMARY_BUTTON}>
              Create account
            </Link>
            <Link href="/login" className={SECONDARY_BUTTON}>
              Log in
            </Link>
          </div>
        </main>
      )}

      {loggedIn && (
        <main className="mx-auto w-full max-w-3xl flex-1 px-4 pb-16 pt-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-2xl font-semibold tracking-tight text-ink">Your challenges</h1>
            <Link href="/challenges/new" className={PRIMARY_BUTTON}>
              Create challenge
            </Link>
          </div>

          {challenges === "error" && (
            <p role="alert" className="mt-6 rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
              Couldn&apos;t load your challenges. Check that the API is running, then refresh the page.
            </p>
          )}

          {Array.isArray(challenges) && challenges.length === 0 && (
            <div className="mt-6 rounded-2xl border border-line bg-panel p-8 text-center">
              <h2 className="text-lg font-semibold text-ink">Create your first challenge</h2>
              <p className="mt-1 text-sm text-muted">
                Write a few questions, set a timer, and you&apos;re ready to compete.
              </p>
            </div>
          )}

          {Array.isArray(challenges) && challenges.length > 0 && (
            <ul className="mt-6 flex flex-col gap-3">
              {challenges.map((challenge) => (
                <li
                  key={challenge.id}
                  className="flex items-center justify-between gap-4 rounded-2xl border border-line bg-panel p-5"
                >
                  <div className="min-w-0 flex-1">
                    <h2 className="truncate text-base font-semibold text-ink">{challenge.title}</h2>
                    <p className="mt-1 text-sm text-muted">
                      {challenge.question_count} {challenge.question_count === 1 ? "question" : "questions"}
                      {" · "}
                      {formatTimer(challenge.duration_seconds)}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-xs text-muted">Join code</p>
                    <p className="font-mono text-lg font-semibold tracking-widest text-accent">
                      {challenge.join_code}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </main>
      )}
    </>
  );
}