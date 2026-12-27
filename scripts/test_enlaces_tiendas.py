"""Los enlaces de tiendas llevan a páginas que existen y ninguna página carga nada de terceros por su cuenta.

Entre el 7 y el 23 de diciembre de 2026 los enlaces de Norauto por medida iban a una dirección
que daba error 404: contaban como clic, pero no podían acabar en venta.
"""
import html as html_lib
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
import build  # noqa: E402

PUBLIC = BASE / "public"
# Direcciones comprobadas a mano en cada tienda. Si se añade otra, ábrela antes.
DESTINOS = {
    "www.norauto.es": r"/t/neumatico/w-\d{3}-h-\d{2}-r-\d{2}\.html|/e/neumaticos\.html|/e/cita-taller\.html",
    "www.neumaticos.es": r"/neumaticos/\d{3}-\d{2}-\d{2}/200\+201\+202|/neumaticos"
                         r"|/neumaticos/coche(?:/neumaticos-(?:invierno|verano|4-estaciones))?|/llantas"
                         r"|/neumaticos/(?:todoterrenos-suv-4x4|furgoneta|motocicleta)"
                         r"|/aceites/aceites-y-lubricantes/aceite-motor",
    "www.motoblouz.es": r"/|/neumaticos-46658-pz\.html",
    "www.autodoc.es": r"/|/search\?keyword=[^&]+",
}


def destino_real(url):
    """La página de la tienda a la que lleva un enlace de Awin o Effinity."""
    datos = parse_qs(urlsplit(url).query)
    return (datos.get("ued") or datos.get("url") or [url])[0]


def main():
    portada = (PUBLIC / "index.html").read_text(encoding="utf-8")
    vistos = {}
    for pagina in PUBLIC.rglob("*.html"):
        texto = pagina.read_text(encoding="utf-8")
        assert "47595-neumaticos" not in texto, f"{pagina.name}: enlace de Norauto que da error 404"
        for href in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', texto):
            if "${" in href:
                continue
            u = urlsplit(destino_real(html_lib.unescape(href)))
            if u.hostname in DESTINOS:
                ruta = u.path + (f"?{u.query}" if u.query else "")
                assert re.fullmatch(DESTINOS[u.hostname], ruta), f"{pagina.name}: destino sin comprobar {u.hostname}{ruta}"
                vistos[u.hostname] = vistos.get(u.hostname, 0) + 1

        # Nada de terceros antes de que el visitante elija: ni scripts, ni estilos, ni conexiones previas.
        for etiqueta in re.findall(r"<(?:script|link|img|iframe)\b[^>]*>", texto):
            m = re.search(r'\b(?:src|href)="(https?://[^"]+)"', etiqueta)
            if not m or re.search(r'rel="(?:canonical|alternate|author)"', etiqueta):
                continue
            assert urlsplit(m.group(1)).hostname in ("autocalc.es", "josejmartinez.github.io"), f"{pagina.name}: carga {m.group(1)}"
    assert set(vistos) == set(DESTINOS), f"Falta alguna tienda en la web: {sorted(set(DESTINOS) - set(vistos))}"

    # La calculadora construye las mismas direcciones que el generador.
    for trozo in ("https://www.norauto.es/t/neumatico/w-${a}-h-${p}-r-${l}.html",
                  "https://www.neumaticos.es/neumaticos/${a}-${p}-${l}/200+201+202"):
        assert trozo in portada, trozo

    # Norauto solo vende pieza nueva: nunca en «Desguace o nuevo».
    tarjetas = re.findall(r'<(?:a|aside)\b[^>]*data-solo="([^"]+)"[^>]*>(?:\s*<p[^>]*>[^<]*</p>\s*<a[^>]*href="([^"]+)")?', portada)
    assert len(tarjetas) >= 8
    for etiqueta in re.findall(r'<(?:a|aside)\b[^>]*data-solo="[^"]*desguace[^"]*"[^>]*>', portada):
        assert "norauto" not in etiqueta.lower(), etiqueta[:160]
    for ident in ("cta-norauto", "cta-norauto-taller"):
        assert re.search(rf'id="{ident}" data-solo="[^"]+"', portada), ident

    # Tabla de candidatas: con catálogo, solo medidas que se venden hoy y dentro del ±3 %.
    en_venta = build.medidas_en_venta()
    assert en_venta, "No hay catálogo de neumáticos en data/feeds"
    candidatas = build.candidatas_equivalentes(205, 55, 16, en_venta)
    assert 5 <= len(candidatas) <= 12
    for _, a, p, l, dif, precio, _ in candidatas:
        assert (a, p, l) in en_venta and abs(dif) <= 3 and precio > 0
        assert f"cargarMedidaCandidata({a},{p},{l})" in portada
    assert build.candidatas_equivalentes(205, 55, 16, {}), "Sin catálogo debe quedar el cálculo puro"
    indice = json.loads((PUBLIC / "datos" / "medidas.json").read_text(encoding="utf-8"))
    assert len(indice) == len(en_venta) and indice["205-55-16"][0] == en_venta[(205, 55, 16)][0]

    # Ley de Consumidores, art. 20: criterio de orden junto a los precios y explicado en el aviso legal.
    assert "Cómo ordenamos:" in portada and "aviso-legal.html#como-ordenamos" in portada
    assert 'id="como-ordenamos"' in (PUBLIC / "aviso-legal.html").read_text(encoding="utf-8")

    # Las preguntas del esquema FAQPage tienen que verse en la página.
    esquema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', portada, re.S).group(1))
    faq = next(x for x in esquema["@graph"] if x["@type"] == "FAQPage")
    for pregunta in faq["mainEntity"]:
        assert html_lib.escape(pregunta["name"]) in portada.split("<body", 1)[1], pregunta["name"]
    print(f"[OK] {sum(vistos.values())} enlaces a tiendas con destino comprobado; sin cargas de terceros.")


if __name__ == "__main__":
    main()
