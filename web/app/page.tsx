"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Logo } from "../components/logo";
import { api, type User } from "../lib/api";

const PRIMARY_BUTTON =
  "inline-flex h-11 items-center justify-center rounded-lg bg-primary px-5 text-sm font-semibold text-white " +
  "outline-none transition hover:bg-primary-hover focus-visible:ring-2 focus-visible:ring-focus " +
  "focus-visible:ring-offset-2 focus-visible:ring-offset-night";

const SECONDARY_BUTTON =
  "inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-5 text-sm font-semibold text-ink " +
  "outline-none transition hover:bg-panel focus-visible:ring-2 focus-visible:ring-focus " +
  "focus-visible:ring-offset-2 focus-visible:ring-offset-night";

export default function HomePage() {
  // "loading" until we know whether someone is logged in
  const [user, setUser] = useState<User | null | "loading">("loading");

  useEffect(() => {
    let cancelled = false;
    api<User>("/auth/me")
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) setUser(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleLogout() {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
    }
  }

  const loggedIn = user !== "loading" && user !== null;

  return (
    <>
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-5">
        <Logo />
        {loggedIn && (
          <button type="button" onClick={handleLogout} className={SECONDARY_BUTTON}>
            Log out
          </button>
        )}
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center px-4 pb-24 text-center">
        <p className="text-sm font-medium text-gold">Live challenges</p>
        <h1 className="mt-3 max-w-2xl text-balance text-4xl font-semibold tracking-tight text-ink sm:text-5xl">
          Challenge anyone. Prove it live.
        </h1>
        <p className="mt-4 max-w-xl text-base text-muted">
          Create a challenge, invite friends or strangers, race the timer, and see who tops the ranking.
        </p>

        <div className="mt-8 flex min-h-11 flex-wrap items-center justify-center gap-3">
          {user === null && (
            <>
              <Link href="/signup" className={PRIMARY_BUTTON}>
                Create account
              </Link>
              <Link href="/login" className={SECONDARY_BUTTON}>
                Log in
              </Link>
            </>
          )}
          {loggedIn && (
            <p className="rounded-lg border border-line bg-panel px-5 py-3 text-sm text-ink">
              You&apos;re in, <span className="font-semibold text-accent">{user.username}</span>. Creating
              challenges comes next.
            </p>
          )}
        </div>
      </main>
    </>
  );
}