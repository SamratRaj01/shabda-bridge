import { CONFIDENCE } from "../constants.js";

// "Confidence: 0.69" (the top answer's similarity), a plain bar in green / yellow / red for high / medium / low,
// and a short explanation. `fill` (0-1) comes from the server: each label owns a third of the bar and the
// similarity sets the position inside it, so colour and length always agree.
export default function ConfidenceBar({ level, fill, score }) {
  const [label, text] = CONFIDENCE[level];
  const pct = Math.round(Math.max(0.04, Math.min(1, fill)) * 100);
  return (
    <div className="conf">
      <p className="conf-score" title="Similarity of the top answer in the aligned space (cosine, 1 = identical)">
        Confidence: <span className="num">{score.toFixed(2)}</span>
      </p>
      <div className="conf-track" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label={`Confidence: ${label}`}>
        <i className={`conf-fill ${level}`} style={{ width: `${pct}%` }} />
      </div>
      <p className="conf-text">
        <strong>{label}:</strong> {text}
      </p>
    </div>
  );
}
