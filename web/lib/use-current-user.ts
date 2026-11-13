"use client";

import { useEffect, useState } from "react";

import { api, type User } from "./api";

// "loading" until the API tells us, then the user, or null if nobody is logged in
export type CurrentUser = User | null | "loading";

export function useCurrentUser() {
  const [user, setUser] = useState<CurrentUser>("loading");

  useEffect(() => {
    let cancelled = false;
    api<User>("/auth/me")
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) setUser(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return [user, setUser] as const;
}