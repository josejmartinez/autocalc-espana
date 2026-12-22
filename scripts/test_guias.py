"""Las guías prácticas se publican, enlazan a su calculadora y están en el sitemap y el menú."""

import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from guias import GUIAS  # noqa: E402
from marca import GUIAS_POR_TEMA  # noqa: E402

PUBLIC = os.path.join(BASE, "public")


def main() -> None:
    sitemap = open(os.path.join(PUBLIC, "sitemap.xml"), encoding="utf-8").read()
    portada = open(os.path.join(PUBLIC, "index.html"), encoding="utf-8").read()
    assert "/guias/</loc>" in sitemap, "Falta el índice de guías en el sitemap"
    assert os.path.exists(os.path.join(PUBLIC, "guias", "index.html")), "Falta el índice de guías"
    indice = open(os.path.join(PUBLIC, "guias", "index.html"), encoding="utf-8").read()
    en_temas = [slug for _, _, guias in GUIAS_POR_TEMA for slug, _, _ in guias]
    assert sorted(en_temas) == sorted(g.slug for g in GUIAS), "Cada guía debe estar en un tema, y solo en uno"
    assert '<details class="ac-tema" name="ac-tema" open>' not in portada, "En la portada los temas van plegados"
    for clave, _, _ in GUIAS_POR_TEMA:
        assert f'<h2 id="{clave}">' in indice, f"Falta el tema {clave} en el índice"
    for g in GUIAS:
        ruta = os.path.join(PUBLIC, "guias", f"{g.slug}.html")
        html = open(ruta, encoding="utf-8").read()
        assert f"/guias/{g.slug}.html</loc>" in sitemap, f"{g.slug} no está en el sitemap"
        assert f'href="/guias/{g.slug}.html"' in portada, f"{g.slug} no está en el menú"
        assert f'href="/guias/{g.slug}.html"' in indice, f"{g.slug} no está en el índice"
        assert html.count('name="ac-tema" open>') == 1, f"{g.slug}: su tema debe salir abierto en el menú"
        assert html.count("<h1") == 1, f"{g.slug}: debe tener un único h1"
        assert f'href="{g.calculadora[1]}"' in html, f"{g.slug}: no enlaza a su calculadora"
        assert 'rel="canonical"' in html and 'id="ac-menu"' in html, f"{g.slug}: falta canónica o menú"
        palabras = len(re.sub(r"<[^>]+>", " ", g.cuerpo).split())
        assert palabras >= 350, f"{g.slug}: contenido demasiado corto ({palabras} palabras)"
    print(f"OK guías: {len(GUIAS)} publicadas con menú, sitemap y enlace a su calculadora")


if __name__ == "__main__":
    main()
