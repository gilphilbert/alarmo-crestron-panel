import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  base: mode === 'production' ? '/alarmo-panel/' : './',
  build: {
    target: 'chrome64',
    cssTarget: 'chrome58',
    outDir: 'custom_components/alarmo_crestron_panel/frontend',
    emptyOutDir: true,
    assetsDir: 'assets',
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true,
  },
}));
