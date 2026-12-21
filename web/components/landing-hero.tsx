// web/components/landing-hero.tsx
// The challenge on the front page: a real question against four other players, with real points at the end.
"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { rightNow } from "../lib/clock";
import { formatClock, ordinal } from "../lib/format";
import { useCountUp } from "../lib/motion";
import { pointsByPlace } from "../lib/points";
import { BIG_PRIMARY_BUTTON, PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { Icon } from "./icons";
import { Face, PointsChip, type Tint } from "./landing-parts";

const SECONDS = 20;
const OPTIONS = ["6", "7", "9", "11"];
const ANSWER = 1;
const LETTERS = ["A", "B", "C", "D"];

// The maths reads left to right in every language. The marks around it keep it in one piece inside Arabic.
const maths = (text: string) => `\u2066${text}\u2069`;
const GIVEN = maths("x + 1/x = 3");
const ASKED = maths("x² + 1/x²");

// The same question in a few of the languages people play in
const LANGUAGES = [
  { code: "en", name: "English", text: `If ${GIVEN}, what is ${ASKED}?` },
  { code: "am", name: "አማርኛ", text: `${GIVEN} ከሆነ፣ ${ASKED} ስንት ነው?` },
  { code: "ar", name: "العربية", text: `إذا كان ${GIVEN}، فما قيمة ${ASKED}؟` },
  { code: "hi", name: "हिन्दी", text: `यदि ${GIVEN} है, तो ${ASKED} का मान क्या है?` },
  { code: "sw", name: "Kiswahili", text: `Ikiwa ${GIVEN}, ${ASKED} ni ngapi?` },
];

type Player = { name: string; short: string; tint: Tint; you: boolean; right: boolean; at: number | null };

// The other four players: how many seconds they take, and whether they get it right
const RIVALS: Player[] = [
  { name: "Lina Tesfaye", short: "Lina", tint: "sand", you: false, right: true, at: 7.4 },
  { name: "Omar Haddad", short: "Omar", tint: "sky", you: false, right: true, at: 11.2 },
  { name: "Sara Ahmed", short: "Sara", tint: "rose", you: false, right: false, at: 5.3 },
  { name: "Kenji Sato", short: "Kenji", tint: "sage", you: false, right: true, at: 16.8 },
];

const POINTS = pointsByPlace(RIVALS.length + 1);

// Right answers first, fastest first. Then wrong answers, then no answer.
function rank(players: Player[]): Player[] {
  const group = (player: Player) => (player.at === null ? 2 : player.right ? 0 : 1);
  return [...players].sort((a, b) => group(a) - group(b) || (a.at ?? 0) - (b.at ?? 0));
}

function detailOf(player: Player): string {
  if (player.at === null) return "No answer";
  return `${player.right ? "Right" : "Wrong"} in ${player.at.toFixed(1)} s`;
}

type Phase = "ready" | "playing" | "finishing" | "done";

export function HeroChallenge() {
  const [phase, setPhase] = useState<Phase>("ready");
  const [language, setLanguage] = useState(0);
  const [startedAt, setStartedAt] = useState(0);
  const [now, setNow] = useState(0);
  const [chosen, setChosen] = useState<number | null>(null);
  // Seconds you took, or null if the clock ran out
  const [yourTime, setYourTime] = useState<number | null>(null);
  // How many of the others have answered while the round finishes after you
  const [caughtUp, setCaughtUp] = useState(0);
  const resultsHeading = useRef<HTMLParagraphElement | null>(null);
  const firstChoice = useRef<HTMLButtonElement | null>(null);

  const elapsed = phase === "playing" ? Math.max(0, (now - startedAt) / 1000) : (yourTime ?? SECONDS);

  // The clock, while you play
  useEffect(() => {
    if (phase !== "playing") {
      return;
    }
    const ticker = setInterval(() => {
      const current = Date.now();
      setNow(current);
      if (current - startedAt >= SECONDS * 1000) {
        setYourTime(null);
        setPhase("finishing");
      }
    }, 100);
    return () => clearInterval(ticker);
  }, [phase, startedAt]);

  // After you answer, the others finish quickly, then the results come in
  useEffect(() => {
    if (phase !== "finishing") {
      return;
    }
    const waiting = RIVALS.filter((rival) => rival.at !== null && rival.at > elapsed).length;
    if (caughtUp >= waiting) {
      const timer = setTimeout(() => setPhase("done"), 350);
      return () => clearTimeout(timer);
    }
    const timer = setTimeout(() => setCaughtUp((count) => count + 1), 260);
    return () => clearTimeout(timer);
  }, [phase, caughtUp, elapsed]);

  // Keep keyboards and screen readers with the action: the choices when you start, the result at the end
  useEffect(() => {
    if (phase === "playing") {
      firstChoice.current?.focus({ preventScroll: true });
    }
    if (phase === "done") {
      resultsHeading.current?.focus({ preventScroll: true });
    }
  }, [phase]);

  function start() {
    const current = Date.now();
    setStartedAt(current);
    setNow(current);
    setChosen(null);
    setYourTime(null);
    setCaughtUp(0);
    setPhase("playing");
  }

  function choose(index: number) {
    if (phase !== "playing") {
      return;
    }
    setChosen(index);
    setYourTime(Math.max(0.1, Math.round(((rightNow() - startedAt) / 1000) * 10) / 10));
    setPhase("finishing");
  }

  const you: Player = { name: "You", short: "You", tint: "ink", you: true, right: chosen === ANSWER, at: yourTime };
  const players = [...RIVALS, you];
  const standings = rank(players);
  const yourPlace = standings.findIndex((player) => player.you);
  const yourPoints = POINTS[yourPlace];
  const shownPoints = useCountUp(Math.abs(yourPoints), phase === "done");

  const secondsLeft = phase === "ready" ? SECONDS : Math.max(0, Math.ceil(SECONDS - elapsed));
  const share = phase === "ready" ? 100 : Math.max(0, ((SECONDS - elapsed) / SECONDS) * 100);
  const hurry = phase === "playing" && secondsLeft <= 3;
  const question = LANGUAGES[language];

  // Whether a rival has answered yet, as far as the screen shows
  function hasAnswered(rival: Player): boolean {
    if (phase === "ready") return false;
    if (phase === "done") return true;
    if (rival.at !== null && rival.at <= elapsed) return true;
    if (phase !== "finishing") return false;
    // After you answer, the ones still thinking finish one after another, quickest first
    const late = RIVALS.filter((other) => other.at !== null && other.at > elapsed).sort(
      (a, b) => (a.at ?? 0) - (b.at ?? 0),
    );
    const position = late.indexOf(rival);
    return position !== -1 && position < caughtUp;
  }

  return (
    <section aria-label="Try a challenge" className="rounded-[28px] border border-line bg-panel shadow-lift">
      <div className="flex items-start justify-between gap-4 px-5 pt-5 sm:px-7 sm:pt-6">
        <div className="pt-1">
          <p className="flex items-center gap-2 text-sm font-medium text-ink">
            {phase === "playing" || phase === "finishing" ? (
              <>
                <span className="h-2 w-2 rounded-full bg-live" />
                Live
              </>
            ) : phase === "done" ? (
              "Results"
            ) : (
              "Try a challenge"
            )}
          </p>
          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-sm text-graphite">
            <span>Mathematics</span>
            <span>5 players</span>
            <span className="inline-flex items-center gap-1.5">
              <PointsChip points={POINTS[0]} size="sm" />
              to the winner
            </span>
          </p>
        </div>
        <p
          className={`font-display text-6xl font-bold leading-[0.8] tabular-nums sm:text-7xl ${hurry ? "text-live" : "text-ink"}`}
        >
          <span className="sr-only">Time left: </span>
          {formatClock(secondsLeft)}
        </p>
      </div>
      <div className="mx-5 mt-5 h-1 overflow-hidden rounded-full bg-line sm:mx-7" aria-hidden="true">
        <div
          className={`h-full rounded-full transition-[width] duration-100 ease-linear ${hurry ? "bg-live" : "bg-brand"}`}
          style={{ width: `${share}%` }}
        />
      </div>

      <div className="flex min-h-[25rem] flex-col px-5 pb-6 pt-5 sm:px-7 sm:pb-7">
        {phase !== "done" ? (
          <>
            <div role="group" aria-label="Language of the question" className="-mx-1 flex flex-wrap gap-1.5">
              {LANGUAGES.map((item, index) => (
                <button
                  key={item.code}
                  type="button"
                  lang={item.code}
                  aria-pressed={index === language}
                  onClick={() => setLanguage(index)}
                  className={`h-8 rounded-full px-3 text-[13px] font-medium outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${
                    index === language ? "bg-ink text-paper" : "text-graphite hover:bg-mist hover:text-ink"
                  }`}
                >
                  {item.name}
                </button>
              ))}
            </div>

            <p
              lang={question.code}
              dir={question.code === "ar" ? "rtl" : "ltr"}
              aria-live="polite"
              className="mt-5 min-h-[3.75rem] text-[22px] font-semibold leading-snug text-ink"
            >
              {/* A new language fades in. The line around it stays, so screen readers read out the change. */}
              <span key={question.code} className="block animate-fade">
                {question.text}
              </span>
            </p>

            {phase === "ready" ? (
              <div className="mt-4 rounded-2xl bg-mist px-4 py-3 text-sm text-graphite">
                The choices appear when you press Play. Nobody sees who was right until the clock stops.
              </div>
            ) : (
              <div className="mt-4 grid animate-fade grid-cols-2 gap-2.5">
                {OPTIONS.map((option, index) => {
                  const picked = chosen === index;
                  return (
                    <button
                      key={option}
                      ref={index === 0 ? firstChoice : undefined}
                      type="button"
                      onClick={() => choose(index)}
                      disabled={phase !== "playing"}
                      className={`flex h-14 items-center gap-3 rounded-2xl border px-4 text-left text-base outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${
                        picked
                          ? "border-ink bg-ink text-paper"
                          : phase === "playing"
                            ? "border-line text-ink hover:border-line-strong"
                            : "border-line text-graphite"
                      }`}
                    >
                      <span className="w-4 font-display text-lg font-bold">{LETTERS[index]}</span>
                      <span className="flex-1">{option}</span>
                    </button>
                  );
                })}
              </div>
            )}

            <ul aria-label="Players" className="mt-6 grid grid-cols-5 gap-2">
              {players.map((player, index) => {
                const answered = player.you ? yourTime !== null && phase !== "ready" : hasAnswered(player);
                const status =
                  phase === "ready"
                    ? "Ready"
                    : answered
                      ? "Answered"
                      : player.you && phase === "finishing"
                        ? "No answer"
                        : "Thinking";
                return (
                  <li key={player.name} className="flex min-w-0 flex-col items-center text-center">
                    <span className="relative animate-arrive" style={{ animationDelay: `${150 + index * 110}ms` }}>
                      <Face name={player.name} tint={player.tint} />
                      {answered && (
                        <span className="absolute -bottom-0.5 -right-0.5 flex h-4 w-4 animate-arrive items-center justify-center rounded-full bg-ink text-paper ring-2 ring-panel">
                          <Icon name="check" className="h-2.5 w-2.5" />
                        </span>
                      )}
                    </span>
                    <span className="mt-1.5 w-full truncate text-xs font-medium text-ink">{player.short}</span>
                    <span className={`w-full truncate text-[11px] ${answered ? "text-ink" : "text-graphite"}`}>{status}</span>
                  </li>
                );
              })}
            </ul>

            <div className="mt-auto pt-6">
              {phase === "ready" && (
                <button type="button" onClick={start} className={`w-full ${BIG_PRIMARY_BUTTON}`}>
                  Play this question
                </button>
              )}
              {phase === "playing" && <p className="text-center text-sm text-graphite">Pick an answer before the clock stops.</p>}
              {phase === "finishing" && (
                <p role="status" className="text-center text-sm text-graphite">
                  {yourTime === null ? "Time's up." : "Answer locked in."} Waiting for the others…
                </p>
              )}
            </div>
          </>
        ) : (
          <>
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <p ref={resultsHeading} tabIndex={-1} className="text-[22px] font-semibold leading-snug text-ink outline-none">
                  You placed {ordinal(yourPlace + 1)} of {players.length}.
                </p>
                <p className="mt-1 text-sm text-graphite">
                  The answer is {OPTIONS[ANSWER]}.{" "}
                  {chosen === ANSWER ? "You got it." : chosen === null ? "You ran out of time." : "Not this time."}
                </p>
              </div>
              <PointsChip points={yourPoints} shown={Math.sign(yourPoints) * shownPoints} size="lg" />
            </div>
            <ol aria-label="Ranking" className="mt-5 flex flex-col">
              {standings.map((player, index) => (
                <li
                  key={player.name}
                  className={`flex animate-rise items-center gap-3 rounded-xl px-2.5 py-2 ${player.you ? "bg-mist" : ""}`}
                  style={{ animationDelay: `${index * 70}ms` }}
                >
                  <span className="w-5 text-center font-display text-xl font-bold leading-none tabular-nums text-ink">
                    {index + 1}
                  </span>
                  <Face name={player.name} tint={player.tint} size="sm" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-[15px] font-medium text-ink">{player.you ? "You" : player.name}</span>
                    <span className="block truncate text-xs text-graphite">{detailOf(player)}</span>
                  </span>
                  <PointsChip points={POINTS[index]} />
                </li>
              ))}
            </ol>
            <div className="mt-auto flex flex-col gap-2 pt-5 sm:flex-row sm:items-center">
              <Link href="/signup" className={PRIMARY_BUTTON}>
                Sign up to play for points
              </Link>
              <button type="button" onClick={start} className={TEXT_BUTTON}>
                Play again
              </button>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
