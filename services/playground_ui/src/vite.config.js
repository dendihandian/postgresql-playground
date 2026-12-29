import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // Used by `npm run dev`. In Docker, nginx.conf does this instead.
    proxy: {
      '/api': {
        target: process.env.POSTGREST_URL ?? 'http://localhost:3000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
