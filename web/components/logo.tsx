// web/components/logo.tsx

import { BRAND } from "../lib/brand";

// The Xpertia mark: two chevrons pointing up, like a rank badge. It takes the colour of the text around it.
export function LogoMark({ className = "h-6 w-6" }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`shrink-0 ${className}`}
    >
      <path d="M5 12.5 12 6l7 6.5" />
      <path d="M5 19 12 12.5 19 19" />
    </svg>
  );
}

// The mark and the name, for the top of each page
export function Logo({ size = "text-xl" }: { size?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 font-semibold leading-none tracking-[-0.03em] text-ink ${size}`}>
      <LogoMark className="h-[1.1em] w-[1.1em]" />
      {BRAND.name}
    </span>
  );
}
