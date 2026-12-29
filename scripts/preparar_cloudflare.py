#!/usr/bin/env python3
"""Escribe public/_redirects y public/_headers para Cloudflare.

Se ejecuta el último, con la web ya generada: mira qué carpetas tienen index.html y convierte
en 301 las direcciones antiguas de public/legacy-redirects.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"

CABECERAS = (
    ("/*", {
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), payment=(), usb=()",
        # Vercel la añade solo; aquí hay que pedirla.
        "Strict-Transport-Security": "max-age=63072000",
    }),
    ("/datos/*", {
        "X-Robots-Tag": "noindex",
        "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
    }),
    # Los precios que Contaller lee desde el navegador del taller: son públicos y no llevan nada personal.
    ("/datos/taller.json", {"Access-Control-Allow-Origin": "*"}),
    # Llevan la huella en el nombre: si cambian, cambia la dirección.
    ("/app/*", {"Cache-Control": "public, max-age=31536000, immutable"}),
    ("/estilos/*", {"Cache-Control": "public, max-age=31536000, immutable"}),
    # La copia de pruebas no debe competir con autocalc.es en los buscadores.
    ("https://:proyecto.:cuenta.workers.dev/*", {"X-Robots-Tag": "noindex"}),
)


def redirecciones(publico: Path = PUBLIC) -> list[tuple[str, str, int]]:
    """(origen, destino, código): carpetas servidas con su index.html y direcciones antiguas."""
    carpetas = sorted(
        "/" + p.parent.relative_to(publico).as_posix() for p in publico.glob("**/index.html") if p.parent != publico
    )
    reglas = [("/", "/index.html", 200)]
    for carpeta in carpetas:
        reglas.append((f"{carpeta}/", f"{carpeta}/index.html", 200))
        reglas.append((carpeta, f"{carpeta}/", 301))
    antiguas = json.loads((publico / "legacy-redirects.json").read_text(encoding="utf-8"))
    reglas.extend((quote(r["source"]), r["destination"], 301) for r in sorted(antiguas, key=lambda r: r["source"]))
    return reglas


def main() -> int:
    reglas = redirecciones()
    (PUBLIC / "_redirects").write_text("".join(f"{o} {d} {c}\n" for o, d, c in reglas), encoding="utf-8")
    (PUBLIC / "_headers").write_text(
        "".join(f"{ruta}\n" + "".join(f"  {k}: {v}\n" for k, v in valores.items()) for ruta, valores in CABECERAS),
        encoding="utf-8",
    )
    print(f"[OK] Cloudflare: {len(reglas)} reglas de dirección y {len(CABECERAS)} de cabeceras.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
