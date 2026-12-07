#!/usr/bin/env python3
"""Copia public/legacy-redirects.json a vercel.json como redirecciones 301.

Ejecutar tras `python src/build.py` cuando cambie el catálogo de medidas, modelos, rutas o zonas.
scripts/test_legacy_redirects.py falla si vercel.json queda desincronizado.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    redirects = json.loads((ROOT / "public" / "legacy-redirects.json").read_text(encoding="utf-8"))
    vercel_path = ROOT / "vercel.json"
    vercel = json.loads(vercel_path.read_text(encoding="utf-8"))
    vercel["redirects"] = [
        {"source": r["source"], "destination": r["destination"], "permanent": True}
        for r in sorted(redirects, key=lambda r: r["source"])
    ]
    vercel_path.write_text(json.dumps(vercel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] {len(redirects)} redirecciones 301 copiadas a vercel.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
