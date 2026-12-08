import ResultEntry from "./ResultEntry.jsx";

// Right panel: empty state, loading, server error, or one ResultEntry per word.
export default function ResultPane({ text, status, entries, onPick }) {
  let content;
  if (status === "error") {
    content = (
      <p className="error">
        The translator isn't running. Start it with <code>.venv/bin/python web/server.py</code> and reload this page.
      </p>
    );
  } else if (!text.trim()) {
    content = <p className="empty">Type a Nepali or English word. You'll see the five closest translations.</p>;
  } else if (status === "done" && entries.length > 0) {
    content = entries.map((entry, i) => (
      <ResultEntry key={i + entry.input} entry={entry} showAsked={entries.length > 1} onPick={onPick} />
    ));
  } else {
    content = <p className="empty">Translating…</p>;
  }
  return (
    <div className="pane out" aria-live="polite">
      {content}
    </div>
  );
}
