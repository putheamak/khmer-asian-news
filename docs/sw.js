// Service worker (Mak, 10 Dec: "load like Facebook, Bluesky").
// The site page and the stories files open at once from the phone's own copy; a fresh copy is fetched in the
// background every time. If it is newer, the page is told ("fresh") and takes the new stories in (or shows
// "↑ New posts"); a newer site version is switched in. Nothing else is cached: posts, sign-in and the post
// server always go to the network. "?net=1" = always the network (used by the page's own checks).
const CACHE = "kan-v3";   // v3 (15 Dec, taprom.com): Cloudflare Pages sends /index.html on to / — a saved redirect broke opening   // v2 (14 Dec): the page reads radar-new.json / radar-old.json instead of the big radar.json
const DATA = /\/(radar|radar-new|radar-old|sport|watch)\.json$/;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);
  await self.clients.claim();
  // keep a first copy at once, so the very next visit opens instantly
  const c = await caches.open(CACHE), base = scopePath();
  await Promise.all(["index.html", "radar-new.json", "sport.json", "watch.json"].map(async (f) => {
    if (await c.match(base + f)) return;
    try { const r = await clean(await fetch(netUrl(base + f), { cache: "no-cache" })); if (r.ok) await c.put(base + f, r); } catch (err) { /* next visit */ }
  }));
})()));

const scopePath = () => new URL(self.registration.scope).pathname;
// the page itself is asked for at the site's own address ("/"), never "/index.html" (Cloudflare Pages redirects that)
const netUrl = (key) => key.endsWith("/index.html") ? key.slice(0, -"index.html".length) : key;
// a browser refuses a saved redirect as the answer to opening a page: keep only the final page
async function clean(r) {
  if (!r || !r.redirected) return r;
  return new Response(await r.blob(), { status: r.status, statusText: r.statusText, headers: r.headers });
}
function keyFor(req) {
  const u = new URL(req.url);
  if (u.origin !== location.origin || req.method !== "GET") return null;
  if (req.mode === "navigate" && (u.pathname === scopePath() || u.pathname === scopePath() + "index.html")) return scopePath() + "index.html";
  if (DATA.test(u.pathname)) return u.pathname;
  return null;
}
const stamp = (r) => r && (r.headers.get("etag") || r.headers.get("last-modified") || "");

async function refresh(key, url) {
  const cache = await caches.open(CACHE);
  const old = await cache.match(key);
  const res = await clean(await fetch(netUrl(url), { cache: "no-cache" }));
  if (!res.ok) return res;
  await cache.put(key, res.clone());
  if (old && stamp(old) !== stamp(res)) {
    for (const c of await self.clients.matchAll({ type: "window" })) c.postMessage({ type: "fresh", url: key });
  }
  return res;
}

self.addEventListener("fetch", (e) => {
  const key = keyFor(e.request);
  if (!key) return;                                   // everything else: straight to the network
  const u = new URL(e.request.url);
  const net = u.searchParams.has("net");
  const url = key.endsWith("index.html") ? key : u.pathname;
  e.respondWith((async () => {
    if (net) { try { return await refresh(key, url); } catch (err) { const c = await caches.match(key); if (c) return c; throw err; } }
    const cached = await caches.match(key);
    const fresh = refresh(key, url).catch(() => null);
    if (cached) { e.waitUntil(fresh); return cached; }
    return (await fresh) || clean(await fetch(e.request));
  })());
});
