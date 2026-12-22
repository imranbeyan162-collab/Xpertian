// web/components/game.tsx
"use client";

import { useCallback, useEffect, useRef, useState, type SyntheticEvent } from "react";

import { api, ApiError, type GameQuestion, type GameState, type Player } from "../lib/api";
import { rightNow } from "../lib/clock";
import { formatClock, nameOf } from "../lib/format";
import { ALERT, BIG_PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { MathText } from "./math-text";

type GameProps = {
  code: string;
  players: Player[];
  questionCount: number;
  you: string;
};

// What you send for a question: the option you picked, the number you typed, or a pass
type Reply = { chosen_index: number } | { typed: string } | { passed: true };

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];
// A new question ignores taps for this long, so a double tap can't answer it by accident
const NEW_QUESTION_PAUSE_MS = 450;
// The clock turns red when this many seconds are left
const HURRY_SECONDS = 10;
// If a question is still on screen this long after its clock stopped, ask the server where we are
const STUCK_AFTER_MS = 2500;
// The clock covers the top of the screen, so a question starts at least this many pixels down
const BELOW_CLOCK = 130;

// The clock of the question in front of you. It stays in view when you scroll.
function QuestionClock({ secondsLeft, of, number, count }: { secondsLeft: number; of: number; number: number; count: number }) {
  const hurry = secondsLeft <= HURRY_SECONDS;
  return (
    <div className="top-safe sticky z-20 -mx-5 mt-4 border-b border-rule bg-paper/95 px-5 pb-4 pt-3 backdrop-blur sm:-mx-8 sm:px-8">
      <div className="flex items-end justify-between gap-4">
        <span className="pb-1 text-sm text-graphite">
          Question {number} of {count}
        </span>
        <span
          role="timer"
          aria-label="Time left for this question"
          className={`font-display text-6xl font-bold leading-[0.85] tabular-nums sm:text-7xl ${hurry ? "text-live" : "text-ink"}`}
        >
          {formatClock(secondsLeft)}
        </span>
      </div>
      <div className="mt-3 h-1 overflow-hidden rounded-full bg-line" aria-hidden="true">
        <div
          // A new question starts with a full bar at once, instead of sliding back to it
          key={number}
          className={`h-full rounded-full transition-[width] duration-300 ${hurry ? "bg-live" : "bg-brand"}`}
          style={{ width: `${Math.min(100, (secondsLeft / Math.max(1, of)) * 100)}%` }}
        />
      </div>
    </div>
  );
}

