// web/components/math-text.tsx
"use client";

import "katex/dist/katex.min.css";

import katex from "katex";

import { splitMaths } from "../lib/questions";

// KaTeX draws the maths and makes everything else in it harmless. It isn't allowed to make links or load pictures,
// and if it can't read something, it shows the text as it was written.
function draw(maths: string): string {
  return katex.renderToString(maths, { throwOnError: false, trust: false, strict: "ignore", maxExpand: 100, maxSize: 10 });
}

// A question with its maths, written between $ signs, drawn as real maths
export function MathText({ text }: { text: string }) {
  return (
    <>
      {splitMaths(text).map((piece, index) =>
        piece.maths ? (
          <span key={index} dangerouslySetInnerHTML={{ __html: draw(piece.text) }} />
        ) : (
          <span key={index}>{piece.text}</span>
        ),
      )}
    </>
  );
}
