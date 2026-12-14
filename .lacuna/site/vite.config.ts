import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig({
  base: "./",
  plugins: [react()],
  resolve: { alias: { "@": resolve(__dirname, "src") } },
  build: {
    rollupOptions: {
      input: {
        index: resolve(__dirname, "index.html"),
        install: resolve(__dirname, "install.html"),
        technicals: resolve(__dirname, "technicals.html"),
      },
    },
  },
});
