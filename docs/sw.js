// Minimal service worker: makes the site installable so Android shows "ខ្មែរ-អាស៊ី" in the Share menu (ផុស).
// It does not cache anything: the site always loads fresh.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
