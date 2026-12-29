/* Avisos con la app cerrada. Se carga desde el service worker. */
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch { /* aviso sin texto */ }
  e.waitUntil((async () => { const open = await self.clients.matchAll({ type: 'window' }); /* En los de Apple un aviso que no se enseña cuenta como abuso: allí se enseña siempre. */ if (!/iPhone|iPad|Macintosh/.test(self.navigator.userAgent) && open.some(c => c.visibilityState === 'visible')) return; await self.registration.showNotification(d.title || 'Maqueta', { body: d.body || 'Tienes algo nuevo en tu piso', tag: d.tag, icon: new URL('icons/icon-192.png', self.registration.scope).href, badge: new URL('icons/badge.png', self.registration.scope).href, data: d }); })());
});
self.addEventListener('notificationclick', e => {
  e.notification.close(); const d = e.notification.data || {}, at = new URL(self.registration.scope); if (d.view || d.note) at.hash = `ir=${encodeURIComponent(d.note ? 'nota' : 'envio')}.${encodeURIComponent(d.view || '')}`;
  e.waitUntil((async () => { const open = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }), w = open.find(c => c.url.startsWith(self.registration.scope)); if (w) { await w.focus(); w.postMessage({ go: d }); } else await self.clients.openWindow(at.href); })());
});
