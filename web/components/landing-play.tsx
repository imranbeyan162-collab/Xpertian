// web/components/landing-play.tsx
// The ways to play, each shown as the screen you'd actually see.
"use client";

import { useRef, useState, type KeyboardEvent, type ReactNode } from "react";

import { Icon } from "./icons";
import { Face, Frame, type Tint } from "./landing-parts";

// ---------- With friends: the waiting room, with voice ----------

function FriendsScreen() {
  const people: { name: string; tint: Tint; state: string }[] = [
    { name: "You", tint: "ink", state: "Host" },
    { name: "Lina Tesfaye", tint: "sand", state: "Joined" },
    { name: "Omar Haddad", tint: "sky", state: "Joined" },
    { name: "Kenji Sato", tint: "sage", state: "Invited" },
  ];
  return (
    <Frame title="Waiting room" aside="4 players">
      <p className="text-xl font-semibold leading-snug text-ink">Friday geometry night</p>
      <p className="mt-0.5 text-sm text-graphite">10 questions in 5 minutes</p>

      <div className="mt-4 flex items-center justify-between gap-3 rounded-2xl bg-mist px-3.5 py-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ink text-paper">
            <Icon name="mic" className="h-4 w-4" />
          </span>
          <span className="min-w-0">
            <span className="block text-sm font-semibold text-ink">Voice chat</span>
            <span className="block truncate text-xs text-graphite">Lina is talking</span>
          </span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Face name="Lina Tesfaye" tint="sand" size="sm" className="ring-2 ring-online ring-offset-2 ring-offset-mist" />
          <Face name="Omar Haddad" tint="sky" size="sm" />
          <Face name="You" tint="ink" size="sm" />
        </div>
      </div>

      <ul className="mt-4 border-t border-rule">
        {people.map((person) => (
          <li key={person.name} className="flex items-center gap-3 border-b border-rule py-2.5">
            <Face name={person.name} tint={person.tint} size="sm" />
            <span className="min-w-0 flex-1 truncate text-sm font-medium text-ink">{person.name}</span>
            <span className={`text-xs ${person.state === "Invited" ? "text-graphite" : "text-ink"}`}>{person.state}</span>
          </li>
        ))}
      </ul>
      <div className="mt-4 flex items-center justify-between gap-3">
        <span className="inline-flex h-9 items-center rounded-full bg-brand px-4 text-sm font-semibold text-on-brand">
          Start challenge
        </span>
        <span className="text-xs text-graphite">Same questions, same clock</span>
      </div>
    </Frame>
  );
}

// ---------- At your level: finding people near your score ----------

const SCALE_FROM = 1700;
const SCALE_TO = 2200;
const YOURS = 1940;
const RANGE = 100;

function along(points: number): string {
  return `${((points - SCALE_FROM) / (SCALE_TO - SCALE_FROM)) * 100}%`;
}

function LevelScreen() {
  const found: { name: string; tint: Tint; points: number }[] = [
    { name: "Amina Yusuf", tint: "rose", points: 1972 },
    { name: "Daniel Mekonnen", tint: "sand", points: 1915 },
    { name: "Priya Nair", tint: "lilac", points: 2031 },
    { name: "Carlos Ruiz", tint: "sky", points: 1868 },
  ];
  const farAway = [1745, 1790, 2105, 2160];
  return (
    <Frame title="Find a match" aside="Mathematics">
      <p className="text-xs text-graphite">Your points in Mathematics</p>
      <p className="mt-1 font-display text-6xl font-bold leading-[0.85] tabular-nums text-ink">1,940</p>

      <div className="relative mt-6 h-10">
        <div className="absolute inset-x-0 top-1/2 h-px bg-line" />
        <div
          className="absolute top-1 bottom-1 rounded-full bg-mist ring-1 ring-line-strong"
          style={{ left: along(YOURS - RANGE), width: `${((2 * RANGE) / (SCALE_TO - SCALE_FROM)) * 100}%` }}
        />
        {farAway.map((points) => (
          <span
            key={points}
            className="absolute top-1/2 h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-line-strong"
            style={{ left: along(points) }}
          />
        ))}
        {found.map((person) => (
          <span
            key={person.name}
            className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-graphite"
            style={{ left: along(person.points) }}
          />
        ))}
        <span
          className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full bg-ink ring-4 ring-panel"
          style={{ left: along(YOURS) }}
        />
      </div>
      <div className="relative mt-1 h-4 text-[11px] tabular-nums text-graphite">
        <span className="absolute -translate-x-1/2" style={{ left: along(YOURS - RANGE) }}>
          1,840
        </span>
        <span className="absolute -translate-x-1/2" style={{ left: along(YOURS + RANGE) }}>
          2,040
        </span>
      </div>

      <p className="mt-4 text-sm font-medium text-ink">Found 4 people within 100 points</p>
      <ul className="mt-2 border-t border-rule">
        {found.map((person) => (
          <li key={person.name} className="flex items-center gap-3 border-b border-rule py-2">
            <Face name={person.name} tint={person.tint} size="sm" />
            <span className="min-w-0 flex-1 truncate text-sm font-medium text-ink">{person.name}</span>
            <span className="font-display text-lg font-bold tabular-nums text-ink">{person.points.toLocaleString("en")}</span>
          </li>
        ))}
      </ul>
      <p className="mt-3 flex items-center gap-2 text-xs text-ink">
        <span className="h-2 w-2 rounded-full bg-live" />
        Starting in 0:05
      </p>
    </Frame>
  );
}

