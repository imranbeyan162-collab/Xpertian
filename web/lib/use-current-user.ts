// web/lib/use-current-user.ts
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ApiError, type User } from "./api";
import { startWaiting } from "./waiting";

const ASK_AGAIN_MS = 3000;
const GIVE_UP_AFTER_MS = 90_000;

// "loading" until the API tells us, then the user, or null if nobody is logged in
export type CurrentUser = User | null | "loading";

export function useCurrentUser() {
  const [user, setUser] = useState<CurrentUser>("loading");

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const giveUpAt = Date.now() + GIVE_UP_AFTER_MS;
    const stopWaiting = startWaiting();

    async function ask() {
      try {
        const me = await api<User>("/auth/me");
        stopWaiting();
        if (!cancelled) setUser(me);
      } catch (err) {
        // Only a 401 means "not logged in". Anything else is the server waking up, so ask again in a moment.
        const loggedOut = err instanceof ApiError && err.status === 401;
        if (!loggedOut && !cancelled && Date.now() < giveUpAt) {
          timer = setTimeout(ask, ASK_AGAIN_MS);
          return;
        }
        stopWaiting();
        if (!cancelled) setUser(null);
      }
    }

    ask();
    return () => {
      cancelled = true;
      clearTimeout(timer);
      stopWaiting();
    };
  }, []);

  return [user, setUser] as const;
}

// For pages only logged-in people may see: sends everyone else to the login page.
// Returns the user, or null while we're still checking.
export function useRequiredUser(): User | null {
  const router = useRouter();
  const [user] = useCurrentUser();

  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  return user === "loading" ? null : user;
}
