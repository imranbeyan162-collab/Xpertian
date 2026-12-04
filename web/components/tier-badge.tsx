// web/components/tier-badge.tsx

const SIZES = {
  sm: "h-8 w-8 rounded-lg text-base",
  md: "h-11 w-11 rounded-xl text-xl",
  lg: "h-16 w-16 rounded-2xl text-3xl",
};

// A tier's number in a rounded square. Your own tier is filled in.
// The AI Training Lab tiers (Apex Core and up) have a gold number.
export function TierBadge({
  tier,
  size = "md",
  filled = false,
  lab = false,
}: {
  tier: number;
  size?: keyof typeof SIZES;
  filled?: boolean;
  lab?: boolean;
}) {
  const look = filled ? "bg-brand text-on-brand" : `border border-line bg-paper ${lab ? "text-gold" : "text-ink"}`;
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center font-display font-bold leading-none tabular-nums ${SIZES[size]} ${look}`}
    >
      {tier}
    </span>
  );
}
