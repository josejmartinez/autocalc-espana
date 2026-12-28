"""Ofertas vigentes de las tiendas afiliadas, con fecha de caducidad.

Salen de «Mis ofertas» de Awin y se copian a mano: cada una lleva el texto del anunciante
(«hasta un X %»), su página de destino comprobada y su fecha de fin. Una oferta caducada
desaparece al regenerar la web y, por si ese día no se regenera, también en el navegador.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from html import escape
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre")


TITULOS = {"itv": "Neumáticos y llantas en oferta", "preitv": "Aceite en oferta"}


@dataclass(frozen=True)
class Oferta:
    clave: str
    seccion: str
    producto: str
    descuento: int  # «hasta un X %»
    destino: str


@dataclass(frozen=True)
class Campana:
    tienda: str
    awinmid: int
    campana: str
    desde: date
    hasta: date
    ofertas: tuple[Oferta, ...]


_N = "https://www.neumaticos.es"
CAMPANAS: tuple[Campana, ...] = (
    # Awin, «winter sale 2027», leídas el 27/12/2026. Única condición: comprar directamente en Neumaticos.es.
    Campana("Neumaticos.es", 11552, "winter sale 2027", date(2026, 9, 10), date(2027, 2, 28), (
        Oferta("coche", "itv", "Coche", 40, f"{_N}/neumaticos/coche"),
        Oferta("invierno", "itv", "Invierno", 40, f"{_N}/neumaticos/coche/neumaticos-invierno"),
        Oferta("4-estaciones", "itv", "4 estaciones", 30, f"{_N}/neumaticos/coche/neumaticos-4-estaciones"),
        Oferta("verano", "itv", "Verano", 30, f"{_N}/neumaticos/coche/neumaticos-verano"),
        Oferta("suv", "itv", "Todoterreno y SUV", 30, f"{_N}/neumaticos/todoterrenos-suv-4x4"),
        Oferta("furgoneta", "itv", "Furgoneta", 20, f"{_N}/neumaticos/furgoneta"),
        Oferta("moto", "itv", "Moto", 40, f"{_N}/neumaticos/motocicleta"),
        Oferta("llantas", "itv", "Llantas", 20, f"{_N}/llantas"),
        Oferta("aceite", "preitv", "Aceite de motor", 35, f"{_N}/aceites/aceites-y-lubricantes/aceite-motor"),
    )),
)


def hoy_en_espana() -> date:
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


def _enlace(c: Campana, o: Oferta, publisher_id: str) -> str:
    return (f"https://www.awin1.com/cread.php?awinmid={c.awinmid}&awinaffid={publisher_id}"
            f"&campaign={quote_plus(c.campana)}&ued={quote_plus(o.destino)}")


def bloque_ofertas(seccion: str, publisher_id: str, hoy: date | None = None) -> str:
    """Ofertas vigentes de una sección; vacío si no hay ninguna."""
    hoy = hoy or hoy_en_espana()
    if not publisher_id:
        return ""
    bloques = []
    for c in CAMPANAS:
        ofertas = [o for o in c.ofertas if o.seccion == seccion]
        if not ofertas or not c.desde <= hoy <= c.hasta:
            continue
        enlaces = "".join(
            f'<a id="oferta-{o.clave}" href="{escape(_enlace(c, o, publisher_id), quote=True)}" target="_blank" '
            f'rel="nofollow sponsored noopener"><strong>Hasta −{o.descuento} %</strong> <span>{escape(o.producto)}</span></a>'
            for o in ofertas
        )
        fin = f"{c.hasta.day} de {MESES[c.hasta.month - 1]}"
        bloques.append(
            f'<aside class="ac-tiendas ac-ofertas no-print" data-hasta="{c.hasta.isoformat()}" '
            f'aria-label="Ofertas de {escape(c.tienda)}"><h3>{TITULOS[seccion]} · {escape(c.tienda)}, hasta el {fin}</h3>'
            f'<div class="ac-ofertas-lista">{enlaces}</div>'
            f'<p>Descuento máximo que anuncia la tienda en productos seleccionados. '
            f'Enlaces de afiliado · pueden generar comisión.</p></aside>'
        )
    return "".join(bloques)


# Oculta lo caducado si la web no se ha regenerado ese día.
SCRIPT_OFERTAS = """<script>
(function(){
  var h=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  document.querySelectorAll('.ac-ofertas[data-hasta]').forEach(function(b){if(h>b.dataset.hasta)b.remove();});
})();
</script>"""

ESTILO_OFERTAS = """
.ac-ofertas-lista{display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(136px,1fr))}
.ac-ofertas-lista a{display:flex;flex-direction:column;justify-content:center;min-height:52px;padding:7px 12px;line-height:1.35;border:1px solid #d5d2c7;background:#efede5;color:#202a31;font-size:14px;text-decoration:none}
.ac-ofertas-lista a:hover{border-color:#202a31;background:#fff}
.ac-ofertas-lista strong{font-weight:900;color:#9a3412;white-space:nowrap}
.ac-ofertas p{margin:10px 0 0;font-size:12px;color:#565d64}
"""
