"""La hoja de estilos compilada incluye todas las clases que usan las calculadoras."""
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "src"))
from marca import enlace_estilos, hoja_estilos  # noqa: E402

PUBLIC = BASE / "public"
# Una clase de Tailwind: variante opcional (hover:, sm:…) y una utilidad conocida.
UTILIDAD = re.compile(
    r"(?:(?:sm|md|lg|xl|hover|focus|first|last)(?::|-)[a-z:-]*)?"
    r"(?:bg|text|border|rounded|shadow|font|tracking|leading|grid|flex|items|justify|gap|space|p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|"
    r"w|h|min|max|overflow|whitespace|col|order|ring|from|to|opacity|z|inset|top|bottom|left|right|shrink|fill)-[\w./\[\]%#-]+"
)


def clases(texto):
    """Clases de los atributos class y de las cadenas de JavaScript que las cambian."""
    texto = re.sub(r"<style\b.*?</style>", "", texto, flags=re.S)
    trozos = re.findall(r'class="([^"]*)"', texto) + re.findall(r"className = '([^']*)'", texto) + re.findall(r"\? '([^']*)' : '", texto)
    encontradas = set()
    for trozo in trozos:
        for token in re.sub(r"\$\{|\}|\?|'|:\s", " ", trozo).split():
            if UTILIDAD.fullmatch(token):
                encontradas.add(token)
    return encontradas


def main():
    nombre, css = hoja_estilos()
    assert (PUBLIC / "estilos" / nombre).read_text(encoding="utf-8") == css
    definidas = re.sub(r"\\", "", css)
    faltan = set()
    for pagina in ("index.html", "carga-vehiculo-electrico.html"):
        texto = (PUBLIC / pagina).read_text(encoding="utf-8")
        assert enlace_estilos() in texto, f"{pagina} no usa la hoja de estilos"
        assert "cdn.tailwindcss.com" not in texto
        usadas = clases(texto)
        assert len(usadas) > 80, f"{pagina}: solo {len(usadas)} clases detectadas"
        faltan |= {c for c in usadas if f".{c}" not in definidas}
    assert not faltan, f"Ejecuta scripts/compilar_estilos.sh: faltan {sorted(faltan)}"
    print(f"[OK] Hoja de estilos al día ({len(css) // 1024} KB).")


if __name__ == "__main__":
    main()
