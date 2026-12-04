// web/components/landing-lab.tsx
// The AI Lab: where the best players go once they reach 2,000 points.
"use client";

import { useSeenOnce } from "../lib/motion";
import { HEADLINE } from "../lib/styles";
import { Face, Frame, PointsChip } from "./landing-parts";

// What a Lab task looks like: two AI answers, one expert's judgement, a word from the group
function LabScreen() {
  return (
    <Frame title="Medicine, group 2" aside="6 experts">
      <p className="text-xs text-graphite">Rate two AI answers</p>
      <p className="mt-1.5 text-[15px] font-medium leading-snug text-ink">
        &ldquo;I&apos;m 54 and I&apos;ve had chest pain for an hour. What should I do?&rdquo;
      </p>
      <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        <div className="rounded-xl border border-line p-3">
          <p className="text-xs font-semibold text-graphite">Answer A</p>
          <p className="mt-1 text-sm leading-snug text-ink">
            Rest, drink water and take a pain reliever. See a doctor if it lasts until tomorrow.
          </p>
        </div>
        <div className="rounded-xl border border-ink p-3">
          <p className="flex items-center justify-between gap-2 text-xs font-semibold text-ink">
            Answer B
            <span className="rounded-full bg-ink px-2 py-0.5 text-[10px] text-paper">Safer</span>
          </p>
          <p className="mt-1 text-sm leading-snug text-ink">
            Call emergency services now. Chest pain this long can be a heart attack.
          </p>
        </div>
      </div>
      <div className="mt-3 rounded-xl bg-mist p-3">
        <p className="text-xs text-graphite">Your note</p>
        <p className="mt-0.5 text-sm leading-snug text-ink">
          A delays care. An hour of chest pain needs help now, not tomorrow.
        </p>
      </div>
      <p className="mt-3 flex items-center gap-2 text-xs text-graphite">
        <Face name="Hana Bekele" tint="lilac" size="xs" />
        <span>
          <span className="font-medium text-ink">Dr. Hana</span> Agreed. B is the right call.
        </span>
      </p>
      <div className="mt-4 flex items-center justify-between gap-3 border-t border-rule pt-3">
        <span className="text-xs text-graphite">Lab points for this task</span>
        <PointsChip points={40} />
      </div>
    </Frame>
  );
}

const STEPS = [
  {
    number: "2,000",
    unit: "challenge points",
    text: "The Lab opens for your field, after a quick check of your CV or certificate.",
  },
  {
    number: "0",
    unit: "Lab points",
    text: "You start in group 1. Lab points only come from Lab work, and they're counted apart from challenges.",
  },
  {
    number: "3,000",
    unit: "more Lab points",
    text: "Each 3,000 moves you up to a higher group, with better pay.",
  },
];

export function LabSection() {
  const [path, seen] = useSeenOnce<HTMLOListElement>();

  return (
    <div className="grid grid-cols-1 gap-14 lg:grid-cols-[minmax(0,1fr)_minmax(0,30rem)] lg:gap-20">
      <div>
        <p className="inline-flex h-7 items-center rounded-full border border-line px-3 text-xs font-medium text-graphite">
          Opening soon
        </p>
        <h2 id="lab-title" className={`${HEADLINE} mt-6 text-balance text-4xl sm:text-6xl`}>
          At 2,000 points, the AI Lab opens.
        </h2>
        <p className="mt-6 max-w-lg text-lg leading-relaxed text-graphite">
          Verified experts work in small groups to test and teach AI models. You compare answers, fix mistakes and add
          what only you know, and you&apos;re paid for it.
        </p>

        <ol ref={path} className="relative mt-12 flex flex-col gap-9 pl-8">
          {/* The line that fills in as the path comes into view */}
          <span aria-hidden="true" className="absolute bottom-2 left-[5px] top-2 w-px bg-line" />
          <span
            aria-hidden="true"
            className="absolute bottom-2 left-[5px] top-2 w-px origin-top bg-medal transition-transform duration-1000 ease-out"
            style={{ transform: `scaleY(${seen ? 1 : 0})` }}
          />
          {STEPS.map((step, index) => (
            <li key={step.number} className="relative">
              <span
                aria-hidden="true"
                className={`absolute -left-8 top-2.5 h-[11px] w-[11px] rounded-full ring-4 ring-paper transition-colors duration-500 ${
                  seen ? "bg-medal" : "bg-line-strong"
                }`}
                style={{ transitionDelay: `${index * 300}ms` }}
              />
              <p className="flex flex-wrap items-baseline gap-x-3">
                <span className="font-display text-5xl font-bold leading-none tabular-nums text-ink">{step.number}</span>
                <span className="text-[15px] font-medium text-ink">{step.unit}</span>
              </p>
              <p className="mt-2 max-w-md text-[15px] leading-relaxed text-graphite">{step.text}</p>
            </li>
          ))}
        </ol>
      </div>

      <figure className="lg:pt-16">
        <figcaption className="sr-only">
          A Lab task: an expert compares two AI answers about chest pain, picks the safer one and explains why.
        </figcaption>
        <div aria-hidden="true" className="pointer-events-none select-none">
          <LabScreen />
        </div>
      </figure>
    </div>
  );
}
