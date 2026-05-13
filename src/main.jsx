import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

// Dev-mode guard: cookies are scoped to .127.0.0.1.nip.io
// If the browser is on localhost or a network IP, redirect to the nip.io URL
// so that Set-Cookie headers from Django are accepted by the browser.
if (import.meta.env.DEV) {
  const host = window.location.hostname;
  const isNipIo = host.endsWith('.nip.io') || host === '127.0.0.1.nip.io';
  if (!isNipIo) {
    const nipUrl = new URL(window.location.href);
    nipUrl.hostname = '127.0.0.1.nip.io';
    nipUrl.port = '5173';
    window.location.replace(nipUrl.href);
  }
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
