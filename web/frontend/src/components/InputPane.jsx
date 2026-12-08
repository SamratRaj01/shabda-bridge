import { forwardRef } from "react";
import { EXAMPLES } from "../constants.js";

// Left panel: the text box, a clear button and example words.
const InputPane = forwardRef(function InputPane({ text, fromNepali, onChange, onPick }, ref) {
  return (
    <div className="pane in">
      <label className="field">
        <span style={{ position: "absolute", left: "-9999px" }}>Word to translate</span>
        <textarea
          ref={ref}
          value={text}
          autoFocus
          spellCheck={false}
          autoComplete="off"
          rows={2}
          placeholder={fromNepali ? "शब्द लेख्नुहोस्" : "Type a word"}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") e.preventDefault();
            if (e.key === "Escape") onChange("");
          }}
        />
        {text && (
          <button className="clear" onClick={() => onPick("")} aria-label="Clear">
            ×
          </button>
        )}
      </label>
      <div className="try">
        <span>Try</span>
        {EXAMPLES.map((word) => (
          <button className="chip" key={word} onClick={() => onPick(word)}>
            {word}
          </button>
        ))}
      </div>
    </div>
  );
});

export default InputPane;