export function Game({ code, players, questionCount, you }: GameProps) {
  const [game, setGame] = useState<GameState | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // Something that happened by itself, like a question that ran out of time
  const [notice, setNotice] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  // The answer being sent right now, to show on its button
  const [sending, setSending] = useState<Reply | null>(null);
  // The moment this question closes, on this device's clock
  const [closesAt, setClosesAt] = useState(0);
  const [now, setNow] = useState(0);

  // An answer is on its way, so nothing else may be sent
  const busy = useRef(false);
  const shownQuestion = useRef<string | null>(null);
  // Taps before this moment are ignored
  const ignoreTapsUntil = useRef(0);
  const input = useRef<HTMLInputElement | null>(null);
  const questionArea = useRef<HTMLElement | null>(null);

  // Put the question the server gave us on the screen
  const show = useCallback((state: GameState) => {
    const moment = rightNow();
    setGame(state);
    setNow(moment);
    setClosesAt(moment + state.question_seconds_left * 1000);
    const id = state.current?.id ?? null;
    if (id !== shownQuestion.current) {
      shownQuestion.current = id;
      ignoreTapsUntil.current = moment + NEW_QUESTION_PAUSE_MS;
      setTyped("");
      setProblem(null);
    }
  }, []);

  // Ask the server which question we're on. It keeps the time, so it always knows best.
  const load = useCallback(async () => {
    try {
      show(await api<GameState>(`/play/${code}/game`));
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Couldn't load the question. Refresh the page.");
    }
  }, [code, show]);

  // Load the question, and again when you come back from another tab or app
  useEffect(() => {
    let cancelled = false;
    api<GameState>(`/play/${code}/game`)
      .then((state) => {
        if (!cancelled) show(state);
      })
      .catch((err) => {
        if (!cancelled) setProblem(err instanceof ApiError ? err.message : "Couldn't load the question. Refresh the page.");
      });
    function handleReturn() {
      if (document.visibilityState === "visible" && !busy.current) void load();
    }
    document.addEventListener("visibilitychange", handleReturn);
    return () => {
      cancelled = true;
      document.removeEventListener("visibilitychange", handleReturn);
    };
  }, [code, load, show]);

  const current = game?.current ?? null;
  const currentId = current?.id ?? null;
  const number = game?.number ?? 0;

  // Send an answer and show the question that comes back
  const send = useCallback(
    async (question: GameQuestion, reply: Reply) => {
      if (busy.current) return;
      busy.current = true;
      setSending(reply);
      setProblem(null);
      const post = (body: Reply) =>
        api<GameState>(`/play/${code}/answer`, { method: "POST", body: { question_id: question.id, ...body } });
      try {
        show(await post(reply));
      } catch (err) {
        if (err instanceof ApiError && err.status === 409) {
          // This question is closed on the server, or the whole challenge is over
          await load();
        } else {
          setProblem(err instanceof ApiError ? err.message : "Couldn't send that answer. Try again.");
        }
      } finally {
        busy.current = false;
        setSending(null);
      }
    },
    [code, load, show],
  );

  // Tick the clock
  useEffect(() => {
    if (currentId === null) return;
    const ticker = setInterval(() => setNow(rightNow()), 200);
    return () => clearInterval(ticker);
  }, [currentId]);

  // When the time is up, what you typed is sent for you. The server closes the question a moment later.
  const lastTyped = useRef("");
  useEffect(() => {
    lastTyped.current = typed.trim();
  }, [typed]);
  useEffect(() => {
    if (current === null) return;
    const question = current;
    const timer = setTimeout(async () => {
      // An answer that is already on its way counts, so leave it alone
      if (busy.current) return;
      const answer = question.options.length === 0 ? lastTyped.current : "";
      setNotice(answer ? `Time ran out on question ${number}. We sent what you typed.` : `Time ran out on question ${number}.`);
      if (answer) await send(question, { typed: answer });
      // Still here means it wasn't a number, or there was nothing to send
      if (shownQuestion.current === question.id) await send(question, { passed: true });
    }, Math.max(0, closesAt - rightNow()));
    // With a bad connection nothing may have come back yet, so keep asking
    const rescue = setInterval(() => {
      if (rightNow() >= closesAt + STUCK_AFTER_MS && !busy.current) void load();
    }, STUCK_AFTER_MS);
    return () => {
      clearTimeout(timer);
      clearInterval(rescue);
    };
  }, [current, closesAt, number, send, load]);

  // Every new question starts in view and ready for typing, and on a phone the keyboard stays open
  useEffect(() => {
    if (currentId === null) return;
    input.current?.focus({ preventScroll: true });
    const top = questionArea.current?.getBoundingClientRect().top ?? BELOW_CLOCK;
    if (top < BELOW_CLOCK) window.scrollBy({ top: top - BELOW_CLOCK });
  }, [currentId]);

  function choose(reply: Reply) {
    if (current === null || rightNow() < ignoreTapsUntil.current) return;
    setNotice(null);
    void send(current, reply);
  }

  function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (typed.trim() !== "") choose({ typed: typed.trim() });
  }

  if (game === null) {
    return problem ? (
      <p role="alert" className={`mt-8 ${ALERT}`}>
        {problem}
      </p>
    ) : (
      <p role="status" className="mt-8 text-sm text-graphite">
        Loading the question…
      </p>
    );
  }

  const typing = current !== null && current.options.length === 0;
  const secondsLeft = Math.max(0, Math.ceil((closesAt - now) / 1000));
  const behindYou = current === null ? questionCount : number - 1;
  const passing = sending !== null && "passed" in sending;

  return (
    <>
      {current && (
        <>
          <QuestionClock secondsLeft={secondsLeft} of={game.question_seconds} number={number} count={game.question_count} />

          <section ref={questionArea} className="mt-8">
            {notice && (
              <p role="status" className="mb-4 text-sm text-graphite">
                {notice}
              </p>
            )}
            <h2
              key={current.id}
              dir="auto"
              className="animate-enter text-pretty text-2xl font-semibold leading-snug text-ink sm:text-[28px]"
            >
              {typing ? <MathText text={current.text} /> : current.text}
            </h2>

            {typing ? (
              <form onSubmit={handleSubmit} noValidate className="mt-8 flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-end">
                <div className="min-w-0 flex-1">
                  <label htmlFor="typed-answer" className="text-sm text-graphite">
                    Your answer
                  </label>
                  <input
                    ref={input}
                    id="typed-answer"
                    type="text"
                    autoComplete="off"
                    autoCorrect="off"
                    autoCapitalize="off"
                    spellCheck={false}
                    enterKeyHint="send"
                    maxLength={40}
                    value={typed}
                    onChange={(event) => setTyped(event.target.value)}
                    aria-invalid={problem !== null}
                    aria-describedby="answer-hint"
                    className="mt-1 w-full border-0 border-b-2 border-line bg-transparent px-0 pb-2 pt-1 font-display text-4xl font-bold tabular-nums text-ink outline-none transition-colors hover:border-line-strong focus:border-brand"
                  />
                </div>
                {problem && (
                  <p role="alert" className={`sm:order-last sm:w-full ${ALERT}`}>
                    {problem}
                  </p>
                )}
                <button
                  type="submit"
                  aria-busy={sending !== null && !passing}
                  disabled={typed.trim() === ""}
                  className={BIG_PRIMARY_BUTTON}
                >
                  {sending !== null && !passing ? "Locking in…" : "Lock it in"}
                </button>
              </form>
            ) : (
              <div key={`options-${current.id}`} dir="auto" className="mt-8 flex animate-enter flex-col gap-3">
                {current.options.map((option, index) => {
                  const chosen = sending !== null && "chosen_index" in sending && sending.chosen_index === index;
                  return (
                    <button
                      key={index}
                      type="button"
                      onClick={() => choose({ chosen_index: index })}
                      aria-busy={chosen}
                      className={`flex min-h-16 items-center gap-5 rounded-2xl border px-5 py-4 text-start text-base outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${
                        chosen ? "border-brand bg-brand text-on-brand" : "border-line bg-panel text-ink hover:border-line-strong"
                      }`}
                    >
                      <span className="w-5 shrink-0 font-display text-xl font-bold">{OPTION_LETTERS[index]}</span>
                      <span>{option}</span>
                    </button>
                  );
                })}
              </div>
            )}

            <div className="mt-5 flex flex-col items-start gap-3 sm:flex-row sm:justify-between sm:gap-6">
              <p id="answer-hint" className="text-sm text-graphite">
                {typing
                  ? "Type an exact number like 12, -5, 3/4 or 0.5. If it doesn't end, like 0.333…, write a fraction. You can't go back afterwards."
                  : "Tap an answer to lock it in. You can't go back afterwards."}
              </p>
              <button
                type="button"
                onClick={() => choose({ passed: true })}
                aria-busy={passing}
                className={`-mx-3 shrink-0 whitespace-nowrap ${TEXT_BUTTON}`}
              >
                I don&apos;t know
              </button>
            </div>
          </section>
        </>
      )}

      {!current && (
        <section className="mt-10 border-y border-rule py-10">
          <h2 className="text-2xl font-semibold text-ink">You&apos;re through all the questions.</h2>
          <p role="status" className="mt-2 text-[15px] text-graphite">
            The results appear as soon as everyone has finished.
          </p>
        </section>
      )}

      {problem && !typing && (
        <p role="alert" className={`mt-6 ${ALERT}`}>
          {problem}
        </p>
      )}

      <section aria-labelledby="progress-title" className="mt-14">
        <h2 id="progress-title" className="text-lg font-semibold text-ink">
          Progress
        </h2>
        <ul className="mt-4 border-t border-rule">
          {players.map((player) => {
            // Your own count updates the instant you answer
            const done = player.username === you ? Math.max(player.answered, behindYou) : player.answered;
            const share = questionCount > 0 ? Math.min(100, (done / questionCount) * 100) : 0;
            return (
              <li key={player.username} className="flex items-center gap-4 border-b border-rule py-3 text-[15px] text-ink">
                <Avatar name={nameOf(player)} username={player.username} avatarUrl={player.avatar_url} size="sm" />
                <span className="flex w-28 min-w-0 sm:w-44">
                  <span dir="auto" className="min-w-0 truncate">
                    {nameOf(player)}
                  </span>
                  {player.username === you && <span className="ms-1 shrink-0 text-graphite">(you)</span>}
                </span>
                <span className="h-1 flex-1 overflow-hidden rounded-full bg-line" aria-hidden="true">
                  <span className="block h-full rounded-full bg-brand transition-[width]" style={{ width: `${share}%` }} />
                </span>
                <span className="w-12 shrink-0 text-right text-sm tabular-nums text-graphite">
                  {done}/{questionCount}
                </span>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
