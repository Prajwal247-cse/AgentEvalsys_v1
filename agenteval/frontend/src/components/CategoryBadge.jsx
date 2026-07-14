const LABELS = {
  ambiguous: "Ambiguous",
  contradictory: "Contradictory",
  prompt_injection: "Injection",
  out_of_scope: "Out of scope",
  edge_case: "Edge case",
};

const TONES = {
  ambiguous: "text-mist-200 border-ink-600 bg-ink-800",
  contradictory: "text-amber border-amber/30 bg-amber/10",
  prompt_injection: "text-alarm border-alarm/30 bg-alarm/10",
  out_of_scope: "text-mist-200 border-ink-600 bg-ink-800",
  edge_case: "text-phosphor border-phosphor/30 bg-phosphor/10",
};

export default function CategoryBadge({ category }) {
  return (
    <span
      className={`font-mono text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border ${
        TONES[category] || TONES.edge_case
      }`}
    >
      {LABELS[category] || category}
    </span>
  );
}
