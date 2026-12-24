// Minimal service worker. It exists so phones treat the page as an installable
// app. It does not cache anything, so updates always come straight from the server.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});
