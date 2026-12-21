// web/lib/fields.ts
// The fields people work in. Each person picks one, and points are counted separately in each.
// The server has the same list in api/app/fields.py.

export type FieldOption = {
  key: string;
  // The short name, used everywhere, like "Medicine and health"
  name: string;
  // A longer name for the picker, when the short one needs explaining
  label?: string;
};

export const FIELDS: FieldOption[] = [
  { key: "software", name: "Software engineering" },
  { key: "data", name: "Data and AI" },
  { key: "medicine", name: "Medicine and health" },
  { key: "law", name: "Law" },
  { key: "business", name: "Business and finance" },
  { key: "engineering", name: "Engineering", label: "Engineering (civil, electrical, mechanical)" },
  { key: "math", name: "Mathematics" },
  { key: "science", name: "Science" },
  { key: "teaching", name: "Teaching" },
  { key: "language", name: "Language and writing" },
  { key: "design", name: "Design" },
];

// For people whose field isn't listed yet. They play just for fun until we add it.
export const OTHER = "other";

// The longest text someone can type for a field that isn't listed
export const MAX_FIELD_OTHER = 60;

// "Medicine and health" for "medicine". Empty for "other", a missing or an unknown field.
export function fieldName(key: string): string {
  return FIELDS.find((field) => field.key === key)?.name ?? "";
}
