"use strict";

const CACHE_NAME = "itoms-shell-v2";
const SHELL_ASSETS = [
  "/static/vendor/bootstrap/css/bootstrap.min.css",
  "/static/css/app.css",
  "/static/vendor/bootstrap/js/bootstrap.bundle.min.js",
  "/static/js/app.js",
  "/static/manifest.webmanifest",
  "/static/images/itoms-icon.svg",
  "/static/images/itoms-icon-192.svg",
  "/static/images/itoms-icon-512.svg",
  "/static/offline.html"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(SHELL_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key.startsWith("itoms-shell-") && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // App navigations are network-first. If the hospital network is unavailable,
  // return only the static offline page; never cache authenticated HTML or records.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(async () => {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match("/static/offline.html")) || Response.error();
      })
    );
    return;
  }

  // Only explicitly approved, non-sensitive static shell assets are cached.
  if (!SHELL_ASSETS.includes(url.pathname)) return;
  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(request, { ignoreSearch: true });
      if (cached) return cached;
      const response = await fetch(request);
      if (response.ok && response.type === "basic") {
        await cache.put(request, response.clone());
      }
      return response;
    })
  );
});
