import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// In development, /api goes to the FastAPI backend. Set VITE_API_PROXY if it runs elsewhere.
const apiTarget = process.env.VITE_API_PROXY || 'http://localhost:8000'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: { '/api': { target: apiTarget, changeOrigin: true } },
    allowedHosts: [
      'male-pulling-tire-tricks.trycloudflare.com/api'
    ]
  },
  preview: {
    proxy: { '/api': { target: apiTarget, changeOrigin: true } },
  },
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
})
