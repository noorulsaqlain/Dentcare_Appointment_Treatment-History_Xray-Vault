
import { defineConfig, mergeConfig } from 'vite';
import { fileURLToPath, URL } from 'node:url';
import base from './vite.config.js';

export default mergeConfig(base, defineConfig({
  resolve: {
    alias: {
      '@clerk/clerk-react': fileURLToPath(new URL('./tests/mocks/clerk.jsx', import.meta.url)),
    },
  },
}));

