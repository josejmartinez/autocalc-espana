"""Las guías prácticas se publican, enlazan a su calculadora y están en el sitemap y el menú."""

import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from guias import GUIAS, ultimas  # noqa: E402
from marca import GUIAS_POR_TEMA, MAX_MENU  # noqa: E402
from recambios import familias_catalogo, precios_taller  # noqa: E402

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
    en_menu = set()
    for clave, _, guias in GUIAS_POR_TEMA:
        assert f'<h2 id="{clave}">' in indice, f"Falta el tema {clave} en el índice"
        en_menu.update(slug for slug, _, _ in guias[:MAX_MENU])
        assert (f'href="/guias/#{clave}"' in portada) == (len(guias) > MAX_MENU), f"{clave}: enlace al resto de sus guías"
    novedades = portada[portada.index('<section id="novedades"'):]
    novedades = novedades[:novedades.index("</section>")]
    assert re.findall(r'href="/guias/([\w-]+)\.html"', novedades) == [g.slug for g in ultimas()], "Novedades de la portada"
    for g in GUIAS:
        ruta = os.path.join(PUBLIC, "guias", f"{g.slug}.html")
        html = open(ruta, encoding="utf-8").read()
        assert f"/guias/{g.slug}.html</loc>" in sitemap, f"{g.slug} no está en el sitemap"
        menu = portada[portada.index('<aside id="ac-menu"'):]
        menu = menu[:menu.index("</aside>")]
        assert (f'href="/guias/{g.slug}.html"' in menu) == (g.slug in en_menu), f"{g.slug}: revisar el menú"
        assert f'"datePublished":"{g.publicada}"' in html and f'<time datetime="{g.publicada}">' in html, f"{g.slug}: falta la fecha"
        assert not g.revisada or g.revisada > g.publicada, f"{g.slug}: la revisión debe ser posterior"
        assert f'href="/guias/{g.slug}.html"' in indice, f"{g.slug} no está en el índice"
        assert html.count('name="ac-tema" open>') == 1, f"{g.slug}: su tema debe salir abierto en el menú"
        assert html.count("<h1") == 1, f"{g.slug}: debe tener un único h1"
        assert f'href="{g.calculadora[1]}"' in html, f"{g.slug}: no enlaza a su calculadora"
        assert 'rel="canonical"' in html and 'id="ac-menu"' in html, f"{g.slug}: falta canónica o menú"
        palabras = len(re.sub(r"<[^>]+>", " ", g.cuerpo).split())
        assert palabras >= 350, f"{g.slug}: contenido demasiado corto ({palabras} palabras)"
    if familias_catalogo():
        precios = open(os.path.join(PUBLIC, "guias", "cuanto-cuestan-recambios-coche.html"), encoding="utf-8").read()
        piezas = precios.count('aria-label="Ver ')
        assert piezas > 30, f"La guía promete precios de más de 30 piezas y solo salen {piezas}"
        # Contaller abre la guía en la fila de la pieza: #filtro_aceite.
        sin_fila = [c for c in precios_taller() if precios.count(f'<tr id="{c}">') != 1]
        assert not sin_fila, f"Piezas de Contaller sin su fila en la guía: {sin_fila}"
    print(f"OK guías: {len(GUIAS)} publicadas con menú, sitemap y enlace a su calculadora")


if __name__ == "__main__":
    main()
