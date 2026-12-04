// web/lib/styles.ts
// Shared looks, so every button and field in the app matches.

const FOCUS_RING =
  "outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 focus-visible:ring-offset-paper";

// In the brand colour, for the one main thing to do on a screen
export const PRIMARY_BUTTON =
  "inline-flex h-11 items-center justify-center gap-2 rounded-full bg-brand px-5 text-sm font-semibold text-on-brand " +
  "transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-50 " +
  FOCUS_RING;

export const BIG_PRIMARY_BUTTON =
  "inline-flex h-12 items-center justify-center gap-2 rounded-full bg-brand px-6 text-[15px] font-semibold text-on-brand " +
  "transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-50 " +
  FOCUS_RING;

// Outlined, for the second choice
export const SECONDARY_BUTTON =
  "inline-flex h-11 items-center justify-center gap-2 rounded-full border border-line bg-paper px-5 text-sm " +
  "font-semibold text-ink transition-colors hover:border-line-strong hover:bg-mist disabled:opacity-50 " +
  FOCUS_RING;

export const BIG_SECONDARY_BUTTON =
  "inline-flex h-12 items-center justify-center gap-2 rounded-full border border-line bg-paper px-6 text-[15px] " +
  "font-semibold text-ink transition-colors hover:border-line-strong hover:bg-mist disabled:opacity-50 " +
  FOCUS_RING;

export const SMALL_BUTTON =
  "inline-flex h-9 items-center justify-center gap-1.5 rounded-full border border-line bg-paper px-3.5 text-sm " +
  "font-medium text-ink transition-colors hover:border-line-strong hover:bg-mist disabled:opacity-50 " +
  FOCUS_RING;

export const SMALL_PRIMARY_BUTTON =
  "inline-flex h-9 items-center justify-center gap-1.5 rounded-full bg-brand px-3.5 text-sm font-semibold text-on-brand " +
  "transition-colors hover:bg-brand-hover disabled:opacity-50 " +
  FOCUS_RING;

// For "Leave voice" and other ways out
export const DANGER_SMALL_BUTTON =
  "inline-flex h-9 items-center justify-center gap-1.5 rounded-full border border-line bg-paper px-3.5 text-sm " +
  "font-medium text-alert transition-colors hover:border-alert disabled:opacity-50 " +
  FOCUS_RING;

// Just words, for quiet actions like "Cancel"
export const TEXT_BUTTON =
  "inline-flex h-9 items-center justify-center gap-1.5 rounded-full px-3 text-sm font-medium text-graphite " +
  "transition-colors hover:text-ink " +
  FOCUS_RING;

export const INPUT =
  "w-full rounded-xl border border-line bg-panel px-3.5 text-[15px] text-ink placeholder:text-faint " +
  "outline-none transition-colors hover:border-line-strong focus:border-brand focus:ring-1 focus:ring-brand disabled:opacity-60";

// A drop-down list, with room on the right for its arrow
export const SELECT =
  "h-12 w-full appearance-none rounded-xl border border-line bg-panel pl-3.5 pr-10 text-[15px] text-ink " +
  "outline-none transition-colors hover:border-line-strong focus:border-brand focus:ring-1 focus:ring-brand disabled:opacity-60";

// A search box with room on the left for a magnifying glass
export const SEARCH_INPUT =
  "h-12 w-full rounded-full border border-line bg-panel pl-11 pr-4 text-[15px] text-ink placeholder:text-faint " +
  "outline-none transition-colors hover:border-line-strong focus:border-brand focus:ring-1 focus:ring-brand";

export const LABEL = "text-sm font-medium text-ink";

export const ALERT = "rounded-xl border border-alert/25 bg-alert-bg px-4 py-3 text-sm text-alert";

// Headlines: clean, tight and bright.
// Right-to-left text, like Arabic, gets more line height for its marks above and below, and normal spacing.
const HEADLINE_TYPE = "font-sans font-semibold leading-[1.04] tracking-[-0.04em] rtl:leading-[1.2] rtl:tracking-normal";
export const HEADLINE = `${HEADLINE_TYPE} text-ink`;

// Numbers that matter (the clock, places and points) in the condensed scoreboard font
export const SCORE_NUMBER = "font-display font-bold tabular-nums";
