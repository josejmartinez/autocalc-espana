"""Las tiendas de cada sección solo aparecen cuando su programa está aprobado."""

import json
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from patrocinadores import PATROCINADORES, SECCIONES, activos, bloque_seccion  # noqa: E402


def main() -> None:
    claves = [p.clave for p in PATROCINADORES]
    assert len(claves) == len(set(claves)), "Claves de patrocinador repetidas"
    assert len({p.awinmid for p in PATROCINADORES}) == len(PATROCINADORES), "awinmid repetido"
    for p in PATROCINADORES:
        assert p.secciones and set(p.secciones) <= set(SECCIONES), f"{p.clave}: sección desconocida"

    with tempfile.TemporaryDirectory() as tmp:
        api = os.path.join(tmp, "awin-programas.json")
        # Sin datos de la API ni lista manual: no se muestra nada.
        assert activos({}, api) == []
        assert bloque_seccion("itv", activos({}, api), "3126791") == ""
        # Aprobado a mano.
        lista = activos({"awin_programas_aprobados": [96499]}, api)
        assert [p.clave for p in lista] == ["ottocast"]
        # Aprobado según la API.
        with open(api, "w", encoding="utf-8") as f:
            json.dump({"aprobados": [10726, 130195]}, f)
        lista = activos({}, api)
        assert {p.clave for p in lista} == {"tirendo", "avtopro"}
        itv = bloque_seccion("itv", lista, "3126791")
        assert "awinmid=10726&amp;awinaffid=3126791" in itv and 'rel="nofollow sponsored' in itv
        assert "Enlace de afiliado" in itv and "avtopro" not in itv
        assert "avtopro" in bloque_seccion("preitv", lista, "3126791")
        assert "avtopro" in bloque_seccion("desguace", lista, "3126791")
        assert bloque_seccion("consumo", lista, "3126791") == ""
        # Sin número de publisher no hay enlaces.
        assert bloque_seccion("itv", lista, "") == ""

    html = open(os.path.join(BASE, "public", "index.html"), encoding="utf-8").read()
    assert "__TIENDAS_" not in html, "Quedan marcadores de tiendas sin sustituir"
    with open(os.path.join(BASE, "config.json"), encoding="utf-8") as f:
        config = json.load(f)
    for p in activos(config):
        assert f'data-patrocinador="{p.clave}"' in html, f"Falta {p.nombre} en la web"
    for p in PATROCINADORES:
        if p not in activos(config):
            assert f'data-patrocinador="{p.clave}"' not in html, f"{p.nombre} sale sin estar aprobado"
    print(f"OK patrocinadores: {len(PATROCINADORES)} registrados, {len(activos(config))} activos en la web")


if __name__ == "__main__":
    main()
