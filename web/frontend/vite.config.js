import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run dev`  -> http://localhost:5173 with hot reload; /api calls go to the Python server (start web/server.py first)
// `npm run build` -> dist/, which web/server.py serves at http://127.0.0.1:8000
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { outDir: "dist", emptyOutDir: true },
});
