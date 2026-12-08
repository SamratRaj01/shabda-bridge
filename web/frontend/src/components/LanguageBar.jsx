import Emoji from "./Emoji.jsx";

// Shows the detected direction (source language first) and the swap button, which translates the answer back.
export default function LanguageBar({ fromNepali, canSwap, onSwap }) {
  const nepali = (
    <span className={"lang" + (fromNepali ? " on" : "")}>
      <Emoji char="🇳🇵" />
      नेपाली
    </span>
  );
  const english = (
    <span className={"lang" + (fromNepali ? "" : " on")}>
      <Emoji char="🇺🇸" />
      English
    </span>
  );
  return (
    <div className="langs" aria-label={fromNepali ? "Translating Nepali to English" : "Translating English to Nepali"}>
      {fromNepali ? nepali : english}
      <button className="swap" onClick={onSwap} disabled={!canSwap} title="Translate the answer back" aria-label="Translate the answer back">
        ⇄
      </button>
      {fromNepali ? english : nepali}
    </div>
  );
}
