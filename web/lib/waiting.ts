// web/lib/waiting.ts
// Our server sleeps when nobody plays, and needs up to a minute to wake up.
// This keeps track of whether something takes so long that people should be told.

const SLOW_AFTER_MS = 4000;

let slow = 0;
const listeners = new Set<() => void>();

function change(by: number) {
  slow += by;
  listeners.forEach((tell) => tell());
}

// Call this when you start waiting for the server, and call what it returns when you're done
export function startWaiting(): () => void {
  let counted = false;
  const timer = setTimeout(() => {
    counted = true;
    change(1);
  }, SLOW_AFTER_MS);
  return () => {
    clearTimeout(timer);
    if (counted) {
      counted = false;
      change(-1);
    }
  };
}

export function isSlow(): boolean {
  return slow > 0;
}

export function onSlowChange(tell: () => void): () => void {
  listeners.add(tell);
  return () => {
    listeners.delete(tell);
  };
}