// ---------- Any topic: the AI writes the questions ----------

function TopicScreen() {
  return (
    <Frame title="New challenge" aside="Nobody sees the answers">
      <p className="text-xs text-graphite">What&apos;s it about?</p>
      <p className="mt-1.5 border-b-2 border-ink pb-3 text-2xl font-medium leading-snug text-ink">
        Modular arithmetic, olympiad style
      </p>
      <div className="mt-4 flex flex-wrap gap-1.5">
        {["Number theory", "Geometry", "Combinatorics", "Probability"].map((topic) => (
          <span key={topic} className="inline-flex h-7 items-center rounded-full bg-mist px-3 text-xs font-medium text-ink">
            {topic}
          </span>
        ))}
      </div>
      <dl className="mt-5 border-t border-rule">
        {[
          { name: "Questions", value: "10" },
          { name: "Difficulty", value: "Hard" },
          { name: "Time", value: "15 min" },
        ].map((row) => (
          <div key={row.name} className="flex items-baseline justify-between gap-3 border-b border-rule py-3">
            <dt className="text-sm text-graphite">{row.name}</dt>
            <dd className="font-display text-xl font-bold leading-none tabular-nums text-ink">{row.value}</dd>
          </div>
        ))}
      </dl>
      <span className="mt-5 inline-flex h-9 items-center rounded-full bg-brand px-4 text-sm font-semibold text-on-brand">
        Generate challenge
      </span>
    </Frame>
  );
}

// ---------- The tabs ----------

// soon: we show it because it's next, but it isn't in the app yet
type Mode = { key: string; tab: string; text: string; picture: string; screen: () => ReactNode; soon?: boolean };

const MODES: Mode[] = [
  {
    key: "friends",
    tab: "With friends",
    text: "Invite your connections and talk by voice while everyone joins. Start when you're ready. Points count for 2 to 10 players.",
    picture: "A waiting room with four players, where Lina is talking in the voice chat.",
    screen: FriendsScreen,
  },
  {
    key: "topic",
    tab: "On any topic",
    text: "Name a topic. The AI writes the questions and hides the answers from everyone, you included. These are just for fun: points come from our own mathematics questions.",
    picture: "Making a challenge about modular arithmetic: 10 hard questions in 15 minutes.",
    screen: TopicScreen,
  },
  {
    key: "level",
    tab: "At your level",
    text: "We'll find you opponents close to your own points, so nobody at 200 has to face someone at 2,000.",
    picture: "Finding a mathematics match for someone with 1,940 points: four people between 1,840 and 2,040 are found.",
    screen: LevelScreen,
    soon: true,
  },
];

export function WaysToPlay({ heading }: { heading: ReactNode }) {
  const [active, setActive] = useState(0);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const mode = MODES[active];
  const Screen = mode.screen;

  // Arrow keys move between the tabs, like in any app
  function handleKeys(event: KeyboardEvent<HTMLDivElement>) {
    const moves: Record<string, number> = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
    let next: number | null = null;
    if (event.key in moves) next = (active + moves[event.key] + MODES.length) % MODES.length;
    if (event.key === "Home") next = 0;
    if (event.key === "End") next = MODES.length - 1;
    if (next === null) return;
    event.preventDefault();
    setActive(next);
    tabs.current[next]?.focus();
  }

  return (
    <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,30rem)] lg:gap-20">
      <div>
        {heading}
        <div
          role="tablist"
          aria-label="Ways to play"
          aria-orientation="vertical"
          onKeyDown={handleKeys}
          className="mt-10 flex flex-col border-t border-rule"
        >
          {MODES.map((item, index) => {
            const selected = index === active;
            return (
              <button
                key={item.key}
                ref={(element: HTMLButtonElement | null) => {
                  tabs.current[index] = element;
                }}
                id={`play-tab-${item.key}`}
                type="button"
                role="tab"
                aria-selected={selected}
                aria-controls={`play-panel-${item.key}`}
                tabIndex={selected ? 0 : -1}
                onClick={() => setActive(index)}
                className="group relative flex flex-col items-start gap-1 border-b border-rule py-5 pl-5 pr-2 text-left outline-none focus-visible:bg-mist"
              >
                <span
                  aria-hidden="true"
                  className={`absolute bottom-5 left-0 top-5 w-0.5 rounded-full transition-colors duration-300 ${
                    selected ? "bg-ink" : "bg-transparent"
                  }`}
                />
                <span
                  className={`text-lg font-semibold transition-colors ${selected ? "text-ink" : "text-graphite group-hover:text-ink"}`}
                >
                  {item.tab}
                  {item.soon && (
                    <span className="ml-3 inline-flex h-6 items-center rounded-full border border-line px-2.5 align-middle text-xs font-medium text-graphite">
                      Coming soon
                    </span>
                  )}
                </span>
                <span className="max-w-md text-[15px] leading-relaxed text-graphite">{item.text}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div
        key={mode.key}
        id={`play-panel-${mode.key}`}
        role="tabpanel"
        aria-labelledby={`play-tab-${mode.key}`}
        className="animate-fade"
      >
        <figure>
          <figcaption className="sr-only">{mode.picture}</figcaption>
          <div aria-hidden="true" className="pointer-events-none select-none">
            <Screen />
          </div>
        </figure>
      </div>
    </div>
  );
}
