// Shared looks, so every button and field in the app matches.

const FOCUS_RING =
  "outline-none focus-visible:ring-2 focus-visible:ring-focus focus-visible:ring-offset-2 focus-visible:ring-offset-night";

export const PRIMARY_BUTTON =
  "inline-flex h-11 items-center justify-center rounded-lg bg-primary px-5 text-sm font-semibold text-white " +
  `transition hover:bg-primary-hover ${FOCUS_RING}`;

export const SECONDARY_BUTTON =
  "inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-5 text-sm font-semibold text-ink " +
  `transition hover:bg-panel ${FOCUS_RING}`;

export const SMALL_BUTTON =
  "inline-flex h-9 items-center justify-center rounded-lg border border-line-strong px-3 text-sm font-medium text-ink " +
  `transition hover:bg-field ${FOCUS_RING}`;

export const INPUT =
  "w-full rounded-lg border border-line-strong bg-field px-3 text-sm text-ink placeholder:text-muted " +
  "outline-none transition focus:border-focus focus:ring-2 focus:ring-focus/40";