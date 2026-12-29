#!/usr/bin/env python3
"""ITP de un coche usado: ejemplos a mano y la misma cuenta en Python y en el navegador."""
import itertools
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import itp  # noqa: E402


def comprobar_ejemplos() -> None:
    assert [itp.porcentaje(m) for m in (0, 12, 12.5, 24, 60.5, 120, 120.5, 144, 144.5, 400)] == [100, 100, 84, 84, 39, 19, 17, 13, 10, 10]
    casos = (
        # Ejemplo de la guía de la Administración Tributaria de Aragón: 17.100 €, más de 3 años y menos de 4.
        (("ar", 40, 17100, 5000, 1600), (9576, 383.04)),
        (("ar", 130, 17100, 1000, 1400), (2907, 20)),
        (("ar", 130, 17100, 1000, 2200), (2907, 116.28)),
        (("md", 102.5, 24000, 8500, 1498), (8500, 340)),
        (("an", 30, 40000, 20000, 2993, True), (26800, 2144)),
        (("ib", 30, 30000, 1000, 1800, False, "eco"), (20100, 402)),
        (("ct", 30, 30000, 1000, 0, False, "0"), (20100, 0)),
        (("ct", 119.5, 30000, 1000, 1600), (5700, 285)),
        (("ct", 120, 30000, 1000, 1600), (5700, 0)),
        (("ct", 120, 40000, 1000, 1600), (7600, 380)),
        (("vc", 60, 20000, 1000, 1500), (9400, 564)),
        (("vc", 60, 20000, 1000, 2100), (9400, 752)),
        (("vc", 60.5, 20000, 1000, 2100), (7800, 280)),
        (("vc", 144.5, 20000, 1000, 1500), (2000, 40)),
        (("vc", 100, 90000, 1000, 1500), (21600, 1728)),
        (("ga", 180, 20000, 1000, 1598), (2000, 38)),
        (("ga", 180, 20000, 1000, 1600), (2000, 60)),
        (("mu", 150, 20000, 1000, 999), (2000, 0)),
        (("cn", 130, 20000, 1000, 1900), (3400, 115)),
    )
    for entrada, (base, cuota) in casos:
        b, c, _ = itp.calcular(*entrada)
        assert abs(b - base) < 0.01 and abs(c - cuota) < 0.01, (entrada, b, c)


def comprobar_navegador() -> None:
    """Las dos cuentas, en miles de combinaciones de los límites de cada regla."""
    entradas = [
        list(e) for e in itertools.product(
            itp.POR_CLAVE, (6, 60, 60.5, 119.5, 120, 120.5, 144, 144.5, 179.5, 180), (18000, 40000, 120000), (900, 20000),
            (999, 1199, 1500, 1599, 2000, 2001), (False, True), ("", "eco", "0"))
    ]
    codigo = itp.script() + """
        const e = JSON.parse(require('fs').readFileSync(0, 'utf8'));
        const fecha = (f, h) => itpMeses(f, new Date(h + 'T12:00:00'));
        if (fecha('2018-06-15', '2026-12-28') !== 102.5 || fecha('2016-12-28', '2026-12-28') !== 120 || fecha('2016-12-29', '2026-12-28') !== 119.5) throw new Error('meses');
        console.log(JSON.stringify(e.map(x => { const r = itpCuota(...x); return [r.base, r.cuota, r.como]; })));"""
    salida = subprocess.run(["node", "-e", codigo], input=json.dumps(entradas), text=True, capture_output=True, check=True).stdout
    for entrada, web in zip(entradas, json.loads(salida), strict=True):
        aqui = itp.calcular(*entrada)
        assert abs(aqui[0] - web[0]) < 0.001 and abs(aqui[1] - web[1]) < 0.001 and aqui[2] == web[2], (entrada, aqui, web)
    print(f"[OK] ITP: {len(entradas)} casos iguales en Python y en el navegador.")


def main() -> int:
    assert len(itp.COMUNIDADES) == 19 and len(itp.PORCENTAJES) == 13
    comprobar_ejemplos()
    comprobar_navegador()
    pagina = (ROOT / "public" / "calculadora-itp-coche-segunda-mano.html").read_text(encoding="utf-8")
    assert 'id="itp-ccaa"' in pagina and itp.HACIENDA_URL in pagina and itp.ORDEN_URL in pagina
    assert 'id="itp-ccaa"' not in (ROOT / "public" / "index.html").read_text(encoding="utf-8"), "La portada no carga esta calculadora"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
