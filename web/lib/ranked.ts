// web/lib/ranked.ts
// The shapes the ranked routes send, and small helpers for showing them.

import { useEffect, useState } from "react";

export type Tier = { number: number; name: string; lab: boolean };
export type RankedField = { key: string; name: string; window_hours: number; answer_minutes: number };
export type RankedLanguage = { code: string; name: string; native: string | null };

export type RankedOptions = {
  tiers: Tier[];
  fields: RankedField[];
  languages: RankedLanguage[];
  group_size: number;
  min_group: number;
  max_tracks: number;
};

export type Move = "up" | "stay" | "down";

export type LastResult = {
  round_id: string;
  place: number;
  group_size: number;
  move: Move;
  tier_before: number;
  tier_after: number;
  points: number;
};

// idle: not in line. waiting: in line for a group. preparing: the AI is writing the tasks.
// playing: the round is open. done: you sent your answers and the round hasn't closed yet.
export type TrackState = "idle" | "waiting" | "preparing" | "playing" | "done";

export type Track = {
  field: string;
  language: string;
  tier: number;
  best_tier: number;
  points: number;
  rounds_played: number;
  state: TrackState;
  waiting_count: number | null;
  round_id: string | null;
  round_title: string | null;
  seconds_left: number | null;
  last_result: LastResult | null;
};

export type RankedMe = { consented: boolean; tracks: Track[]; max_tracks: number };

export type MemberStatus = "joined" | "started" | "submitted" | "scored";

export type RoundTask = {
  id: string;
  position: number;
  prompt: string;
  my_answer: string | null;
  score: number | null;
  feedback: string | null;
};

export type RoundMember = {
  username: string;
  display_name: string;
  avatar_url: string | null;
  you: boolean;
  status: MemberStatus;
  place: number | null;
  points: number | null;
  move: Move | null;
};

export type Round = {
  id: string;
  title: string;
  field: string;
  language: string;
  tier: number;
  tier_name: string;
  status: "preparing" | "open" | "closed";
  group_size: number;
  answer_minutes: number;
  task_count: number;
  seconds_left: number | null;
  my_status: MemberStatus;
  my_seconds_left: number | null;
  my_points: number | null;
  submitted_count: number;
  tasks: RoundTask[];
  members: RoundMember[];
  my_place: number | null;
  my_move: Move | null;
  tier_after: number | null;
};

export type AnswerDraft = { task_id: string; text: string };

// 3725 -> "1:02:05", 125 -> "2:05"
export function formatCountdown(totalSeconds: number): string {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = String(seconds % 60).padStart(2, "0");
  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, "0")}:${rest}`;
  }
  return `${minutes}:${rest}`;
}

// "Medicine", from the field's key
export function fieldName(options: RankedOptions | null, key: string): string {
  return options?.fields.find((field) => field.key === key)?.name ?? key;
}

// "Arabic", from the language's code
export function languageName(options: RankedOptions | null, code: string): string {
  return options?.languages.find((language) => language.code === code)?.name ?? code;
}

// "Medicine in Arabic"
export function trackName(options: RankedOptions | null, field: string, language: string): string {
  return `${fieldName(options, field)} in ${languageName(options, language)}`;
}

// "Binary", from the tier's number
export function tierName(options: RankedOptions | null, tier: number): string {
  return options?.tiers.find((item) => item.number === tier)?.name ?? `Tier ${tier}`;
}

// "You moved up to Binary." and friends
export function describeMove(move: Move, tierAfter: string): string {
  if (move === "up") return `You moved up to ${tierAfter}.`;
  if (move === "down") return `You moved down to ${tierAfter}.`;
  return `You stayed in ${tierAfter}.`;
}

// True for Apex Core and the tiers above it, which open the AI Training Lab
export function isLabTier(options: RankedOptions | null, tier: number): boolean {
  return options?.tiers.find((item) => item.number === tier)?.lab ?? false;
}

// 48 -> "2 days", 24 -> "1 day", 36 -> "36 hours"
export function formatHours(hours: number): string {
  if (hours >= 24 && hours % 24 === 0) {
    const days = hours / 24;
    return `${days} ${days === 1 ? "day" : "days"}`;
  }
  return `${hours} ${hours === 1 ? "hour" : "hours"}`;
}

// 1 -> "1 round", 4 -> "4 rounds"
export function countRounds(count: number): string {
  return `${count} ${count === 1 ? "round" : "rounds"}`;
}

// The longest answer the server takes for one task, counted in characters
export const MAX_ANSWER_LENGTH = 6000;

// The points one task can give: a score of 10 from the judge is 100 points
export const POINTS_PER_TASK = 100;

// This device's clock, read four times a second while a countdown is on screen.
// Returns the time and a way to set it at once (when fresh data arrives), like the game room does.
// It starts at 0 and the page sets it when the server answers: Next.js doesn't allow reading
// the clock while it draws the page ahead of time.
export function useTicker(active: boolean): [number, (value: number) => void] {
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (!active) {
      return;
    }
    const ticker = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(ticker);
  }, [active]);
  return [now, setNow];
}

// Seconds left, counted on this device from the moment the server's answer arrived.
// Stays right even if the browser slows down the page while it's in the background.
export function secondsFrom(receivedAt: number, seconds: number | null, now: number): number | null {
  if (seconds === null) {
    return null;
  }
  return Math.max(0, Math.ceil((receivedAt + seconds * 1000 - now) / 1000));
}
