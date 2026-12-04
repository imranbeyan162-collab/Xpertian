// web/components/ranked-round.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ClipboardEvent,
  type DragEvent,
  type FormEvent,
} from "react";

import { api, ApiError } from "../lib/api";
import { BRAND } from "../lib/brand";
import { nameOf, ordinal } from "../lib/format";
import {
  describeMove,
  formatCountdown,
  isLabTier,
  MAX_ANSWER_LENGTH,
  POINTS_PER_TASK,
  secondsFrom,
  tierName,
  trackName,
  useTicker,
  type MemberStatus,
  type Move,
  type RankedOptions,
  type Round,
  type RoundMember,
  type RoundTask,
} from "../lib/ranked";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, PRIMARY_BUTTON, SECONDARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { useRequiredUser } from "../lib/use-current-user";
import { Avatar } from "./avatar";
import { Icon } from "./icons";
import { Logo } from "./logo";
import { Rule, Rules } from "./rules";
import { TierBadge } from "./tier-badge";

const ROUND_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
// While you write, your answers are sent to the server this often
const SAVE_EVERY_MS = 15000;
// Wait this long before trying again after a lost connection
const RETRY_MS = 5000;
// The clock turns red when this many seconds are left
const HURRY_SECONDS = 5 * 60;
// How long a short message like "Pasting is turned off" stays
const NOTICE_MS = 4000;

const STATUS_WORDS: Record<MemberStatus, string> = {
  joined: "Not started",
  started: "Writing",
  submitted: "Sent",
  scored: "Sent",
};

const ANSWER_BOX =
  "mt-4 block min-h-56 w-full resize-y rounded-xl border border-line bg-panel px-4 py-3 text-[15px] leading-relaxed " +
  "text-ink placeholder:text-faint outline-none transition-colors hover:border-line-strong focus:border-brand " +
  "focus:ring-1 focus:ring-brand read-only:bg-mist";

function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : "Something went wrong. Try again.";
}

