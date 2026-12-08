/* Primal Knight offline support.
 *
 * - Pages (index.html, navigations): network first, cached copy only when offline.
 *   The Home Screen updater's checks (?check=) always go straight to the network.
 * - Versioned files (game.js, audio.js, style.css, assets/units/*.png, all with ?v=):
 *   cache first; each new version is a new URL and replaces the older copy.
 * - Art and other files: served from cache, refreshed in the background.
 * Bump CACHE to drop everything cached by an older worker.
 */
const CACHE = 'pk-offline-v1';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key);
    await self.clients.claim();
  })());
});

// Every page request (/, /index.html, ?build=…) is stored under one canonical key.
const PAGE_KEY = () => new Request(new URL('index.html', self.registration.scope).href);

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const fresh = await fetch(request, { cache: 'no-store' });
    if (fresh.ok) await cache.put(PAGE_KEY(), fresh.clone());
    return fresh;
  } catch (e) {
    return (await cache.match(PAGE_KEY())) || Response.error();
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(request);
  if (hit) return hit;
  const fresh = await fetch(request);
  if (fresh.ok) {
    await cache.put(request, fresh.clone());
    // Keep only the newest build of each code file.
    const path = new URL(request.url).pathname;
    for (const old of await cache.keys()) {
      const u = new URL(old.url);
      if (u.pathname === path && u.search && old.url !== request.url) await cache.delete(old);
    }
  }
  return fresh;
}

async function staleWhileRevalidate(event) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(event.request);
  const refresh = fetch(event.request).then(res => {
    if (res.ok) cache.put(event.request, res.clone());
    return res;
  }).catch(() => null);
  if (hit) { event.waitUntil(refresh); return hit; }
  return (await refresh) || Response.error();
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.searchParams.has('check')) return;               // update checker: network only
  const isPage = request.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
  if (isPage) return event.respondWith(networkFirst(request));
  if ((/\/(game\.js|style\.css|audio\.js)$/.test(url.pathname) || /\/assets\/units\//.test(url.pathname)) &&
      url.searchParams.has('v')) return event.respondWith(cacheFirst(request));
  event.respondWith(staleWhileRevalidate(event));
});
