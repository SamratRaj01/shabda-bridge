import ConfidenceBar from "./ConfidenceBar.jsx";

// One translated word: the top answer large, its confidence bar, then alternatives 2-5 with their similarities.
// Clicking any answer calls onPick(word), which translates it back.
export default function ResultEntry({ entry, showAsked, onPick }) {
  if (!entry.found) {
    return (
      <div className="entry notfound">
        <p>
          <b>{entry.input}</b> isn't in the vocabulary. Names, very rare words and function words such as र, छ, of or to have
          no word vector, so they can't be translated.
        </p>
      </div>
    );
  }

  const [top, ...alternatives] = entry.results;
  const lookedUp = entry.resolved !== entry.input || entry.note;

  return (
    <div className="entry">
      {showAsked && <p className="asked">{entry.input}</p>}

      <button className="top" lang={entry.direction === "ne->en" ? "en" : "ne"} onClick={() => onPick(top.word)} title="Translate back">
        {top.word}
      </button>
      {lookedUp && (
        <p className="looked">
          Looked up {entry.resolved}
          {entry.note && ` (${entry.note})`}
        </p>
      )}
      {top.forms.length > 0 && <p className="forms">Also: {top.forms.join(", ")}</p>}

      <ConfidenceBar level={entry.confidence} fill={entry.hp} score={top.similarity} />

      {alternatives.length > 0 && (
        <ul className="alts reveal" key={entry.input + top.word}>
          {alternatives.map((alt, i) => (
            <li key={alt.word}>
              <button className="alt" onClick={() => onPick(alt.word)} title="Click to translate back">
                <span className="rank">{i + 2}</span>
                <span className="word">
                  {alt.word}
                  {alt.forms.length > 0 && <small>{alt.forms.slice(0, 4).join(", ")}</small>}
                </span>
                <span className="num">{alt.similarity.toFixed(2)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
