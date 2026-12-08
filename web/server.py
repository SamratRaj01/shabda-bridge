#!/usr/bin/env python3
"""
Demo web front end for the translator: serves the React app (web/frontend/dist/, built with Vite) and a JSON endpoint.

  .venv/bin/python web/server.py              # then open http://127.0.0.1:8000
  .venv/bin/python web/server.py --lan --port 8080    # also reachable from other devices on the same network
  .venv/bin/python web/server.py --port 8080 --model models/v2_procrustes --open

GET /api/translate?q=<word or words>&k=5  ->  {"entries": [...]}, one entry per word, exactly what translate.py prints:
  {"input", "resolved", "found", "direction" ("ne->en" / "en->ne"), "note", "confidence" ("high" / "medium" / "low"),
   "results": [{"word", "similarity", "forms": [other forms of the same word]}, ...]}
GET /api/info -> model settings.
Uses only the Python standard library; listens on 127.0.0.1 (this computer) only, unless --lan is given
(then anyone on the same network can open it: plain HTTP, no login).
"""
import argparse
import json
import mimetypes
import os
import socket
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "web", "frontend", "dist")   # `npm run build` in web/frontend writes it
os.chdir(ROOT)                      # model and cache paths are relative to the project folder
sys.path.insert(0, ROOT)

import translate as T              # noqa: E402  (reuses the command-line translator's formatting rules)
from core.nn_core import Model     # noqa: E402

MAX_CHARS, MAX_WORDS = 80, 6
model, lock = None, threading.Lock()


def level(r):
    hi, lo = T.CUT[r["direction"]]
    top = r["results"][0][1]
    return "high" if top >= hi else "medium" if top >= lo else "low"


def hp(r):
    """Fill of the confidence bar, 0-1: each label gets one third of the bar (low / medium / high), and the top-1
    similarity sets the position inside its third, so the fill and the colour always agree."""
    hi, lo = T.CUT[r["direction"]]
    s = r["results"][0][1]
    # 0.25 and 0.85: the similarities drawn as an empty and a full bar
    clip = lambda x: max(0.0, min(1.0, x))
    if s < lo:
        return round(0.04 + 0.29 * clip((s - 0.25) / (lo - 0.25)), 3)
    if s < hi:
        return round(0.34 + 0.32 * clip((s - lo) / (hi - lo)), 3)
    return round(0.67 + 0.33 * clip((s - hi) / (0.85 - hi)), 3)


def to_json(r):
    found = r["resolved"] is not None and bool(r["results"])
    return dict(input=r["input"], resolved=r["resolved"], found=found, direction=r["direction"],
                note=T.explain(r["how"]) if found else "", confidence=level(r) if found else None,
                hp=hp(r) if found else None,
                results=[dict(word=w, similarity=round(cos, 3), forms=list(rest[0]) if rest else [])
                         for w, cos, _, *rest in r["results"]] if found else [])


def translate(q, k):
    q = " ".join(q.split()[:MAX_WORDS])[:MAX_CHARS]
    if not q:
        return []
    with lock:
        entries = T.translate_text(model, q, k, True)
    for r in entries:
        r.setdefault("direction", "ne->en" if T.has_devanagari(r["input"]) else "en->ne")
    return [to_json(r) for r in entries]


def lan_ip():
    """This computer's address on the local network (a UDP connect picks the interface; nothing is sent)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return None


class Handler(BaseHTTPRequestHandler):
    timeout = 15                                        # drop stalled connections

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/api/translate":
            qs = urllib.parse.parse_qs(url.query)
            try:
                k = max(1, min(10, int(qs.get("k", ["5"])[0])))
            except ValueError:
                k = 5
            return self._json({"entries": translate(qs.get("q", [""])[0], k)})
        if url.path == "/api/info":
            return self._json({"mapping": model.cfg["mapping"], "train_pairs": model.meta.get("train_pairs")})
        rel = "index.html" if url.path in ("", "/") else urllib.parse.unquote(url.path).lstrip("/")
        path = os.path.realpath(os.path.join(STATIC, rel))
        # serve files inside dist/ only (blocks ../ in the URL)
        if not path.startswith(os.path.realpath(STATIC) + os.sep) or not os.path.isfile(path):
            return self._json({"error": "not found"}, 404)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        with open(path, "rb") as f:
            self._send(200, f.read(), ctype)

    def log_message(self, fmt, *args):            # keep the terminal quiet except for errors
        if args and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)


def main():
    global model
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="models/current")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--lan", action="store_true", help="let other devices on the same network open the page")
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    a = ap.parse_args()
    mimetypes.add_type("font/woff2", ".woff2")
    mimetypes.add_type("text/javascript", ".js")
    print(f"loading {a.model} ...", flush=True)
    if not os.path.isfile(os.path.join(STATIC, "index.html")):
        sys.exit("web/frontend/dist/ is missing: run `npm install && npm run build` in web/frontend first")
    model = Model.load(a.model)
    T.CUT = T.CUTS[model.cfg["mapping"]]
    translate("पानी", 5)                              # warm-up
    srv = ThreadingHTTPServer(("0.0.0.0" if a.lan else "127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}"
    print(f"translator ready: {url}   (Ctrl-C stops it)", flush=True)
    if a.lan:
        print(f"on this network:  http://{lan_ip() or '<this computer\'s IP address>'}:{a.port}", flush=True)
    if a.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
