// web/components/game.tsx
"use client";

import { useEffect, useRef, useState, type SyntheticEvent } from "react";

import { api, ApiError, type GameQuestion, type GameState, type Player } from "../lib/api";
import { rightNow } from "../lib/clock";
import { nameOf } from "../lib/format";
import { isAnswered, nextQuestion } from "../lib/questions";
import { ALERT, BIG_PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { MathText } from "./math-text";

type GameProps = {
  code: string;
  players: Player[];
  questionCount: number;
  you: string;
};

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];
// A new question ignores taps for this long, so a double tap can't answer it by accident
const NEW_QUESTION_PAUSE_MS = 450;

// Where you type a number. It starts empty and ready for every new question.
function NumberAnswer({
  busy,
  problem,
  onSend,
}: {
  busy: boolean;
  // What was wrong with the last try, shown right here where you're looking
  problem: string | null;
  onSend: (typed: string) => void;
}) {
  const [typed, setTyped] = useState("");

  function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (typed.trim() !== "") onSend(typed.trim());
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="mt-8 flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-end">
      <div className="min-w-0 flex-1">
        <label htmlFor="typed-answer" className="text-sm text-graphite">
          Your answer
        </label>
        <input
          id="typed-answer"
          type="text"
          autoFocus
          autoComplete="off"
          autoCorrect="off"
          autoCapitalize="off"
          spellCheck={false}
          enterKeyHint="send"
          maxLength={40}
          value={typed}
          onChange={(event) => setTyped(event.target.value)}
          aria-invalid={problem !== null}
          aria-describedby="typed-hint"
          className="mt-1 w-full border-0 border-b-2 border-line bg-transparent px-0 pb-2 pt-1 font-display text-4xl font-bold tabular-nums text-ink outline-none transition-colors hover:border-line-strong focus:border-brand"
        />
      </div>
      {problem && (
        <p role="alert" className={`sm:order-last sm:w-full ${ALERT}`}>
          {problem}
        </p>
      )}
      <button type="submit" aria-busy={busy} disabled={typed.trim() === ""} className={BIG_PRIMARY_BUTTON}>
        {busy ? "Locking in…" : "Lock it in"}
      </button>
    </form>
  );
}

export function Game({ code, players, questionCount, you }: GameProps) {
  const [questions, setQuestions] = useState<GameQuestion[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // The answer being sent right now, so it can't be sent twice
  const [sending, setSending] = useState<number | string | null>(null);
  // Questions you put off until later, in the order you skipped them
  const [skipped, setSkipped] = useState<string[]>([]);
  // Taps before this moment are ignored
  const ignoreTapsUntil = useRef(0);

  // Fetch the questions once. Answers you already gave come back with them.
  useEffect(() => {
    let cancelled = false;
    api<GameState>(`/play/${code}/game`)
      .then((state) => {
        if (!cancelled) setQuestions(state.questions);
      })
      .catch((err) => {
        if (!cancelled) {
          setProblem(err instanceof ApiError ? err.message : "Couldn't load the questions. Refresh the page.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [code]);

  function markAnswered(questionId: string, answer: number | string) {
    ignoreTapsUntil.current = rightNow() + NEW_QUESTION_PAUSE_MS;
    setQuestions((current) =>
      current === null
        ? current
        : current.map((question) =>
            question.id !== questionId
              ? question
              : typeof answer === "number"
                ? { ...question, your_answer: answer }
                : { ...question, your_typed: answer },
          ),
    );
  }

  // Send the option you picked (a number) or the number you typed (text)
  async function send(question: GameQuestion, answer: number | string) {
    if (sending !== null || rightNow() < ignoreTapsUntil.current) {
      return;
    }
    setSending(answer);
    setProblem(null);
    try {
      await api(`/play/${code}/answer`, {
        method: "POST",
        body: { question_id: question.id, ...(typeof answer === "number" ? { chosen_index: answer } : { typed: answer }) },
      });
      markAnswered(question.id, answer);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && err.message.startsWith("You already")) {
        // It was saved earlier (for example from another tab), so move on
        markAnswered(question.id, answer);
      } else {
        setProblem(err instanceof ApiError ? err.message : "Couldn't save that answer. Try again.");
      }
    } finally {
      setSending(null);
    }
  }

  function skip(question: GameQuestion) {
    ignoreTapsUntil.current = rightNow() + NEW_QUESTION_PAUSE_MS;
    setProblem(null);
    setSkipped((current) => [...current.filter((id) => id !== question.id), question.id]);
  }

  if (questions === null) {
    return problem ? (
      <p role="alert" className={`mt-8 ${ALERT}`}>
        {problem}
      </p>
    ) : (
      <p role="status" className="mt-8 text-sm text-graphite">
        Loading the questions…
      </p>
    );
  }

  const answeredCount = questions.filter(isAnswered).length;
  const current = nextQuestion(questions, skipped);
  const currentIndex = current === null ? -1 : questions.indexOf(current);
  const typing = current !== null && current.options.length === 0;

  return (
    <>
      <div className="mt-8 flex gap-1" aria-hidden="true">
        {questions.map((question, index) => (
          <span
            key={question.id}
            className={`h-1 flex-1 rounded-full transition-colors ${
              isAnswered(question) ? "bg-brand" : index === currentIndex ? "bg-graphite" : "bg-line"
            }`}
          />
        ))}
      </div>

      {current && (
        <section key={current.id} className="mt-8 animate-enter">
          <p className="text-sm text-graphite">
            Question {currentIndex + 1} of {questions.length}
          </p>
          <div dir="auto">
            <h2 className="mt-3 text-balance text-2xl font-semibold leading-snug text-ink sm:text-[28px]">
              {typing ? <MathText text={current.text} /> : current.text}
            </h2>

            {typing && <NumberAnswer busy={sending !== null} problem={problem} onSend={(typed) => send(current, typed)} />}

            <div className={typing ? "hidden" : "mt-8 flex flex-col gap-3"}>
              {current.options.map((option, optionIndex) => (
                <button
                  key={optionIndex}
                  type="button"
                  onClick={() => send(current, optionIndex)}
                  aria-busy={sending === optionIndex}
                  className={`flex min-h-16 items-center gap-5 rounded-2xl border px-5 py-4 text-start text-base outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${
                    sending === optionIndex ? "border-brand bg-brand text-on-brand" : "border-line bg-panel text-ink hover:border-line-strong"
                  }`}
                >
                  <span className="w-5 shrink-0 font-display text-xl font-bold">{OPTION_LETTERS[optionIndex]}</span>
                  <span>{option}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
            <p id="typed-hint" className="text-sm text-graphite">
              {typing
                ? "Type a number like 12, -5, 3/4 or 0.5. If it doesn't end, like 0.333…, write a fraction. You can't change it afterwards."
                : "Tap an answer to lock it in. You can't change it afterwards."}
            </p>
            {questions.length - answeredCount > 1 && (
              <button type="button" onClick={() => skip(current)} className={`-mx-3 ${TEXT_BUTTON}`}>
                Skip for now
              </button>
            )}
          </div>
        </section>
      )}

      {!current && (
        <section className="mt-10 border-y border-rule py-10">
          <h2 className="text-2xl font-semibold text-ink">All answers locked in.</h2>
          <p className="mt-2 text-[15px] text-graphite">
            The ranking appears when everyone has finished or the clock stops.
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
            const answered = player.username === you ? Math.max(player.answered, answeredCount) : player.answered;
            const share = questionCount > 0 ? Math.min(100, (answered / questionCount) * 100) : 0;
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
                  {answered}/{questionCount}
                </span>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
