// web/components/challenge-form.tsx
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type SyntheticEvent } from "react";

import { api, ApiError, type ChallengeRequest, type Difficulty } from "../lib/api";
import { INPUT, PRIMARY_BUTTON, SMALL_BUTTON } from "../lib/styles";
import { useCurrentUser } from "../lib/use-current-user";
import { Logo } from "./logo";

const QUESTION_COUNTS = [5, 10, 15, 20];

const DIFFICULTIES: { value: Difficulty; label: string }[] = [
  { value: "easy", label: "Easy" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Hard" },
];

const TIMERS = [
  { seconds: 60, label: "1 minute" },
  { seconds: 120, label: "2 minutes" },
  { seconds: 300, label: "5 minutes" },
  { seconds: 600, label: "10 minutes" },
  { seconds: 900, label: "15 minutes" },
  { seconds: 1800, label: "30 minutes" },
];

export function ChallengeForm() {
  const router = useRouter();
  const [user] = useCurrentUser();

  const [topic, setTopic] = useState("");
  const [questionCount, setQuestionCount] = useState(10);
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [seconds, setSeconds] = useState(300);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Only logged-in people can create challenges
  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }

    const cleanTopic = topic.trim();
    if (cleanTopic.length < 3) {
      setError("Tell the AI what the challenge is about, in at least 3 characters.");
      return;
    }
    if (cleanTopic.length > 200) {
      setError("Keep the topic to 200 characters or fewer.");
      return;
    }

    const request: ChallengeRequest = {
      topic: cleanTopic,
      question_count: questionCount,
      difficulty,
      duration_seconds: seconds,
    };

    setBusy(true);
    setError(null);
    try {
      await api("/challenges/generate", { method: "POST", body: request });
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  // Show nothing until we know the person is logged in
  if (user === "loading" || user === null) {
    return null;
  }

  return (
    <>
      <header className="mx-auto flex w-full max-w-xl items-center justify-between px-4 py-5">
        <Link href="/" aria-label="Arena home">
          <Logo />
        </Link>
        <Link href="/" className={SMALL_BUTTON}>
          Cancel
        </Link>
      </header>

      <main className="mx-auto w-full max-w-xl flex-1 px-4 pb-16">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Create a challenge</h1>
        <p className="mt-1 text-sm text-muted">
          Tell the AI the topic. It writes the questions and keeps the answers secret from everyone,
          including you, so you can compete too.
        </p>

        <form
          onSubmit={handleSubmit}
          onChange={() => setError(null)}
          noValidate
          className="mt-6 flex flex-col gap-5 rounded-2xl border border-line bg-panel p-5 sm:p-6"
        >
          <div className="flex flex-col gap-1.5">
            <label htmlFor="topic" className="text-sm font-medium text-ink">
              Topic
            </label>
            <textarea
              id="topic"
              rows={3}
              maxLength={200}
              placeholder="Fractions for grade 6"
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
              disabled={busy}
              className={`resize-y py-2.5 ${INPUT}`}
            />
            <p className="text-xs text-muted">
              Add details for better questions, like the grade or the chapter.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="count" className="text-sm font-medium text-ink">
                Questions
              </label>
              <select
                id="count"
                value={questionCount}
                onChange={(event) => setQuestionCount(Number(event.target.value))}
                disabled={busy}
                className={`h-11 ${INPUT}`}
              >
                {QUESTION_COUNTS.map((count) => (
                  <option key={count} value={count}>
                    {count} questions
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="difficulty" className="text-sm font-medium text-ink">
                Difficulty
              </label>
              <select
                id="difficulty"
                value={difficulty}
                onChange={(event) => setDifficulty(event.target.value as Difficulty)}
                disabled={busy}
                className={`h-11 ${INPUT}`}
              >
                {DIFFICULTIES.map((level) => (
                  <option key={level.value} value={level.value}>
                    {level.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="timer" className="text-sm font-medium text-ink">
                Timer
              </label>
              <select
                id="timer"
                value={seconds}
                onChange={(event) => setSeconds(Number(event.target.value))}
                disabled={busy}
                className={`h-11 ${INPUT}`}
              >
                {TIMERS.map((timer) => (
                  <option key={timer.seconds} value={timer.seconds}>
                    {timer.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
              {error}
            </p>
          )}

          {busy && (
            <p role="status" className="rounded-lg border border-line bg-field px-3 py-2 text-sm text-muted">
              The AI is writing your questions and double-checking the answers. This can take up to a minute.
            </p>
          )}

          <button type="submit" aria-busy={busy} className={PRIMARY_BUTTON}>
            {busy ? "Writing your questions…" : "Generate challenge"}
          </button>
        </form>
      </main>
    </>
  );
}