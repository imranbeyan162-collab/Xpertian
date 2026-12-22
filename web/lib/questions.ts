// web/lib/questions.ts
// Small rules about questions, shared by the game and the results.

type Answerable = { your_answer: number | null; your_typed: string | null };

// Whether you locked in an answer, by picking or by typing
export function isAnswered(question: Answerable): boolean {
  return question.your_answer !== null || question.your_typed !== null;
}

export type Piece = { maths: boolean; text: string };

// "What is $2^3$?" becomes "What is ", the maths 2^3, and "?".
// With an odd number of $ signs something is off, so it all stays ordinary text.
export function splitMaths(text: string): Piece[] {
  const parts = text.split("$");
  if (parts.length % 2 === 0) return [{ maths: false, text }];
  return parts.map((part, index) => ({ maths: index % 2 === 1, text: part })).filter((piece) => piece.text !== "");
}
