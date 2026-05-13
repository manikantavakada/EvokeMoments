import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  base: '/static/react/',
  plugins: [react()],
  build: {
    outDir: '../Backend/static/react',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        entryFileNames: 'assets/app.js',
        chunkFileNames: 'assets/[name].js',
        assetFileNames: (assetInfo) => {
          if (assetInfo.name?.endsWith('.css')) {
            return 'assets/app.css';
          }

          return 'assets/[name][extname]';
        },
      },
    },
  },
  server: {
    host: '0.0.0.0',       // Listen on all interfaces so *.nip.io subdomains work
    port: 5173,
    allowedHosts: true,    // Allow any *.nip.io subdomain (multi-tenant dev)
    strictPort: true,
    cors: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: false,
        configure: (proxy) => {
          proxy.on('proxyReq', (proxyReq, req) => {
            const originalHost = req.headers['host'] || '';
            let rewrittenHost;
            if (originalHost.includes('nip.io')) {
              // Browser is on a nip.io domain — just swap port 5173 → 8001
              rewrittenHost = originalHost.replace(':5173', ':8001');
            } else {
              // Browser is on localhost / network IP (e.g. 10.x.x.x) —
              // always forward as the public nip.io domain so Django finds a tenant
              rewrittenHost = '127.0.0.1.nip.io:8001';
            }
            proxyReq.setHeader('host', rewrittenHost);
          });
        },
      },
    },
  },
})

