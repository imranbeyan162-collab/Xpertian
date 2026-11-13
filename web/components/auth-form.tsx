"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type SyntheticEvent } from "react";

import { api, ApiError } from "../lib/api";
import { Logo } from "./logo";

type Mode = "signup" | "login";

const COPY = {
  signup: {
    title: "Create your account",
    subtitle: "Join the arena and start competing.",
    button: "Create account",
    busy: "Creating account…",
    switchText: "Already have an account?",
    switchLink: "Log in",
    switchHref: "/login",
  },
  login: {
    title: "Welcome back",
    subtitle: "Log in to keep competing.",
    button: "Log in",
    busy: "Logging in…",
    switchText: "New here?",
    switchLink: "Create an account",
    switchHref: "/signup",
  },
} as const;

const INPUT_CLASS =
  "h-11 w-full rounded-lg border border-line-strong bg-field px-3 text-sm text-ink " +
  "placeholder:text-muted outline-none transition focus:border-focus focus:ring-2 focus:ring-focus/40";

// The same rules the API enforces, checked early so people get a quick, clear message
function findProblem(mode: Mode, email: string, username: string, password: string): string | null {
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return "Enter a valid email address.";
  }
  if (mode === "signup") {
    if (!/^[a-zA-Z0-9_]{3,30}$/.test(username)) {
      return "Usernames are 3 to 30 characters: letters, numbers, and underscores.";
    }
    if (password.length < 8) {
      return "Use a password with at least 8 characters.";
    }
  }
  if (password.length === 0) {
    return "Enter your password.";
  }
  if (password.length > 128) {
    return "That password is too long. Use 128 characters or fewer.";
  }
  return null;
}

export function AuthForm({ mode }: { mode: Mode }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const copy = COPY[mode];

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }

    const cleanEmail = email.trim();
    const cleanUsername = username.trim();
    const problem = findProblem(mode, cleanEmail, cleanUsername, password);
    if (problem) {
      setError(problem);
      return;
    }

    setBusy(true);
    setError(null);
    try {
      if (mode === "signup") {
        await api("/auth/register", {
          method: "POST",
          body: { email: cleanEmail, username: cleanUsername, password },
        });
      }
      await api("/auth/login", {
        method: "POST",
        body: { email: cleanEmail, password },
      });
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  return (
    <main className="flex flex-1 items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex justify-center">
          <Link href="/" aria-label="Arena home">
            <Logo />
          </Link>
        </div>

        <div className="rounded-2xl border border-line bg-panel p-6 sm:p-8">
          <h1 className="text-xl font-semibold text-ink">{copy.title}</h1>
          <p className="mt-1 text-sm text-muted">{copy.subtitle}</p>

          <form onSubmit={handleSubmit} noValidate className="mt-6 flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-sm font-medium text-ink">
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="name@school.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className={INPUT_CLASS}
              />
            </div>

            {mode === "signup" && (
              <div className="flex flex-col gap-1.5">
                <label htmlFor="username" className="text-sm font-medium text-ink">
                  Username
                </label>
                <input
                  id="username"
                  type="text"
                  autoComplete="username"
                  placeholder="sara_99"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  className={INPUT_CLASS}
                />
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label htmlFor="password" className="text-sm font-medium text-ink">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete={mode === "signup" ? "new-password" : "current-password"}
                placeholder={mode === "signup" ? "At least 8 characters" : "Your password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className={INPUT_CLASS}
              />
            </div>

            {error && (
              <p role="alert" className="rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
                {error}
              </p>
            )}

            <button
              type="submit"
              aria-busy={busy}
              className="h-11 rounded-lg bg-primary text-sm font-semibold text-white outline-none transition hover:bg-primary-hover focus-visible:ring-2 focus-visible:ring-focus focus-visible:ring-offset-2 focus-visible:ring-offset-panel"
            >
              {busy ? copy.busy : copy.button}
            </button>
          </form>
        </div>

        <p className="mt-6 text-center text-sm text-muted">
          {copy.switchText}{" "}
          <Link href={copy.switchHref} className="font-medium text-accent hover:underline">
            {copy.switchLink}
          </Link>
        </p>
      </div>
    </main>
  );
}