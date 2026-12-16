import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API runs on port 8000; the browser only talks to Vite (5173), which proxies /api.
// That way only one port needs forwarding in a Codespace.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    allowedHosts: true,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
