// web/lib/use-current-user.ts
"use client";

import { useRouter } from "next/navigation";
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
