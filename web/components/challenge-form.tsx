// web/components/challenge-form.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, type SyntheticEvent } from "react";

import { api, ApiError, type ChallengeRequest, type ChallengeSummary, type MyPoints, type Profile } from "../lib/api";
import { BRAND } from "../lib/brand";
import { isOpenField, TOPICS } from "../lib/fields";
import { firstName, nameOf } from "../lib/format";
import { describeLeftToday, describeLevel, MAX_APART } from "../lib/points";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, LABEL, TEXT_BUTTON } from "../lib/styles";
import { useCurrentUser } from "../lib/use-current-user";
import { Avatar } from "./avatar";
import { Logo } from "./logo";

// One of our own topics, by its key, or a topic you name yourself
const OWN = "own";
const OUR_MODES = TOPICS.map((topic) => ({ value: topic.key, label: topic.name }));
const ALL_MODES = [...OUR_MODES, { value: OWN, label: "Own topic" }];

const QUESTION_COUNTS = [3, 5, 10, 15, 20];

// Ideas people can tap to fill in the topic
const EXAMPLES = ["Number theory", "Combinatorics", "Probability", "Inequalities", "Calculus", "History of maths"];

// How many questions, as a row of buttons where exactly one is picked
function CountChoice({ value, onChange, disabled }: { value: number; onChange: (value: number) => void; disabled: boolean }) {
  return (
    <fieldset disabled={disabled} className="min-w-0">
      <legend className={LABEL}>Questions</legend>
      <div className="mt-3 flex flex-wrap gap-2">
        {QUESTION_COUNTS.map((count) => (
          <label key={count} className="cursor-pointer">
            <input
              type="radio"
              name="count"
              value={count}
              checked={value === count}
              onChange={() => onChange(count)}
              className="peer sr-only"
            />
            <span className="inline-flex h-10 min-w-12 items-center justify-center rounded-full border border-line px-4 text-sm font-medium text-ink transition-colors hover:border-line-strong peer-checked:border-brand peer-checked:bg-brand peer-checked:text-on-brand peer-focus-visible:ring-2 peer-focus-visible:ring-brand peer-focus-visible:ring-offset-2 peer-disabled:opacity-50">
              {count}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

// Your level in this topic, and what it means for the questions
function LevelNote({ field, topic, points }: { field: string; topic: string; points: MyPoints | null }) {
  if (!isOpenField(field)) {
    return (
      <p className="rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
        Your challenges are just for fun until you{" "}
        <Link href="/" className="font-semibold text-link underline underline-offset-4">
          move to mathematics
        </Link>
        .
      </p>
    );
  }
  const mine = points?.topics.find((one) => one.key === topic);
  return (
    <div className="rounded-xl bg-mist px-4 py-4 text-sm leading-relaxed text-ink">
      <p className="font-semibold" aria-busy={!mine}>
        {mine ? describeLevel(mine) : "Checking your level…"}
      </p>
      <p className="mt-1 text-graphite">
        Your points decide how hard the questions are and how long you get for each one. With friends, it&apos;s everyone&apos;s
        average. Points count for 2 to 10 players who are at most {MAX_APART} points apart.
      </p>
      {typeof mine?.left_today === "number" && <p className="mt-1 text-graphite">{describeLeftToday(mine.left_today)}</p>}
    </div>
  );
}

export function ChallengeForm() {
  const router = useRouter();
  const [user] = useCurrentUser();
  // Who you came to challenge, from the button on their profile
  const rival = (useSearchParams().get("with") ?? "").toLowerCase();
  const [friend, setFriend] = useState<Profile | null>(null);

  const [mode, setMode] = useState(OUR_MODES[0].value);
  // The AI writes your own topic, and it isn't switched on everywhere
  const [ownOpen, setOwnOpen] = useState(false);
  const [topic, setTopic] = useState("");
  const [questionCount, setQuestionCount] = useState(10);
  const [points, setPoints] = useState<MyPoints | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const own = mode === OWN;

  // Only logged-in people can create challenges
  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  useEffect(() => {
    let cancelled = false;
    api<MyPoints>("/points/me")
      .then((loaded) => {
        if (!cancelled) setPoints(loaded);
      })
      .catch(() => {
        // The waiting room shows the level too, so this can be left out
      });
    api<{ open: boolean }>("/challenges/own-topic")
      .then((answer) => {
        if (!cancelled) setOwnOpen(answer.open);
      })
      .catch(() => {
        // Then it stays hidden, and our own topics still work
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!rival) {
      return;
    }
    let cancelled = false;
    api<Profile>(`/people/u/${encodeURIComponent(rival)}`)
      .then((person) => {
        // Only connections can be invited
        if (!cancelled) setFriend(person.relation === "connected" ? person : null);
      })
      .catch(() => {
        // You can still make the challenge and invite people in the waiting room
      });
    return () => {
      cancelled = true;
    };
  }, [rival]);

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }
    const cleanTopic = topic.trim();
    if (own && cleanTopic.length < 2) {
      setError("Tell the AI what the challenge is about, in at least 2 characters.");
      return;
    }
    const request: ChallengeRequest = { topic: own ? cleanTopic : mode, question_count: questionCount };
    setBusy(true);
    setError(null);
    try {
      const made = await api<ChallengeSummary>(own ? "/challenges/generate" : "/challenges/from-bank", {
        method: "POST",
        body: request,
      });
      if (rival) {
        // If this doesn't work, the waiting room still has a button to invite them
        await api(`/play/${made.join_code}/invite`, { method: "POST", body: { username: rival } }).catch(() => {});
      }
      // Straight to the waiting room, to invite people and start
      router.push(`/play?code=${made.join_code}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  function switchMode(next: string) {
    if (!busy) {
      setMode(next);
      setError(null);
    }
  }

  // Show nothing until we know the person is logged in
  if (user === "loading" || user === null) {
    return null;
  }

  return (
    <>
      <header className="safe-top">
        <div className="mx-auto flex h-16 w-full max-w-2xl items-center justify-between px-5 sm:px-8">
          <Link
            href="/"
            aria-label={`${BRAND.name} home`}
            className="rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
          >
            <Logo />
          </Link>
          <Link href="/" className={TEXT_BUTTON}>
            Cancel
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-5 pb-20 pt-8 sm:px-8">
        <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>New challenge</h1>
        <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-graphite">
          The questions and answers stay hidden from everyone, you included, so you can play too.
        </p>

        {friend && (
          <div className="mt-8 flex items-center gap-3">
            <Avatar name={nameOf(friend)} username={friend.username} avatarUrl={friend.avatar_url} size="md" online={friend.online} />
            <p className="min-w-0 text-[15px] text-ink">
              <bdi className="font-semibold">{firstName(friend.display_name, friend.username)}</bdi> gets an invitation when you create it.
            </p>
          </div>
        )}

        <div role="group" aria-label="What it's about" className="mt-10 inline-flex rounded-full border border-line bg-panel p-1">
          {(ownOpen ? ALL_MODES : OUR_MODES).map((choice) => (
            <button
              key={choice.value}
              type="button"
              aria-pressed={mode === choice.value}
              onClick={() => switchMode(choice.value)}
              className={`h-10 whitespace-nowrap rounded-full px-2 text-[13px] font-semibold min-[360px]:px-3 min-[360px]:text-sm outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 sm:px-5 ${
                mode === choice.value ? "bg-brand text-on-brand" : "text-graphite hover:text-ink"
              }`}
            >
              {choice.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} noValidate className="mt-10 flex flex-col gap-10">
          {!own && <LevelNote field={user.field} topic={mode} points={points} />}

          {own && (
            <>
              <div className="flex flex-col gap-3">
                <div className="flex items-baseline justify-between gap-3">
                  <label htmlFor="topic" className={LABEL}>
                    What&apos;s it about?
                  </label>
                  <span className="text-xs tabular-nums text-graphite">{topic.length}/200</span>
                </div>
                <textarea
                  id="topic"
                  dir="auto"
                  rows={2}
                  maxLength={200}
                  placeholder="Modular arithmetic for beginners"
                  value={topic}
                  onChange={(event) => {
                    setTopic(event.target.value);
                    setError(null);
                  }}
                  disabled={busy}
                  aria-describedby="topic-hint"
                  className="w-full resize-none border-0 border-b-2 border-line bg-transparent px-0 pb-3 pt-1 text-2xl font-medium text-ink outline-none transition-colors placeholder:text-faint hover:border-line-strong focus:border-brand disabled:opacity-60 sm:text-3xl"
                />
                <p id="topic-hint" className="text-sm text-graphite">
                  A few words are enough. The questions will be in English.
                </p>
                <div className="flex flex-wrap gap-2">
                  {EXAMPLES.map((example) => (
                    <button
                      key={example}
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        setTopic(example);
                        setError(null);
                      }}
                      className="rounded-full bg-mist px-3.5 py-1.5 text-sm text-ink outline-none transition-colors hover:bg-line focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 disabled:opacity-50"
                    >
                      {example}
                    </button>
                  ))}
                </div>
              </div>

              <p className="rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
                The AI writes these questions, as hard as your best level. They&apos;re just for fun: points only come from our own
                mathematics questions.
              </p>
            </>
          )}

          <CountChoice value={questionCount} onChange={setQuestionCount} disabled={busy} />

          {error && (
            <p role="alert" className={ALERT}>
              {error}
            </p>
          )}

          <div className="flex flex-col gap-4">
            {busy && own && (
              <div role="status" className="flex flex-col gap-3">
                <p className="text-[15px] text-ink">
                  The AI is writing your questions and double-checking the answers. This can take up to a minute.
                </p>
                <div className="h-1 overflow-hidden rounded-full bg-line">
                  <div className="h-full w-1/3 animate-working rounded-full bg-brand" />
                </div>
              </div>
            )}

            <button type="submit" aria-busy={busy} className={`w-full ${BIG_PRIMARY_BUTTON}`}>
              {own ? (busy ? "Writing your questions…" : "Generate challenge") : busy ? "Opening the room…" : "Create challenge"}
            </button>
            <p className="text-center text-sm text-graphite">Nobody sees the answers until the challenge ends.</p>
          </div>
        </form>
      </main>
    </>
  );
}
