// Puente del mapa (src/mapa.py). La DGT y las rutas del IGN son datos abiertos, pero sus servidores no
// dejan que otra web los lea desde el navegador. Deja pasar dos cosas, sin leerlas ni guardar quién las pide:
//   /incidencias.xml                        incidencias de tráfico de este minuto, de la DGT
//   /ruta?de=40.0325,-3.6033&a=39.47,-0.376  camino en coche entre dos puntos, de CartoCiudad (IGN)
const INCIDENCIAS = 'https://nap.dgt.es/datex2/v3/dgt/SituationPublication/datex2_v37.xml';
const RUTAS = 'https://www.cartociudad.es/services/api/route';
// La DGT rechaza a quien no dice quién es.
const QUIEN = { 'User-Agent': 'AutoCalc/1.0 (+https://autocalc.es)' };

// autocalc.es, las copias de prueba de cada cambio y las pruebas en el ordenador.
const PROPIAS = /^https:\/\/(?:(?:www\.)?autocalc\.es|[a-z0-9-]+\.javierprimero\.workers\.dev)$|^http:\/\/localhost(?::\d+)?$/;

function punto(texto) {
  const m = /^(-?\d{1,2}(?:\.\d+)?),(-?\d{1,2}(?:\.\d+)?)$/.exec(texto || '');
  if (!m) return null;
  const [lat, lon] = [Number(m[1]), Number(m[2])];
  // España, con sus islas. Cuatro decimales son diez metros: basta y no afina más de la cuenta.
  return lat > 27 && lat < 44.5 && lon > -19 && lon < 5 ? [lat.toFixed(4), lon.toFixed(4)].join(',') : null;
}

function destino(url) {
  // El minuto va en la dirección: con solo caducidad, el primero en llegar recibe la copia de la última vez.
  if (url.pathname === '/incidencias.xml') return [INCIDENCIAS + '?t=' + Math.floor(Date.now() / 6e4), 60, 'application/xml; charset=utf-8'];
  if (url.pathname !== '/ruta') return null;
  const de = punto(url.searchParams.get('de')), a = punto(url.searchParams.get('a'));
  return de && a ? [RUTAS + '?orig=' + de + '&dest=' + a + '&locale=es&vehicle=CAR', 3600, 'application/json; charset=utf-8'] : null;
}

export default {
  async fetch(peticion) {
    if (peticion.method !== 'GET') return new Response('Solo lectura', { status: 405 });
    const origen = peticion.headers.get('Origin') || '';
    const cabeceras = { 'X-Robots-Tag': 'noindex', 'Vary': 'Origin', ...(PROPIAS.test(origen) ? { 'Access-Control-Allow-Origin': origen } : {}) };
    const pedido = destino(new URL(peticion.url));
    if (!pedido) return new Response('No existe', { status: 404, headers: cabeceras });
    const [direccion, segundos, tipo] = pedido;
    const r = await fetch(direccion, { headers: QUIEN, cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': segundos, '300-599': 0 } } });
    if (!r.ok) return new Response('La fuente oficial no contesta', { status: 502, headers: cabeceras });
    return new Response(r.body, { headers: { ...cabeceras, 'Content-Type': tipo, 'Cache-Control': 'private, max-age=' + segundos } });
  },
};
