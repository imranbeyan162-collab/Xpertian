// web/components/field-step.tsx
// For accounts whose field isn't open: move to an open one, then carry on.
"use client";

import Link from "next/link";
import { useState, type SyntheticEvent } from "react";

import { api, ApiError, type FieldChoice, type Profile, type User } from "../lib/api";
import { BRAND } from "../lib/brand";
import { OPEN_FIELDS, STARTING_FIELD } from "../lib/fields";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE } from "../lib/styles";
import { FieldPicker } from "./field-picker";
import { Logo } from "./logo";

export function FieldStep({ user, onDone }: { user: User; onDone: (user: User) => void }) {
  const [field, setField] = useState(STARTING_FIELD);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }
    if (field === "") {
      setError("Pick your field.");
      return;
    }

    const choice: FieldChoice = { field };
    setBusy(true);
    setError(null);
    try {
      const profile = await api<Profile>("/people/me/field", { method: "PUT", body: choice });
      onDone({ ...user, field: profile.field });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  return (
    <main className="safe-top flex flex-1 flex-col">
      <div className="flex flex-1 flex-col px-5 pb-10 pt-7 sm:px-10">
        <Link
          href="/"
          aria-label={`${BRAND.name} home`}
          className="w-fit rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
        >
          <Logo />
        </Link>

        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-14">
          <p className="text-sm text-graphite">A small change</p>
          <h1 className={`${HEADLINE} mt-3 text-4xl`}>We start with mathematics.</h1>
          <p className="mt-3 text-[15px] leading-relaxed text-graphite">
            Everyone plays in mathematics for now. Programming opens next, then physics. Points you won in another field
            are kept for when it opens.
          </p>

          <form onSubmit={handleSubmit} noValidate className="mt-10 flex flex-col gap-5">
            {OPEN_FIELDS.length > 1 && (
              <FieldPicker
                field={field}
                onField={(picked) => {
                  setField(picked);
                  if (error) setError(null);
                }}
                disabled={busy}
                hint="You can switch it later in your profile. Every field keeps its own points."
              />
            )}

            {error && (
              <p role="alert" className={ALERT}>
                {error}
              </p>
            )}

            <button type="submit" aria-busy={busy} disabled={busy} className={`mt-2 w-full ${BIG_PRIMARY_BUTTON}`}>
              {busy ? "Saving" : "Play in mathematics"}
            </button>
          </form>
        </div>
      </div>
    </main>
  );
}
