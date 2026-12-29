#!/usr/bin/env python3
"""La página de precios por medida dice lo mismo que los catálogos y no compara lo que no toca."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import precio_neumaticos as pn  # noqa: E402


def main() -> int:
    html = (ROOT / "public" / pn.ARCHIVO).read_text(encoding="utf-8")
    fecha, medidas = pn.cargar()
    assert len(medidas) >= 10 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha)
    for m in medidas:
        a, p, l = m["medida"]
        d = json.loads((ROOT / "data" / "feeds" / "neumaticos" / f"{a}-{p}-{l}.json").read_text(encoding="utf-8"))["data"]
        assert m["minimo"] == d["min_price_eur"], f"{m['medida']}: el mínimo no es el del catálogo"
        fila = re.search(rf"<tr><th scope=\"row\"><a href=\"[^\"]*\">{a}/{p} R{l}</a>.*?</tr>", html)
        assert fila and f"{pn._e(m['minimo'])} €" in fila[0] and f"{pn._e(m['minimo'] * 4, 0)} €" in fila[0], m["medida"]
    llantas = [m["medida"][2] for m in medidas]
    assert llantas == sorted(llantas)
    assert "No son el mismo neumático" in html and "acuerdo de afiliación" in html
    assert f"<loc>https://autocalc.es/{pn.ARCHIVO}</loc>" in (ROOT / "public" / "sitemap.xml").read_text(encoding="utf-8")
    assert f'href="/{pn.ARCHIVO}"' in (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    print(f"[OK] Precio por medida: {len(medidas)} medidas del {fecha}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
