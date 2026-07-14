export default function ScorePill({ score, size = "md" }) {
  if (score === null || score === undefined) {
    return <span className="text-mist-400 font-mono text-xs">—</span>;
  }
  const tone =
    score >= 7.5 ? "text-phosphor border-phosphor/40 bg-phosphor/10" :
    score >= 5 ? "text-amber border-amber/40 bg-amber/10" :
    "text-alarm border-alarm/40 bg-alarm/10";
  const sizeClasses = size === "sm" ? "text-xs px-1.5 py-0.5" : "text-sm px-2 py-1";
  return (
    <span className={`score-readout inline-block rounded border ${tone} ${sizeClasses}`}>
      {score.toFixed(1)}
    </span>
  );
}
