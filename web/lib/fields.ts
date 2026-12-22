// web/lib/fields.ts
// The fields people work in. Points are counted separately in each.
// The server has the same list in api/app/fields.py.

export type FieldOption = {
  key: string;
  // The short name, used everywhere, like "Medicine and health"
  name: string;
  // A longer name for the picker, when the short one needs explaining
  label?: string;
};

// Every field we know by name. Older accounts may still have one that isn't open.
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

// The fields people can join right now. We start with mathematics.
// With only one open, the website stops asking people to pick.
export const OPEN_FIELDS: FieldOption[] = FIELDS.filter((field) => ["math"].includes(field.key));

// The field a new account starts with: the only open one, or empty when there's a choice to make
export const STARTING_FIELD = OPEN_FIELDS.length === 1 ? OPEN_FIELDS[0].key : "";

// What you can compete in. Every topic has its own points and its own level.
export const TOPICS: FieldOption[] = [
  { key: "geometry", name: "Geometry" },
  { key: "math", name: "Mixed maths" },
];

export function isOpenField(key: string): boolean {
  return OPEN_FIELDS.some((field) => field.key === key);
}

// "Medicine and health" for "medicine". Empty for "other", a missing or an unknown field.
export function fieldName(key: string): string {
  return FIELDS.find((field) => field.key === key)?.name ?? "";
}
