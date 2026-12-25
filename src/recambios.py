"""«Desguace o nuevo»: qué piezas se comparan, con qué valores de partida y con qué criterio.

La comparación es siempre a igualdad de montaje: la usada y la nueva, las dos en taller o las
dos montadas por el dueño. Así lo que cambia es la pieza, y no quién la monta.

El precio de la nueva sale del catálogo diario de AUTODOC (data/feeds/recambios-precios.json,
que genera rust/autocalc-feeds) cuando la familia está; si no, es un ejemplo. El de la usada es
siempre un ejemplo: no hay ningún catálogo de desguaces con el que contrastarlo.
"""
from __future__ import annotations

import json
import os
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO_PRECIOS = os.path.join(BASE_DIR, "data", "feeds", "recambios-precios.json")

# Mano de obra media aplicada: estudio de GiPA para Ganvam, junio de 2026. No aclara si lleva IVA.
TARIFA_INDEPENDIENTE = 42
TARIFA_OFICIAL = 64

# Ahorro mínimo, sobre el coste total de la nueva, para recomendar la usada. Es un criterio
# propio: si la usada falla, el trabajo se paga dos veces, así que a más riesgo, más ahorro.
AHORRO_MINIMO = {"bajo": 15, "medio": 35, "alto": 50}

# Si el cuarto más caro de una familia vale más de 3,3 veces el más barato, la tienda mezcla ahí
# piezas distintas («Turbo» incluye juntas y sensores, y la mediana salía a 50 €): no sirve de precio.
MEZCLA_MAXIMA = 3.3


@dataclass(frozen=True)
class Pieza:
    clave: str
    nombre: str
    # «comparar»; «ley» (frenos, suspensión y dirección: un taller no puede montarla usada, art. 9 del
    # RD 1457/1986) o «desgaste» (se puede, pero no compensa).
    caso: str
    nueva: int
    horas: float
    consejo: str
    # Precio de la usada como parte del de la nueva, solo para el valor de partida.
    parte_usada: float = 0.4
    riesgo: str = "medio"
    # Gasto que solo tiene la nueva (pintarla) y gasto común a las dos (gas, aceite, alineado).
    pintura: int = 0
    comun: int = 0
    comun_texto: str = ""
    busqueda: str = ""
    familias: tuple[str, ...] = field(default=())


