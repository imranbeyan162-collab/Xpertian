// web/components/field-section.tsx
// On your profile: switch the field you play in. Every field keeps its own points.
"use client";

import { useState, type SyntheticEvent } from "react";

import { api, ApiError, type FieldChoice, type Profile } from "../lib/api";
import { fieldName, isOpenField, OPEN_FIELDS } from "../lib/fields";
import { ALERT, PRIMARY_BUTTON } from "../lib/styles";
import { FieldPicker } from "./field-picker";

export function FieldSection({ initialField }: { initialField: string }) {
  const [field, setField] = useState(isOpenField(initialField) ? initialField : "");
  // What the server has now, so the button only wakes up when something changed
  const [saved, setSaved] = useState(initialField);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const changed = field !== saved;

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !changed) {
      return;
    }
    if (field === "") {
      setError("Pick your field.");
      return;
    }

    const choice: FieldChoice = { field };
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const profile = await api<Profile>("/people/me/field", { method: "PUT", body: choice });
      setSaved(profile.field);
      setMessage(`Saved. You now play for points in ${fieldName(profile.field)}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  // With one open field there's nothing to switch
  if (OPEN_FIELDS.length < 2) {
    return null;
  }

  return (
    <section aria-labelledby="field-title" className="mt-10 border-t border-rule pt-8">
      <h2 id="field-title" className="mb-5 text-sm font-semibold text-ink">
        Field
      </h2>
      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-5">
        <FieldPicker
          field={field}
          onField={(picked) => {
            setField(picked);
            setError(null);
            setMessage(null);
          }}
          disabled={busy}
          hint="Each field keeps its own points. Switching never adds them together, and switching back finds your points where you left them."
        />

        {error && (
          <p role="alert" className={ALERT}>
            {error}
          </p>
        )}
        {message && (
          <p role="status" className="text-[15px] font-medium text-good">
            {message}
          </p>
        )}

        <button
          type="submit"
          aria-busy={busy}
          disabled={busy || !changed}
          className={`w-full sm:w-auto sm:self-start ${PRIMARY_BUTTON}`}
        >
          {busy ? "Saving" : "Save field"}
        </button>
      </form>
    </section>
  );
}
