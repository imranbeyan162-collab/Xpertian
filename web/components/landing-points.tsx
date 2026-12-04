// web/components/landing-points.tsx
// The points rule as a chart you can play with: pick how many players, see what each place wins or loses.
"use client";

import { useState } from "react";

import { ordinal } from "../lib/format";
import { useSeenOnce } from "../lib/motion";
import { formatPoints, MAX_PLAYERS, MAX_POINTS, MIN_PLAYERS, pointsByPlace } from "../lib/points";

// The tallest bar fills this much of its half, leaving room for the number above it
const TALLEST = 0.82;

function Column({ value, grown }: { value: number; grown: boolean }) {
  const share = grown ? (Math.abs(value) / MAX_POINTS) * TALLEST : 0;
  const label = "absolute inset-x-0 text-center font-display text-base font-bold leading-none tabular-nums sm:text-xl";
  const moving = "transition-[bottom,top,transform] duration-500 ease-out";
  return (
    <div className="flex h-full flex-col">
      <div className="relative flex-1">
        {value > 0 && (
          <>
            <div
              className={`absolute inset-x-0 bottom-0 mx-auto h-full max-w-14 origin-bottom rounded-t-lg bg-medal ${moving}`}
              style={{ transform: `scaleY(${share})` }}
            />
            <span className={`${label} text-ink ${moving}`} style={{ bottom: `calc(${share * 100}% + 6px)` }}>
              {formatPoints(value)}
            </span>
          </>
        )}
        {value === 0 && <span className={`${label} bottom-1.5 text-graphite`}>0</span>}
      </div>
      <div className="relative flex-1">
        {value < 0 && (
          <>
            <div
              className={`absolute inset-x-0 top-0 mx-auto h-full max-w-14 origin-top rounded-b-lg bg-line ${moving}`}
              style={{ transform: `scaleY(${share})` }}
            />
            <span className={`${label} text-graphite ${moving}`} style={{ top: `calc(${share * 100}% + 6px)` }}>
              {formatPoints(value)}
            </span>
          </>
        )}
      </div>
    </div>
  );
}

export function PointsExplainer() {
  const [players, setPlayers] = useState(5);
  const [chart, seen] = useSeenOnce<HTMLDivElement>();
  const points = pointsByPlace(players);
  const columns = { gridTemplateColumns: `repeat(${players}, minmax(0, 1fr))` };
  const summary = points.map((value, index) => `${ordinal(index + 1)} place ${formatPoints(value)}`).join(", ");

  return (
    <div className="rounded-[28px] border border-line bg-panel p-5 sm:p-8">
      <div className="flex items-end justify-between gap-4">
        <label htmlFor="points-players" className="pb-1 text-sm font-medium text-ink">
          Players in the challenge
        </label>
        <output htmlFor="points-players" className="font-display text-5xl font-bold leading-[0.8] tabular-nums text-ink">
          {players}
        </output>
      </div>
      <input
        id="points-players"
        type="range"
        min={MIN_PLAYERS}
        max={MAX_PLAYERS}
        step={1}
        value={players}
        aria-valuetext={`${players} players`}
        onChange={(event) => setPlayers(Number(event.target.value))}
        className="mt-5 h-6 w-full cursor-pointer accent-ink"
      />

      <div ref={chart} role="img" aria-label={`With ${players} players: ${summary}.`} className="relative mt-8 h-64 sm:h-72">
        <div aria-hidden="true" className="absolute inset-x-0 top-1/2 z-10 h-px bg-ink" />
        <div aria-hidden="true" className="grid h-full gap-1.5 sm:gap-2" style={columns}>
          {points.map((value, index) => (
            <Column key={index} value={value} grown={seen} />
          ))}
        </div>
      </div>
      <div aria-hidden="true" className="mt-3 grid gap-1.5 sm:gap-2" style={columns}>
        {points.map((_, index) => (
          <span key={index} className="truncate text-center text-xs text-graphite">
            {ordinal(index + 1)}
          </span>
        ))}
      </div>
    </div>
  );
}
