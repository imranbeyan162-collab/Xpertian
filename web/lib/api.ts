// web/lib/api.ts
// The one place the website talks to the API from.

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type User = {
  id: string;
  email: string;
  username: string;
  created_at: string;
};

export type ChallengeSummary = {
  id: string;
  title: string;
  duration_seconds: number;
  join_code: string;
  status: string;
  question_count: number;
  created_at: string;
};

export type Difficulty = "easy" | "medium" | "hard";

export type ChallengeRequest = {
  topic: string;
  question_count: number;
  difficulty: Difficulty;
  duration_seconds: number;
};

export type Lobby = {
  title: string;
  join_code: string;
  // "draft" = waiting in the lobby, "live" = being played, "finished" = time is up
  status: "draft" | "live" | "finished";
  duration_seconds: number;
  question_count: number;
  host: string;
  is_host: boolean;
  players: string[];
  seconds_left: number | null;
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
  method?: "GET" | "POST";
  body?: unknown;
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
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check that the API is running.");
  }

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, readErrorMessage(data));
  }
  return data as T;
}