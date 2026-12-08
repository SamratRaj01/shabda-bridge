import { useEffect, useRef, useState } from "react";
import InputPane from "./components/InputPane.jsx";
import LanguageBar from "./components/LanguageBar.jsx";
import ResultPane from "./components/ResultPane.jsx";
import { isNepali } from "./constants.js";
import { useTranslation } from "./useTranslation.js";

export default function App() {
  // ?q=पानी opens the page with a word filled in
  const [text, setText] = useState(() => new URLSearchParams(window.location.search).get("q") || "");
  const [lastNepali, setLastNepali] = useState(true);
  const inputRef = useRef(null);
  const { status, entries } = useTranslation(text);

  // direction follows the script being typed; when the box is empty, keep the last one
  const fromNepali = text.trim() ? isNepali(text) : lastNepali;
  useEffect(() => {
    if (text.trim()) setLastNepali(isNepali(text));
  }, [text]);

  const first = entries[0];
  const topWord = first && first.found ? first.results[0].word : null;
  const pick = (word) => {
    setText(word);
    inputRef.current?.focus();
  };

  return (
    <main className="page">
      <header className="bar">
        <h1 className="brand">Word translator</h1>
        <LanguageBar fromNepali={fromNepali} canSwap={Boolean(topWord)} onSwap={() => topWord && pick(topWord)} />
      </header>

      <section className="panes">
        <InputPane ref={inputRef} text={text} fromNepali={fromNepali} onChange={setText} onPick={pick} />
        <ResultPane text={text} status={status} entries={entries} onPick={pick} />
      </section>

      <p className="foot">
        One word at a time, translated by lining up a Nepali and an English word-embedding model. Numbers are similarities (1 =
        identical meaning in the model); the order also uses word frequency and other clues, so they are not always decreasing.
        For about 4 in 5 words, the right translation is among the five shown. Click any answer to translate it back.
      </p>
    </main>
  );
}
