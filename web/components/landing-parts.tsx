// web/components/landing-parts.tsx
// Small pieces for drawing the product on the front page: people, points and app windows.

import type { ReactNode } from "react";

import { formatPoints } from "../lib/points";
import { LogoMark } from "./logo";

export type Tint = "sand" | "sky" | "rose" | "sage" | "lilac" | "ink";

const TINTS: Record<Tint, string> = {
  sand: "bg-tint-sand text-on-tint",
  sky: "bg-tint-sky text-on-tint",
  rose: "bg-tint-rose text-on-tint",
  sage: "bg-tint-sage text-on-tint",
  lilac: "bg-tint-lilac text-on-tint",
  ink: "bg-ink text-paper",
};

const FACE_SIZES = {
  xs: "h-6 w-6 text-[10px]",
  sm: "h-8 w-8 text-xs",
  md: "h-10 w-10 text-sm",
} as const;

function initialsOf(name: string): string {
  const words = name.trim().split(/\s+/);
  const first = Array.from(words[0] ?? "")[0] ?? "";
  const last = words.length > 1 ? (Array.from(words[words.length - 1])[0] ?? "") : "";
  return (first + last).toUpperCase();
}

// A made-up person's initials in a soft circle
export function Face({
  name,
  tint,
  size = "md",
  className = "",
}: {
  name: string;
  tint: Tint;
  size?: keyof typeof FACE_SIZES;
  className?: string;
}) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 select-none items-center justify-center rounded-full font-semibold ${FACE_SIZES[size]} ${TINTS[tint]} ${className}`}
    >
      {initialsOf(name)}
    </span>
  );
}

const CHIP_SIZES = {
  sm: "h-6 min-w-10 px-2 text-base",
  md: "h-8 min-w-14 px-3 text-xl",
  lg: "h-12 min-w-20 px-4 text-4xl",
} as const;

// Points won or lost. Only points you win get the medal colour.
// `shown` is the number on screen while it counts up to `points`.
export function PointsChip({
  points,
  shown = points,
  size = "md",
  className = "",
}: {
  points: number;
  shown?: number;
  size?: keyof typeof CHIP_SIZES;
  className?: string;
}) {
  const look =
    points > 0 ? "bg-medal text-on-medal" : points < 0 ? "bg-mist text-ink" : "border border-line text-graphite";
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-display font-bold leading-none tabular-nums ${CHIP_SIZES[size]} ${look} ${className}`}
    >
      {formatPoints(shown)}
    </span>
  );
}

// A window of the app, with the name of the screen at the top
export function Frame({
  title,
  aside,
  children,
  className = "",
}: {
  title: string;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`overflow-hidden rounded-[22px] border border-line bg-panel shadow-lift ${className}`}>
      <div className="flex items-center justify-between gap-3 border-b border-rule px-4 py-3 text-xs">
        <span className="flex min-w-0 items-center gap-2 font-medium text-ink">
          <LogoMark className="h-3.5 w-3.5" />
          <span className="truncate">{title}</span>
        </span>
        {aside && <span className="shrink-0 text-graphite">{aside}</span>}
      </div>
      <div className="p-4 sm:p-5">{children}</div>
    </div>
  );
}
