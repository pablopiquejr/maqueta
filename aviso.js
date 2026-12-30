/* Avisos con la app cerrada. Se carga desde el service worker. */
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch { /* aviso sin texto */ }
  e.waitUntil((async () => { const open = await self.clients.matchAll({ type: 'window' }); /* En los de Apple un aviso que no se enseña cuenta como abuso: allí se enseña siempre. */ if (!/iPhone|iPad|Macintosh/.test(self.navigator.userAgent) && open.some(c => c.visibilityState === 'visible')) return; await self.registration.showNotification(d.title || 'Maqueta', { body: d.body || 'Tienes algo nuevo en tu piso', tag: d.tag, icon: new URL('icons/icon-192.png', self.registration.scope).href, badge: new URL('icons/badge.png', self.registration.scope).href, data: d }); })());
});
self.addEventListener('notificationclick', e => {
  e.notification.close(); const d = e.notification.data || {}, at = new URL(self.registration.scope); if (d.view || d.note) at.hash = `ir=${encodeURIComponent(d.note ? 'nota' : 'envio')}.${encodeURIComponent(d.view || '')}`;
  e.waitUntil((async () => { const open = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }), w = open.find(c => c.url.startsWith(self.registration.scope)); if (w) { await w.focus(); w.postMessage({ go: d }); } else await self.clients.openWindow(at.href); })());
});
/* La web de antes de tener servidor de cuentas era una prueba con pisos inventados, y no sabe ponerse al día mientras quede una pestaña abierta.
   Quien la tenga guardada pasa solo a la de ahora. Entre versiones con servidor manda la app, que avisa y espera a que no haya nada a medias. */
let rescue = false; const served = html => /connect-src[^;"]*https:/.test(html);
self.addEventListener('install', e => e.waitUntil((async () => {
  const at = self.registration.scope, old = []; for (const n of await caches.keys()) { if (!n.includes('precache') || !n.endsWith(at)) continue; const c = await caches.open(n); for (const q of await c.keys()) if (new URL(q.url).pathname.endsWith('/index.html')) old.push(await (await c.match(q)).text()); }
  // Al estrenarse, cada versión borra lo guardado por las anteriores: si queda una página sin servidor, es la que está puesta, aunque haya otra esperando turno.
  if (old.every(served) || !served(await (await fetch(at, { cache: 'no-store' })).text())) return; rescue = true; await self.skipWaiting();
})().catch(() => {})));
self.addEventListener('activate', e => { if (rescue) e.waitUntil(self.clients.matchAll({ type: 'window' }).then(l => { /* Sin esperarla: la página nueva la sirve este mismo, cuando termine de arrancar. */ for (const c of l) void c.navigate(c.url).catch(() => {}); })); });
