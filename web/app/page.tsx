// web/app/page.tsx
"use client";

import { Dashboard } from "../components/dashboard";
import { FieldStep } from "../components/field-step";
import { Landing } from "../components/landing";
import { LogoMark } from "../components/logo";
import { isOpenField } from "../lib/fields";
import { useCurrentUser } from "../lib/use-current-user";

// The front door: the landing page for visitors, your dashboard once you're logged in
export default function HomePage() {
  const [user, setUser] = useCurrentUser();

  if (user === "loading") {
    return (
      <main className="flex flex-1 items-center justify-center" aria-busy="true">
        <LogoMark className="h-12 w-12 animate-pulse text-ink" />
        <span className="sr-only">Loading</span>
      </main>
    );
  }

  if (user === null) {
    return <Landing />;
  }
  // Accounts from before we started with mathematics choose an open field first
  if (!isOpenField(user.field)) {
    return <FieldStep user={user} onDone={setUser} />;
  }
  return <Dashboard user={user} />;
}
