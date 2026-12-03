/* Service worker de CommandFlow (PWA, issue #9).
 *
 * Mínimo y seguro: solo cachea en el navegador los archivos estáticos
 * de la app (JS/CSS/imágenes del mismo origen). Las llamadas a la API
 * (/api/...) NUNCA se cachean: el estado siempre se pide al backend.
 * Se registra solo en producción (ver src/pwa.ts).
 */

const CACHE = "commandflow-v1";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.add("/"))
      .catch(() => undefined),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((claves) =>
        Promise.all(
          claves.filter((clave) => clave !== CACHE).map((clave) => caches.delete(clave)),
        ),
      ),
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  const esApi = url.pathname.startsWith("/api/");
  const esGetMismoOrigen =
    event.request.method === "GET" && url.origin === self.location.origin;
  if (esApi || !esGetMismoOrigen) return;
  event.respondWith(
    caches.match(event.request).then(
      (cacheada) =>
        cacheada ??
        fetch(event.request).then((respuesta) => {
          const copia = respuesta.clone();
          caches.open(CACHE).then((cache) => {
            cache.put(event.request, copia);
          });
          return respuesta;
        }),
    ),
  );
});
