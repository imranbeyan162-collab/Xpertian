"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type SyntheticEvent } from "react";

import { api, ApiError, type NewChallenge } from "../lib/api";
import { INPUT, PRIMARY_BUTTON, SECONDARY_BUTTON, SMALL_BUTTON } from "../lib/styles";
import { useCurrentUser } from "../lib/use-current-user";
import { Logo } from "./logo";

const MAX_QUESTIONS = 50;
const MIN_OPTIONS = 2;
const MAX_OPTIONS = 6;

const TIMERS = [
  { seconds: 60, label: "1 minute" },
  { seconds: 120, label: "2 minutes" },
  { seconds: 300, label: "5 minutes" },
  { seconds: 600, label: "10 minutes" },
  { seconds: 900, label: "15 minutes" },
  { seconds: 1800, label: "30 minutes" },
];

type DraftQuestion = {
  key: number;
  text: string;
  options: string[];
  correctIndex: number;
};

function blankQuestion(key: number): DraftQuestion {
  return { key, text: "", options: ["", ""], correctIndex: 0 };
}

// The same rules the API enforces, checked early so people get a quick, clear message
function findProblem(title: string, questions: DraftQuestion[]): string | null {
  const cleanTitle = title.trim();
  if (cleanTitle.length < 3) {
    return "Give your challenge a title of at least 3 characters.";
  }
  if (cleanTitle.length > 120) {
    return "Keep the title to 120 characters or fewer.";
  }
  for (let index = 0; index < questions.length; index += 1) {
    const question = questions[index];
    const name = `Question ${index + 1}`;
    const text = question.text.trim();
    if (text.length === 0) {
      return `${name} is empty. Type the question.`;
    }
    if (text.length > 500) {
      return `${name} is too long. Keep it to 500 characters or fewer.`;
    }
    const options = question.options.map((option) => option.trim());
    if (options.some((option) => option.length === 0)) {
      return `${name} has an empty option. Fill it in or remove it.`;
    }
    if (options.some((option) => option.length > 200)) {
      return `${name} has an option that is too long. Keep options to 200 characters or fewer.`;
    }
    if (new Set(options.map((option) => option.toLowerCase())).size !== options.length) {
      return `${name} has the same option twice. Make each option different.`;
    }
  }
  return null;
}

