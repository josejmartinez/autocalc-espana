"""Registro de patrocinadores por sección de la calculadora.

Cada tienda tiene su sitio según lo que el visitante está calculando: neumáticos en
la equivalencia de neumáticos, alquiler y aparcamiento en viajes, homologación,
seguro y venta en DGT, recambios en pre-ITV y en desguace o nuevo.

Una tienda solo se muestra cuando su programa está aprobado. Se considera aprobada
si su número de Awin aparece en:

- ``data/feeds/awin-programas.json``, que genera cada día el workflow de catálogos
  a partir de la API de Awin (si existe el secreto ``AWIN_API_TOKEN``), o
- ``awin_programas_aprobados`` de ``config.json``, para activarla a mano.

Mientras está pendiente no aparece ningún enlace: un enlace de Awin de un programa
no aprobado no genera comisión.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from html import escape

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO_AWIN = os.path.join(BASE_DIR, "data", "feeds", "awin-programas.json")

# Secciones de la calculadora (id de la pestaña) y título del bloque de tiendas.
SECCIONES = {
    "itv": "Dónde comprar los neumáticos",
    "consumo": "Para el viaje",
    "amortizacion": "Antes de cambiar de coche",
    "dgt": "Trámites, venta y seguro",
    "preitv": "Recambios para la reparación",
    "desguace": "Piezas nuevas, usadas y de desguace",
}


@dataclass(frozen=True)
class Patrocinador:
    clave: str
    nombre: str
    awinmid: int
    secciones: tuple[str, ...]
    titulo: str
    texto: str
    llamada: str = "Ver ofertas"


PATROCINADORES: tuple[Patrocinador, ...] = (
    # Neumáticos (además de Neumaticos.es, Norauto y Motoblouz, que ya tienen su sitio).
    Patrocinador("tirendo", "Tirendo", 10726, ("itv",),
                 "Tirendo · neumáticos con montaje",
                 "Compra la medida y elige un taller de montaje cercano."),
    Patrocinador("neumaticosonline", "neumaticos-online.es", 10499, ("itv",),
                 "neumaticos-online.es",
                 "Catálogo amplio de turismo, 4x4 y furgoneta con envío a taller."),
    Patrocinador("neumaticosdemoto", "neumaticosdemoto.es", 10722, ("itv",),
                 "Neumáticos de moto",
                 "Para moto y scooter: medidas, marcas y envío a domicilio."),
    # Viajes y conducción.
    Patrocinador("goldcar", "Goldcar", 21227, ("consumo",),
                 "Goldcar · alquiler de coches",
                 "Compara el coste del viaje con un coche de alquiler.", "Ver alquiler"),
    Patrocinador("europcar", "Europcar", 10624, ("consumo",),
                 "Europcar · alquiler de coches y furgonetas",
                 "Recogida en aeropuertos y ciudades de toda España.", "Ver alquiler"),
    Patrocinador("vipcars", "VIP Cars", 128821, ("consumo",),
                 "VIP Cars · comparador de alquiler",
                 "Compara precios de varias empresas de alquiler a la vez.", "Comparar"),
    Patrocinador("wiber", "Wiber", 124596, ("consumo",),
                 "Wiber · alquiler de coches",
                 "Oficinas en Alicante, Málaga, Mallorca, Ibiza, Valencia y Sevilla.", "Ver alquiler"),
    Patrocinador("camperdays", "CamperDays", 52113, ("consumo",),
                 "CamperDays · alquiler de autocaravanas",
                 "Compara y reserva autocaravanas y campers para la ruta.", "Ver autocaravanas"),
    Patrocinador("parkimeter", "Parkimeter", 25234, ("consumo",),
                 "Parkimeter · aparcamiento",
                 "Reserva parking en aeropuertos, estaciones y centros urbanos.", "Reservar"),
    Patrocinador("ottocast", "Ottocast", 96499, ("consumo",),
                 "Ottocast · CarPlay y Android Auto inalámbricos",
                 "Adaptadores para usar el móvil en la pantalla del coche."),
    Patrocinador("pajgps", "PAJ GPS", 109918, ("consumo",),
                 "PAJ GPS · localizador para el coche",
                 "Localizadores GPS para vehículos, motos y remolques."),
    # Cambio de coche, trámites y seguro.
    Patrocinador("compramostucoche", "compramostucoche", 10393, ("amortizacion", "dgt"),
                 "compramostucoche · vende tu coche",
                 "Tasación gratuita y venta rápida de tu coche actual.", "Tasar mi coche"),
    Patrocinador("lineadirecta", "Línea Directa", 11078, ("amortizacion", "dgt"),
                 "Línea Directa · seguro de coche",
                 "Calcula el precio del seguro antes de decidir.", "Calcular seguro"),
    Patrocinador("coconline", "COC Online", 127029, ("dgt",),
                 "COC Online · certificado de conformidad",
                 "El COC que piden para matricular un coche importado.", "Pedir COC"),
    # Recambios y desguaces.
    Patrocinador("avtopro", "Avtopro", 130195, ("preitv", "desguace"),
                 "Avtopro · recambios nuevos y usados",
                 "Busca la pieza por bastidor (VIN) entre muchos vendedores.", "Buscar pieza"),
    Patrocinador("repuestoscoches24", "Repuestoscoches24", 12635, ("preitv", "desguace"),
                 "Repuestoscoches24 · recambios",
                 "Filtros, frenos, suspensión y piezas de mantenimiento.", "Buscar pieza"),
    Patrocinador("recambioscoches", "recambioscoches", 10727, ("preitv", "desguace"),
                 "recambioscoches · recambios",
                 "Piezas para tu modelo con comprobación de compatibilidad.", "Buscar pieza"),
    Patrocinador("desguacesbecerril", "Desguaces Becerril", 128129, ("desguace",),
                 "Desguaces Becerril · piezas usadas",
                 "Piezas de desguace verificadas con envío.", "Ver piezas"),
    Patrocinador("maxiscoot", "Maxiscoot", 63574, ("desguace",),
                 "Maxiscoot · recambios de moto y scooter",
                 "Piezas y accesorios para scooters y motos."),
)


def _ids_desde_api(ruta: str = ARCHIVO_AWIN) -> set[int]:
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        return set()
    return {int(i) for i in datos.get("aprobados", []) if str(i).isdigit()}


def programas_aprobados(config: dict, ruta_api: str = ARCHIVO_AWIN) -> set[int]:
    manuales = config.get("awin_programas_aprobados", [])
    if not isinstance(manuales, list):
        raise TypeError("awin_programas_aprobados debe ser una lista de números de Awin.")
    return _ids_desde_api(ruta_api) | {int(i) for i in manuales if str(i).isdigit()}


def activos(config: dict, ruta_api: str = ARCHIVO_AWIN) -> list[Patrocinador]:
    aprobados = programas_aprobados(config, ruta_api)
    return [p for p in PATROCINADORES if p.awinmid in aprobados]


def enlace(p: Patrocinador, publisher_id: str) -> str:
    # Sin «ued»: Awin lleva a la página que el anunciante ha elegido para afiliados.
    return f"https://www.awin1.com/cread.php?awinmid={p.awinmid}&awinaffid={publisher_id}"


def bloque_seccion(seccion: str, lista: list[Patrocinador], publisher_id: str) -> str:
    """Tarjetas de tiendas aprobadas para una sección; vacío si no hay ninguna."""
    if not publisher_id:
        return ""
    elegidos = [p for p in lista if seccion in p.secciones]
    if not elegidos:
        return ""
    tarjetas = []
    for p in elegidos:
        tarjetas.append(
            f'<a class="ac-tienda" href="{escape(enlace(p, publisher_id), quote=True)}" target="_blank" '
            f'rel="nofollow sponsored noopener" data-patrocinador="{p.clave}">'
            f'<strong>{escape(p.titulo)}</strong><span>{escape(p.texto)}</span>'
            f'<em>{escape(p.llamada)} →</em><small>Enlace de afiliado · puede generar comisión</small></a>'
        )
    return (
        f'<aside class="ac-tiendas no-print" aria-label="{escape(SECCIONES[seccion])}">'
        f'<h3>{escape(SECCIONES[seccion])}</h3><div class="ac-tiendas-rejilla">{"".join(tarjetas)}</div></aside>'
    )


ESTILO_TIENDAS = """
.ac-tiendas{margin-top:18px;padding:16px;background:#fffef9;border:1px solid var(--ac-tinta,#202a31);box-shadow:4px 4px 0 var(--ac-tinta,#202a31)}
.ac-tiendas h3{margin:0 0 10px;font:800 11px/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.13em;text-transform:uppercase;color:#565d64}
.ac-tiendas-rejilla{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}
.ac-tienda{display:flex;flex-direction:column;gap:4px;padding:12px;border:1px solid #d5d2c7;background:#efede5;color:#202a31;text-decoration:none}
.ac-tienda:hover{border-color:#202a31;background:#fff}
.ac-tienda strong{font-size:14px;font-weight:900;letter-spacing:-.01em}
.ac-tienda span{font-size:13px;line-height:1.4;color:#4a5962}
.ac-tienda em{font-style:normal;font-weight:800;font-size:13px;color:#0369a1;margin-top:auto}
.ac-tienda small{font-size:12px;color:#565d64}
"""
