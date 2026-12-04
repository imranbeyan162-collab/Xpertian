// web/components/rules.tsx
import type { ReactNode } from "react";

// A short list of rules, each with a small dot in front
export function Rules({ children }: { children: ReactNode }) {
  return <ul className="flex flex-col gap-3 text-[15px] leading-relaxed text-graphite">{children}</ul>;
}

export function Rule({ children }: { children: ReactNode }) {
  return (
    <li className="flex gap-3">
      <span aria-hidden="true" className="mt-[0.6em] h-1.5 w-1.5 shrink-0 rounded-full bg-ink" />
      <span>{children}</span>
    </li>
  );
}
