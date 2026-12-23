#!/usr/bin/env python3
"""Instalación en el móvil, compartir, accesibilidad básica y huecos de anuncio listos para activar."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import build  # noqa: E402
import guias  # noqa: E402

PUBLIC = ROOT / "public"
LEGALES = {"aviso-legal.html", "privacidad-cookies.html", "quienes-somos.html"}


def leer(nombre: str) -> str:
    return (PUBLIC / nombre).read_text(encoding="utf-8")


def comprobar_instalable() -> None:
    manifiesto = json.loads(leer("manifest.webmanifest"))
    assert manifiesto["display"] == "standalone" and manifiesto["start_url"] == "/"
    for icono in manifiesto["icons"]:
        datos = (PUBLIC / icono["src"].lstrip("/")).read_bytes()
        lado = int.from_bytes(datos[16:20], "big")
        assert datos[:8] == b"\x89PNG\r\n\x1a\n" and f"{lado}x{lado}" == icono["sizes"], icono["src"]
    sw = leer("sw.js")
    basico = json.loads(re.search(r"const BASICO = (\[.*?\]);", sw).group(1).replace("'", '"'))
    for ruta in basico:
        assert (PUBLIC / (ruta.lstrip("/") or "index.html")).is_file(), f"sw.js guarda {ruta}, que no existe"
    assert "__" not in sw, "Queda una marca sin sustituir en sw.js"
    # Primero la red: nunca se enseña una página vieja con conexión.
    assert sw.index("fetch(e.request).then") < sw.index("caches.match(clave)")
    assert "u.origin !== self.location.origin" in sw, "sw.js no debe tocar otros dominios"


def comprobar_paginas() -> None:
    for nombre in ("index.html", "carga-vehiculo-electrico.html", "guias/index.html", "guias/caballos-fiscales.html", *LEGALES):
        html = leer(nombre)
        for marca in ('rel="manifest"', 'property="og:image" content="https://', 'id="btn-compartir"', 'class="ac-tira no-print"'):
            assert marca in html, f"{nombre}: falta {marca}"
        sin_foco = re.findall(r'<div class="[^"]*(?:overflow-x-auto|table-wrap)[^"]*"(?![^>]*tabindex)[^>]*>', html)
        assert not sin_foco, f"{nombre}: tabla sin acceso por teclado {sin_foco[:1]}"
    portada = leer("index.html")
    assert 'id="ac-anuncio"' in portada and "anunciarResultados();" in portada, "Los resultados no se anuncian"
    assert not re.search(r"text-\[(?:8|9|10)px\]", portada), "Hay textos de menos de 11 px"
    assert not re.search(r'<input type="number"(?![^>]*inputmode)', portada), "Hay campos numéricos sin inputmode"
    assert "function enlaceCalculo()" in portada, "Compartir no lleva los datos de la calculadora"


def comprobar_anuncios() -> None:
    """Apagados no dejan rastro; encendidos salen en calculadoras y guías, nunca en las páginas legales."""
    for ruta in PUBLIC.rglob("*.html"):
        assert "adsbygoogle.js" not in ruta.read_text(encoding="utf-8"), f"{ruta.name} carga AdSense sin estar activado"
    build.ADSENSE_ADS_ENABLED = build.GOOGLE_CERTIFIED_CMP_CONFIGURED = True
    hueco = build.render_ad_slot("guia", adsense_slots={"guia": "1234567890"})
    assert 'data-ad-slot="1234567890"' in hueco and "min-height:280px" in hueco and "Publicidad" in hueco
    for guia in guias.GUIAS:
        html = guias._articulo(guia, "https://autocalc.es", hueco)
        assert html.count(hueco) == (2 if guia.cuerpo.count("<h2>") > 2 else 1), guia.slug
        assert guias._articulo(guia, "https://autocalc.es").count("autocalc-ad") == 0, guia.slug


def main() -> int:
    comprobar_instalable()
    comprobar_paginas()
    comprobar_anuncios()
    print("[OK] Instalable, compartible, accesible con teclado y anuncios listos para activar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
