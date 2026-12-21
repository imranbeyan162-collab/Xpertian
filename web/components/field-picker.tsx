// web/components/field-picker.tsx
// Pick the field you play in. Used when signing up, for older accounts whose field isn't open,
// and on your profile to switch. Only shown while there is more than one open field.
"use client";

import { OPEN_FIELDS } from "../lib/fields";
import { LABEL, SELECT } from "../lib/styles";
import { Icon } from "./icons";

type FieldPickerProps = {
  field: string;
  onField: (field: string) => void;
  // One line under the picker saying what the field is for
  hint: string;
  disabled?: boolean;
};

export function FieldPicker({ field, onField, hint, disabled = false }: FieldPickerProps) {
  return (
    <div className="flex flex-col gap-2">
      <label htmlFor="field" className={LABEL}>
        Your field
      </label>
      <div className="relative">
        <select
          id="field"
          value={field}
          onChange={(event) => onField(event.target.value)}
          disabled={disabled}
          required
          aria-describedby="field-hint"
          className={SELECT}
        >
          <option value="" disabled>
            Pick your field
          </option>
          {OPEN_FIELDS.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label ?? item.name}
            </option>
          ))}
        </select>
        <span className="pointer-events-none absolute inset-y-0 right-3.5 flex items-center text-graphite">
          <Icon name="chevronDown" className="h-4 w-4" />
        </span>
      </div>
      <p id="field-hint" className="text-sm leading-relaxed text-graphite">
        {hint}
      </p>
    </div>
  );
}
