// web/components/field-section.tsx
// On your profile: switch the field you play in. Every field keeps its own points.
"use client";

import { useState, type SyntheticEvent } from "react";

import { api, ApiError, type FieldChoice, type Profile } from "../lib/api";
import { fieldName, OTHER } from "../lib/fields";
import { ALERT, PRIMARY_BUTTON } from "../lib/styles";
import { FieldPicker } from "./field-picker";

// What we say once the switch is saved
function savedMessage(field: string): string {
  const name = fieldName(field);
  return name ? `Saved. You now play for points in ${name}.` : "Saved. You'll play just for fun until we add your field.";
}

export function FieldSection({ initialField, initialOther }: { initialField: string; initialOther: string }) {
  const [field, setField] = useState(initialField);
  const [other, setOther] = useState(initialOther);
  // What the server has now, so the button only wakes up when something changed
  const [saved, setSaved] = useState<FieldChoice>({ field: initialField, field_other: initialOther });
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const cleanOther = field === OTHER ? other.trim() : "";
  const changed = field !== saved.field || cleanOther !== saved.field_other;

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !changed) {
      return;
    }
    if (field === "") {
      setError("Pick your field.");
      return;
    }

    const choice: FieldChoice = { field, field_other: cleanOther };
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const profile = await api<Profile>("/people/me/field", { method: "PUT", body: choice });
      setSaved({ field: profile.field, field_other: choice.field_other });
      setOther(choice.field_other);
      setMessage(savedMessage(profile.field));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="field-title" className="mt-10 border-t border-rule pt-8">
      <h2 id="field-title" className="mb-5 text-sm font-semibold text-ink">
        Field
      </h2>
      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-5">
        <FieldPicker
          field={field}
          other={other}
          onField={(picked) => {
            setField(picked);
            setError(null);
            setMessage(null);
          }}
          onOther={(typed) => {
            setOther(typed);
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
