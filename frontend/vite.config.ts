import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Vite proxy config shared by both `dev` and `preview` servers.
// `preview` (serving the production build) needs the same /api → backend
// proxy as `dev`, otherwise the built bundle would hit a 404 for every
// /api/* call (the static server has no backend).
const apiProxy = {
  '/api': {
    target: 'http://127.0.0.1:8002',
    changeOrigin: true,
  },
}

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: apiProxy,
  },
  preview: {
    port: 3000,
    proxy: apiProxy,
  },
})
