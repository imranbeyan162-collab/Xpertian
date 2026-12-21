// web/components/field-picker.tsx
// Pick the field you play in. Used when signing up, for older accounts that haven't
// picked one yet, and on your profile to switch.
"use client";

import { FIELDS, MAX_FIELD_OTHER, OTHER } from "../lib/fields";
import { INPUT, LABEL, SELECT } from "../lib/styles";
import { Icon } from "./icons";

type FieldPickerProps = {
  field: string;
  other: string;
  onField: (field: string) => void;
  onOther: (other: string) => void;
  // One line under the picker saying what the field is for
  hint: string;
  disabled?: boolean;
};

export function FieldPicker({ field, other, onField, onOther, hint, disabled = false }: FieldPickerProps) {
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
          {FIELDS.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label ?? item.name}
            </option>
          ))}
          <option value={OTHER}>Other</option>
        </select>
        <span className="pointer-events-none absolute inset-y-0 right-3.5 flex items-center text-graphite">
          <Icon name="chevronDown" className="h-4 w-4" />
        </span>
      </div>
      <p id="field-hint" className="text-sm leading-relaxed text-graphite">
        {hint}
      </p>

      {field === OTHER && (
        <div className="mt-3 flex flex-col gap-2">
          <label htmlFor="field-other" className={LABEL}>
            What&apos;s your field?
          </label>
          <input
            id="field-other"
            type="text"
            dir="auto"
            placeholder="Architecture"
            maxLength={MAX_FIELD_OTHER}
            value={other}
            onChange={(event) => onOther(event.target.value)}
            disabled={disabled}
            aria-describedby="field-other-hint"
            className={`h-12 ${INPUT}`}
          />
          <p id="field-other-hint" className="text-sm leading-relaxed text-graphite">
            Optional. You&apos;ll play just for fun until we add your field to the list.
          </p>
        </div>
      )}
    </div>
  );
}
