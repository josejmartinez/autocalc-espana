#!/usr/bin/env python3
"""Cloudflare sirve las mismas direcciones y cabeceras que hasta ahora."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from preparar_cloudflare import CABECERAS, redirecciones  # noqa: E402

PUBLIC = ROOT / "public"


def main() -> int:
    subprocess.run(["bash", str(ROOT / "scripts" / "generar_web.sh")], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    # wrangler.jsonc: comentarios fuera de las cadenas.
    config = json.loads(re.sub(r"^\s*//.*$", "", (ROOT / "wrangler.jsonc").read_text(encoding="utf-8"), flags=re.M))
    assert config["name"] == "autocalc-espana", "El nombre debe ser el del proyecto en Cloudflare"
    assert config["assets"]["directory"] == "./public"
    assert config["assets"]["html_handling"] == "none", "Cloudflare quitaría el .html de todas las direcciones"
    assert config.get("previews") == {}, "Sin el bloque «previews» falla la vista previa de cada PR"
    assert "main" not in config, "La web es solo estática: sin código, las visitas no tienen tope"

    reglas = redirecciones()
    origenes = [o for o, _, _ in reglas]
    assert len(origenes) == len(set(origenes)), "Hay direcciones repetidas"
    assert len(reglas) <= 2000 and all(len(f"{o} {d} {c}") <= 1000 for o, d, c in reglas), "Fuera de los límites"
    assert (PUBLIC / "_redirects").read_text(encoding="utf-8").count("\n") == len(reglas)

    # Toda página del sitemap responde: es un fichero o una carpeta resuelta con su index.html.
    internas = {o: d for o, d, c in reglas if c == 200}
    movidas = {unquote(o) for o, _, c in reglas if c == 301}
    paginas = re.findall(r"<loc>https://[^/<]+([^<]*)</loc>", (PUBLIC / "sitemap.xml").read_text(encoding="utf-8"))
    assert len(paginas) >= 15
    for ruta in paginas:
        ruta = ruta or "/"
        assert (PUBLIC / internas.get(ruta, ruta).lstrip("/")).is_file(), f"{ruta} daría error 404"
        assert ruta not in movidas, f"{ruta} está en el sitemap y redirige"

    # Mientras exista vercel.json, las dos configuraciones dicen lo mismo.
    ruta_vercel = ROOT / "vercel.json"
    if ruta_vercel.is_file():
        vercel = json.loads(ruta_vercel.read_text(encoding="utf-8"))
        en_vercel = {(r["source"], r["destination"]) for r in vercel["redirects"]}
        antiguas = {r["source"] for r in json.loads((PUBLIC / "legacy-redirects.json").read_text(encoding="utf-8"))}
        en_cloudflare = {(unquote(o), d) for o, d, c in reglas if c == 301 and unquote(o) in antiguas}
        assert en_vercel == en_cloudflare, f"Redirecciones distintas: {sorted(en_vercel ^ en_cloudflare)[:3]}"
        propias = {ruta: {k: v for k, v in c.items() if k != "Strict-Transport-Security"} for ruta, c in CABECERAS}
        assert "Strict-Transport-Security" in dict(CABECERAS)["/*"], "Vercel fuerza https; Cloudflare debe pedirlo"
        for origen, destino in (("/(.*)", "/*"), ("/datos/(.*)", "/datos/*"), ("/datos/taller.json", "/datos/taller.json"), ("/estilos/(.*)", "/estilos/*"), ("/app/(.*)", "/app/*")):
            esperadas = next({h["key"]: h["value"] for h in c["headers"]} for c in vercel["headers"] if c["source"] == origen)
            assert propias[destino] == esperadas, f"Cabeceras distintas en {destino}"
    assert "noindex" in (PUBLIC / "404.html").read_text(encoding="utf-8")
    print(f"[OK] Cloudflare: {len(reglas)} reglas, {len(paginas)} páginas del sitemap y cabeceras iguales a las de Vercel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
