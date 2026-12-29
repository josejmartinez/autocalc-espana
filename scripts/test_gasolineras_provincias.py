#!/usr/bin/env python3
"""Una página de gasolineras por provincia, con datos propios, y los datos abiertos que la acompañan."""
import csv
import json
import re
import sys
from datetime import date
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "src"))
import gasolineras  # noqa: E402
from carburantes import PROVINCIAS  # noqa: E402


def comprobar_piezas() -> None:
    codigos = {p[0] for p in PROVINCIAS}
    assert {m[0] for m in gasolineras.MOSAICO} == codigos and len(gasolineras.MOSAICO) == 52
    assert len({(m[2], m[3]) for m in gasolineras.MOSAICO}) == 52, "Dos provincias en el mismo cuadro del mapa"
    assert len({gasolineras.slug(c) for c in codigos}) == 52, "Dos provincias con la misma dirección"
    assert gasolineras.ruta("01") == "/gasolineras/araba.html" and gasolineras.ruta("15") == "/gasolineras/a-coruna.html"
    assert "35" in gasolineras.vecinas("38") and "28" in gasolineras.vecinas("45") and not gasolineras.vecinas("07")
    assert gasolineras._cambio(1.5, 1.52, "ayer") == "2,0 céntimos menos que ayer"
    assert gasolineras._cambio(1.5, 1.5, "ayer") == "igual que ayer" and gasolineras._cambio(1.5, None, "ayer") == ""
    historico = {"2026-12-01": {"28": [1.4, None]}, "2026-12-20": {"28": [1.5, 1.6]}}
    assert gasolineras._hace(historico, "28", 0, "2026-12-28", 7) == 1.5, "Vale un día cercano"
    assert gasolineras._hace(historico, "28", 0, "2026-12-15", 7) is None, "Uno lejano no vale"
    assert gasolineras._horario("L-D:  24H") == "Abierta 24 horas"


def comprobar_paginas() -> None:
    resumen, historico = gasolineras.cargar()
    sitemap = (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
    nacional = (PUBLIC / "gasolineras" / "index.html").read_text(encoding="utf-8")
    descripciones = set()
    for codigo, nombre, *_ in PROVINCIAS:
        ruta = gasolineras.ruta(codigo)
        html = (PUBLIC / ruta.lstrip("/")).read_text(encoding="utf-8")
        zona = resumen["provincias"][codigo]
        assert f"<loc>https://autocalc.es{ruta}</loc>" in sitemap and f'href="{ruta}"' in nacional, f"{ruta} no se encuentra"
        assert f'<link rel="canonical" href="https://autocalc.es{ruta}">' in html, f"{ruta}: canonical"
        assert html.count("<h1>") == 1 and nombre in unescape(re.search(r"<h1>(.*?)</h1>", html)[1])
        assert f"/gasolineras/?provincia={codigo}" in html, f"{ruta}: no lleva al buscador"
        assert "Geoportal de gasolineras" in html, f"{ruta}: sin la fuente"
        assert not re.search(r"\b(?:None|nan|inf)\b", re.sub(r"<script.*?</script>", "", html, flags=re.S)), f"{ruta}: hueco sin dato"
        for clave in ("gasolina95", "diesel"):
            precios = [g["precio"] for g in zona["baratas"][clave]]
            assert precios and precios == sorted(precios) and precios[0] == zona["minimos"][clave], f"{ruta}: {clave} sin ordenar"
            assert precios[0] <= zona["medias"][clave]
            assert f"{gasolineras._e(precios[0])} €" in html
        descripciones.add(re.search(r'<meta name="description" content="(.*?)"', html)[1])
        for href in set(re.findall(r'href="(/[^"#?]*)', html)):
            destino = PUBLIC / href.lstrip("/")
            assert destino.is_file() or (destino / "index.html").is_file(), f"{ruta}: enlace roto {href}"
    assert len(descripciones) == 52, "Hay descripciones repetidas"
    assert len(list((PUBLIC / "gasolineras").glob("*.html"))) == 53
    assert nacional.count('class="gas-mosaico"') == 1 and "gas-grafico" in nacional

    fechas = sorted(historico)
    assert fechas[-1] <= resumen["fecha"][:10] and (date.fromisoformat(fechas[-1]) - date.fromisoformat(fechas[0])).days >= 300
    for nombre, minimo in (("gasolineras.csv", 53), ("gasolineras-historico.csv", 53 * 40)):
        with open(PUBLIC / "datos" / nombre, encoding="utf-8") as f:
            filas = list(csv.DictReader(f))
        assert len(filas) >= minimo and filas[0]["codigo_ine"], nombre


def main() -> int:
    comprobar_piezas()
    comprobar_paginas()
    print(f"[OK] 52 provincias con precio escrito, {json.dumps(gasolineras.cargar()[0]['espana']['medias'])} de media.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