GRUPOS: tuple[tuple[str, tuple[Pieza, ...]], ...] = (
    ("Carrocería y luces", (
        Pieza("paragolpes", "Paragolpes", "comparar", 170, 1.5,
              "Búscalo del mismo color y con los mismos huecos para sensores y antinieblas: te ahorras pintarlo.",
              0.45, "bajo", pintura=180, busqueda="paragolpes", familias=("Parachoques", "Paragolpes")),
        Pieza("aleta", "Aleta delantera", "comparar", 75, 1.5,
              "Comprueba que no tenga masilla ni golpes en los anclajes. Del mismo color, no hay que pintarla.",
              0.6, "bajo", pintura=150, busqueda="aleta delantera", familias=("Aletas", "Aleta", "Guardabarros")),
        Pieza("capo", "Capó", "comparar", 190, 1.0,
              "Mira los bordes y las bisagras por si está doblado o picado. Del mismo color, no hay que pintarlo.",
              0.5, "bajo", pintura=220, busqueda="capó", familias=("Capó", "Capó del motor")),
        Pieza("puerta", "Puerta", "comparar", 420, 2.5,
              "Pídela del mismo color y completa, con cristal, elevalunas y cerradura: la nueva suele venir sin "
              "pintar y sin nada de eso.",
              0.35, "bajo", pintura=280),
        Pieza("faro", "Faro delantero", "comparar", 150, 0.8,
              "Revisa las patillas y que la óptica no esté amarilla. Si es de xenón o led, pregunta si incluye el "
              "módulo y si hay que codificarlo.",
              0.4, "bajo", busqueda="faro delantero", familias=("Faros delanteros", "Faro delantero", "Faro principal")),
        Pieza("piloto", "Piloto trasero", "comparar", 65, 0.3,
              "Comprueba que no entre agua y que traiga el portalámparas.",
              0.45, "bajo", busqueda="piloto trasero", familias=("Piloto trasero", "Pilotos traseros", "Luz trasera")),
        Pieza("retrovisor", "Retrovisor exterior", "comparar", 75, 0.5,
              "Cuenta los cables del conector: calefactado, plegado eléctrico y sensor de punto ciego cambian la pieza.",
              0.45, "bajo", pintura=40, busqueda="retrovisor exterior", familias=("Espejo retrovisor", "Retrovisor exterior")),
        Pieza("llanta", "Llanta de aleación", "comparar", 140, 0.3,
              "Que la giren en la equilibradora antes de pagar: doblada o soldada, no vale. Comprueba anchura, ET y tornillos.",
              0.45, "medio", comun=15, comun_texto="equilibrado", busqueda="llanta de aleación",
              familias=("Llantas de aleación", "Llanta de aleación", "Llantas")),
    )),
    ("Motor, eléctrica y clima", (
        Pieza("alternador", "Alternador", "comparar", 170, 1.3,
              "Pide que lo prueben cargando y pregunta los kilómetros del coche del que sale.",
              0.35, "medio", busqueda="alternador", familias=("Alternador",)),
        Pieza("arranque", "Motor de arranque", "comparar", 120, 1.2,
              "Que lo prueben con una batería delante de ti.",
              0.4, "medio", busqueda="motor de arranque", familias=("Motor de arranque", "Motores de arranque")),
        Pieza("elevalunas", "Elevalunas eléctrico", "comparar", 60, 1.2,
              "Comprueba que suba y baje sin tirones y que sea de la misma puerta y con el mismo conector.",
              0.5, "medio", busqueda="elevalunas eléctrico", familias=("Elevalunas", "Elevalunas eléctrico")),
        Pieza("radiador", "Radiador del motor", "comparar", 90, 1.5,
              "Mira que no tenga aletas comidas ni restos de cal o de tapafugas en las bocas.",
              0.4, "medio", comun=20, comun_texto="anticongelante", busqueda="radiador motor",
              familias=("Radiador", "Radiador de motor")),
        Pieza("caja", "Caja de cambios manual", "comparar", 900, 5.5,
              "El código grabado en la caja tiene que ser el mismo. Pregunta los kilómetros y exige la garantía por escrito.",
              0.35, "medio", comun=50, comun_texto="aceite y retenes", busqueda="caja de cambios",
              familias=("Caja de cambios", "Caja de cambios manual")),
        Pieza("compresor", "Compresor de aire acondicionado", "comparar", 260, 1.8,
              "Debe venir con las bocas tapadas: si ha cogido humedad o virutas, estropea el circuito.",
              0.35, "alto", comun=80, comun_texto="carga de gas y filtro", busqueda="compresor aire acondicionado",
              familias=("Compresor de aire acondicionado", "Compresor aire acondicionado")),
        Pieza("turbo", "Turbo", "comparar", 420, 3.5,
              "Comprueba la holgura del eje y que no haya aceite en la admisión. Averigua antes por qué se rompió el tuyo.",
              0.35, "alto", comun=60, comun_texto="aceite, filtro y juntas", busqueda="turbocompresor",
              familias=("Turbocompresor", "Turbo")),
        Pieza("egr", "Válvula EGR", "comparar", 130, 1.3,
              "La usada suele venir con la misma carbonilla que la tuya. Prueba antes a diagnosticarla y limpiarla.",
              0.35, "alto", busqueda="válvula egr", familias=("Válvula EGR",)),
    )),
    ("Siempre nuevas", (
        Pieza("frenos", "Discos y pastillas de freno (un eje)", "ley", 90, 1.2,
              "Cambia siempre los dos lados del eje.", busqueda="discos de freno"),
        Pieza("pinza", "Pinza de freno", "ley", 90, 1.0,
              "Pide que purguen el circuito al terminar.", comun=15, comun_texto="líquido de frenos",
              busqueda="pinza de freno", familias=("Pinza de freno", "Pinzas de freno")),
        Pieza("amortiguadores", "Amortiguadores (pareja)", "ley", 130, 2.0,
              "Se cambian por parejas. Después hay que alinear.", comun=45, comun_texto="alineado",
              busqueda="amortiguadores"),
        Pieza("brazo", "Brazo de suspensión", "ley", 45, 1.0,
              "Después hay que alinear la dirección.", comun=45, comun_texto="alineado",
              busqueda="brazo de suspensión", familias=("Brazo de suspensión", "Brazos de suspensión")),
        Pieza("cremallera", "Cremallera de dirección", "ley", 260, 3.0,
              "Existe reconstruida por especialistas autorizados, que sí se puede montar. Después hay que alinear.",
              comun=45, comun_texto="alineado", busqueda="cremallera de dirección",
              familias=("Cremallera de dirección",)),
        Pieza("distribucion", "Kit de distribución con bomba de agua", "desgaste", 120, 3.5,
              "Si una correa usada se rompe, se lleva por delante el motor.", comun=20, comun_texto="anticongelante",
              busqueda="kit de distribución con bomba de agua", familias=("Kit de distribución con bomba de agua",)),
        Pieza("embrague", "Kit de embrague", "desgaste", 220, 5.5,
              "Con la caja fuera, pide que miren el volante bimasa.", busqueda="kit de embrague",
              familias=("Kit de embrague",)),
    )),
)

