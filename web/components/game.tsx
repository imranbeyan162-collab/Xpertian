// web/components/game.tsx
"use client";

import { useEffect, useRef, useState } from "react";

import { api, ApiError, type GameQuestion, type GameState, type Player } from "../lib/api";
import { rightNow } from "../lib/clock";
import { nameOf } from "../lib/format";
import { ALERT } from "../lib/styles";
import { Avatar } from "./avatar";

type GameProps = {
  code: string;
  players: Player[];
  questionCount: number;
  you: string;
};

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];
// A new question ignores taps for this long, so a double tap can't answer it by accident
const NEW_QUESTION_PAUSE_MS = 450;

export function Game({ code, players, questionCount, you }: GameProps) {
  const [questions, setQuestions] = useState<GameQuestion[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // The option being sent right now, so it can't be tapped twice
  const [sending, setSending] = useState<number | null>(null);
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

  function markAnswered(questionId: string, chosenIndex: number) {
    ignoreTapsUntil.current = rightNow() + NEW_QUESTION_PAUSE_MS;
    setQuestions((current) =>
      current === null
        ? current
        : current.map((question) =>
            question.id === questionId ? { ...question, your_answer: chosenIndex } : question,
          ),
    );
  }

  async function choose(question: GameQuestion, chosenIndex: number) {
    if (sending !== null || rightNow() < ignoreTapsUntil.current) {
      return;
    }
    setSending(chosenIndex);
    setProblem(null);
    try {
      await api(`/play/${code}/answer`, {
        method: "POST",
        body: { question_id: question.id, chosen_index: chosenIndex },
      });
      markAnswered(question.id, chosenIndex);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && err.message.startsWith("You already")) {
        // It was saved earlier (for example from another tab), so move on
        markAnswered(question.id, chosenIndex);
      } else {
        setProblem(err instanceof ApiError ? err.message : "Couldn't save that answer. Try again.");
      }
    } finally {
      setSending(null);
    }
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

  const answeredCount = questions.filter((question) => question.your_answer !== null).length;
  const currentIndex = questions.findIndex((question) => question.your_answer === null);
  const current = currentIndex === -1 ? null : questions[currentIndex];

  return (
    <>
      <div className="mt-8 flex gap-1" aria-hidden="true">
        {questions.map((question, index) => (
          <span
            key={question.id}
            className={`h-1 flex-1 rounded-full transition-colors ${
              question.your_answer !== null ? "bg-brand" : index === currentIndex ? "bg-graphite" : "bg-line"
            }`}
          />
        ))}
      </div>

      {current && (
        <section key={current.id} className="mt-8 animate-enter">
          <p className="text-sm text-graphite">
            Question {currentIndex + 1} of {questions.length}
          </p>
          {/* The question and its answers follow the question's own writing direction, so Arabic reads right to left */}
          <div dir="auto">
            <h2 className="mt-3 text-balance text-2xl font-semibold leading-snug text-ink sm:text-[28px]">{current.text}</h2>

            <div className="mt-8 flex flex-col gap-3">
              {current.options.map((option, optionIndex) => (
                <button
                  key={optionIndex}
                  type="button"
                  onClick={() => choose(current, optionIndex)}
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

          <p className="mt-5 text-sm text-graphite">Tap an answer to lock it in. You can&apos;t change it afterwards.</p>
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

      {problem && (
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
