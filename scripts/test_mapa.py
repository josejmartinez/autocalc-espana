#!/usr/bin/env python3
"""Mapa de tráfico: lectura de las incidencias, cuentas de la ruta, puente con la DGT y página publicada."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "src"))
import carburantes  # noqa: E402
import mapa  # noqa: E402

PRUEBA = r"""
const assert = require('node:assert');
globalThis.localStorage = { getItem: () => null, setItem() {} };
__MOTOR__
const m = globalThis.mapaPruebas;
const punto = (lat, lon, pk) => `<loc:latitude>${lat}</loc:latitude><loc:longitude>${lon}</loc:longitude><lse:kilometerPoint>${pk}</lse:kilometerPoint><lse:municipality>Alía</lse:municipality><lse:province>Cáceres</lse:province>`;
const registro = (causa, detalle, { origen = 'DGT', desde = '2026-12-29T13:50:00.000+01:00', extra = '' } = {}) => `<sit:situationRecord xsi:type="sit:X" id="9" version="1">
 <com:sourceIdentification>${origen}</com:sourceIdentification><com:overallStartTime>${desde}</com:overallStartTime><sit:cause><sit:causeType>${causa}</sit:causeType>
 <sit:detailedCauseType>
   <sit:cosaType>${detalle}</sit:cosaType></sit:detailedCauseType></sit:cause><loc:roadName>A-62</loc:roadName>${punto(40.1, -3.2, '25.3')}${extra}</sit:situationRecord>`;
const situacion = (id, ...r) => `<sit:situation id="${id}">${r.join('')}</sit:situation>`;
const ahora = Date.parse('2026-12-29T14:20:00+01:00');
const leido = m.leerIncidencias(`<d2:payload><com:publicationTime>2026-12-29T14:14:17.045+01:00</com:publicationTime>` +
  situacion('1', registro('roadMaintenance', 'roadworks'), registro('roadMaintenance', 'roadworks', { extra: '<sit:roadOrCarriagewayOrLaneManagementType>roadClosed</sit:roadOrCarriagewayOrLaneManagementType>' })) +
  situacion('2', registro('vehicleObstruction', 'vehicleStuck', { origen: 'DGT3.0' })) +
  situacion('3', registro('vehicleObstruction', 'vehicleStuck', { origen: 'DGT3.0', desde: '2026-11-18T15:29:53.000+01:00' })) +
  situacion('4', registro('poorEnvironment', 'snowfall', { extra: '<sit:temporarySpeedLimit>80.0</sit:temporarySpeedLimit><sit:speedManagementType>speedRestrictionInOperation</sit:speedManagementType>' })) +
  situacion('5', registro('algoNuevo', 'quenoconocemos')) + '</d2:payload>', ahora);
assert.equal(leido.fecha, '2026-12-29T14:14:17.045+01:00');
assert.equal(leido.parados.length, 1, 'El aviso de hace un mes no es un coche parado ahora');
assert.deepEqual(leido.incidencias.map(i => [i.id, i.tipo, i.nivel, i.causa, i.textos.join()]), [
  ['1', 'corte', 3, 'Obras', 'Carretera cortada'], ['4', 'tiempo', 2, 'Nieve', 'Velocidad limitada a 80 km/h'], ['5', 'obstaculo', 2, 'Aviso', '']]);
assert.deepEqual([leido.incidencias[0].via, leido.incidencias[0].pk[0], leido.incidencias[0].municipio, leido.incidencias[0].lat], ['A-62', 25.3, 'Alía', 40.1]);
assert.deepEqual(m.leerIncidencias('no es xml'), { fecha: '', incidencias: [], parados: [] });

// Línea codificada: el ejemplo de la documentación del formato.
assert.deepEqual(m.descodificar('_p~iF~ps|U_ulLnnqC_mqNvxq`@'), [[38.5, -120.2], [40.7, -120.95], [43.252, -126.453]]);

