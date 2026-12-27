"""Gasolineras: descuentos, rótulos, lectura de la API, enlace con descuentos y precio de partida."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
import carburantes  # noqa: E402
import mi_coche  # noqa: E402

PRUEBA = r"""
const assert = require('node:assert');
const guardado = {};
globalThis.localStorage = { getItem: k => guardado[k] ?? null, setItem: (k, v) => { guardado[k] = v; } };
globalThis.num = (v, d) => Number(v).toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
__SCRIPT__
// Descuentos: por palabra entera del rótulo, sumados, y nunca por debajo de cero.
gas.descuentos = [
  { marca: 'repsol', valor: 5, tipo: 'c' }, { marca: 'todas', valor: 1, tipo: 'p' },
  { marca: 'bp', valor: 3, tipo: 'c' }, { marca: 'otra', valor: 10, tipo: 'c', rotulo: 'Súper Barato' }];
assert.equal(gasMiPrecio(1.5, 'E.S. REPSOL ARANJUEZ'), 1.435);
assert.equal(gasMiPrecio(1.5, 'PETRONOR'), 1.435);
assert.equal(gasMiPrecio(1.5, 'BP LA RAYA'), 1.455);
assert.equal(gasMiPrecio(1.5, 'ABPLUS'), 1.485, 'BP dentro de otra palabra no cuenta');
assert.equal(gasMiPrecio(1.5, 'super barato S.L.'), 1.385);
assert.equal(gasMiPrecio(0.02, 'REPSOL'), 0);
assert.equal(gasMiPrecio(2, 'REPSOL', 'kg'), 1.98, 'por kilo solo valen los porcentajes');
// El enlace lleva los mismos descuentos y descarta lo que no tiene sentido.
assert.deepEqual(gasDescuentosDeTexto(gasDescuentosATexto()), gas.descuentos);
assert.deepEqual(gasDescuentosDeTexto('repsol~500c|nadie~5c|galp~5x|bp~40p|otra~5c|<b>~1c'), []);
// Un guardado roto o manipulado no rompe la página.
guardado.autocalc_carburante_v1 = '{"provincia":"99","combustible":"x","litros":-3,"descuentos":[{"marca":"bp"}],"favorita":{"id":"<b>"}}';
assert.deepEqual(gasLeer(), { provincia: '', municipio: '', combustible: 'gasolina95', viaje: 'gasolina95', litros: 50, kilos: 5, abiertas: false, favorita: null, descuentos: [] });
guardado.autocalc_carburante_v1 = 'no es json';
assert.equal(gasLeer().provincia, '');
// Respuesta del Ministerio: comas decimales, huecos vacíos y venta restringida.
const lista = gasEstaciones({ ListaEESSPrecio: [
  { IDEESS: '1', 'Rótulo': 'REPSOL', 'Tipo Venta': 'P', 'Precio Gasolina 95 E5': '1,459', 'Precio Gasoleo A': '', Latitud: '40,031', 'Longitud (WGS84)': '-3,603', IDProvincia: '28', IDMunicipio: '4281', Municipio: 'Aranjuez' },
  { IDEESS: '2', 'Rótulo': 'COOPERATIVA', 'Tipo Venta': 'R', 'Precio Gasoleo A': '0,900' }] });
