// web/components/results.tsx
"use client";

import { useEffect, useState, type ReactNode } from "react";

import { api, ApiError, type GameState } from "../lib/api";
import { nameOf, ordinal } from "../lib/format";
import { ALERT, HEADLINE } from "../lib/styles";
import { Avatar } from "./avatar";
import { Icon } from "./icons";
import { PointsChip } from "./points-chip";

type ResultsProps = {
  code: string;
  you: string;
  // Something to show between the ranking and the answers, like the voice call
  between?: ReactNode;
};

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];

// "You won 15 points in Medicine. You now have 115." and friends
function pointsSentence(change: number, field: string, total: number): string {
  if (change > 0) return `You won ${change} points in ${field}. You now have ${total.toLocaleString("en")}.`;
  if (change < 0) return `You lost ${Math.abs(change)} points in ${field}. You now have ${total.toLocaleString("en")}.`;
  return `Your points in ${field} stay at ${total.toLocaleString("en")}.`;
}

export function Results({ code, you, between }: ResultsProps) {
  const [game, setGame] = useState<GameState | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  // Ask for the final result. If the server's clock is a moment behind ours, ask again.
  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const state = await api<GameState>(`/play/${code}/game`);
        if (cancelled) return;
        if (state.status === "finished") {
          setGame(state);
          setProblem(null);
          return;
        }
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status >= 400 && err.status < 500) {
          setProblem(err.message);
          return;
        }
        setProblem("Lost the connection. Trying again…");
      }
      timer = setTimeout(load, 1000);
    }

    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [code]);

  if (game === null) {
    return problem ? (
      <p role="alert" className={`mt-8 ${ALERT}`}>
        {problem}
      </p>
    ) : (
      <p role="status" className="mt-8 text-sm text-graphite">
        Counting the scores…
      </p>
    );
  }

  const total = game.questions.length;
  const yourPlace = game.ranking.findIndex((row) => row.username === you) + 1;
  const yourRow = yourPlace > 0 ? game.ranking[yourPlace - 1] : null;

  return (
    <>
      <section aria-labelledby="ranking-title" className="mt-12">
        <h2 id="ranking-title" className="sr-only">
          Ranking
        </h2>
        {yourRow && (
          <>
            <p className={`${HEADLINE} text-3xl sm:text-4xl`}>
              You finished {ordinal(yourPlace)} of {game.ranking.length}.
            </p>
            <p className="mt-3 text-[15px] text-graphite">
              {yourRow.correct} of {total} correct.
            </p>
          </>
        )}
        {game.points_on && yourRow && yourRow.points_change !== null && game.your_total !== null ? (
          <p className="mt-4 flex flex-wrap items-center gap-3 text-[15px] font-medium text-ink">
            <PointsChip points={yourRow.points_change} />
            {pointsSentence(yourRow.points_change, game.field_name, game.your_total)}
          </p>
        ) : (
          game.points_note && <p className="mt-4 text-[15px] text-graphite">{game.points_note}</p>
        )}

        <ol className="mt-8 border-t border-line">
          {game.ranking.map((row, index) => (
            <li
              key={row.username}
              className={`flex items-center gap-4 border-b border-rule py-4 sm:gap-5 ${row.username === you ? "bg-mist" : ""}`}
            >
              <span
                className={`w-12 shrink-0 text-center font-display text-4xl font-bold leading-none tabular-nums ${
                  index === 0 ? "text-gold" : "text-ink"
                }`}
              >
                {index + 1}
              </span>
              <Avatar name={nameOf(row)} username={row.username} avatarUrl={row.avatar_url} size="md" />
              <span className="min-w-0 flex-1">
                <span className="flex min-w-0 text-[15px] font-semibold text-ink">
                  <span dir="auto" className="min-w-0 truncate">
                    {nameOf(row)}
                  </span>
                  {row.username === you && <span className="ms-1 shrink-0 font-normal text-graphite">(you)</span>}
                </span>
                <span className="block text-sm text-graphite">
                  {row.correct} of {total} correct
                </span>
              </span>
              {game.points_on && row.points_change !== null && (
                <span className="shrink-0 pr-2">
                  <PointsChip points={row.points_change} />
                </span>
              )}
            </li>
          ))}
        </ol>
      </section>

      {between}

      <section aria-labelledby="answers-title" className="mt-14">
        <h2 id="answers-title" className="text-lg font-semibold text-ink">
          Answers
        </h2>
        <ol className="mt-4 border-t border-rule">
          {game.questions.map((question, questionIndex) => {
            const gotIt = question.your_answer !== null && question.your_answer === question.correct_index;
            return (
              <li key={question.id} className="border-b border-rule py-6">
                <div className="flex items-baseline justify-between gap-4">
                  <p className="text-sm text-graphite">Question {questionIndex + 1}</p>
                  {gotIt ? (
                    <span className="inline-flex items-center gap-1 text-sm font-medium text-good">
                      <Icon name="check" className="h-4 w-4" />
                      You got it
                    </span>
                  ) : question.your_answer === null ? (
                    <span className="text-sm text-graphite">Not answered</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-sm font-medium text-live">
                      <Icon name="x" className="h-4 w-4" />
                      Missed
                    </span>
                  )}
                </div>
                {/* The question and its answers follow the question's own writing direction */}
                <div dir="auto">
                  <p className="mt-2 text-[17px] font-semibold leading-snug text-ink">{question.text}</p>
                  <ul className="mt-4 flex flex-col gap-2">
                    {question.options.map((option, optionIndex) => {
                      const isRight = optionIndex === question.correct_index;
                      const isYours = optionIndex === question.your_answer;
                      return (
                        <li
                          key={optionIndex}
                          className={`flex items-center gap-4 rounded-xl border px-4 py-2.5 text-[15px] ${
                            isRight
                              ? "border-good text-ink"
                              : isYours
                                ? "border-live text-ink"
                                : "border-transparent text-graphite"
                          }`}
                        >
                          <span className="w-4 shrink-0 font-display font-bold">{OPTION_LETTERS[optionIndex]}</span>
                          <span className="min-w-0 flex-1">{option}</span>
                          {isRight && <span className="shrink-0 text-sm font-medium text-good">Correct answer</span>}
                          {isYours && !isRight && <span className="shrink-0 text-sm font-medium text-live">Your answer</span>}
                        </li>
                      );
                    })}
                  </ul>
                </div>
              </li>
            );
          })}
        </ol>
      </section>
    </>
  );
}
