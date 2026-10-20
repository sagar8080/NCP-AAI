import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    // mermaid ships its ELK layout engine (~1.4 MB) as its own lazy chunk; everything
    // mermaid-related loads only when a lesson with a diagram is opened.
    chunkSizeWarningLimit: 1600,
  },
})
