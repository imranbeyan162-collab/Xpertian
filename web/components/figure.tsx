// web/components/figure.tsx
import type { Drawing, DrawingPart } from "../lib/api";

// One part of a drawing. A kind we don't know is left out, so an older page never breaks on a new question.
function Part({ part }: { part: DrawingPart }) {
  const [x, y, a, b, c, d, size, large] = part.at;
  switch (part.kind) {
    case "shape":
      return <polygon points={part.at.join(" ")} />;
    case "fill":
      return <polygon points={part.at.join(" ")} className="fill-ink/10" stroke="none" />;
    case "line":
      return <line x1={x} y1={y} x2={a} y2={b} />;
    case "thin":
      return <line x1={x} y1={y} x2={a} y2={b} strokeWidth={1.2} />;
    case "dashed":
      return <line x1={x} y1={y} x2={a} y2={b} strokeDasharray="5 4" strokeWidth={1.5} />;
    case "circle":
      return <circle cx={x} cy={y} r={a} />;
    case "dot":
      return <circle cx={x} cy={y} r={3.5} className="fill-ink" stroke="none" />;
    case "arc":
      // A slice of a circle around the corner x, y, from a, b to c, d
      return <path d={`M ${x} ${y} L ${a} ${b} A ${size} ${size} 0 ${large} 0 ${c} ${d} Z`} className="fill-ink/15" strokeWidth={1} />;
    case "label":
      return (
        <text x={x} y={y} textAnchor="middle" dominantBaseline="central" className="fill-ink" stroke="none" fontSize={15} fontWeight={600}>
          {part.text.replaceAll("-", "−")}
        </text>
      );
    default:
      return null;
  }
}

// Filled areas go first, so the lines stay sharp on top of them
const isFilled = (part: DrawingPart) => part.kind === "arc" || part.kind === "fill";

// The drawing that goes with a question. The server only sends places and labels, and we draw them here.
export function Figure({ drawing }: { drawing: Drawing }) {
  return (
    <figure dir="ltr" className="mt-4 w-full max-w-[280px] sm:max-w-[340px]">
      <svg
        role="img"
        aria-label={drawing.about}
        viewBox={`0 0 ${drawing.width} ${drawing.height}`}
        className="block h-auto w-full fill-none stroke-ink"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        {[...drawing.parts.filter(isFilled), ...drawing.parts.filter((part) => !isFilled(part))].map((part, index) => (
          <Part key={index} part={part} />
        ))}
      </svg>
      <figcaption className="mt-1 text-xs text-graphite">Not drawn exactly</figcaption>
    </figure>
  );
}
