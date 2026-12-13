"""Comprueba el logo «A!» de AutoCalc: icono de pestaña, icono del móvil y cabecera."""

import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from marca import AZUL_CIELO, LOGO_PLANO_SVG, LOGO_SVG  # noqa: E402

PUBLIC = os.path.join(BASE, "public")


def main() -> None:
    for svg in (LOGO_SVG, LOGO_PLANO_SVG):
        assert svg.startswith("<svg") and svg.endswith("</svg>")
        assert AZUL_CIELO in svg, "el recuadro del logo debe ser azul cielo"
        assert svg.count("<path") == 2, "deben ir la «A» y la «!» como trazos"
        assert "<text" not in svg, "las letras no pueden depender de una tipografía instalada"

    with open(os.path.join(PUBLIC, "favicon.svg"), encoding="utf-8") as f:
        assert f.read() == LOGO_SVG
    with open(os.path.join(PUBLIC, "apple-touch-icon.png"), "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"

    paginas = [n for n in os.listdir(PUBLIC) if n.endswith(".html")]
    assert paginas, "falta generar public/"
    for nombre in paginas:
        with open(os.path.join(PUBLIC, nombre), encoding="utf-8") as f:
            html = f.read()
        assert "__ICONOS_MARCA__" not in html and "__LOGO_CABECERA__" not in html, nombre
        assert re.search(r'<link rel="icon"[^>]*href="/favicon\.svg"', html), f"{nombre}: falta el icono"
        if "<header" in html:
            assert 'src="/favicon.svg"' in html, f"{nombre}: falta el logo en la cabecera"
            assert 'rel="apple-touch-icon"' in html, f"{nombre}: falta el icono del móvil"
    print(f"OK marca: logo «A!» en {len(paginas)} páginas")


if __name__ == "__main__":
    main()
