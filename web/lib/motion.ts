// web/lib/motion.ts
// Small helpers for movement on the page. Every one of them respects people who
// turn motion down in their device settings.

import { useEffect, useRef, useState, useSyncExternalStore, type RefObject } from "react";

const LESS_MOTION = "(prefers-reduced-motion: reduce)";

function watchMotionSetting(onChange: () => void) {
  const query = window.matchMedia(LESS_MOTION);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

// True when the person has asked their device for less motion
export function useReducedMotion(): boolean {
  return useSyncExternalStore(
    watchMotionSetting,
    () => window.matchMedia(LESS_MOTION).matches,
    () => false,
  );
}

// True once the element has scrolled into view, and it stays true, so a reveal plays only once
export function useSeenOnce<T extends Element>(): [RefObject<T | null>, boolean] {
  const ref = useRef<T | null>(null);
  const [seen, setSeen] = useState(false);

  useEffect(() => {
    const element = ref.current;
    if (element === null || seen) {
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setSeen(true);
          observer.disconnect();
        }
      },
      { rootMargin: "0px 0px -12% 0px", threshold: 0.15 },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, [seen]);

  return [ref, seen];
}

// A number that counts up to its target once `run` is true, for a result that lands in front of you
export function useCountUp(target: number, run: boolean, duration = 700): number {
  const reduced = useReducedMotion();
  const [value, setValue] = useState(0);

  useEffect(() => {
    if (!run) {
      return;
    }
    const length = reduced ? 0 : duration;
    const started = performance.now();
    let frame = requestAnimationFrame(function step(now) {
      const progress = length === 0 ? 1 : Math.min(1, (now - started) / length);
      // Fast at first, gentle at the end
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(Math.round(target * eased));
      if (progress < 1) {
        frame = requestAnimationFrame(step);
      }
    });
    return () => cancelAnimationFrame(frame);
  }, [target, run, reduced, duration]);

  return run ? value : 0;
}
