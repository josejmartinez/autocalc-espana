#!/usr/bin/env python3
"""Regression tests for the canonical sitemap emitted by the static-site builder."""
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
import json

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
base = ("https://" + cfg["custom_domain"].strip().lower()) if cfg.get("use_custom_domain") else str(cfg.get("github_pages_url") or cfg.get("domain", "")).rstrip("/")
root = ET.parse(PUBLIC / "sitemap.xml").getroot()
assert root.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset", "Sitemap must use the standard urlset format"
entries = root.findall("sm:url", NS)
urls = [e.findtext("sm:loc", default="", namespaces=NS).strip() for e in entries]
assert urls and all(urls), "Sitemap must contain non-empty loc URLs"
assert len(urls) == len(set(urls)), "Sitemap must not contain duplicate URLs"
for url in urls:
    parsed = urlsplit(url)
    assert parsed.scheme == "https" and parsed.netloc == urlsplit(base).netloc, f"Non-canonical URL in sitemap: {url}"
    assert not parsed.query and not parsed.fragment, f"URL with query/fragment in sitemap: {url}"
    # Solo tienen fecha real las guías (publicada o revisada), las gasolineras (la de sus precios) y el mapa (la de sus puntos).
    lastmod = entries[urls.index(url)].findtext("sm:lastmod", namespaces=NS)
    if "/guias/" in url or "/gasolineras/" in url or url.endswith("/mapa-trafico.html"):
        assert date.fromisoformat(lastmod) <= date.today() + timedelta(days=1), f"Fecha futura en {url}: {lastmod}"
    else:
        assert lastmod is None, f"Unreliable lastmod emitted for {url}"

expected = [
    "index.html",
    "carga-vehiculo-electrico.html",
    "guia-cargadores-electricos.html",
    "aviso-legal.html",
    "privacidad-cookies.html",
]
for filename in expected:
    canonical = base + ("/" if filename == "index.html" else "/" + filename)
    assert canonical in urls, f"Priority URL missing from sitemap: {canonical}"
    assert (PUBLIC / filename).is_file(), f"Sitemap priority page not generated: {filename}"

print(f"[OK] Sitemap SEO: {len(urls)} URLs únicas en dominio canónico; lastmod solo en guías y gasolineras; páginas prioritarias presentes.")
