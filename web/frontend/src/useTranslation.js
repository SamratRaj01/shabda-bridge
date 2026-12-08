import { useEffect, useState } from "react";

// Asks the Python server for the translations of `text`, 180 ms after the last keystroke.
// Returns { status: "idle" | "loading" | "done" | "error", entries: [...] } (entry format: web/server.py).
export function useTranslation(text, k = 5) {
  const [state, setState] = useState({ status: "idle", entries: [] });

  useEffect(() => {
    const q = text.trim();
    if (!q) {
      setState({ status: "idle", entries: [] });
      return;
    }
    // keep the previous answer on screen while the next one loads
    setState((s) => ({ ...s, status: s.entries.length ? s.status : "loading" }));
    const ctrl = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/translate?k=${k}&q=${encodeURIComponent(q)}`, { signal: ctrl.signal });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        setState({ status: "done", entries: data.entries });
      } catch (err) {
        if (err.name !== "AbortError") setState({ status: "error", entries: [] });
      }
    }, 180);
    // on the next keystroke: cancel, so a slow old answer cannot replace a newer one
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [text, k]);

  return state;
}