assert.equal(lista.length, 1);
assert.deepEqual(lista[0].precios, { gasolina95: 1.459 });
assert.deepEqual([lista[0].lat, lista[0].lon], [40.031, -3.603]);
// Todos los combustibles, con el nombre de campo de la API y sin depender de las tildes.
const todos = Object.fromEntries(Object.values(GAS_COMBUSTIBLES).map(c => [c.campo, '1,111']));
assert.deepEqual(Object.keys(gasEstaciones({ ListaEESSPrecio: [todos] })[0].precios), Object.keys(GAS_COMBUSTIBLES));
assert.deepEqual(gasEstaciones({ ListaEESSPrecio: [{ 'Precio Gasóleo A': '1,5', 'Precio Hidrógeno': '14,25' }] })[0].precios, { diesel: 1.5, hidrogeno: 14.25 });
assert.deepEqual(gasEstaciones({ ListaEESSPrecio: [{ PrecioProducto: '1,821', IDProvincia: '8' }] }, 'gnc')[0].precios, { gnc: 1.821 });
// Horarios: varios días, partidos, de madrugada, 24 horas y lo que no se entiende. 0 = lunes.
const en = (h, dia, hora) => { const [a, b] = hora.split(':'); return gasEstado(h, [dia, a * 60 + +b]); };
assert.deepEqual(en('L-D: 24H', 6, '03:00'), { abierta: true, texto: 'Abierta ahora' });
assert.deepEqual(en('L-V: 06:00-22:00; S: 08:00-14:00', 0, '06:00'), { abierta: true, texto: 'Abierta ahora, hasta las 22:00' });
assert.deepEqual(en('L-V: 06:00-22:00; S: 08:00-14:00', 4, '22:00'), { abierta: false, texto: 'Cerrada ahora, abre mañana a las 08:00' });
assert.deepEqual(en('L-V: 06:00-22:00; S: 08:00-14:00', 5, '15:00'), { abierta: false, texto: 'Cerrada ahora' });
assert.deepEqual(en('L-S: 08:00-14:00 y 16:00-20:30', 2, '15:10'), { abierta: false, texto: 'Cerrada ahora, abre a las 16:00' });
assert.equal(en('L-S: 08:00-14:00 y 16:00-20:30', 2, '20:29').texto, 'Abierta ahora, hasta las 20:30');
assert.deepEqual(en('V-S: 20:00-02:00', 6, '01:59'), { abierta: true, texto: 'Abierta ahora, hasta las 02:00' });
assert.equal(en('V-S: 20:00-02:00', 6, '02:00').abierta, false);
assert.equal(en('D: 20:00-02:00', 0, '01:00').abierta, true, 'la madrugada del lunes es del domingo');
assert.equal(en('L-D: 00:00-00:00', 3, '12:00').texto, 'Abierta ahora');
assert.equal(en('L,X,V: 09:00-13:00', 2, '10:00').abierta, true);
assert.equal(en('L,X,V: 09:00-13:00', 1, '10:00').abierta, false);
for (const raro of ['', 'Consultar', 'L-V: cerrado', 'L-V: 09:00-13:00; festivos: no', 'L: 25:00-26:00']) assert.equal(en(raro, 0, '10:00').abierta, null, raro);
assert.deepEqual([gasAhora(false, new Date('2026-12-27T23:30:00Z')), gasAhora(true, new Date('2026-12-27T23:30:00Z'))], [[0, 30], [6, 1410]], 'en Canarias aún es domingo');
// Junto a un límite de provincia se piden las dos.
assert.deepEqual(gasProvinciasCerca(40.03, -3.60).slice(0, 2).sort(), ['28', '45']);
for (const [lugar, lat, lon, provincia] of [['Miranda de Ebro', 42.69, -2.95, '09'], ['La Línea', 36.17, -5.35, '11'], ['Fraga', 41.52, 0.35, '22'],
  ['Siruela', 38.98, -5.05, '06'], ['Ademuz', 40.06, -1.29, '46'], ['Ponferrada', 42.55, -6.6, '24'], ['Tortosa', 40.81, 0.52, '43'], ['Maó', 39.89, 4.26, '07']])
  assert.ok(gasProvinciasCerca(lat, lon).includes(provincia), lugar);
