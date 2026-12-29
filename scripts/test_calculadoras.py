#!/usr/bin/env python3
"""Cada calculadora tiene su página: una sola herramienta, texto propio y enlaces que funcionan."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "src"))
import calculadoras  # noqa: E402

DOMINIO = "https://autocalc.es"


def visible(html: str) -> str:
    html = re.sub(r"<(script|style|nav|footer|header)\b.*?</\1>", " ", html, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def main() -> int:
    sitemap = (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
    portada = (PUBLIC / "index.html").read_text(encoding="utf-8")
    paginas = {p: (PUBLIC / p.archivo).read_text(encoding="utf-8") for p in calculadoras.PAGINAS}

    for campo in ("titulo", "descripcion", "h1", "ruta"):
        assert len({getattr(p, campo) for p in paginas}) == len(paginas), f"{campo} repetido entre calculadoras"

    comunes = set()
    for p, html in paginas.items():
        assert not re.findall(r"__[A-ZÁÉÍÓÚÑ_]{4,}__|<!--/?calc:", html), f"{p.archivo}: marca sin sustituir"
        assert html.count("<h1") == 1 and p.h1 in html, f"{p.archivo}: h1"
        assert f'<link rel="canonical" href="{DOMINIO}{p.ruta}">' in html, f"{p.archivo}: canonical"
        assert 'content="index, follow"' in html and f"<loc>{DOMINIO}{p.ruta}</loc>" in sitemap, f"{p.archivo} no se indexa"
        titulo = re.search(r"<title>(.*?)</title>", html)[1]
        assert len(titulo) <= 85 and 70 <= len(p.descripcion) <= 170, f"{p.archivo}: título o descripción ({len(titulo)}, {len(p.descripcion)})"
        # Una sola calculadora por página: es lo que la distingue de la portada y de las demás.
        assert len(re.findall(r'<section[^>]*id="sec-', html)) == 1, f"{p.archivo}: más de una sección"
        articulo = re.search(r'<article class="mt-8.*?</article>', html, re.S)[0]
        assert len(visible(articulo).split()) >= 150, f"{p.archivo}: texto propio corto"
        ids = re.findall(r'\sid="([^"]+)"', html)
        assert len(ids) == len(set(ids)), f"{p.archivo}: id repetidos {[i for i in set(ids) if ids.count(i) > 1][:3]}"
        esquema = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
        assert "BreadcrumbList" in json.dumps(esquema), f"{p.archivo}: sin migas"
        comunes.add(re.search(r'src="/(app/calculadoras\.[0-9a-f]{10}\.js)" defer', html)[1])
        assert "const AMAZON_TAG" not in html, f"{p.archivo}: repite el JavaScript"
        assert f'href="{p.ruta}"' in portada, f"La portada no enlaza {p.ruta}"
        for href in re.findall(r'href="(/[^"#?]*)', html):
            destino = PUBLIC / href.lstrip("/")
            assert destino.is_file() or (destino / "index.html").is_file(), f"{p.archivo}: enlace roto {href}"
        assert "?tab=" not in html, f"{p.archivo}: enlaza a una pestaña y no a la página"

    assert len(comunes) == 1 and (PUBLIC / comunes.pop()).is_file(), "El JavaScript común no es único"
    textos = [re.search(r'<article class="mt-8.*?</article>', h, re.S)[0] for h in paginas.values()]
    parrafos = [x for t in textos for x in re.findall(r"<p[^>]*>(.{80,}?)</p>", t)]
    assert len(parrafos) == len(set(parrafos)), "Hay párrafos repetidos entre calculadoras"
    print(f"[OK] {len(paginas)} páginas de calculadora con herramienta, texto y enlaces propios.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
