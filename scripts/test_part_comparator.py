#!/usr/bin/env python3
"""Comprueba «¿Pieza de desguace o nueva?»: piezas, criterio, controles y cálculo a igualdad de montaje."""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import recambios  # noqa: E402

INDEX = ROOT / "public" / "index.html"
CONTROLES = {
    "rep-pieza", "rep-montaje", "rep-usada", "rep-nueva", "rep-nueva-nota", "rep-horas", "rep-tarifa",
    "rep-pintura", "rep-comun", "rep-comun-texto", "rep-caja-usada", "rep-caja-pintura", "res-desguace",
    "link-pieza-autodoc",
}
# Un taller no puede montarlas usadas (art. 9 del RD 1457/1986): frenos, suspensión y dirección.
SIN_USADA = {"frenos", "pinza", "amortiguadores", "brazo", "cremallera"}


def exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise AssertionError(mensaje)


def comprobar_piezas() -> None:
    claves = [p.clave for p in recambios.PIEZAS]
    exigir(len(claves) == len(set(claves)), "Hay claves de pieza repetidas.")
    datos = recambios.datos_piezas({})
    exigir({p.clave for p in recambios.PIEZAS if p.caso == "ley"} == SIN_USADA,
           "Frenos, suspensión y dirección deben ser siempre nuevos.")
    for p in recambios.PIEZAS:
        d = datos[p.clave]
        exigir(p.caso in {"comparar", "ley", "desgaste"}, f"Caso desconocido en {p.nombre}.")
        exigir(p.nueva > 0 and p.horas > 0 and p.pintura >= 0 and p.comun >= 0, f"Valores no válidos en {p.nombre}.")
        exigir(bool(p.consejo.strip()), f"Falta el consejo de {p.nombre}.")
        exigir(bool(p.comun) == bool(p.comun_texto), f"El gasto común de {p.nombre} no se explica.")
        if p.caso == "comparar":
            exigir(p.riesgo in recambios.AHORRO_MINIMO, f"Riesgo desconocido en {p.nombre}.")
            exigir(0 < d["usada"] < d["nueva"], f"La usada de {p.nombre} no es más barata que la nueva.")
        else:
            exigir("usada" not in d, f"{p.nombre} es siempre nueva y no debe llevar precio de usada.")
    minimos = [recambios.AHORRO_MINIMO[r] for r in ("bajo", "medio", "alto")]
    exigir(minimos == sorted(minimos), "A más riesgo hay que pedir más ahorro.")


def comprobar_catalogo() -> None:
    """Con catálogo se usa su mediana; un dato incoherente o una familia que mezcla piezas se descarta."""
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "precios.json"
        ruta.write_text(json.dumps({"data": {
            "ALTERNADOR": {"count": 900, "p25_eur": 110.4, "median_eur": 160.2, "p75_eur": 240.0},
            "Turbocompresor": {"count": 300, "p25_eur": 500, "median_eur": 400, "p75_eur": 900},
            # Turbos y juntas de turbo en la misma familia: la mediana no es el precio de un turbo.
            "Turbo": {"count": 131, "p25_eur": 34.33, "median_eur": 49.51, "p75_eur": 340.29},
        }}), encoding="utf-8")
        precios = recambios.precios_catalogo(str(ruta))
    exigir(precios == {"alternador": {"n": 900, "p25": 110, "p50": 160, "p75": 240}},
           f"Lectura inesperada del catálogo: {precios}")
    exigir(recambios.datos_piezas(precios)["alternador"]["nueva"] == 160, "No se usa la mediana del catálogo.")
    exigir(recambios.precios_catalogo("/no/existe.json") == {}, "Sin catálogo hay que seguir con los ejemplos.")


def comprobar_pagina() -> None:
    exigir(INDEX.is_file(), "No existe public/index.html; ejecuta src/build.py antes del test.")
    html = INDEX.read_text(encoding="utf-8")
    seccion = html[html.index('id="sec-desguace"'):]
    seccion = seccion[:seccion.index("</section>")]
    faltan = CONTROLES - set(re.findall(r'id="([^"]+)"', seccion))
    exigir(not faltan, "Faltan controles del comparador: " + ", ".join(sorted(faltan)))

    selector = re.search(r'<select id="rep-pieza".*?</select>', seccion, re.S).group(0)
    exigir(re.findall(r'<option value="([^"]+)"', selector) == [p.clave for p in recambios.PIEZAS],
           "El selector no lista las piezas de src/recambios.py.")
    exigir(selector.count("<optgroup") == len(recambios.GRUPOS), "Faltan grupos en el selector de piezas.")
    datos = json.loads(re.search(r"const PIEZAS = (\{.*?\});\n", html).group(1))
    exigir(datos == recambios.datos_piezas(), "La calculadora no lleva los datos de src/recambios.py.")

    # La mano de obra y los gastos comunes van en los dos totales: solo así se comparan las piezas.
    for logica in (
        "const totalUsada = usada + manoObra + comun;",
        "const totalNueva = nueva + pintura + manoObra + comun;",
        "const ahorro = totalNueva - totalUsada;",
        "if (ahorroPct >= minimo) return 'usada';",
    ):
        exigir(logica in html, "Falta lógica esperada en la sección 6: " + logica)

    exigir("Es un ejemplo: pon el precio que te den en el desguace." in seccion,
           "El precio de la usada tiene que presentarse como ejemplo.")
    for frase in ("precios medios reales", "precios reales", "suele ofrecer el precio más bajo", "hasta un 70 %"):
        exigir(frase not in seccion, "Afirmación comercial no justificada: " + frase)


def main() -> int:
    comprobar_piezas()
    comprobar_catalogo()
    comprobar_pagina()
    print(f"[OK] Sección 6: {len(recambios.PIEZAS)} piezas, comparación a igualdad de montaje y precios del catálogo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