assert.ok(gasProvinciasCerca(28.1, -15.4).every(p => ['35', '38'].includes(p)));
assert.equal(GAS_PROVINCIAS.length, 52);
// Si la primera dirección del Ministerio falla, responde la segunda; si fallan las dos, se dice.
(async () => {
  const pedidas = [];
  const buena = { ok: true, json: async () => ({ Fecha: '27/12/2026 12:00:00', ListaEESSPrecio: [{ IDEESS: '1', 'Precio Gasolina 95 E5': '1,459' }] }) };
  globalThis.fetch = async url => { pedidas.push(new URL(url).hostname); return pedidas.length === 1 ? { ok: false, status: 503 } : buena; };
  assert.equal((await gasPedir('28')).lista.length, 1);
  assert.deepEqual(pedidas, ['sedeaplicaciones.minetur.gob.es', 'energia.serviciosmin.gob.es']);
  await gasPedir('28');
  assert.equal(pedidas.length, 2, 'dentro del cuarto de hora no se vuelve a pedir');
  globalThis.fetch = async () => { throw new Error('sin red'); };
  await assert.rejects(gasPedir('45'));
  // Un combustible raro se pide para toda España por su número de producto, y puede no venderse.
  let ruta;
  globalThis.fetch = async url => { ruta = new URL(url).pathname; return { ok: true, json: async () => ({ ListaEESSPrecio: [] }) }; };
  assert.equal((await gasPedir('ES-hidrogeno')).lista.length, 0);
  assert.ok(ruta.endsWith('/EstacionesTerrestres/FiltroProducto/22'), ruta);
})().catch(e => { console.error(e); process.exit(1); });
"""


def main() -> None:
    assert sorted(p[0] for p in carburantes.PROVINCIAS) == [f"{i:02d}" for i in range(1, 53)], "Provincias del INE"
    with tempfile.TemporaryDirectory() as carpeta:
        js = Path(carpeta) / "gasolineras.js"
        js.write_text(PRUEBA.replace("__SCRIPT__", carburantes.script() + mi_coche.script()), encoding="utf-8")
        r = subprocess.run(["node", str(js)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]
        # Precio de partida: la media del día si es buena; si no, la de catalogo.py.
        ruta = Path(carpeta) / "medias.json"
        ruta.write_text(json.dumps({"fecha": "2027-01-07", "medias": {"gasolina95": 1.451, "diesel": 1.602}}), encoding="utf-8")
        assert carburantes.precios_partida(str(ruta)) == (1.451, 1.602, "7 de enero de 2027", "la Comisión Europea")
        for malo in ("{", '{"fecha": "2027-01-07", "medias": {"gasolina95": 0, "diesel": 1.6}}', '{"medias": {}}'):
            ruta.write_text(malo, encoding="utf-8")
            assert carburantes.precios_partida(str(ruta))[2] == carburantes.FECHA_PRECIOS_CARBURANTE, malo

    portada = (BASE / "public" / "index.html").read_text(encoding="utf-8")
    gasolina, gasoleo, fecha, _ = carburantes.precios_partida()
    assert {c.unidad for c in carburantes.COMBUSTIBLES} == {"L", "kg"}
    assert set(carburantes.CONSUMO_EJEMPLO) <= {c.clave for c in carburantes.COMBUSTIBLES} | {"electricidad"}
    for lado, elegido in (("viaje", "gasolina95"), ("a", "gasolina95"), ("b", "diesel")):
        selector = portada[portada.index(f'<select id="comb-{lado}"'):]
        selector = selector[:selector.index("</select>")]
        assert re.findall(r'value="([^"]+)" selected', selector) == [elegido], f"comb-{lado}"
        assert 'value="electricidad"' in selector and 'value="adblue"' not in selector, f"comb-{lado}"
    for campo, precio in (("precio-litro", gasolina), ("real-precio", gasolina), ("prec-a", gasolina), ("prec-b", gasoleo)):
        assert re.search(rf'id="{campo}" value="{precio:.2f}"', portada), f"{campo} no parte de la media nacional"
    assert portada.count(f"Media de España del {fecha}") == 3, "Falta decir de qué día es el precio de partida"
    privacidad = (BASE / "public" / "privacidad-cookies.html").read_text(encoding="utf-8")
    assert "autocalc_carburante_v1" in privacidad and "apidatos" in (BASE / "public" / "carga-vehiculo-electrico.html").read_text(encoding="utf-8")
    assert "Red Eléctrica" in privacidad, "La privacidad debe decir a quién se pide el precio de la luz"
    print(f"OK gasolineras: descuentos, 52 provincias y precio de partida del {fecha}")


if __name__ == "__main__":
    main()
