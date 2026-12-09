// Builds one small loader (islands.js) plus one lazy chunk per page experience into ../static/dist.
// Django templates include only islands.js; it loads the chunk a page asks for, and only when
// WebGL is available and the person has not asked for reduced motion.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig({
  plugins: [react()],
  base: "/static/dist/",
  build: {
    outDir: resolve(import.meta.dirname, "../static/dist"),
    emptyOutDir: true,
    sourcemap: false,
    target: "es2020",
    rollupOptions: {
      input: { islands: resolve(import.meta.dirname, "src/islands.jsx") },
      output: {
        entryFileNames: "[name].js",
        chunkFileNames: "chunks/[name]-[hash].js",
        assetFileNames: "assets/[name]-[hash][extname]",
      },
    },
  },
});