PIEZAS: tuple[Pieza, ...] = tuple(p for _, piezas in GRUPOS for p in piezas)


def _normal(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.casefold())
    return " ".join("".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").split())


def familias_catalogo(ruta: str = ARCHIVO_PRECIOS) -> dict[str, dict]:
    """{familia normalizada: {n, p25, p50, p75}} del catálogo de hoy, sin las familias mezcladas; vacío si no hay."""
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f).get("data") or {}
    except (OSError, ValueError):
        return {}
    return {
        _normal(nombre): {"n": int(d["count"]), "p25": round(d["p25_eur"]), "p50": round(d["median_eur"]),
                          "p75": round(d["p75_eur"])}
        for nombre, d in datos.items()
        if 0 < d["p25_eur"] <= d["median_eur"] <= d["p75_eur"] <= MEZCLA_MAXIMA * d["p25_eur"]
    }


def datos_catalogo(ruta: str = ARCHIVO_PRECIOS) -> tuple[str, int]:
    """(día del catálogo en AAAA-MM-DD, referencias de AUTODOC); ("", 0) si no hay."""
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        dia = datetime.fromtimestamp(d["generated_at_unix"], timezone.utc).date().isoformat()
        return dia, int(d["sources"]["autodoc"])
    except (OSError, ValueError, KeyError):
        return "", 0


def precio_familia(familias: dict[str, dict], *nombres: str) -> dict | None:
    return next((familias[_normal(n)] for n in nombres if _normal(n) in familias), None)


def precios_catalogo(ruta: str = ARCHIVO_PRECIOS) -> dict[str, dict]:
    """{clave de pieza: {n, p25, p50, p75}} de las piezas del comparador que están en el catálogo."""
    familias = familias_catalogo(ruta)
    precios = {p.clave: precio_familia(familias, *p.familias) for p in PIEZAS}
    return {clave: precio for clave, precio in precios.items() if precio}


def datos_piezas(precios: dict[str, dict] | None = None) -> dict[str, dict]:
    """Lo que necesita la calculadora en el navegador, por clave de pieza."""
    precios = precios_catalogo() if precios is None else precios
    datos = {}
    for p in PIEZAS:
        catalogo = precios.get(p.clave)
        nueva = catalogo["p50"] if catalogo else p.nueva
        d = {
            "nombre": p.nombre, "caso": p.caso, "nueva": nueva, "horas": p.horas, "consejo": p.consejo,
            "pintura": p.pintura, "comun": p.comun, "comunTexto": p.comun_texto, "busqueda": p.busqueda,
        }
        if p.caso == "comparar":
            d["usada"] = max(5, 5 * round(nueva * p.parte_usada / 5))
            d["riesgo"] = p.riesgo
        if catalogo:
            d["catalogo"] = catalogo
        datos[p.clave] = d
    return datos


def opciones_piezas() -> str:
    return "\n".join(
        f'                        <optgroup label="{escape(grupo)}">\n'
        + "\n".join(f'                            <option value="{p.clave}">{escape(p.nombre)}</option>' for p in piezas)
        + "\n                        </optgroup>"
        for grupo, piezas in GRUPOS
    )
