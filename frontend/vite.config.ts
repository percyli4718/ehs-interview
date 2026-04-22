import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Routes that have /api/ prefix on backend (infra, evals, prompts, scenarios, rag, agent)
      '/api/infra': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/evals': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/prompts': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/scenarios': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/rag': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/agent': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/multimodal': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/vllm': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      // Routes without /api prefix on backend - strip /api from path
      '/api/health': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/metrics': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    }
  }
});
