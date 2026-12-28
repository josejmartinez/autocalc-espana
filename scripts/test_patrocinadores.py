"""Las tiendas de cada sección solo aparecen cuando su programa está aprobado."""

import json
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from datetime import date, timedelta  # noqa: E402

from ofertas import CAMPANAS, bloque_ofertas, hoy_en_espana  # noqa: E402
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
    # Ofertas: solo dentro de sus fechas, con enlace de afiliado, fecha de fin y aviso.
    secciones = {o.seccion for c in CAMPANAS for o in c.ofertas}
    assert secciones <= set(SECCIONES)
    ids = [o.clave for c in CAMPANAS for o in c.ofertas]
    assert len(ids) == len(set(ids)), "Claves de oferta repetidas"
    c = CAMPANAS[0]
    ultimo = bloque_ofertas("itv", "3126791", c.hasta)
    assert "hasta el 28 de febrero" in ultimo and 'data-hasta="2027-02-28"' in ultimo
    assert "awinmid=11552&amp;awinaffid=3126791" in ultimo and 'rel="nofollow sponsored noopener"' in ultimo
    assert "Enlaces de afiliado" in ultimo and "Hasta −" in ultimo
    assert bloque_ofertas("itv", "3126791", c.hasta + timedelta(days=1)) == "", "Sale una oferta caducada"
    assert bloque_ofertas("itv", "3126791", c.desde - timedelta(days=1)) == "", "Sale una oferta que no ha empezado"
    assert bloque_ofertas("itv", "", date(2027, 1, 1)) == ""
    for c in CAMPANAS:
        vigente = c.desde <= hoy_en_espana() <= c.hasta
        for o in c.ofertas:
            assert (f'id="oferta-{o.clave}"' in html) == vigente, f"Oferta {o.clave}: no coincide con su fecha"

    print(f"OK patrocinadores: {len(PATROCINADORES)} registrados, {len(activos(config))} activos en la web")


if __name__ == "__main__":
    main()
