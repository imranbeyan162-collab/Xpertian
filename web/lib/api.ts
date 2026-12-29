// web/lib/api.ts
// The one place the website talks to the API from.

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type User = {
  id: string;
  email: string;
  username: string;
  display_name: string;
  // Where the profile photo lives, or null if there is none
  avatar_url: string | null;
  // Your field, like "medicine", or "other". Empty until you pick one.
  field: string;
  created_at: string;
};

// Picking or switching your field
export type FieldChoice = {
  field: string;
};

// How another person relates to you
export type Relation = "self" | "none" | "connected" | "request_sent" | "request_received";

export type Profile = {
  username: string;
  display_name: string;
  avatar_url: string | null;
  headline: string;
  bio: string;
  interests: string[];
  // Their field, like "medicine", and its name, like "Medicine and health"
  field: string;
  field_name: string;
  relation: Relation;
  // True when they are using the app right now. Only shown for your connections.
  online: boolean;
  // Interests this person has in common with you
  shared_interests: string[];
};

// How someone does in one topic
export type TopicRecord = {
  key: string;
  name: string;
  points: number;
  level: number;
  // How many opponents they finished ahead of, out of everyone they met
  beaten: number;
  met: number;
  // Their places in the latest challenges, newest first
  latest: { place: number; players: number }[];
};

// You against one other person. Ties are the matches that are left over.
export type Versus = {
  matches: number;
  won: number;
  lost: number;
};

// The topics someone plays for points, best first
export type PersonRecord = {
  topics: TopicRecord[];
  // Null when you look at yourself
  versus: Versus | null;
};

export type ProfileUpdate = {
  display_name: string;
  headline: string;
  bio: string;
  interests: string[];
};

export type Connections = {
  connected: Profile[];
  // Requests other people sent to you
  received: Profile[];
  // Requests you sent that haven't been answered
  sent: Profile[];
};

export type ChallengeSummary = {
  id: string;
  title: string;
  duration_seconds: number;
  join_code: string;
  status: string;
  // "waiting" before the start, "live" while it runs, "finished" after
  phase: "waiting" | "live" | "finished";
  question_count: number;
  // Where the questions come from: ours, the host's own topic, or, in older challenges, a photo
  source: "bank" | "topic" | "photo";
  // The topic it counts for, like "geometry", or empty when it's just for fun
  field: string;
  created_at: string;
};

// One of our topics, like "geometry", or a topic of your own that the AI writes about.
// Nobody picks a level or a time: those follow from the players' points.
export type ChallengeRequest = {
  topic: string;
  question_count: number;
};

// One of the host's connections, and where their invitation stands
export type Invitable = {
  username: string;
  display_name: string;
  avatar_url: string | null;
  state: "none" | "invited" | "joined" | "declined";
  online: boolean;
};

// An invitation waiting for your answer
export type Invitation = {
  id: string;
  title: string;
  host: string;
  host_name: string;
  host_avatar_url: string | null;
  question_count: number;
  duration_seconds: number;
};

export type Player = {
  username: string;
  display_name: string;
  avatar_url: string | null;
  // How many questions this player has behind them
  answered: number;
};

export type Lobby = {
  title: string;
  join_code: string;
  // "draft" = waiting in the lobby, "live" = being played, "finished" = it's over
  status: "draft" | "live" | "finished";
  // The most time one player can take for all the questions together
  duration_seconds: number;
  // About how long each question gets
  seconds_each: number;
  question_count: number;
  host: string;
  host_name: string;
  is_host: boolean;
  // Your own username
  you: string;
  players: Player[];
  // The most time it can still take until everyone is through
  seconds_left: number | null;
  // The host's connections. Empty for everyone else.
  invitable: Invitable[];
  // The topic in words, like "Geometry". Empty when there is none.
  topic_name: string;
  // Whether it gives points: before the start, if it started now; after the start, for good
  points_on: boolean;
  // Why it's just for fun, when it is
  points_note: string;
  // What each place wins or loses for you, with the players in the room now
  points_by_place: number[];
  // The level of the questions, 1 to 10. 0 when they aren't ours.
  level: number;
};

