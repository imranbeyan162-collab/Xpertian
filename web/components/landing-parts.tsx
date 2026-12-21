// web/components/landing-parts.tsx
// Small pieces for drawing the product on the front page: people, points and app windows.

import type { ReactNode } from "react";

import { LogoMark } from "./logo";

export { PointsChip } from "./points-chip";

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
