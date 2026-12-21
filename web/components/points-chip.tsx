// web/components/points-chip.tsx
import { formatPoints } from "../lib/points";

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
