import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Built into frontend/dist and served by FastAPI at /app.
// `npm run dev` gives hot reload on :5173 and proxies the API to `brain serve` on :8000.
export default defineConfig({
  base: '/app/',
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
  build: { outDir: 'dist', emptyOutDir: true, chunkSizeWarningLimit: 1500 },
});