// Una ruta recta de un grado hacia el norte: 111 km en línea recta, 120 por carretera.
const recta = m.prepararRuta(Array.from({ length: 101 }, (_, i) => [40 + i / 100, -3]), 120);
assert.equal(Math.round(recta.km), 120);
const a = m.cercaDeRuta(recta, 40.5, -2.99, 3);
assert.ok(Math.abs(a.distancia - 0.85) < 0.02 && Math.abs(a.km - 60) < 0.1, JSON.stringify(a));
assert.equal(m.cercaDeRuta(recta, 40.5, -2.9, 3), null, 'A 8 km no pilla de paso');
assert.equal(m.cercaDeRuta(recta, 41.2, -3, 3), null, 'Más allá del destino tampoco');
assert.equal(m.desvioKm(0.1), 0);
// La más barata pierde si el desvío se come la diferencia.
const orden = m.ordenarParadas([{ id: 'lejos', mio: 1.4, distancia: 3, km: 1 }, { id: 'aqui', mio: 1.41, distancia: 0.1, km: 5 }, { id: 'cara', mio: 1.6, distancia: 0, km: 9 }], { cantidad: 30, consumo: 7 });
assert.deepEqual(orden.map(p => p.id), ['aqui', 'lejos', 'cara']);
assert.ok(Math.abs(orden[1].total - 1.4 * (30 + 7.8 * 0.07)) < 1e-9);
// Un viaje de cinco horas: dos descansos, antes de las dos horas y de las cuatro, mejor con servicios.
const areas = [30, 150, 175, 330, 360, 480].map(km => ({ km, servicio: km !== 175 }));
assert.deepEqual(m.descansos(areas, 500, 300).map(x => x.km), [150, 330]);
assert.deepEqual(m.descansos(areas, 150, 90), [], 'Con menos de dos horas no hace falta');
assert.deepEqual(m.descansos([], 500, 300), []);
// Lo que se pisa en la pantalla se junta y manda el primero.
const g = m.agrupar([{ x: 0, y: 0, n: 1 }, { x: 40, y: 10, n: 2 }, { x: 300, y: 0, n: 3 }], 58, 30);
assert.deepEqual(g.map(x => [x.jefe.n, x.todos.length]), [[1, 2], [3, 1]]);
assert.deepEqual(['a6', 'AP 7', ' m-40 ', 'n-340a', 'Toledo', 'calle 5', ''].map(m.carretera), ['A-6', 'AP-7', 'M-40', 'N-340A', '', '', '']);
const provincias = [{ codigo: '28', lat: 40.42, lon: -3.7, caja: [40, -4.4, 41, -3.2] }, { codigo: '45', lat: 39.86, lon: -4.02, caja: [39.3, -5.2, 40.2, -3] }, { codigo: '08', lat: 41.39, lon: 2.17, caja: [41.2, 1.4, 42.2, 2.7] }];
assert.deepEqual(m.provinciasDeRuta(recta, provincias).sort(), ['28', '45']);
"""

PUENTE = r"""
import puente from '__PUENTE__';
import assert from 'node:assert';
const pedidos = [];
globalThis.fetch = async (u, o) => { pedidos.push([String(u), o]); return new Response('<x/>', { status: fallo ? 500 : 200, headers: { 'Set-Cookie': 'a=1' } }); };
let fallo = false;
const pedir = (ruta, o = {}) => puente.fetch(new Request('https://puente.example' + ruta, o));
let r = await pedir('/incidencias.xml', { headers: { Origin: 'https://autocalc.es' } });
assert.equal(r.status, 200);
assert.equal(r.headers.get('Access-Control-Allow-Origin'), 'https://autocalc.es');
assert.equal(r.headers.get('Set-Cookie'), null, 'No deja pasar cookies de la fuente');
assert.match(pedidos[0][0], /^https:\/\/nap\.dgt\.es\/datex2\/.*\?t=\d+$/);
assert.match(pedidos[0][1].headers['User-Agent'], /autocalc\.es/);
r = await pedir('/ruta?de=40.032512,-3.603345&a=39.4699,-0.3763', { headers: { Origin: 'https://mapa-autocalc-espana.javierprimero.workers.dev' } });
assert.ok(r.headers.get('Access-Control-Allow-Origin'));
assert.match(pedidos[1][0], /orig=40\.0325,-3\.6033&dest=39\.4699,-0\.3763&/, 'El punto va redondeado a unos diez metros');
for (const o of ['https://otra.es', 'https://autocalc.es.malo.com', 'https://malo.workers.dev']) assert.equal((await pedir('/incidencias.xml', { headers: { Origin: o } })).headers.get('Access-Control-Allow-Origin'), null, o);
const antes = pedidos.length;
for (const mala of ['/', '/ruta', '/ruta?de=48.8,2.3&a=40,-3', '/ruta?de=40,-3&a=40;x,-3', '/ruta?de=https://x.es&a=40,-3', '/otra']) assert.equal((await pedir(mala)).status, 404, mala);
assert.equal((await pedir('/incidencias.xml', { method: 'POST' })).status, 405);
assert.equal(pedidos.length, antes, 'Lo que no vale no llega a la fuente');
fallo = true;
assert.equal((await pedir('/incidencias.xml')).status, 502);
"""


def node(texto: str, sufijo: str) -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        fichero = Path(carpeta) / f"prueba{sufijo}"
        fichero.write_text(texto, encoding="utf-8")
        r = subprocess.run(["node", str(fichero)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1800:]


def comprobar_datos() -> None:
    datos = mapa.cargar()
    assert datos, "Faltan ficheros en data/feeds/mapa"
    codigos = {p[0] for p in carburantes.PROVINCIAS}
    dentro = lambda lat, lon: 27 < lat < 44.5 and -19 < lon < 5  # noqa: E731
    camaras = datos["camaras"]["camaras"]
    assert len(camaras) > 1000 and len({c[0] for c in camaras}) == len(camaras) and all(len(c) == 7 and dentro(c[1], c[2]) for c in camaras)
    assert all(len(r) == 6 and dentro(*r[:2]) for r in datos["radares"]["fijos"]) and all(len(t) == 9 and dentro(*t[:2]) and dentro(*t[2:4]) for t in datos["radares"]["tramos"])
    zonas = datos["cargadores"]["provincias"]
    assert set(zonas) <= codigos and len(zonas) > 45
    for codigo, zona in zonas.items():
        lista = json.loads((mapa_dir := Path(mapa.CARPETA)).joinpath(f"cargadores-{codigo}.json").read_text(encoding="utf-8"))
        assert len(lista) == zona["sitios"] and all(len(c) == 10 and dentro(*c[:2]) and 1 <= c[6] <= 1000 for c in lista), codigo
        assert (PUBLIC / "datos" / "mapa" / f"cargadores-{codigo}.json").read_bytes() == (mapa_dir / f"cargadores-{codigo}.json").read_bytes()
    assert len(datos["lugares"]["itv"]) > 250 and len(datos["lugares"]["tiendas"]["norauto"]) > 40


def comprobar_pagina() -> None:
    html = (PUBLIC / mapa.ARCHIVO).read_text(encoding="utf-8")
    assert f"https://autocalc.es/{mapa.ARCHIVO}</loc>" in (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
    assert html.count("<h1>") == 1 and html.count('data-capa="') == len(mapa.CAPAS)
    # Todo lo propio, desde casa: nada de Leaflet ni de fuentes en servidores ajenos.
    for m in re.finditer(r'(?:<script[^>]*src|<link rel="stylesheet" href)="([^"]+)"', html):
        assert m[1].startswith("/") and (PUBLIC / m[1].lstrip("/")).is_file(), m[1]
    motor = next((PUBLIC / "app").glob("mapa.*.js")).read_text(encoding="utf-8")
    assert "NUCLEO_GASOLINERAS" not in motor and "__GAS_" not in motor
    identificadores = set(re.findall(r'\bid="([^"]+)"', html))
    for ident in re.findall(r"\bel\('([a-z-]+)'\)", motor):
        assert ident in identificadores or ident in motor.split("ruta-resultado').innerHTML", 1)[1], f"El mapa busca #{ident} y no está"
    capas = re.search(r"const CAPAS = \[(.*?)\]", motor)[1]
    assert set(re.findall(r"'(\w+)'", capas)) == {c[0] for c in mapa.CAPAS}
    norauto = json.loads(re.search(r'id="mapa-datos">(.*?)</script>', html)[1])["norauto"]
    assert norauto.startswith("https://track.effiliation.com/") and 'rel="nofollow sponsored noopener"' in motor
    for texto in ("CC BY 4.0 scne.es", "OpenStreetMap", "ODbL", "Punto de Acceso Nacional"):
        assert texto in html, f"Falta el crédito: {texto}"
    privacidad = (PUBLIC / "privacidad-cookies.html").read_text(encoding="utf-8")
    assert "Mapa de tráfico" in privacidad and "autocalc_mapa_v1" in privacidad and "autocalc_mapa_v1" in motor
    for pagina in ("gasolineras/index.html", "gasolineras/madrid.html", "carga-vehiculo-electrico.html", "calculadora-coste-viaje.html", "index.html"):
        assert "/mapa-trafico.html" in (PUBLIC / pagina).read_text(encoding="utf-8"), f"{pagina} no lleva al mapa"


if __name__ == "__main__":
    node(PRUEBA.replace("__MOTOR__", mapa.guion()), ".cjs")
    node(PUENTE.replace("__PUENTE__", (ROOT / "workers" / "trafico" / "index.js").as_uri()), ".mjs")
    comprobar_datos()
    comprobar_pagina()
    print("[OK] Mapa: incidencias, ruta, puente con la DGT, datos y página.")
