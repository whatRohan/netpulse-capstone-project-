import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth': process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8001',
      '/devices': process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8001',
      '/analytics': process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8001',
      '/alerts': process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8001',
    },
  },
})
