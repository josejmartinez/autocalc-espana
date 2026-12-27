"""«Mi coche»: lectura de lo guardado, neumático, ITV, calendario y consumo; y los precios que lee Contaller."""
import json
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
globalThis.num = v => String(v);
__SCRIPT__
// La medida, escrita como la escribe la gente.
const n = t => { const m = mcNeumatico(t); return m && mcTextoNeumatico(m); };
for (const t of ['205/55 R16 91V', '205/55R16 91V', '205 55 16 91v', ' 205-55-16  91V ', '205/55 ZR16 91V XL']) assert.equal(n(t), '205/55 R16 91V', t);
assert.equal(n('205/55 R16'), '205/55 R16');
assert.equal(n('195/75 R16C 107/105R'), '195/75 R16 107R');
for (const t of ['', '205', '205/55', '206/55 R16', '205/55 R99', '1205/55 R16', '<b>', '205/55 R16 <script>']) assert.equal(n(t), null, t);
// Un guardado roto, antiguo o tocado no pasa.
assert.deepEqual(mcValido({ combustible: 'diesel', consumo: 5.4, km: 15000, neumatico: '205/55 R16', itv: '2027-03-14', matricula: '1234ABC' }),
  { combustible: 'diesel', consumo: 5.4, km: 15000, neumatico: '205/55 R16', itv: '2027-03-14' });
assert.deepEqual(mcValido({ combustible: 'adblue', consumo: 5, km: -1, neumatico: '<b>', itv: '2027-02-31' }), {});
for (const malo of [null, 'x', 3, []]) assert.deepEqual(mcValido(malo), {});
guardado.autocalc_mi_coche_v1 = 'no es json';
assert.deepEqual(mcLeer(), {});
// El enlace para otro dispositivo lleva y trae lo mismo, detrás de «#».
miCoche = { combustible: 'diesel', consumo: 5.4, km: 15000, neumatico: '205/55 R16 91V', itv: '2027-03-14' };
globalThis.location = { origin: 'https://autocalc.es' };
const enlace = new URL(mcEnlace());
assert.equal(enlace.origin + enlace.pathname + enlace.search, 'https://autocalc.es/');
assert.deepEqual(mcValido(Object.fromEntries(new URLSearchParams(enlace.hash.slice(1)))), miCoche);
// Tu consumo vale para combustibles de la misma familia; para otros, el de ejemplo.
miCoche = { combustible: 'gasolina95', consumo: 5.1 };
assert.deepEqual([mcConsumo('gasolina95'), mcConsumo('gasolina98'), mcConsumo('diesel'), mcConsumo('hidrogeno')], [5.1, 5.1, GAS_CONSUMOS.diesel, 1]);
miCoche = {};
assert.equal(mcConsumo('gasolina95'), GAS_CONSUMOS.gasolina95);
// Días hasta la ITV, también al cruzar un cambio de hora.
assert.equal(mcDias(mcFecha('2027-04-05'), new Date(2027, 2, 6, 23, 50)), 30);
assert.match(mcTextoITV(-1), /hace un día/); assert.match(mcTextoITV(-9), /hace 9 días/);
assert.match(mcTextoITV(0), /hoy/); assert.match(mcTextoITV(1), /en un día/); assert.match(mcTextoITV(30), /en 30 días.*30 días antes/);
// El aviso para el calendario.
const ics = mcICS(mcFecha('2027-03-14'), new Date('2026-12-27T12:00:00Z'));
for (const linea of ['DTSTART;VALUE=DATE:20270314', 'DTSTAMP:20261227T120000Z', 'TRIGGER:-P30D', 'TRIGGER:-P7D']) assert.ok(ics.split('\r\n').includes(linea), linea);
assert.ok(ics.startsWith('BEGIN:VCALENDAR') && ics.endsWith('END:VCALENDAR\r\n') && !/[^\r]\n/.test(ics));
"""


def main() -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        js = Path(carpeta) / "mi_coche.js"
        js.write_text(PRUEBA.replace("__SCRIPT__", carburantes.script() + mi_coche.script()), encoding="utf-8")
        r = subprocess.run(["node", str(js)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]

    portada = (BASE / "public" / "index.html").read_text(encoding="utf-8")
    for trozo in ('id="mi-coche"', "no pedimos matrícula ni bastidor", 'id="gas-abiertas"'):
        assert trozo in portada, trozo
    assert "autocalc_mi_coche_v1" in (BASE / "public" / "privacidad-cookies.html").read_text(encoding="utf-8")

    # Lo que lee Contaller: solo precios agregados, sin enlaces ni nombres de tienda.
    texto = (BASE / "public" / "datos" / "taller.json").read_text(encoding="utf-8")
    datos = json.loads(texto)
    assert set(datos) == {"fecha", "neumaticos", "rangos", "piezas"} and "http" not in texto
    recambios = __import__("recambios")
    comparador, diario = {p.clave for p in recambios.PIEZAS}, set(recambios.RECAMBIOS_TALLER)
    assert not comparador & diario, "Una clave no puede ser dos piezas"
    assert set(datos["piezas"]) <= comparador | diario
    # Si AUTODOC cambia el nombre de una familia, deja de salir; si cambian muchas, hay que revisarlas.
    con_precio = diario & set(datos["piezas"])
    assert len(con_precio) > 0.8 * len(diario), sorted(diario - con_precio)
    assert all(0 < bajo <= medio <= alto for bajo, medio, alto in datos["piezas"].values())
    assert all(precio > 0 and len(m.split("-")) == 3 for m, precio in datos["neumaticos"].items())
    assert set(datos["rangos"]) <= set(datos["neumaticos"])
    assert all(datos["neumaticos"][m] <= bajo <= alto for m, (bajo, alto) in datos["rangos"].items())
    assert len(texto) < 60_000, "Se descarga al abrir un presupuesto: tiene que pesar poco"
    print(f"OK mi coche; para Contaller, {len(datos['neumaticos'])} medidas y {len(datos['piezas'])} piezas")


if __name__ == "__main__":
    main()
