// Service worker : l'app s'ouvre sans réseau avec la dernière liste connue (spec 8.4).
const VERSION = "jams-v3";
const COQUILLE = [
  "./", "index.html", "style.css", "app.js", "logique.mjs", "manifest.webmanifest",
  "fonts/atkinson-next-latin.woff2", "icons/favicon.svg", "icons/icon-192.png", "icons/icon-32.png",
];
const DONNEES = ["events.json", "status.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll([...COQUILLE, ...DONNEES])).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((cles) => Promise.all(cles.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  const estDonnee = DONNEES.some((d) => url.pathname.endsWith("/" + d)) || url.pathname.endsWith(".ics");
  if (estDonnee || e.request.mode === "navigate") {
    // Réseau d'abord : la liste du jour, sinon la dernière gardée en cache.
    e.respondWith(
      fetch(e.request)
        .then((r) => {
          // Une erreur passagère (404, 500) ne doit pas remplacer la bonne liste en cache.
          if (r.ok) { const copie = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copie)); }
          return r;
        })
        .catch(() => caches.match(e.request, { ignoreSearch: true }))
    );
  } else {
    // Coquille : cache d'abord, mis à jour en arrière-plan.
    e.respondWith(
      caches.match(e.request).then((enCache) => {
        const reseau = fetch(e.request).then((r) => {
          if (r.ok) { const copie = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copie)); }
          return r;
        });
        return enCache || reseau;
      })
    );
  }
});
