#!/usr/bin/env python3
"""Las páginas antiguas casi duplicadas deben redirigir y no indexarse.

- Cada variante antigua existe como stub con noindex y canonical a la página de su calculadora.
- Ninguna aparece en el sitemap.
- vercel.json tiene la misma lista como 301 (scripts/sync_vercel_redirects.py).
- Cada destino es la página de una calculadora, con parámetros que la calculadora entiende.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import calculadoras  # noqa: E402

RUTAS = {p.ruta for p in calculadoras.PAGINAS}
PUBLIC = ROOT / "public"
ALLOWED_PARAMS = {"a1", "p1", "l1", "a2", "p2", "l2", "km", "l100", "tab"}
TABS = {"itv", "consumo", "amortizacion", "dgt", "preitv", "desguace"}

redirects = json.loads((PUBLIC / "legacy-redirects.json").read_text(encoding="utf-8"))
assert len(redirects) >= 100, f"Se esperaban las variantes antiguas como redirecciones, hay {len(redirects)}"
sources = [r["source"] for r in redirects]
assert len(sources) == len(set(sources)), "Redirecciones duplicadas"

sitemap = (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
locs = [e.text for e in ET.fromstring(sitemap).findall("sm:url/sm:loc", ns)]
# Las guías son contenido propio redactado (test_guias.py las valida); el límite evita que
# vuelvan las páginas generadas en serie, que son las que no deben crecer.
sin_guias = [loc for loc in locs if "/guias/" not in loc]
propias = [loc for loc in sin_guias if urlsplit(loc).path not in RUTAS and "/gasolineras/" not in loc]
assert len(propias) <= 12, f"El sitemap debe quedarse en las páginas con contenido propio; tiene {len(propias)} sin contar guías ni calculadoras"

for r in redirects:
    src, dest = r["source"], r["destination"]
    stub = (PUBLIC / src.lstrip("/")).read_text(encoding="utf-8")
    assert 'content="noindex, follow"' in stub, f"{src} sin noindex"
    assert f'<link rel="canonical" href="https://autocalc.es{urlsplit(dest).path}">' in stub, f"{src} sin canonical a su calculadora"
    assert len(stub) < 1500, f"{src} no es un stub ligero"
    assert not any(l.endswith(src) for l in locs), f"{src} sigue en el sitemap"
    parts = urlsplit(dest)
    assert (parts.path in RUTAS or src == "/mapa-web.html") and not parts.fragment, f"Destino inesperado: {dest}"
    params = parse_qs(parts.query)
    assert set(params) <= ALLOWED_PARAMS, f"Parámetros no soportados en {dest}"
    if "tab" in params:
        assert params["tab"][0] in TABS, f"Pestaña desconocida en {dest}"

vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
in_vercel = {(r["source"], r["destination"]) for r in vercel.get("redirects", []) if r.get("permanent")}
expected = {(r["source"], r["destination"]) for r in redirects}
missing = expected - in_vercel
assert not missing, f"vercel.json desincronizado ({len(missing)} sin 301). Ejecuta scripts/sync_vercel_redirects.py"

html = (PUBLIC / "index.html").read_text(encoding="utf-8")
for needle in ("TABS_VALIDAS", "camposNumericos"):
    assert needle in html, f"La portada no incluye {needle}"
assert 'id="zonas-desguaces"' in (PUBLIC / "pieza-desguace-o-nueva.html").read_text(encoding="utf-8"), "Falta el listado de desguaces por zona"

legacy_names = {r["source"].lstrip("/") for r in redirects}
for page in PUBLIC.rglob("*.html"):
    rel = page.relative_to(PUBLIC).as_posix()
    if rel in legacy_names:
        continue
    hrefs = set(re.findall(r'href="([^"#?]+)', page.read_text(encoding="utf-8")))
    stale = {h for h in hrefs if h.lstrip("/").split("/")[-1] in legacy_names}
    assert not stale, f"{rel} enlaza a páginas antiguas que ya redirigen: {sorted(stale)[:3]}"
assert 'id="tabla-equivalencias-precalculada"' in html and "pintarCandidatas(a1, p1, l1)" in html, "La tabla de candidatas no se recalcula con otra medida"

print(f"[OK] {len(redirects)} páginas antiguas redirigen a su calculadora; sitemap con {len(locs)} URL.")