export function ChallengeForm() {
  const router = useRouter();
  const [user] = useCurrentUser();
  const nextKey = useRef(1);

  const [title, setTitle] = useState("");
  const [seconds, setSeconds] = useState(300);
  const [questions, setQuestions] = useState<DraftQuestion[]>([blankQuestion(0)]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Only logged-in people can create challenges
  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  function updateQuestion(key: number, change: (question: DraftQuestion) => DraftQuestion) {
    setQuestions((current) => current.map((question) => (question.key === key ? change(question) : question)));
  }

  function addQuestion() {
    const key = nextKey.current;
    nextKey.current += 1;
    setQuestions((current) => [...current, blankQuestion(key)]);
  }

  function removeQuestion(key: number) {
    setQuestions((current) => current.filter((question) => question.key !== key));
  }

  function setOption(key: number, optionIndex: number, value: string) {
    updateQuestion(key, (question) => ({
      ...question,
      options: question.options.map((option, index) => (index === optionIndex ? value : option)),
    }));
  }

  function addOption(key: number) {
    updateQuestion(key, (question) => ({ ...question, options: [...question.options, ""] }));
  }

  function removeOption(key: number, optionIndex: number) {
    updateQuestion(key, (question) => {
      // Keep the "correct" mark on the same option after one is removed
      let correctIndex = question.correctIndex;
      if (optionIndex < correctIndex) {
        correctIndex -= 1;
      } else if (optionIndex === correctIndex) {
        correctIndex = 0;
      }
      return {
        ...question,
        options: question.options.filter((_, index) => index !== optionIndex),
        correctIndex,
      };
    });
  }

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }

    const problem = findProblem(title, questions);
    if (problem) {
      setError(problem);
      return;
    }

    const challenge: NewChallenge = {
      title: title.trim(),
      duration_seconds: seconds,
      questions: questions.map((question) => ({
        text: question.text.trim(),
        options: question.options.map((option) => option.trim()),
        correct_index: question.correctIndex,
      })),
    };

    setBusy(true);
    setError(null);
    try {
      await api("/challenges", { method: "POST", body: challenge });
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
      <header className="mx-auto flex w-full max-w-2xl items-center justify-between px-4 py-5">
        <Link href="/" aria-label="Arena home">
          <Logo />
        </Link>
        <Link href="/" className={SMALL_BUTTON}>
          Cancel
        </Link>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 pb-16">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Create a challenge</h1>
        <p className="mt-1 text-sm text-muted">
          Write your questions, tick the right answer for each one, and pick a timer.
        </p>

        <form
          onSubmit={handleSubmit}
          onChange={() => setError(null)}
          noValidate
          className="mt-6 flex flex-col gap-5"
        >
          <section className="flex flex-col gap-4 rounded-2xl border border-line bg-panel p-5 sm:flex-row">
            <div className="flex flex-1 flex-col gap-1.5">
              <label htmlFor="title" className="text-sm font-medium text-ink">
                Title
              </label>
              <input
                id="title"
                type="text"
                placeholder="Quick maths"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                className={`h-11 ${INPUT}`}
              />
            </div>
            <div className="flex flex-col gap-1.5 sm:w-44">
              <label htmlFor="timer" className="text-sm font-medium text-ink">
                Timer
              </label>
              <select
                id="timer"
                value={seconds}
                onChange={(event) => setSeconds(Number(event.target.value))}
                className={`h-11 ${INPUT}`}
              >
                {TIMERS.map((timer) => (
                  <option key={timer.seconds} value={timer.seconds}>
                    {timer.label}
                  </option>
                ))}
              </select>
            </div>
          </section>

          {questions.map((question, questionIndex) => (
            <section key={question.key} className="rounded-2xl border border-line bg-panel p-5">
              <div className="flex items-center justify-between gap-3">
                <h2 className="text-sm font-semibold text-gold">Question {questionIndex + 1}</h2>
                {questions.length > 1 && (
                  <button type="button" onClick={() => removeQuestion(question.key)} className={SMALL_BUTTON}>
                    Remove question
                  </button>
                )}
              </div>

              <label htmlFor={`question-${question.key}`} className="sr-only">
                Question {questionIndex + 1} text
              </label>
              <textarea
                id={`question-${question.key}`}
                rows={2}
                placeholder="What is 7 x 8?"
                value={question.text}
                onChange={(event) =>
                  updateQuestion(question.key, (current) => ({ ...current, text: event.target.value }))
                }
                className={`mt-3 resize-y py-2.5 ${INPUT}`}
              />

              <fieldset className="mt-4">
                <legend className="text-sm text-muted">Options. Tick the right answer.</legend>
                <div className="mt-2 flex flex-col gap-2">
                  {question.options.map((option, optionIndex) => (
                    <div key={optionIndex} className="flex items-center gap-2">
                      <input
                        type="radio"
                        name={`correct-${question.key}`}
                        aria-label={`Option ${optionIndex + 1} is the right answer`}
                        checked={question.correctIndex === optionIndex}
                        onChange={() =>
                          updateQuestion(question.key, (current) => ({ ...current, correctIndex: optionIndex }))
                        }
                        className="h-5 w-5 shrink-0 accent-primary"
                      />
                      <input
                        type="text"
                        aria-label={`Option ${optionIndex + 1}`}
                        placeholder={`Option ${optionIndex + 1}`}
                        value={option}
                        onChange={(event) => setOption(question.key, optionIndex, event.target.value)}
                        className={`h-10 ${INPUT}`}
                      />
                      {question.options.length > MIN_OPTIONS && (
                        <button
                          type="button"
                          aria-label={`Remove option ${optionIndex + 1}`}
                          onClick={() => removeOption(question.key, optionIndex)}
                          className={`shrink-0 ${SMALL_BUTTON}`}
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  ))}
                </div>
                {question.options.length < MAX_OPTIONS && (
                  <button type="button" onClick={() => addOption(question.key)} className={`mt-3 ${SMALL_BUTTON}`}>
                    Add option
                  </button>
                )}
              </fieldset>
            </section>
          ))}

          {questions.length < MAX_QUESTIONS && (
            <button type="button" onClick={addQuestion} className={SECONDARY_BUTTON}>
              Add question
            </button>
          )}

          {error && (
            <p role="alert" className="rounded-lg bg-danger-bg px-3 py-2 text-sm text-danger">
              {error}
            </p>
          )}

          <button type="submit" aria-busy={busy} className={PRIMARY_BUTTON}>
            {busy ? "Creating challenge…" : "Create challenge"}
          </button>
        </form>
      </main>
    </>
  );
}