function pause(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// How long to wait before checking the round again, or null when nothing changes by itself
function refreshDelay(round: Round, mySeconds: number | null): number | null {
  if (round.status === "closed") return null;
  if (round.status === "preparing") return 5000;
  // While you write, the page leaves you alone. Once your time is up, it watches for the hand-in.
  if (round.my_status === "started") return mySeconds === 0 ? 5000 : null;
  // Waiting for the AI judge
  if (round.my_status === "submitted") return 5000;
  return 20000;
}

// ---------- Your draft, kept in this tab too ----------

type Draft = { texts: Record<string, string>; pasteAttempts: number };

// A copy of your answers in this browser tab, so a reload or a lost connection never loses your writing.
// It's cleared when you send, and the browser forgets it when the tab is closed.
function readBackup(key: string): Draft | null {
  try {
    const raw = window.sessionStorage.getItem(key);
    if (!raw) return null;
    const value: unknown = JSON.parse(raw);
    if (typeof value !== "object" || value === null) return null;
    const { texts, pasteAttempts } = value as { texts?: unknown; pasteAttempts?: unknown };
    if (typeof texts !== "object" || texts === null) return null;
    const clean: Record<string, string> = {};
    for (const [taskId, text] of Object.entries(texts)) {
      if (typeof text === "string") clean[taskId] = text;
    }
    const attempts = typeof pasteAttempts === "number" && Number.isFinite(pasteAttempts) ? pasteAttempts : 0;
    return { texts: clean, pasteAttempts: Math.min(10000, Math.max(0, Math.floor(attempts))) };
  } catch {
    return null;
  }
}

function writeBackup(key: string, draft: Draft): void {
  try {
    window.sessionStorage.setItem(key, JSON.stringify(draft));
  } catch {
    // Storage can be full or turned off. The server copy still works.
  }
}

function clearBackup(key: string): void {
  try {
    window.sessionStorage.removeItem(key);
  } catch {
    // Nothing to clear
  }
}

// What to show in the boxes when the page opens: this tab's copy if there is one, otherwise the server's
function startingDraft(tasks: RoundTask[], key: string): { draft: Draft; changed: boolean } {
  const fromServer: Record<string, string> = {};
  for (const task of tasks) fromServer[task.id] = task.my_answer ?? "";
  const backup = readBackup(key);
  if (backup === null) {
    return { draft: { texts: fromServer, pasteAttempts: 0 }, changed: false };
  }
  const texts = { ...fromServer };
  let changed = false;
  for (const task of tasks) {
    const kept = backup.texts[task.id];
    if (typeof kept === "string") {
      texts[task.id] = kept.slice(0, MAX_ANSWER_LENGTH);
      changed = changed || texts[task.id] !== fromServer[task.id];
    }
  }
  return { draft: { texts, pasteAttempts: backup.pasteAttempts }, changed: changed || backup.pasteAttempts > 0 };
}

function answersBody(taskIds: string[], draft: Draft) {
  return {
    answers: taskIds.map((taskId) => ({ task_id: taskId, text: (draft.texts[taskId] ?? "").slice(0, MAX_ANSWER_LENGTH) })),
    paste_attempts: Math.min(10000, draft.pasteAttempts),
  };
}

// "Task 2 is empty." / "Tasks 1 and 3 are empty."
function describeEmpty(numbers: number[], total: number): string {
  if (numbers.length === 0) return "";
  if (numbers.length === total) return "You haven't written anything yet.";
  if (numbers.length === 1) return `Task ${numbers[0]} is empty.`;
  return `Tasks ${numbers.slice(0, -1).join(", ")} and ${numbers[numbers.length - 1]} are empty.`;
}

// ---------- Small pieces ----------

function WorkingBar() {
  return (
    <div className="h-1 overflow-hidden rounded-full bg-line">
      <div className="h-full w-1/3 animate-working rounded-full bg-brand" />
    </div>
  );
}

function StatusLine({ round, seconds }: { round: Round; seconds: number | null }) {
  if (round.status === "preparing") {
    return (
      <p className="inline-flex items-center gap-2 text-sm font-medium text-ink">
        <span className="h-2 w-2 animate-pulse rounded-full bg-ink" />
        Getting ready
      </p>
    );
  }
  if (round.status === "open") {
    return (
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
        <span className="inline-flex items-center gap-2 font-medium text-live">
          <span className="h-2 w-2 rounded-full bg-live" />
          Round open
        </span>
        {seconds !== null && (
          <span className="text-graphite">{seconds > 0 ? `Closes in ${formatCountdown(seconds)}` : "Closing now"}</span>
        )}
      </p>
    );
  }
  return <p className="text-sm text-graphite">Final results</p>;
}

function MemberName({ member }: { member: RoundMember }) {
  return (
    <span className="flex min-w-0 text-[15px] font-semibold text-ink">
      <span dir="auto" className="min-w-0 truncate">
        {nameOf(member)}
      </span>
      {member.you && <span className="ms-1 shrink-0 font-normal text-graphite">(you)</span>}
    </span>
  );
}

// Everyone in the round, and how far they've got
function Group({ members }: { members: RoundMember[] }) {
  return (
    <section aria-labelledby="group-title" className="mt-14">
      <h2 id="group-title" className="text-lg font-semibold text-ink">
        Your group <span className="font-normal text-graphite">{members.length}</span>
      </h2>
      <ul className="mt-4 grid grid-cols-1 border-t border-rule sm:grid-cols-2 sm:gap-x-8">
        {members.map((member) => {
          const sent = member.status === "submitted" || member.status === "scored";
          return (
            <li key={member.username} className="flex items-center gap-3 border-b border-rule py-3">
              <Avatar name={nameOf(member)} username={member.username} avatarUrl={member.avatar_url} size="sm" />
              <span className="min-w-0 flex-1">
                <MemberName member={member} />
              </span>
              <span className={`inline-flex shrink-0 items-center gap-1 text-sm ${sent ? "font-medium text-ink" : "text-graphite"}`}>
                {sent && <Icon name="check" className="h-4 w-4" />}
                {STATUS_WORDS[member.status]}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function MoveLabel({ move }: { move: Move | null }) {
  if (move === "up") {
    return (
      <span className="inline-flex items-center gap-1 font-medium text-good">
        <Icon name="arrowRight" className="h-3.5 w-3.5 -rotate-90" />
        Moved up
      </span>
    );
  }
  if (move === "down") {
    return (
      <span className="inline-flex items-center gap-1 font-medium text-live">
        <Icon name="arrowRight" className="h-3.5 w-3.5 rotate-90" />
        Moved down
      </span>
    );
  }
  return move === "stay" ? <span>Stayed</span> : null;
}

// The final places, with who moved up and down
function Ranking({ members }: { members: RoundMember[] }) {
  return (
    <section aria-labelledby="ranking-title" className="mt-14">
      <h2 id="ranking-title" className="text-lg font-semibold text-ink">
        Group ranking
      </h2>
      <ol className="mt-4 border-t border-line">
        {members.map((member) => (
          <li
            key={member.username}
            className={`flex items-center gap-4 border-b border-rule py-3.5 sm:gap-5 ${member.you ? "bg-mist" : ""}`}
          >
            <span className="w-12 shrink-0 text-center font-display text-3xl font-bold leading-none tabular-nums text-ink">
              {member.place ?? ""}
            </span>
            <Avatar name={nameOf(member)} username={member.username} avatarUrl={member.avatar_url} size="md" />
            <span className="min-w-0 flex-1">
              <MemberName member={member} />
              <span className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-graphite">
                <MoveLabel move={member.move} />
                {member.status === "joined" && <span>Didn&apos;t play</span>}
              </span>
            </span>
            <span className="shrink-0 pr-2 text-right">
              <span className="block font-display text-2xl font-bold leading-none tabular-nums text-ink">
                {member.points ?? 0}
              </span>
              <span className="block text-xs text-graphite">points</span>
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

// Your answers, with the judge's scores once they're in
function Review({ tasks }: { tasks: RoundTask[] }) {
  if (tasks.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby="review-title" className="mt-14">
      <h2 id="review-title" className="text-lg font-semibold text-ink">
        Your answers
      </h2>
      <ol className="mt-4 border-t border-rule">
        {tasks.map((task, index) => (
          <li key={task.id} className="border-b border-rule py-7">
            <div className="flex items-baseline justify-between gap-4">
              <p className="text-sm text-graphite">Task {index + 1}</p>
              {task.score !== null && (
                <p className="text-sm text-graphite">
                  <span className="font-display text-3xl font-bold leading-none tabular-nums text-ink">{task.score}</span>{" "}
                  of 10
                </p>
              )}
            </div>
            <p dir="auto" className="mt-2 whitespace-pre-wrap break-words text-[15px] leading-relaxed text-ink">
              {task.prompt}
            </p>
            <div className="mt-4 rounded-xl bg-mist px-4 py-3">
              <p className="text-xs font-medium text-graphite">Your answer</p>
              {task.my_answer ? (
                <p dir="auto" className="mt-1 whitespace-pre-wrap break-words text-[15px] leading-relaxed text-ink">
                  {task.my_answer}
                </p>
              ) : (
                <p className="mt-1 text-[15px] text-graphite">No answer.</p>
              )}
            </div>
            {task.feedback && (
              <div className="mt-4">
                <p className="text-xs font-medium text-graphite">From the judge</p>
                <p dir="auto" className="mt-1 whitespace-pre-wrap break-words text-[15px] leading-relaxed text-ink">
                  {task.feedback}
                </p>
              </div>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

// ---------- Writing your answers ----------

type Phase = "writing" | "confirming" | "sending" | "stopped";
type SaveState = "saving" | "saved" | "failed" | null;

type AnswerFormProps = {
  round: Round;
  username: string;
  // Your own time left, counted on this device
  seconds: number;
  onSent: (next: Round) => void;
  // Ask the server where things stand now
  onCheck: () => void;
  onLoggedOut: () => void;
};

function AnswerForm({ round, username, seconds, onSent, onCheck, onLoggedOut }: AnswerFormProps) {
  const roundId = round.id;
  const storageKey = `xpertia:ranked-draft:${username}:${roundId}`;
  const [start] = useState(() => startingDraft(round.tasks, storageKey));
  const [draft, setDraft] = useState<Draft>(start.draft);
  const [phase, setPhase] = useState<Phase>("writing");
  const [stopMessage, setStopMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saveState, setSaveState] = useState<SaveState>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // The latest of everything, for timers and page events that outlive a single render
  const latest = useRef<Draft>(start.draft);
  const dirty = useRef(start.changed);
  const saving = useRef(false);
  const finished = useRef(false);
  const alive = useRef(true);
  const taskIds = useRef<string[]>(round.tasks.map((task) => task.id));
  const callbacks = useRef({ onSent, onCheck, onLoggedOut });
  const confirmButton = useRef<HTMLButtonElement | null>(null);
  const sendButton = useRef<HTMLButtonElement | null>(null);
  const noticeTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => {
    callbacks.current = { onSent, onCheck, onLoggedOut };
  });

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      clearTimeout(noticeTimer.current);
    };
  }, []);

  const save = useCallback(
    async (keepalive: boolean) => {
      if (!dirty.current || saving.current || finished.current) {
        return;
      }
      saving.current = true;
      dirty.current = false;
      if (alive.current) setSaveState("saving");
      try {
        await api(`/ranked/rounds/${roundId}/draft`, {
          method: "PUT",
          body: answersBody(taskIds.current, latest.current),
          keepalive,
        });
        if (alive.current) setSaveState("saved");
      } catch (err) {
        if (finished.current) {
          // Your answers are already on their way, so this save doesn't matter any more
          return;
        }
        dirty.current = true;
        if (alive.current) setSaveState("failed");
        if (err instanceof ApiError && err.status === 401) {
          callbacks.current.onLoggedOut();
        } else if (err instanceof ApiError && err.status === 409) {
          // Your time ran out, or the round moved on: the server takes it from here
          finished.current = true;
          if (alive.current) {
            setStopMessage(err.message);
            setPhase("stopped");
          }
          callbacks.current.onCheck();
        }
      } finally {
        saving.current = false;
      }
    },
    [roundId],
  );

  const send = useCallback(
    async (automatic: boolean) => {
      if (finished.current) {
        return;
      }
      finished.current = true;
      setError(null);
      setPhase(automatic ? "stopped" : "sending");
      if (automatic) setStopMessage("Time's up. Sending your answers…");

      // When time runs out, keep trying for a short while. The server allows a few seconds of grace.
      const tries = automatic ? 5 : 1;
      for (let attempt = 1; attempt <= tries; attempt += 1) {
        try {
          const next = await api<Round>(`/ranked/rounds/${roundId}/submit`, {
            method: "POST",
            body: answersBody(taskIds.current, latest.current),
          });
          clearBackup(storageKey);
          callbacks.current.onSent(next);
          return;
        } catch (err) {
          if (err instanceof ApiError && err.status === 401) {
            callbacks.current.onLoggedOut();
            return;
          }
          if (err instanceof ApiError && err.status === 409) {
            // Already sent, or the time is over: the server hands in what it saved last
            clearBackup(storageKey);
            if (alive.current) {
              setStopMessage(err.message);
              setPhase("stopped");
            }
            callbacks.current.onCheck();
            return;
          }
          if (attempt < tries && alive.current) {
            await pause(RETRY_MS);
            if (!alive.current) {
              return;
            }
            continue;
          }
          if (!alive.current) {
            return;
          }
          if (automatic) {
            setStopMessage("Time's up. We couldn't reach the server, so your last saved answers will be handed in.");
            callbacks.current.onCheck();
            return;
          }
          finished.current = false;
          setPhase("writing");
          setError(err instanceof ApiError ? err.message : "Couldn't send your answers. Try again.");
        }
      }
    },
    [roundId, storageKey],
  );

  // Save every few seconds while you write
  useEffect(() => {
    const timer = setInterval(() => {
      void save(false);
    }, SAVE_EVERY_MS);
    return () => clearInterval(timer);
  }, [save]);

  // Save when you switch away, close the page, or go to another page in the app
  useEffect(() => {
    function handleVisibility() {
      if (document.visibilityState === "hidden") {
        void save(true);
      }
    }
    function handlePageHide() {
      void save(true);
    }
    document.addEventListener("visibilitychange", handleVisibility);
    window.addEventListener("pagehide", handlePageHide);
    return () => {
      document.removeEventListener("visibilitychange", handleVisibility);
      window.removeEventListener("pagehide", handlePageHide);
      void save(true);
    };
  }, [save]);

  // When your time runs out, your answers are sent for you
  const timeUp = seconds <= 0;
  useEffect(() => {
    if (timeUp) {
      void send(true);
    }
  }, [timeUp, send]);

  useEffect(() => {
    if (phase === "confirming") {
      confirmButton.current?.focus();
    }
  }, [phase]);

  function update(next: Draft) {
    if (finished.current) {
      return;
    }
    latest.current = next;
    dirty.current = true;
    setDraft(next);
    writeBackup(storageKey, next);
  }

  function showNotice(message: string) {
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), NOTICE_MS);
  }

  function blockPaste(event: ClipboardEvent<HTMLTextAreaElement> | DragEvent<HTMLTextAreaElement>) {
    event.preventDefault();
    if (finished.current) {
      return;
    }
    update({ ...latest.current, pasteAttempts: Math.min(10000, latest.current.pasteAttempts + 1) });
    showNotice("Pasting is turned off in ranked rounds. Type your answer.");
  }

  function blockCopy(event: ClipboardEvent<HTMLFormElement>) {
    event.preventDefault();
    showNotice("Copying is turned off in ranked rounds.");
  }

  // Dragging text out of the tasks would be another way to copy them
  function blockDrag(event: DragEvent<HTMLFormElement>) {
    event.preventDefault();
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (phase === "writing") {
      setPhase("confirming");
    }
  }

  function keepWriting() {
    setPhase("writing");
    // The send button comes back on the next frame
    requestAnimationFrame(() => sendButton.current?.focus());
  }

  const locked = phase === "sending" || phase === "stopped";
  const total = round.answer_minutes * 60;
  const hurry = seconds <= HURRY_SECONDS;
  const empty = round.tasks
    .map((task, index) => ((draft.texts[task.id] ?? "").trim() === "" ? index + 1 : 0))
    .filter((number) => number > 0);
  const saveWords =
    saveState === "saving"
      ? "Saving…"
      : saveState === "saved"
        ? "Saved"
        : saveState === "failed"
          ? "Not saved yet. Check your connection."
          : "Saves as you write";
  const milestone = seconds <= 60 ? "1 minute left." : seconds <= HURRY_SECONDS ? "5 minutes left." : "";

  return (
    <>
      <div className="top-safe sticky z-20 -mx-5 mt-8 border-b border-rule bg-paper/95 px-5 pb-4 pt-3 backdrop-blur sm:-mx-8 sm:px-8">
        <div className="flex items-end justify-between gap-4">
          <div className="min-w-0 pb-1">
            <p className="text-sm text-graphite">Your time</p>
            <p className={`mt-0.5 text-xs ${saveState === "failed" ? "font-medium text-alert" : "text-graphite"}`}>{saveWords}</p>
          </div>
          <p
            className={`font-display text-5xl font-bold leading-[0.85] tabular-nums sm:text-6xl ${hurry ? "text-live" : "text-ink"}`}
          >
            <span className="sr-only">Time left: </span>
            {formatCountdown(seconds)}
          </p>
        </div>
        <div className="mt-3 h-1 overflow-hidden rounded-full bg-line">
          <div
            className={`h-full rounded-full transition-[width] duration-300 ${hurry ? "bg-live" : "bg-brand"}`}
            style={{ width: `${Math.min(100, (seconds / Math.max(1, total)) * 100)}%` }}
          />
        </div>
        <p aria-live="polite" className="sr-only">
          {milestone}
        </p>
      </div>

      {/* Short messages float at the bottom of the screen, so nothing you're writing moves */}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-0 z-40 safe-bottom">
        <div className="flex justify-center px-5 pb-6">
          {notice && (
            <p className="max-w-md rounded-2xl bg-ink px-4 py-2.5 text-center text-sm font-medium text-paper shadow-menu">{notice}</p>
          )}
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        onCopy={blockCopy}
        onCut={blockCopy}
        onDragStart={blockDrag}
        className="mt-2"
      >
        {round.tasks.map((task, index) => {
          const text = draft.texts[task.id] ?? "";
          return (
            <section key={task.id} aria-labelledby={`task-${task.id}`} className="border-b border-rule py-8">
              <h2 id={`task-${task.id}`} className="text-sm font-medium text-graphite">
                Task {index + 1} of {round.tasks.length}
              </h2>
              <p
                id={`prompt-${task.id}`}
                dir="auto"
                className="mt-2 whitespace-pre-wrap break-words text-[17px] leading-relaxed text-ink"
              >
                {task.prompt}
              </p>
              <label htmlFor={`answer-${task.id}`} className="sr-only">
                Your answer to task {index + 1}
              </label>
              <textarea
                id={`answer-${task.id}`}
                dir="auto"
                rows={9}
                value={text}
                maxLength={MAX_ANSWER_LENGTH}
                readOnly={locked}
                aria-describedby={`prompt-${task.id}`}
                autoComplete="off"
                placeholder="Write your answer here"
                onChange={(event) => update({ ...latest.current, texts: { ...latest.current.texts, [task.id]: event.target.value } })}
                onBlur={() => void save(false)}
                onPaste={blockPaste}
                onDrop={blockPaste}
                className={ANSWER_BOX}
              />
              <p className="mt-2 text-right text-xs tabular-nums text-graphite">
                {text.length.toLocaleString()} / {MAX_ANSWER_LENGTH.toLocaleString()}
              </p>
            </section>
          );
        })}

        <div className="mt-8">
          {error && (
            <p role="alert" className={`mb-4 ${ALERT}`}>
              {error}
            </p>
          )}

          {phase === "stopped" && stopMessage && (
            <div role="status" className="flex flex-col gap-3">
              <p className="text-[15px] font-medium text-ink">{stopMessage}</p>
              <WorkingBar />
            </div>
          )}

          {phase === "confirming" && (
            <div role="group" aria-labelledby="confirm-title" className="rounded-2xl border border-line p-5 sm:p-6">
              <p id="confirm-title" className="text-[15px] font-semibold text-ink">
                Send your answers now?
              </p>
              <p className="mt-1 text-sm text-graphite">
                {describeEmpty(empty, round.tasks.length)} You can&apos;t change them after this.
              </p>
              <div className="mt-5 flex flex-col gap-2 sm:flex-row">
                <button ref={confirmButton} type="button" onClick={() => void send(false)} className={PRIMARY_BUTTON}>
                  Yes, send them
                </button>
                <button type="button" onClick={keepWriting} className={SECONDARY_BUTTON}>
                  Keep writing
                </button>
              </div>
            </div>
          )}

          {(phase === "writing" || phase === "sending") && (
            <button
              ref={sendButton}
              type="submit"
              aria-busy={phase === "sending"}
              className={`w-full sm:w-auto ${BIG_PRIMARY_BUTTON}`}
            >
              {phase === "sending" ? "Sending…" : "Send answers"}
            </button>
          )}

          {phase === "sending" && (
            <div role="status" className="mt-5 flex flex-col gap-3">
              <p className="text-[15px] text-ink">
                Sending your answers. The AI judge scores them straight away, which can take up to a minute.
              </p>
              <WorkingBar />
            </div>
          )}
        </div>
      </form>
    </>
  );
}

// ---------- The page ----------

// A fresh page for every round, so nothing from one round is left over in the next
export function RankedRound() {
  const id = useSearchParams().get("id") ?? "";
  return <RoundPage key={id} id={id} />;
}

function RoundPage({ id }: { id: string }) {
  const user = useRequiredUser();
  const router = useRouter();
  const validId = ROUND_ID.test(id);
  const loggedIn = user !== null;

  const [round, setRound] = useState<Round | null>(null);
  // When the last answer from the server arrived, on this device's clock
  const [receivedAt, setReceivedAt] = useState(0);
  const [options, setOptions] = useState<RankedOptions | null>(null);
  // A problem loading the round. stopped means it won't fix itself.
  const [problem, setProblem] = useState<string | null>(null);
  const [stopped, setStopped] = useState(false);
  // A problem with something you just did
  const [notice, setNotice] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  // Counts the loads, so each one sets up the next
  const [loads, setLoads] = useState(0);
  // Every check gets a number, so an older answer that arrives late never replaces a newer one
  const sent = useRef(0);
  const shown = useRef(0);

  const [now, setNow] = useTicker(round !== null && round.status === "open");

  // number is the check's number, or null for the answer to something you just did.
  // That answer wins over every check sent before it.
  const show = useCallback(
    (next: Round, number: number | null) => {
      if (number === null) {
        shown.current = sent.current;
      } else if (number <= shown.current) {
        return;
      } else {
        shown.current = number;
      }
      const at = Date.now();
      setRound(next);
      setReceivedAt(at);
      setNow(at);
    },
    [setNow],
  );

  const goToLogin = useCallback(() => router.replace("/login"), [router]);

  // Ask once, straight away, without waiting for the regular checks
  const checkNow = useCallback(async () => {
    const number = ++sent.current;
    try {
      show(await api<Round>(`/ranked/rounds/${id}`), number);
    } catch {
      // The regular checks try again
    }
  }, [id, show]);

  // The names of fields, languages and tiers. Without them the page still works, with plainer words.
  useEffect(() => {
    if (!loggedIn) {
      return;
    }
    let cancelled = false;
    api<RankedOptions>("/ranked/options")
      .then((loaded) => {
        if (!cancelled) setOptions(loaded);
      })
      .catch(() => {
        // Not needed to play
      });
    return () => {
      cancelled = true;
    };
  }, [loggedIn]);

  const roundSeconds = round ? secondsFrom(receivedAt, round.seconds_left, now) : null;
  const mySeconds = round ? secondsFrom(receivedAt, round.my_seconds_left, now) : null;

  // Load the round, then keep checking while something can still change by itself
  let wait: number | null = null;
  if (loggedIn && validId && !stopped) {
    if (round !== null) {
      wait = refreshDelay(round, mySeconds);
    } else {
      wait = loads === 0 ? 0 : RETRY_MS;
    }
  }
  useEffect(() => {
    if (wait === null) {
      return;
    }
    let cancelled = false;
    const timer = setTimeout(async () => {
      const number = ++sent.current;
      try {
        const next = await api<Round>(`/ranked/rounds/${id}`);
        if (cancelled) return;
        show(next, number);
        setProblem(null);
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          goToLogin();
          return;
        }
        // A missing round or someone else's round won't fix itself, so stop asking
        if (err instanceof ApiError && err.status >= 400 && err.status < 500) {
          setProblem(err.message);
          setStopped(true);
          return;
        }
        setProblem("Lost the connection. Trying again…");
      }
      if (!cancelled) {
        setLoads((count) => count + 1);
      }
    }, wait);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [wait, loads, id, show, goToLogin]);

  async function handleStart() {
    if (starting) {
      return;
    }
    setStarting(true);
    setNotice(null);
    try {
      show(await api<Round>(`/ranked/rounds/${id}/start`, { method: "POST" }), null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        goToLogin();
        return;
      }
      setNotice(errorMessage(err));
      // The round may have moved on (for example it just ended), so show where it stands now
      if (err instanceof ApiError && err.status === 409) {
        void checkNow();
      }
    } finally {
      setStarting(false);
    }
  }

  const handleSent = useCallback((next: Round) => show(next, null), [show]);

  if (user === null) {
    return null;
  }

  const track = round ? trackName(options, round.field, round.language) : "";
  const tiersCount = options?.tiers.length ?? 10;
  const short = round !== null && roundSeconds !== null && roundSeconds < round.answer_minutes * 60;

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
          <Link href="/ranked" className={TEXT_BUTTON}>
            Back to ranked
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-5 pb-20 pt-6 sm:px-8">
        {!validId && (
          <p role="alert" className={ALERT}>
            This link isn&apos;t complete. Open the round from the Ranked page.
          </p>
        )}

        {problem && (
          <p role="alert" className={`mb-6 ${ALERT}`}>
            {problem}
          </p>
        )}

        {validId && round === null && !problem && <p className="text-sm text-graphite">Opening the round…</p>}

        {round && !stopped && (
          <>
            <StatusLine round={round} seconds={roundSeconds} />
            <h1 dir="auto" className={`${HEADLINE} mt-3 w-fit max-w-full text-balance break-words text-4xl sm:text-5xl`}>
              {round.title || track}
            </h1>
            <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-[15px] text-graphite">
              <span className="inline-flex items-center gap-2">
                <TierBadge tier={round.tier} size="sm" lab={isLabTier(options, round.tier)} />
                {round.tier_name}
              </span>
              {round.title && <span>{track}</span>}
              <span>
                {round.members.length} {round.members.length === 1 ? "player" : "players"}
              </span>
            </div>

            {notice && (
              <p role="alert" className={`mt-6 ${ALERT}`}>
                {notice}
              </p>
            )}

            {round.status === "preparing" && (
              <>
                <div role="status" className="mt-10 flex flex-col gap-3">
                  <p className="text-[15px] text-ink">
                    Your group is ready. The AI is writing the tasks, which usually takes under a minute. This page
                    updates by itself.
                  </p>
                  <WorkingBar />
                </div>
                <Group members={round.members} />
              </>
            )}

            {round.status === "open" && round.my_status === "joined" && (
              <>
                {roundSeconds === 0 ? (
                  <p className="mt-10 text-[15px] text-ink">This round has ended. The results are on their way.</p>
                ) : (
                  <section aria-labelledby="start-title" className="mt-10 rounded-2xl border border-line p-6 sm:p-8">
                    <h2 id="start-title" className="text-xl font-semibold text-ink">
                      {round.task_count} {round.task_count === 1 ? "task" : "tasks"}, {round.answer_minutes} minutes
                    </h2>
                    <div className="mt-5">
                      <Rules>
                        <Rule>Your clock starts when you press Start and keeps running, even if you close the page.</Rule>
                        <Rule>Copying and pasting are turned off, and attempts are recorded.</Rule>
                        <Rule>Your answers save as you write. When your time runs out, they&apos;re sent for you.</Rule>
                        <Rule>An AI judge scores each task from 0 to 10.</Rule>
                      </Rules>
                    </div>
                    {short && roundSeconds !== null && (
                      <p className="mt-5 text-sm font-medium text-live">
                        The round closes in {formatCountdown(roundSeconds)}, so that&apos;s all the time you&apos;ll have.
                      </p>
                    )}
                    <button
                      type="button"
                      onClick={handleStart}
                      aria-busy={starting}
                      className={`mt-7 w-full sm:w-auto ${BIG_PRIMARY_BUTTON}`}
                    >
                      {starting ? "Starting…" : short ? "Start now" : `Start my ${round.answer_minutes} minutes`}
                    </button>
                  </section>
                )}
                <Group members={round.members} />
              </>
            )}

            {round.status === "open" && round.my_status === "started" && mySeconds !== null && (
              <AnswerForm
                key={round.id}
                round={round}
                username={user.username}
                seconds={mySeconds}
                onSent={handleSent}
                onCheck={checkNow}
                onLoggedOut={goToLogin}
              />
            )}

            {round.status === "open" && (round.my_status === "submitted" || round.my_status === "scored") && (
              <>
                <section aria-labelledby="sent-title" className="mt-10">
                  <h2 id="sent-title" className={`${HEADLINE} text-3xl sm:text-4xl`}>
                    Your answers are in.
                  </h2>
                  {round.my_status === "submitted" ? (
                    <div role="status" className="mt-6 flex flex-col gap-3">
                      <p className="text-[15px] text-ink">The AI judge is scoring them. This usually takes under a minute.</p>
                      <WorkingBar />
                    </div>
                  ) : (
                    <p className="mt-6 flex items-baseline gap-3">
                      <span className="font-display text-6xl font-bold leading-none tabular-nums text-ink">
                        {round.my_points ?? 0}
                      </span>
                      <span className="text-[15px] text-graphite">of {round.task_count * POINTS_PER_TASK} points</span>
                    </p>
                  )}
                  <p className="mt-6 text-[15px] text-graphite">
                    {round.submitted_count} of {round.members.length} players have sent their answers. Places are
                    decided when the round closes
                    {roundSeconds ? `, in ${formatCountdown(roundSeconds)}` : ""}.
                  </p>
                </section>
                <Review tasks={round.tasks} />
                <Group members={round.members} />
              </>
            )}

            {round.status === "closed" && (
              <>
                <section aria-labelledby="result-title" className="mt-10">
                  <h2 id="result-title" className={`${HEADLINE} text-3xl sm:text-4xl`}>
                    {round.my_place !== null
                      ? `You placed ${ordinal(round.my_place)} of ${round.members.length}.`
                      : "This round is over."}
                  </h2>
                  {round.my_move !== null && round.tier_after !== null && (
                    <div className="contrast mt-7 flex items-center gap-5 rounded-2xl p-5 sm:p-6">
                      <TierBadge tier={round.tier_after} size="lg" filled />
                      <div className="min-w-0">
                        <p className="text-lg font-semibold text-ink">
                          {describeMove(round.my_move, tierName(options, round.tier_after))}
                        </p>
                        <p className="mt-1 text-sm text-graphite">
                          Tier {round.tier_after} of {tiersCount}.{" "}
                          {round.my_points !== null
                            ? "You're in line for the next round in this track."
                            : "You didn't send answers, so join again to play the next round."}
                        </p>
                      </div>
                    </div>
                  )}
                  {round.my_points !== null && (
                    <p className="mt-6 flex items-baseline gap-3">
                      <span className="font-display text-5xl font-bold leading-none tabular-nums text-ink">
                        {round.my_points}
                      </span>
                      <span className="text-[15px] text-graphite">of {round.task_count * POINTS_PER_TASK} points</span>
                    </p>
                  )}
                </section>
                <Ranking members={round.members} />
                <Review tasks={round.tasks} />
              </>
            )}
          </>
        )}

        {stopped && (
          <Link href="/ranked" className={SECONDARY_BUTTON}>
            Back to ranked
          </Link>
        )}
      </main>
    </>
  );
}
