import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/query': 'http://192.168.1.78:3264',
      '/health': 'http://192.168.1.78:3264',
    },
  },
})
