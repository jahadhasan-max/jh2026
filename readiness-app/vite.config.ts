import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';

// `--mode page` packs everything into one HTML file for a private hosted copy.
export default defineConfig(({ mode }) => ({
  plugins: [react(), ...(mode === 'page' ? [viteSingleFile()] : [])],
  build: { outDir: mode === 'page' ? 'dist-page' : 'dist', chunkSizeWarningLimit: 1500, assetsInlineLimit: mode === 'page' ? 1e8 : 0 },
  esbuild: { charset: 'ascii', legalComments: 'inline' },
  server: { proxy: { '/api': 'http://127.0.0.1:8787' } },
}));
