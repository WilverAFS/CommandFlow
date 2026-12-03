/** Registro del service worker (PWA).
 *
 * Solo en producción y solo si el navegador lo admite. El worker
 * (public/sw.js) no cachea las llamadas a la API: el estado siempre se
 * pide al backend. La instalación como PWA además requiere los iconos
 * PNG del manifiesto (ver docs/branding.md).
 */
export function registrarServiceWorker(): void {
  if (!import.meta.env.PROD) return;
  if (!("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("/sw.js").catch(() => {
    // Sin service worker la app sigue funcionando como web normal.
  });
}