// What the browser needs to join a voice room
export type VoicePass = {
  url: string;
  token: string;
};

// One line, arc or label of a drawing, with its places in pixels
export type DrawingPart = { kind: string; at: number[]; text: string };

export type Drawing = {
  width: number;
  height: number;
  // What it shows, for people who can't see it
  about: string;
  parts: DrawingPart[];
};

export type GameQuestion = {
  id: string;
  text: string;
  // The drawing that goes with it. Null for questions without one.
  drawing: Drawing | null;
  // Empty when you type a number instead of picking an option
  options: string[];
  // What you picked or typed, or null if you didn't answer
  your_answer: number | null;
  your_typed: string | null;
  // The right answer, and whether you got it. They stay null until the challenge is finished.
  correct_index: number | null;
  correct_answer: string | null;
  got_it: boolean | null;
  // Whether you already told us something is wrong with it
  reported: boolean;
};

export type ReportReason = "wrong_answer" | "unclear" | "other";

export type RankRow = {
  username: string;
  display_name: string;
  avatar_url: string | null;
  score: number;
  correct: number;
  answered: number;
  // How this challenge changed their points, or null when it was just for fun
  points_change: number | null;
};

// The game as you see it. While it runs, that's only the one question in front of you.
export type GameState = {
  status: "live" | "finished";
  question_count: number;
  // The question in front of you. Null in the pause before it opens, and once you're through.
  current: GameQuestion | null;
  // Its number, from 1. In the pause it's the number of the question that comes next, and 0 once you're through.
  number: number;
  // In the pause: the seconds until that question opens
  opens_in: number;
  // How long this question gets, and how much of that is left
  question_seconds: number;
  question_seconds_left: number;
  // The most time until everyone is through
  seconds_left: number;
  // All the questions with their answers. Empty until the challenge is finished.
  questions: GameQuestion[];
  // Empty until the challenge is finished
  ranking: RankRow[];
  topic_name: string;
  points_on: boolean;
  points_note: string;
  // Your points in this topic after the challenge, once points were given
  your_total: number | null;
};

// Your points in one topic, and the level that comes with them
export type TopicPoints = {
  key: string;
  name: string;
  points: number;
  level: number;
  played: number;
  won: number;
  // The topic these points come from when you haven't played this one yet, like "Geometry". Empty otherwise.
  start_from: string;
  // How many point challenges you have left today. null when there's no daily total for you here.
  left_today: number | null;
};

export type MyPoints = {
  // Your field now, like "medicine", or "other". Empty until you pick one.
  field: string;
  // The topics of your field. Empty when your field isn't open.
  topics: TopicPoints[];
  // Points you kept from other fields you played before. Never added together.
  others: TopicPoints[];
};

// Your own invite link: its code, and how many people joined with it
export type InviteLink = {
  code: string;
  joined: number;
};

// Who an invite link belongs to
export type Inviter = {
  username: string;
  name: string;
};

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type ApiOptions = {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: unknown;
  // Lets the request finish even if the page is closing (for saving work at the last moment)
  keepalive?: boolean;
};

function readErrorMessage(data: unknown): string {
  if (typeof data === "object" && data !== null && "detail" in data) {
    const detail = (data as { detail: unknown }).detail;
    if (typeof detail === "string") {
      return detail;
    }
  }
  return "Check your details and try again.";
}

export async function api<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const hasBody = options.body !== undefined;

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: options.method ?? "GET",
      // Send and receive the login cookie
      credentials: "include",
      headers: hasBody ? { "Content-Type": "application/json" } : undefined,
      body: hasBody ? JSON.stringify(options.body) : undefined,
      keepalive: options.keepalive,
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, readErrorMessage(data));
  }
  return data as T;
}

// The full address of a profile photo, or null when there isn't one
export function photoAddress(avatarUrl: string | null | undefined): string | null {
  return avatarUrl ? `${API_URL}${avatarUrl}` : null;
}
