// web/components/results.tsx
"use client";

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";

import { api, ApiError, type GameQuestion, type GameState, type ReportReason } from "../lib/api";
import { nameOf, ordinal } from "../lib/format";
import { isAnswered } from "../lib/questions";
import { ALERT, HEADLINE, SECONDARY_BUTTON, SMALL_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { Figure } from "./figure";
import { Icon } from "./icons";
import { MathText } from "./math-text";
import { PointsChip } from "./points-chip";

type ResultsProps = {
  code: string;
  you: string;
  // Something to show between the ranking and the answers, like the voice call
  between?: ReactNode;
};

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];

// "You won 100 points in Geometry. You now have 300." and friends
function pointsSentence(change: number, topic: string, total: number): string {
  if (change > 0) return `You won ${change} points in ${topic}. You now have ${total.toLocaleString("en")}.`;
  if (change < 0) return `You lost ${Math.abs(change)} points in ${topic}. You now have ${total.toLocaleString("en")}.`;
  return `Your points in ${topic} stay at ${total.toLocaleString("en")}.`;
}

const REASONS: { value: ReportReason; label: string }[] = [
  { value: "wrong_answer", label: "The answer is wrong" },
  { value: "unclear", label: "It's unclear" },
  { value: "other", label: "Something else" },
];

// Tell us a question is broken, so nobody gets it again
function Report({ code, question }: { code: string; question: GameQuestion }) {
  const [step, setStep] = useState<"closed" | "open" | "sending" | "sent">(question.reported ? "sent" : "closed");
  const [problem, setProblem] = useState<string | null>(null);

  async function send(reason: ReportReason) {
    setStep("sending");
    setProblem(null);
    try {
      await api(`/play/${code}/report`, { method: "POST", body: { question_id: question.id, reason } });
      setStep("sent");
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Couldn't send that. Try again.");
      setStep("open");
    }
  }

  if (step === "sent") {
    return (
      <p role="status" className="mt-3 text-sm text-graphite">
        Reported. Thank you, we&apos;ll check this question.
      </p>
    );
  }
  if (step === "closed") {
    return (
      <button type="button" onClick={() => setStep("open")} className={`-ml-3 mt-2 ${TEXT_BUTTON}`}>
        Report a problem
      </button>
    );
  }
  return (
    <div role="group" aria-label="What's wrong with this question?" className="mt-4">
      <p className="text-sm font-medium text-ink">What&apos;s wrong with it?</p>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {REASONS.map((reason) => (
          <button key={reason.value} type="button" disabled={step === "sending"} onClick={() => send(reason.value)} className={SMALL_BUTTON}>
            {reason.label}
          </button>
        ))}
        <button type="button" disabled={step === "sending"} onClick={() => setStep("closed")} className={TEXT_BUTTON}>
          Cancel
        </button>
      </div>
      {problem && (
        <p role="alert" className={`mt-3 ${ALERT}`}>
          {problem}
        </p>
      )}
    </div>
  );
}

// What you typed next to the right answer
function TypedAnswers({ question }: { question: GameQuestion }) {
  return (
    <dl className="mt-4 flex flex-wrap gap-x-10 gap-y-3">
      <div>
        <dt className="text-sm text-graphite">Correct answer</dt>
        <dd className="font-display text-2xl font-bold tabular-nums text-ink">{question.correct_answer}</dd>
      </div>
      {question.your_typed !== null && !question.got_it && (
        <div className="min-w-0">
          <dt className="text-sm text-graphite">Your answer</dt>
          <dd className="break-words font-display text-2xl font-bold tabular-nums text-live">{question.your_typed}</dd>
        </div>
      )}
    </dl>
  );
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
            {pointsSentence(yourRow.points_change, game.topic_name, game.your_total)}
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

      <Link href="/challenges/new" className={`mt-8 ${SECONDARY_BUTTON}`}>
        New challenge
      </Link>

      {between}

      <section aria-labelledby="answers-title" className="mt-14">
        <h2 id="answers-title" className="text-lg font-semibold text-ink">
          Answers
        </h2>
        <ol className="mt-4 border-t border-rule">
          {game.questions.map((question, questionIndex) => {
            const typed = question.options.length === 0;
            return (
              <li key={question.id} className="border-b border-rule py-6">
                <div className="flex items-baseline justify-between gap-4">
                  <p className="text-sm text-graphite">Question {questionIndex + 1}</p>
                  {question.got_it ? (
                    <span className="inline-flex items-center gap-1 text-sm font-medium text-good">
                      <Icon name="check" className="h-4 w-4" />
                      You got it
                    </span>
                  ) : !isAnswered(question) ? (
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
                  <p className="mt-2 text-[17px] font-semibold leading-snug text-ink">
                    {typed ? <MathText text={question.text} /> : question.text}
                  </p>
                  {question.drawing && <Figure drawing={question.drawing} />}
                  {typed && <TypedAnswers question={question} />}
                  <ul className={typed ? "hidden" : "mt-4 flex flex-col gap-2"}>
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
                <Report code={code} question={question} />
              </li>
            );
          })}
        </ol>
      </section>
    </>
  );
}
