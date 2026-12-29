// Puente con el Ministerio: sus servidores no contestan a GitHub y a Cloudflare sí.
// Solo deja pasar dos cosas, la lista de hoy y la de un día pasado, sin leerlas ni tocarlas:
//   /hoy.json            precios de todas las gasolineras, guardados 30 minutos
//   /dia/2026-12-01.json los de ese día, guardados un mes porque ya no cambian
const MINISTERIO = 'https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/';

function destino(ruta) {
  if (ruta === '/hoy.json') return ['EstacionesTerrestres/', 1800];
  const dia = /^\/dia\/(20\d\d)-(\d\d)-(\d\d)\.json$/.exec(ruta);
  if (!dia) return null;
  const fecha = Date.UTC(+dia[1], +dia[2] - 1, +dia[3]);
  if (new Date(fecha).toISOString().slice(0, 10) !== ruta.slice(5, 15)) return null;
  if (fecha > Date.now() - 864e5) return null;
  return [`EstacionesTerrestresHist/${dia[3]}-${dia[2]}-${dia[1]}`, 2592000];
}

export default {
  async fetch(peticion) {
    if (peticion.method !== 'GET') return new Response('Solo lectura', { status: 405 });
    const pedido = destino(new URL(peticion.url).pathname);
    if (!pedido) return new Response('No existe', { status: 404 });
    const [ruta, segundos] = pedido;
    const r = await fetch(MINISTERIO + ruta, {
      headers: { Accept: 'application/json' },
      cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': segundos, '300-599': 0 } },
    });
    if (!r.ok) return new Response('El Ministerio no contesta', { status: 502 });
    return new Response(r.body, {
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' },
    });
  },
};
