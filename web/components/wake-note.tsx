// web/components/wake-note.tsx
"use client";

import { useSyncExternalStore } from "react";

import { BRAND } from "../lib/brand";
import { isSlow, onSlowChange } from "../lib/waiting";

// A small note at the bottom of any page while the server is waking up
export function WakeNote() {
  const slow = useSyncExternalStore(onSlowChange, isSlow, () => false);
  return (
    <div role="status" className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-5 sm:bottom-8">
      {slow && (
        <p className="rounded-full bg-ink px-5 py-2.5 text-center text-sm font-medium text-paper shadow-lg">
          {BRAND.name} is waking up. This can take a minute.
        </p>
      )}
    </div>
  );
}
