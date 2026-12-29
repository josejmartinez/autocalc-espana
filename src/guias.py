"""Guías prácticas de AutoCalc España.

Cada guía explica, con datos de la normativa española, lo que hay detrás de una
calculadora del sitio y enlaza a ella. Se publican en /guias/<slug>.html y en el
índice /guias/. El contenido es propio; las cifras legales se indican con su norma.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from urllib.parse import quote

from catalogo import HITOS_MATRICULA, MEDIDAS_ESPANA
import boletin
from marca import GUIAS_POR_TEMA, aplicar_marca
from medicion import BOTON_CONFIGURAR, aviso_consentimiento
from recambios import (RECAMBIOS_TALLER, TARIFA_INDEPENDIENTE, TARIFA_OFICIAL, datos_catalogo, datos_piezas, familias_catalogo,
                       precio_familia)

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


def fecha_larga(iso: str) -> str:
    """«2026-12-25» → «25 de diciembre de 2026»."""
    anio, mes, dia = (int(x) for x in iso.split("-"))
    return f"{dia} de {MESES[mes - 1]} de {anio}"


@dataclass(frozen=True)
class Guia:
    slug: str
    publicada: str  # AAAA-MM-DD, el día que se publica
    titulo: str
    descripcion: str
    entradilla: str
    calculadora: tuple[str, str]  # (texto del botón, enlace)
    cuerpo: str
    fuentes: str = (
        "Reglamento General de Vehículos (Real Decreto 2822/1998) y Manual de Reformas de Vehículos "
        "del Ministerio de Industria, en su versión vigente"
    )
    revisada: str = ""  # AAAA-MM-DD, solo si se revisó el contenido después de publicarla

    @property
    def fecha(self) -> str:
        return self.revisada or self.publicada


# ---- Datos calculados para las guías con tablas ----

_ALFABETO_MATRICULA = "BCDFGHJKLMNPRSTVWXYZ"
_HITOS_MATRICULA = HITOS_MATRICULA  # los mismos que usa la calculadora


def _letras_de_indice(indice: int) -> str:
    a = _ALFABETO_MATRICULA
    return a[indice // 400] + a[(indice // 20) % 20] + a[indice % 20]


def _indice_en_fecha(anio: float) -> int | None:
    for (i0, f0), (i1, f1) in zip(_HITOS_MATRICULA, _HITOS_MATRICULA[1:]):
        if f0 <= anio <= f1:
            return round(i0 + (i1 - i0) * (anio - f0) / (f1 - f0))
    return None


def _tabla_matriculas() -> str:
    filas = []
    for anio in range(2001, 2100):
        indice = _indice_en_fecha(float(anio))
        if indice is None:
            continue
        filas.append(f"<tr><td>Enero de {anio}</td><td><strong>{_letras_de_indice(indice)}</strong></td></tr>")
    return ('<div class="table-wrap"><table><tr><th>Fecha</th><th>Letras que se asignaban (aprox.)</th></tr>'
            + "".join(filas) + "</table></div>")


def _diametro(ancho: int, perfil: int, llanta: int) -> float:
    return 2.0 * ancho * perfil / 100.0 + llanta * 25.4


_MEDIDAS_TABLA = (
    (165, 70, 14), (175, 65, 14), (185, 65, 15), (195, 65, 15), (205, 55, 16), (215, 60, 16),
    (205, 60, 16), (215, 55, 17), (225, 45, 17), (225, 50, 17), (215, 65, 16), (225, 40, 18),
    (235, 45, 18), (225, 65, 17),
)
_ANCHOS = (155, 165, 175, 185, 195, 205, 215, 225, 235, 245, 255)
_PERFILES = (35, 40, 45, 50, 55, 60, 65, 70, 75)


def _tabla_neumaticos() -> str:
    filas = []
    for a, p, l in _MEDIDAS_TABLA:
        d0 = _diametro(a, p, l)
        candidatas = []
        for llanta in (l - 1, l, l + 1):
            for ancho in _ANCHOS:
                if abs(ancho - a) > 20:
                    continue
                for perfil in _PERFILES:
                    if (ancho, perfil, llanta) == (a, p, l):
                        continue
                    dif = (_diametro(ancho, perfil, llanta) - d0) / d0 * 100
                    if abs(dif) <= 1.5:
                        candidatas.append((abs(dif), f"{ancho}/{perfil} R{llanta} ({dif:+.1f} %)".replace(".", ",")))
        candidatas.sort()
        lista = ", ".join(t for _, t in candidatas[:5]) or "—"
        filas.append(f"<tr><td><strong>{a}/{p} R{l}</strong></td><td>{d0:.0f} mm</td><td>{lista}</td></tr>")
    return ('<div class="table-wrap"><table><tr><th>Medida de la ficha</th><th>Diámetro</th>'
            '<th>Medidas con menos de un 1,5 % de diferencia de diámetro</th></tr>' + "".join(filas) + "</table></div>")


def _config() -> dict:
    import json
    import os

    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _amazon(busqueda: str, texto: str) -> str:
    tag = _config().get("amazon_tag", "")
    url = f"https://www.amazon.es/s?k={busqueda}" + (f"&tag={tag}" if tag else "")
    return (f'<p><a class="cta" href="{escape(url, quote=True)}" target="_blank" rel="nofollow sponsored noopener">{escape(texto)} →</a>'
            '<br><small>Enlace de afiliado de Amazon · puede generar comisión</small></p>')


NOMBRE_TIENDA = {"autodoc": "AUTODOC", "norauto": "Norauto", "neumaticoses": "Neumaticos.es", "motoblouz": "Motoblouz"}


def _plantilla_tienda(tienda: str) -> str:
    """Plantilla de seguimiento del programa aprobado, o "" si no hay."""
    cfg = _config()
    plantilla = cfg.get("affiliate_link_templates", {}).get(tienda, "")
    mid = cfg.get("awin_advertiser_ids", {}).get(tienda)
    if not plantilla and mid:
        plantilla = f"https://www.awin1.com/cread.php?awinmid={mid}&awinaffid={cfg['awin_publisher_id']}&ued={{destination}}"
    return plantilla


def _enlace_tienda(tienda: str, destino: str, texto: str, clase: str = "") -> str:
    """Enlace a una página de la tienda, de afiliado si hay programa y directo si no.

    Los destinos admitidos están en scripts/test_enlaces_tiendas.py."""
    plantilla = _plantilla_tienda(tienda)
    url = plantilla.replace("{destination}", quote(destino, safe="")) if plantilla else destino
    rel = "nofollow sponsored noopener" if plantilla else "nofollow noopener"
    clase = f' class="{clase}"' if clase else ""
    return f'<a{clase} href="{escape(url, quote=True)}" target="_blank" rel="{rel}">{escape(texto)}</a>'


def _tienda(tienda: str, destino: str, texto: str) -> str:
    """Botón de tienda con su aviso, como `_amazon`."""
    aviso = (f"<br><small>Enlace de afiliado de {NOMBRE_TIENDA[tienda]} · puede generar comisión</small>"
             if _plantilla_tienda(tienda) else "")
    return f'<p>{_enlace_tienda(tienda, destino, texto + " →", "cta")}{aviso}</p>'


# ---- Precios de recambios, del catálogo que se renueva cada noche ----

_FAMILIAS = familias_catalogo()
_FECHA_CATALOGO, _REFERENCIAS = datos_catalogo()


def _texto_catalogo() -> str:
    if not _FECHA_CATALOGO:
        return ""
    miles = f"{_REFERENCIAS // 1000 * 1000:,}".replace(",", ".")
    return f", con más de {miles} referencias (datos del {fecha_larga(_FECHA_CATALOGO)}),"


_CLAVES_TALLER = {familia: clave for clave, familia in RECAMBIOS_TALLER.items()}


def _tabla_recambios(*filas: tuple[str, str, str]) -> str:
    """Filas (nombre visible, familia en AUTODOC, búsqueda). Las familias que hoy no estén no salen.

    El id de cada fila es la clave de RECAMBIOS_TALLER: Contaller enlaza a su pieza con él."""
    html = []
    for nombre, familia, busqueda in filas:
        precio = precio_familia(_FAMILIAS, familia)
        if precio:
            enlace = _enlace_tienda("autodoc", f"https://www.autodoc.es/search?keyword={quote(busqueda)}", "Ver")
            enlace = enlace.replace("<a ", f'<a aria-label="Ver {escape(nombre.lower(), quote=True)} en AUTODOC" ', 1)
            ancla = f' id="{_CLAVES_TALLER[familia]}"' if familia in _CLAVES_TALLER else ""
            html.append(f"<tr{ancla}><td>{escape(nombre)}</td><td><strong>{precio['p50']} €</strong></td>"
                        f"<td>{precio['p25']}–{precio['p75']} €</td><td>{enlace}</td></tr>")
    if not html:
        return "<p>Hoy no tenemos el catálogo de precios. Vuelve a mirar mañana.</p>"
    return ('<div class="table-wrap"><table><tr><th>Pieza</th><th>Precio central</th><th>Lo habitual</th>'
            "<th>Tienda</th></tr>" + "".join(html) + "</table></div>")


def _tabla_montaje(*claves: str) -> str:
    """Pieza y mano de obra con las mismas horas y tarifas que la calculadora «Desguace o nuevo»."""
    datos = datos_piezas()
    filas = []
    for clave in claves:
        d = datos[clave]
        totales = [round((d["nueva"] + d["comun"] + d["horas"] * t) / 5) * 5 for t in (TARIFA_INDEPENDIENTE, TARIFA_OFICIAL)]
        horas = f"{d['horas']:g}".replace(".", ",")
        filas.append(f"<tr><td>{escape(d['nombre'])}</td><td>{d['nueva']} €</td><td>{horas} h</td>"
                     f"<td><strong>{totales[0]} €</strong></td><td><strong>{totales[1]} €</strong></td></tr>")
    return ('<div class="table-wrap"><table><tr><th>Reparación</th><th>Pieza</th><th>Horas</th>'
            f"<th>A {TARIFA_INDEPENDIENTE} €/h</th><th>A {TARIFA_OFICIAL} €/h</th></tr>" + "".join(filas) + "</table></div>")


# ---- Precio del neumático de verano y del all season, del catálogo que se renueva cada noche ----

_KMH = {"N": 140, "P": 150, "Q": 160, "R": 170, "S": 180, "T": 190, "U": 200, "H": 210, "V": 240, "W": 270, "Y": 300}
MIN_FILAS_TEMPORADA = 5


def _minimos_por_temporada(ofertas: list[dict]) -> dict[str, dict]:
    """La oferta más barata de cada temporada, solo si es seguro que no hay otra más barata.

    El fichero de una medida guarda 12 ofertas: la primera de cada tienda, las que suben de índice y el resto
    por precio. Hasta el precio de la última de ese resto están todas; por encima puede faltar alguna."""
    tiendas: set[str] = set()
    indices: dict[str, list[tuple[int, int]]] = {}
    tope = 0.0
    for o in ofertas:
        forzada = o["merchant"] not in tiendas
        tiendas.add(o["merchant"])
        carga, velocidad = o.get("load_index"), _KMH.get(o.get("speed_rating") or "")
        if carga and velocidad:
            previas = indices.setdefault(o["merchant"], [])
            if not any(c >= carga and v >= velocidad for c, v in previas):
                previas.append((carga, velocidad))
                forzada = True
        if not forzada:
            tope = o["price_eur"]
    minimos: dict[str, dict] = {}
    for o in ofertas:
        if o.get("season") and o["price_eur"] <= tope:
            minimos.setdefault(o["season"], o)
    return minimos


def _filas_temporada(maximo: int = 10) -> list[tuple[tuple[int, int, int], str, dict, dict]]:
    """(medida, coches, oferta de verano, oferta all season) de las medidas de turismo con más ofertas."""
    import json
    import os

    carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "feeds", "neumaticos")
    coches: dict[tuple[int, int, int], str] = {}
    for a, p, l, *_, texto in MEDIDAS_ESPANA:
        coches.setdefault((a, p, l), texto)
    filas = []
    for (a, p, l), texto in coches.items():
        try:
            with open(os.path.join(carpeta, f"{a}-{p}-{l}.json"), encoding="utf-8") as f:
                datos = json.load(f)["data"]
        except OSError:
            continue
        m = _minimos_por_temporada(datos["offers"])
        if "verano" in m and "todo_el_ano" in m:
            filas.append((datos["offer_count"], (a, p, l), texto, m["verano"], m["todo_el_ano"]))
    filas.sort(key=lambda f: -f[0])
    return sorted((f[1:] for f in filas[:maximo]), key=lambda f: (f[0][2], f[0][0], f[0][1]))


def _euros(x: float) -> str:
    return f"{x:.2f}".replace(".", ",") + "\u00a0€"


def _comparativa_temporada() -> str:
    """Frase con el resultado de hoy y tabla. Las cifras y la frase salen de los datos, sea cual sea el signo."""
    import json
    import os
    from datetime import datetime, timezone

    filas = _filas_temporada()
    if len(filas) < MIN_FILAS_TEMPORADA:
        return "<p>Hoy no tenemos precios suficientes para compararlos. Vuelve a mirar mañana.</p>"
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "feeds", "neumaticos.json")
    with open(ruta, encoding="utf-8") as f:
        fecha = datetime.fromtimestamp(json.load(f)["generated_at_unix"], timezone.utc).date().isoformat()
    difs = [t["price_eur"] - v["price_eur"] for _, _, v, t in filas]
    baratas = sum(d <= 0 for d in difs)
    mayor = max(difs)
    resumen = f"En <strong>{baratas} de estas {len(filas)} medidas</strong>, el all season más barato cuesta lo mismo o menos que el de verano más barato."
    if mayor > 0:
        resumen += f" Donde más sube, son {_euros(mayor)} más por rueda."

    def oferta(o: dict) -> str:
        indice = f"{o['load_index']}{o['speed_rating']}" if o.get("load_index") and o.get("speed_rating") else ""
        return f"<strong>{_euros(o['price_eur'])}</strong>" + (f"<br><small>{indice}</small>" if indice else "")

    html = []
    for (a, p, l), coches, verano, todo in filas:
        nombre = f"{a}/{p} R{l}"
        enlace = _enlace_tienda("norauto", f"https://www.norauto.es/t/neumatico/w-{a}-h-{p}-r-{l}.html", nombre)
        modelos = ", ".join(coches.split(", ")[:2])
        dif = f"{todo['price_eur'] - verano['price_eur']:+.2f}".replace(".", ",").replace("-", "−") + "\u00a0€"
        html.append(f"<tr><td>{enlace}<br><small>{escape(modelos)}</small></td><td>{oferta(verano)}</td>"
                    f"<td>{oferta(todo)}</td><td>{dif}</td></tr>")
    return (f"<p>{resumen}</p>"
            '<div class="table-wrap"><table><tr><th>Medida</th><th>Verano, desde</th><th>All season, desde</th>'
            "<th>Cambio</th></tr>" + "".join(html) + "</table></div>"
            f"<p><small>Precio por neumático, sin montaje, del {fecha_larga(fecha)}. Catálogos de Norauto y Neumaticos.es; "
            "solo ofertas en las que la tienda indica la temporada. Debajo del precio, el índice de carga y el código de "
            "velocidad. Cada medida enlaza a Norauto. Los enlaces son de afiliado: si compras, podemos ganar una comisión, sin coste para ti.</small></p>")


GUIAS: tuple[Guia, ...] = (
    Guia(
        slug="neumaticos-equivalentes-itv",
        publicada="2026-12-14",
        titulo="Neumáticos equivalentes: qué medidas puedes montar sin problemas en la ITV",
        descripcion=(
            "Las tres condiciones para cambiar la medida de los neumáticos sin reforma: índice de carga, "
            "código de velocidad y diámetro exterior dentro del ±3 %. Con ejemplo de cálculo."
        ),
        entradilla=(
            "Cambiar a una medida distinta de la que trae el coche es posible sin papeleo, siempre que el "
            "neumático nuevo sea equivalente al que figura en la ficha técnica. Aquí tienes las condiciones, "
            "cómo se calcula el diámetro y cuándo hace falta legalizar el cambio como reforma."
        ),
        calculadora=("Calcular la equivalencia de mis neumáticos", "/calculadora-equivalencia-neumaticos.html"),
        cuerpo=f"""
<h2>Qué se considera un neumático equivalente</h2>
<p>La referencia es siempre la medida que aparece en la ficha técnica (tarjeta ITV) o en el certificado de conformidad del vehículo. El Reglamento General de Vehículos admite montar otra medida sin tramitar una reforma cuando el nuevo neumático cumple a la vez tres condiciones:</p>
<ol class="check">
<li><strong>Índice de carga igual o superior</strong> al del neumático de la ficha técnica.</li>
<li><strong>Código de velocidad igual o superior</strong> al de la ficha técnica.</li>
<li><strong>Mismo diámetro exterior</strong>, con una tolerancia de ±3 %. Además, el perfil de la llanta tiene que corresponder al neumático que se monta.</li>
</ol>
<p>Si falla cualquiera de las tres, el cambio deja de ser una equivalencia. Hay una excepción: si la medida nueva figura en la homologación de tipo del vehículo y no afecta a ninguna otra reforma, el Manual de Reformas de Vehículos solo exige una anotación administrativa en la ficha técnica, no una reforma. En los demás casos es una <strong>reforma</strong> que debe legalizarse en una estación ITV, con su documentación y anotación en la ficha técnica.</p>

<h2>Cómo se calcula el diámetro exterior</h2>
<p>Una medida como <strong>205/55 R16</strong> indica el ancho en milímetros (205), el perfil como porcentaje del ancho (55 %) y el diámetro de la llanta en pulgadas (16). El diámetro exterior es la llanta más dos veces la altura del flanco:</p>
<div class="table-wrap"><table>
<tr><th>Paso</th><th>Cálculo</th><th>Resultado</th></tr>
<tr><td>Altura del flanco</td><td>205 × 0,55</td><td>112,75 mm</td></tr>
<tr><td>Diámetro de la llanta</td><td>16 × 25,4</td><td>406,4 mm</td></tr>
<tr><td>Diámetro exterior</td><td>406,4 + 2 × 112,75</td><td>631,9 mm</td></tr>
</table></div>
<p>El margen del ±3 % sobre 631,9 mm va de unos 612,9 mm a 650,9 mm. Una <strong>225/45 R17</strong> mide 634,3 mm, un 0,38 % más, así que en diámetro sería equivalente. Aun así, hay que comprobar el índice de carga, el código de velocidad y que la llanta de 17 pulgadas sea adecuada para el coche.</p>

<h2>Lo que el cálculo no comprueba</h2>
<ul class="check">
<li><strong>Roces:</strong> un neumático más ancho puede tocar el paso de rueda, la suspensión o la dirección al girar o con el coche cargado.</li>
<li><strong>Llanta y bombín:</strong> el ancho de llanta admitido para cada neumático lo fija el fabricante; cambiar de llanta (diámetro, ancho o ET) puede ser por sí mismo una reforma.</li>
<li><strong>Velocímetro y ayudas a la conducción:</strong> con un diámetro mayor, el coche va algo más rápido de lo que marca el cuadro; con uno menor, más despacio. Dentro del margen la diferencia es pequeña, pero existe.</li>
<li><strong>Medidas homologadas alternativas:</strong> muchos coches ya tienen varias medidas en la ficha técnica o en el certificado de conformidad. Si la que quieres aparece ahí, no hay nada que comprobar.</li>
</ul>

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo montar un índice de carga mayor?</h3>
<p>Sí. Igual o superior está permitido; lo que no se admite es uno menor que el de la ficha técnica.</p>
<h3>¿Y un código de velocidad inferior en neumáticos de invierno?</h3>
<p>Sí, si llevan las marcas M+S y 3PMSF. No puede bajar de 160 km/h (letra Q) si el coche corre más que eso, y tienes que llevar dentro, a la vista, un aviso con la velocidad máxima del neumático. Lo contamos en <a href="/guias/neumaticos-invierno-all-season-cadenas.html">neumáticos de invierno, all season o cadenas</a>.</p>
<h3>¿Quién decide si es equivalente?</h3>
<p>La estación ITV en la inspección. Las calculadoras, también la nuestra, son una comprobación previa orientativa.</p>
<h3>¿Qué más miran en la ITV de los neumáticos?</h3>
<p>Además de la medida, el estado: cortes, deformaciones y la profundidad del dibujo, que no puede bajar de 1,6 mm. Un medidor de profundidad cuesta poco y te ahorra sorpresas.</p>
{_amazon("medidor+profundidad+dibujo+neumaticos", "Ver medidores de profundidad del dibujo en Amazon")}
""",
    ),
    Guia(
        slug="caballos-fiscales",
        publicada="2026-12-14",
        titulo="Caballos fiscales (CVF): qué son, cómo se calculan y para qué sirven",
        descripcion=(
            "La potencia fiscal no es la potencia del motor: es un valor para el impuesto de circulación. "
            "Fórmulas oficiales para gasolina, diésel y eléctricos, con ejemplos."
        ),
        entradilla=(
            "Los caballos fiscales aparecen en la ficha técnica y deciden cuánto pagas de impuesto de "
            "circulación, pero no miden la fuerza del motor. Te explicamos de dónde salen y cómo calcularlos."
        ),
        calculadora=("Calcular los caballos fiscales de un coche", "/calculadora-caballos-fiscales.html"),
        cuerpo="""
<h2>Qué son los caballos fiscales</h2>
<p>La potencia fiscal, expresada en caballos de vapor fiscales (CVF), es un valor de cálculo que fija el Anexo V del Reglamento General de Vehículos (Real Decreto 2822/1998). No es la potencia real en kW o CV que da el motor: es una cifra pensada para clasificar los vehículos a efectos de impuestos. Figura en la ficha técnica con el nombre de potencia fiscal.</p>

<h2>Fórmula para motores de gasolina y diésel (cuatro tiempos)</h2>
<p>La fórmula oficial usa el diámetro (D) y la carrera (R) del cilindro en centímetros y el número de cilindros (N):</p>
<p class="formula">CVF = 0,08 × (0,785 × D² × R)<sup>0,6</sup> × N</p>
<p>Como 0,785 × D² × R es la cilindrada de un cilindro, se puede calcular con la cilindrada total, que es el dato que viene en la ficha técnica:</p>
<p class="formula">CVF = 0,08 × (cilindrada en cm³ ÷ N)<sup>0,6</sup> × N</p>
<div class="table-wrap"><table>
<tr><th>Motor</th><th>Cálculo</th><th>Potencia fiscal</th></tr>
<tr><td>1.598 cm³, 4 cilindros</td><td>0,08 × (399,5)<sup>0,6</sup> × 4</td><td>≈ 11,6 CVF</td></tr>
<tr><td>1.995 cm³, 4 cilindros</td><td>0,08 × (498,75)<sup>0,6</sup> × 4</td><td>≈ 13,3 CVF</td></tr>
<tr><td>999 cm³, 3 cilindros</td><td>0,08 × (333)<sup>0,6</sup> × 3</td><td>≈ 7,8 CVF</td></tr>
</table></div>
<p>Para motores de dos tiempos el coeficiente es 0,11 en lugar de 0,08.</p>

<h2>Fórmula para coches eléctricos</h2>
<p>En los eléctricos no hay cilindrada. La potencia fiscal se obtiene dividiendo la potencia efectiva en kW entre 5,152:</p>
<p class="formula">CVF = potencia efectiva (kW) ÷ 5,152</p>
<p>La potencia efectiva no es la potencia máxima que se anuncia, sino la que el motor mantiene durante 30 minutos según la homologación, que suele ser bastante menor. Por eso muchos eléctricos potentes tienen pocos caballos fiscales.</p>

<h2>Para qué sirven: el impuesto de circulación</h2>
<p>El impuesto sobre vehículos de tracción mecánica (IVTM), que cobra cada ayuntamiento, se calcula en los turismos por tramos de potencia fiscal: menos de 8 CVF, de 8 a 11,99, de 12 a 15,99, de 16 a 19,99 y 20 o más. La Ley de Haciendas Locales fija una cuota mínima para cada tramo y cada ayuntamiento puede aumentarla hasta un límite y aplicar bonificaciones, por ejemplo a vehículos eléctricos o históricos. Por eso el mismo coche paga distinto según dónde esté empadronado.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Dónde veo los caballos fiscales de mi coche?</h3>
<p>En la ficha técnica (tarjeta ITV), en el apartado de potencia fiscal. Si no la tienes a mano, puedes calcularla con la cilindrada y el número de cilindros.</p>
<h3>¿Más caballos fiscales significa más potencia?</h3>
<p>No necesariamente. Dos motores con la misma cilindrada tienen casi los mismos CVF aunque uno rinda mucha más potencia, por ejemplo por llevar turbo.</p>
""",
    ),
    Guia(
        slug="coste-viaje-coche",
        publicada="2026-12-14",
        titulo="Cuánto cuesta un viaje en coche: cómo calcular el combustible y ahorrar",
        descripcion=(
            "La fórmula del gasto en combustible de un viaje, cómo saber tu consumo real y qué hace "
            "que suba. Con ejemplo de cálculo y consejos para gastar menos."
        ),
        entradilla=(
            "El coste en combustible de un viaje se calcula con tres datos: kilómetros, consumo y precio del "
            "litro. El que más se suele equivocar es el consumo; aquí te explicamos cómo medir el tuyo."
        ),
        calculadora=("Calcular el coste de mi viaje", "/calculadora-coste-viaje.html"),
        cuerpo="""
<h2>La fórmula</h2>
<p class="formula">Litros = kilómetros × consumo (l/100 km) ÷ 100</p>
<p class="formula">Coste = litros × precio del litro</p>
<p>Ejemplo: un viaje de 400 km con un coche que gasta 6,5 l/100 km necesita 26 litros. Con el litro a 1,55 € cuesta 40,30 €. Si sois cuatro, sale a algo más de 10 € por persona, sin contar peajes ni aparcamiento.</p>

<h2>Cómo saber tu consumo real</h2>
<p>El consumo homologado del catálogo (ciclo WLTP) sirve para comparar coches entre sí, pero en la carretera casi siempre se gasta algo más. Para conocer el tuyo:</p>
<ol class="check">
<li>Llena el depósito hasta que salte el surtidor y pon a cero el cuentakilómetros parcial.</li>
<li>Conduce con normalidad hasta gastar al menos medio depósito.</li>
<li>Vuelve a llenar hasta que salte y apunta los litros que entran.</li>
<li>Consumo = litros repostados × 100 ÷ kilómetros recorridos.</li>
</ol>
<p>El dato del ordenador de a bordo es útil, pero suele quedarse un poco corto; el método del depósito lleno es más fiable. Hazlo en un trayecto parecido al que vas a calcular: el consumo en autovía y en ciudad puede ser muy distinto.</p>

<h2>Qué hace que suba el consumo</h2>
<ul class="check">
<li><strong>Velocidad:</strong> la resistencia del aire crece muy deprisa con la velocidad; bajar de 130 a 110 km/h en autovía se nota en el depósito.</li>
<li><strong>Carga y baca:</strong> el peso y, sobre todo, cofres y bacas en el techo aumentan el gasto.</li>
<li><strong>Presión de los neumáticos:</strong> por debajo de la recomendada aumenta la resistencia a la rodadura y el desgaste. La presión correcta está en el marco de la puerta o en la tapa del depósito.</li>
<li><strong>Aire acondicionado y atascos:</strong> en ciudad y con calor el consumo puede subir mucho.</li>
</ul>

<h2>Dónde repostar más barato</h2>
<p>El precio del combustible cambia de una gasolinera a otra, a veces varios céntimos por litro en la misma zona. El Ministerio para la Transición Ecológica publica a diario los precios de todas las estaciones de servicio de España. Nuestra calculadora de viajes los consulta para que elijas dónde repostar antes de salir.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Es mejor calcular por persona?</h3>
<p>Para repartir gastos, sí: divide el coste total entre los ocupantes y añade peajes y aparcamiento si los hay.</p>
<h3>¿Y si mi coche es eléctrico?</h3>
<p>Funciona igual cambiando litros por kWh y el precio del litro por el de la electricidad. Tienes una calculadora específica de carga para coches eléctricos.</p>
""",
        fuentes="Precios de carburantes publicados por el Ministerio para la Transición Ecológica (Geoportal de gasolineras)",
    ),
    Guia(
        slug="diesel-hibrido-o-glp",
        publicada="2026-12-14",
        titulo="¿Diésel, gasolina, híbrido o GLP? Cómo saber qué coche te compensa",
        descripcion=(
            "Qué cuenta de verdad al elegir motor: kilómetros al año, tipo de trayecto, precio de compra, "
            "etiqueta ambiental de la DGT y coste por kilómetro. Con un método paso a paso."
        ),
        entradilla=(
            "No hay un motor mejor para todo el mundo. Lo que decide es cuántos kilómetros haces, por dónde "
            "y cuánto más cuesta el coche al comprarlo. Así puedes calcular cuándo se recupera la diferencia."
        ),
        calculadora=("Comparar diésel, híbrido y GLP con mis datos", "/comparador-gasolina-diesel-hibrido-electrico.html"),
        cuerpo="""
<h2>Lo que más pesa en la decisión</h2>
<ul class="check">
<li><strong>Kilómetros al año:</strong> cuantos más haces, más pesa el ahorro por kilómetro y antes se recupera un precio de compra más alto.</li>
<li><strong>Tipo de trayecto:</strong> los híbridos rinden mejor en ciudad y atascos, donde recuperan energía al frenar; el diésel brilla en viajes largos por carretera.</li>
<li><strong>Precio de compra:</strong> la diferencia entre versiones del mismo modelo es lo que hay que recuperar con el ahorro de combustible.</li>
<li><strong>Dónde aparcas y circulas:</strong> la etiqueta ambiental de la DGT condiciona el acceso a zonas de bajas emisiones.</li>
</ul>

<h2>El cálculo de la amortización</h2>
<ol class="check">
<li>Coste por kilómetro de cada opción = consumo (l/100 km) × precio del litro ÷ 100.</li>
<li>Ahorro al año = (coste por km de la opción más barata de comprar − coste por km de la más cara de comprar) × kilómetros al año.</li>
<li>Años para recuperar la diferencia = diferencia de precio de compra ÷ ahorro al año. Si el ahorro sale cero o negativo, la opción más cara de comprar también gasta más al usarla y la diferencia no se recupera nunca.</li>
</ol>
<p>Ejemplo orientativo: si un híbrido cuesta 3.000 € más que su versión de gasolina y te ahorra 2 litros cada 100 km con el litro a 1,55 €, ahorras 3,10 € cada 100 km. Haciendo 15.000 km al año son 465 € al año, y la diferencia se recupera en unos seis años y medio. Con 30.000 km al año, en algo más de tres.</p>
<p>Conviene añadir al cálculo el mantenimiento, el seguro y el valor de reventa, que también cambian según el motor.</p>

<h2>Las etiquetas ambientales de la DGT</h2>
<div class="table-wrap"><table>
<tr><th>Etiqueta</th><th>A quién se da (turismos)</th></tr>
<tr><td>0 emisiones</td><td>Eléctricos y enchufables con al menos 40 km de autonomía eléctrica.</td></tr>
<tr><td>ECO</td><td>Híbridos no enchufables, enchufables con menos de 40 km de autonomía y coches de gas (GLP o gas natural), siempre que cumplan además los requisitos de la etiqueta C (en la práctica, Euro 4, 5 o 6 si son de gasolina).</td></tr>
<tr><td>C</td><td>Gasolina matriculados desde 2006 y diésel desde septiembre de 2015 (normas Euro 4, 5 y 6 en gasolina; Euro 6 en diésel).</td></tr>
<tr><td>B</td><td>Gasolina matriculados desde 2001 y diésel desde 2006.</td></tr>
</table></div>
<p>Los coches sin etiqueta tienen cada vez más restricciones en las zonas de bajas emisiones de las grandes ciudades. Comprueba la etiqueta exacta de un coche concreto con su matrícula en la sede electrónica de la DGT.</p>

<h2>El caso del GLP</h2>
<p>El autogás suele costar bastante menos por litro que la gasolina, aunque el motor gasta algo más de GLP que de gasolina. Da etiqueta ECO solo si el coche cumple además la norma de emisiones de la etiqueta C (Euro 4, 5 o 6 en gasolina): un coche antiguo transformado a GLP puede quedarse sin ella. Comprueba la etiqueta con la matrícula antes de transformar o comprar. Muchos coches de GLP pueden funcionar también con gasolina. La pega es encontrar surtidores en algunas zonas; revisa los que tienes cerca antes de decidir.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Sigue compensando el diésel?</h3>
<p>Para quien hace muchos kilómetros por carretera puede seguir siendo la opción más barata por kilómetro, pero ten en cuenta las restricciones de acceso y el precio de compra.</p>
<h3>¿Y un eléctrico?</h3>
<p>Depende sobre todo de dónde puedas cargar. Con carga en casa el coste por kilómetro suele ser muy bajo; nuestra calculadora de carga te ayuda a estimarlo.</p>
""",
        fuentes="Clasificación de distintivos ambientales de la DGT y Reglamento General de Vehículos",
    ),
    Guia(
        slug="coches-hidrogeno",
        publicada="2026-12-14",
        titulo="Coches de hidrógeno en España: cómo funcionan, ventajas y dónde repostar",
        descripcion=(
            "Qué es un coche de pila de combustible, qué modelos se venden, cuántas hidrogeneras hay, "
            "qué apoyo da el Estado y hacia dónde va la industria del hidrógeno en España."
        ),
        entradilla=(
            "El coche de hidrógeno es un eléctrico que fabrica su propia electricidad a bordo. Reposta en "
            "minutos y solo emite agua, pero en España choca con un problema muy concreto: casi no hay "
            "dónde repostar. Repasamos la tecnología, las ayudas y lo que está haciendo la industria."
        ),
        calculadora=("Comparar el coste por kilómetro de cada motor", "/comparador-gasolina-diesel-hibrido-electrico.html"),
        cuerpo="""
<h2>Cómo funciona</h2>
<p>Un coche de hidrógeno de pila de combustible (en inglés, FCEV) lleva depósitos de hidrógeno a alta presión y una pila que combina ese hidrógeno con el oxígeno del aire. La reacción produce electricidad, que mueve un motor eléctrico, y agua, que es lo único que sale por el escape. Lleva además una batería pequeña que guarda la energía de las frenadas.</p>

<h2>Ventajas</h2>
<ul class="check">
<li><strong>Repostaje rápido:</strong> se llena en unos cinco minutos, como un coche de gasolina.</li>
<li><strong>Autonomía:</strong> los modelos actuales anuncian del orden de 600 a 800 km por depósito.</li>
<li><strong>Cero emisiones en el uso:</strong> solo vapor de agua. Por eso lleva la etiqueta 0 emisiones de la DGT, con sus ventajas de acceso a zonas de bajas emisiones y de aparcamiento.</li>
<li><strong>Silencio y suavidad</strong> de un eléctrico.</li>
</ul>

<h2>El gran problema: las hidrogeneras</h2>
<p>En España solo se venden dos turismos de hidrógeno, el Toyota Mirai y el Hyundai Nexo, y ambos rondan los 70.000 €. La red de repostaje es muy pequeña: la asociación del sector (Gasnam) contaba una docena de hidrogeneras operativas y unas ocho en construcción, y muchas están pensadas para flotas de autobuses o camiones y no están abiertas a cualquier conductor. Antes de plantearse un coche de hidrógeno hay que comprobar que se tiene una hidrogenera pública a mano en el día a día.</p>
<p>El hidrógeno además se paga por kilo, y hoy el coste por kilómetro suele ser mayor que el de un eléctrico que carga en casa. Puedes compararlo con nuestra calculadora de coste por kilómetro.</p>

<h2>Qué hace el Estado</h2>
<ul class="check">
<li><strong>Etiqueta 0 emisiones</strong> y las ventajas que conceden los ayuntamientos a esa etiqueta (zonas de bajas emisiones, aparcamiento regulado, bonificaciones en el impuesto de circulación según cada municipio).</li>
<li><strong>Hoja de Ruta del Hidrógeno:</strong> el Gobierno se fijó para 2030 llegar a entre 100 y 150 hidrogeneras, con prioridad para autobuses, camiones y trenes.</li>
<li><strong>Ayudas a la producción de hidrógeno verde</strong> dentro del PERTE de Energías Renovables, Hidrógeno y Almacenamiento (ERHA): programas como H2 Pioneros, H2 Cadena de Valor y H2 Valles, y subastas para financiar la producción.</li>
</ul>

<h2>La industria</h2>
<p>Donde más se mueve el hidrógeno en España no es en el coche particular, sino en la industria y el transporte pesado. Los llamados <strong>valles de hidrógeno</strong> reúnen en un mismo polo industrial la producción con grandes electrolizadores (de 100 MW o más), el almacenamiento y el consumo. Hay proyectos en Aragón, Andalucía, Castilla y León, Cataluña y Galicia, entre otros, para sustituir el hidrógeno de origen fósil que ya usan refinerías y fábricas de fertilizantes y para abastecer a camiones y autobuses.</p>

<h2>¿Compensa hoy?</h2>
<p>Para un particular, en la mayoría de los casos todavía no: precio de compra alto, pocas hidrogeneras y combustible caro. Puede tener sentido para flotas con una hidrogenera propia o muy cerca. Si buscas cero emisiones para uso diario, hoy el coche eléctrico de batería es una opción mucho más práctica en España.</p>

<h2>¿Y si el coche pasa a ser propiedad del Estado?</h2>
<p>Un coche de hidrógeno sigue las mismas reglas que cualquier otro vehículo. Si su dueño lo deja abandonado en un depósito, si un juez lo decomisa o si su titular muere sin herederos, la Administración puede quedárselo, adjudicarlo o subastarlo. Si se destruye, tiene que pasar por un centro autorizado de tratamiento (CAT) que lo descontamine, como cualquier otro coche. Lo explicamos paso a paso en nuestra <a href="/guias/vehiculos-propiedad-estado.html">guía sobre vehículos que pasan a ser del Estado</a>.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Es peligroso llevar hidrógeno en el coche?</h3>
<p>Los depósitos están diseñados y homologados para soportar choques y altas presiones, con válvulas que liberan el gas de forma controlada si hace falta. Los modelos a la venta superan las mismas pruebas de seguridad que cualquier coche.</p>
<h3>¿Un motor de gasolina puede quemar hidrógeno?</h3>
<p>Existen motores de combustión de hidrógeno, sobre todo en vehículos industriales en pruebas, pero los turismos a la venta en España usan pila de combustible.</p>
""",
        fuentes=(
            "Hoja de Ruta del Hidrógeno y comunicados del Ministerio para la Transición Ecológica sobre el PERTE ERHA "
            "y los valles de hidrógeno (2024-2026); datos de hidrogeneras de Gasnam (2025); artículo 106 de la Ley sobre Tráfico (RDL 6/2015)"
        ),
    ),
    Guia(
        slug="combustibles-renovables",
        publicada="2026-12-14",
        titulo="Combustibles renovables (HVO y e-fuels): qué son y si sirven para tu coche",
        descripcion=(
            "Diésel y gasolina de origen renovable: qué son, dónde se venden en España, si valen para "
            "cualquier motor, qué dice la normativa europea sobre 2035 y qué está haciendo la industria."
        ),
        entradilla=(
            "Ya hay gasolineras en España que venden diésel y gasolina 100 % renovables, que se echan en el "
            "mismo depósito que los de siempre. Te explicamos de dónde salen, qué ventajas tienen y qué papel "
            "les da Europa en el futuro del motor de combustión."
        ),
        calculadora=("Calcular cuánto me cuesta un viaje", "/calculadora-coste-viaje.html"),
        cuerpo="""
<h2>Tipos de combustibles renovables</h2>
<ul class="check">
<li><strong>HVO (aceite vegetal hidrotratado):</strong> un diésel renovable que se fabrica a partir de residuos, como aceite de cocina usado, grasas animales o restos agrícolas. No contiene gasóleo fósil y cumple la norma europea EN 15940 de combustibles parafínicos.</li>
<li><strong>Gasolina renovable:</strong> gasolina de origen biológico o residual que cumple la misma norma (EN 228) que la gasolina convencional.</li>
<li><strong>Biodiésel mezclado (B7, B10):</strong> el gasóleo de cualquier gasolinera ya lleva hasta un 7 % de biodiésel (B7); el B10 lleva hasta un 10 %.</li>
<li><strong>E-fuels o combustibles sintéticos:</strong> se fabrican con hidrógeno renovable y CO₂ capturado. Son químicamente parecidos a la gasolina o al diésel, pero hoy se producen en cantidades muy pequeñas y a un coste alto.</li>
</ul>

<h2>Ventajas</h2>
<ul class="check">
<li><strong>Sirven para el coche que ya tienes:</strong> los fabricantes de estos combustibles los anuncian aptos para motores de gasolina o diésel sin cambios. Aun así, consulta el manual o al fabricante del coche si el diésel es parafínico (etiqueta XTL en el surtidor).</li>
<li><strong>Menos emisiones en el ciclo completo:</strong> el CO₂ que sale por el escape es en buena parte el que se capturó al producir las materias primas. Los productores declaran reducciones de emisiones netas de entre el 70 % y el 90 % frente al combustible fósil, según el producto.</li>
<li><strong>Usan la red existente:</strong> mismos surtidores, mismos camiones cisterna y mismos depósitos.</li>
</ul>
<p>La contrapartida es el precio: suelen costar más por litro que el gasóleo o la gasolina convencionales, y la oferta depende de que haya residuos suficientes como materia prima.</p>

<h2>Dónde encontrarlos en España</h2>
<p>Repsol vende diésel y gasolina 100 % renovables en varios cientos de estaciones de la península, y Moeve ofrece HVO en una treintena de estaciones y a clientes profesionales. Para encontrarlos, lo más práctico es usar el buscador de gasolineras de cada compañía y filtrar por combustibles renovables. Etiquetas que verás en el surtidor: B7, B10 y XTL (diésel parafínico como el HVO).</p>

<h2>Qué dice la normativa</h2>
<p>La Unión Europea aprobó que a partir de 2035 los coches nuevos no emitan CO₂ por el escape, con el compromiso de abrir una vía para vehículos que funcionen solo con combustibles neutros en carbono. Esa norma tenía una revisión prevista en 2026, y en Bruselas está en debate dar más cabida a los e-fuels y biocombustibles sostenibles. Mientras no se apruebe un texto definitivo, conviene tomar con prudencia cualquier titular sobre «el fin» o «la salvación» del motor de combustión.</p>
<p>En España, la Hoja de Ruta de los Biocombustibles y las obligaciones de venta de renovables en el transporte empujan a las petroleras a mezclar cada vez más combustible de origen renovable.</p>

<h2>La industria en España</h2>
<p>España es un actor importante en estos combustibles. Repsol puso en marcha en 2024 en su complejo de Cartagena la primera planta a gran escala de combustibles 100 % renovables de España, que produce diésel renovable y combustible de aviación sostenible a partir de residuos. Moeve produce biocombustibles de segunda generación en su parque energético de La Rábida (Huelva) y construye una planta más grande junto a Bio-Oils. Las refinerías españolas están adaptando sus instalaciones con nuevas líneas de producción renovable.</p>

<h2>¿Y si el vehículo pasa a ser propiedad del Estado?</h2>
<p>El combustible no cambia nada: un coche que funcione con HVO o con gasolina renovable se trata igual que uno de gasóleo o gasolina convencional cuando pasa a manos de la Administración, ya sea por abandono, por decomiso judicial o por una herencia sin herederos. Lo explicamos en nuestra <a href="/guias/vehiculos-propiedad-estado.html">guía sobre vehículos que pasan a ser del Estado</a>.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo mezclar HVO con el diésel normal?</h3>
<p>Sí: los productores lo presentan como mezclable en cualquier proporción con el gasóleo convencional.</p>
<h3>¿Cambia la etiqueta ambiental de mi coche?</h3>
<p>No. La etiqueta de la DGT depende del coche (tipo de motor y año), no del combustible que eches.</p>
""",
        fuentes=(
            "Reglamento (UE) 2023/851 sobre emisiones de CO₂ de turismos y furgonetas y su revisión en curso; "
            "normas EN 15940 y EN 228; información pública de Repsol y Moeve sobre producción y venta (2024-2026)"
        ),
    ),
    Guia(
        slug="vehiculos-historicos",
        publicada="2026-12-14",
        titulo="Vehículos históricos: requisitos, ITV, ventajas y cómo matricularlos",
        descripcion=(
            "El Reglamento de Vehículos Históricos de 2024: requisitos de 30 años, grupos A y B, ITV según la "
            "antigüedad, uso ocasional, impuesto de circulación y acceso a zonas de bajas emisiones."
        ),
        entradilla=(
            "Desde octubre de 2024 rige un nuevo Reglamento de Vehículos Históricos que simplifica los trámites "
            "y cambia la ITV de los coches y motos clásicos. Te explicamos quién puede pasar su vehículo a "
            "histórico, qué ventajas tiene y qué limitaciones de uso implica."
        ),
        calculadora=("Consultar la antigüedad de una matrícula", "/calculadora-fecha-matricula.html"),
        cuerpo="""
<h2>La norma</h2>
<p>El Reglamento de Vehículos Históricos aprobado por el Real Decreto 892/2024 está en vigor desde el 1 de octubre de 2024 y sustituye al de 1995. Reconoce estos vehículos como parte del patrimonio, simplifica su clasificación y fija cómo pueden circular.</p>

<h2>Requisitos</h2>
<ul class="check">
<li><strong>Antigüedad:</strong> al menos 30 años desde su fabricación o su primera matriculación.</li>
<li><strong>Estado original:</strong> sin modificaciones sustanciales en motor, frenos, dirección, suspensión o carrocería; se admiten las reformas propias de su época.</li>
<li>Los antiguos «vehículos de colección» ya no pueden clasificarse como históricos.</li>
</ul>

<h2>Dos vías para conseguirlo</h2>
<div class="table-wrap"><table>
<tr><th>Grupo</th><th>A quién se aplica</th><th>Trámite</th></tr>
<tr><td>A (abreviado)</td><td>Vehículos con matrícula española, al menos 30 años, en circulación y con la ITV en vigor.</td><td>Cambio de servicio a histórico en Tráfico. Si tiene reformas permitidas, hace falta un certificado de idoneidad de una entidad de vehículos históricos.</td></tr>
<tr><td>B (ordinario)</td><td>Los que no cumplen lo anterior: ITV caducada, importados o sin documentación española.</td><td>Informe favorable de un Servicio Técnico de Vehículos Históricos, inspección en una estación ITV y matriculación en la DGT.</td></tr>
</table></div>
<p>Desaparece la antigua resolución de catalogación y el vehículo pasa a tener una sola matrícula.</p>

<h2>La ITV de un histórico</h2>
<div class="table-wrap"><table>
<tr><th>Antigüedad</th><th>Frecuencia</th></tr>
<tr><td>Menos de 40 años</td><td>Cada 2 años</td></tr>
<tr><td>Entre 40 y 45 años</td><td>Cada 3 años</td></tr>
<tr><td>Más de 45 años</td><td>Cada 4 años</td></tr>
</table></div>
<p>Los históricos de más de 60 años y los ciclomotores históricos quedan exentos de ITV obligatoria, aunque pueden pasarla de forma voluntaria. En la inspección no se exigen elementos mecánicos o de seguridad que el vehículo no llevaba de origen.</p>

<h2>Cómo pueden circular</h2>
<ul class="check">
<li><strong>Uso ocasional:</strong> como máximo 96 días al año, y no como medio de transporte del día a día.</li>
<li><strong>Velocidad:</strong> límite de 80 km/h para los que, por diseño, no tienen cinturones en las plazas delanteras; además, en vías interurbanas no pueden viajar en ellos menores de 135 cm de estatura si les falta el cinturón.</li>
<li><strong>Distintivo:</strong> llevan un distintivo circular amarillo con una «H» negra.</li>
<li>Siguen necesitando seguro obligatorio y, si les corresponde, la ITV al día.</li>
</ul>

<h2>Ventajas</h2>
<ul class="check">
<li><strong>Zonas de bajas emisiones:</strong> el reglamento permite que circulen por ellas en las condiciones que fije cada ayuntamiento en su ordenanza, aunque no tengan etiqueta ambiental. Consulta la de tu ciudad antes de entrar.</li>
<li><strong>Impuesto de circulación:</strong> los ayuntamientos pueden bonificarlo hasta el 100 % para los vehículos históricos. La DGT comunica el cambio, pero conviene pedir la bonificación directamente en tu ayuntamiento.</li>
<li><strong>Seguro:</strong> muchas aseguradoras tienen pólizas específicas, más baratas, por su uso ocasional.</li>
<li><strong>ITV más espaciada</strong>, como se ve en la tabla.</li>
</ul>

<h2>El sector</h2>
<p>La DGT contaba unos 47.000 vehículos históricos cuando entró en vigor el nuevo reglamento, que se negoció con la Federación Española de Vehículos Antiguos (FEVA) y las comunidades autónomas. Alrededor de los clásicos hay un sector de restauración, recambios, seguros, eventos y turismo que el reglamento quiere favorecer simplificando los trámites.</p>

<h2>Cuando un histórico pasa a ser propiedad del Estado</h2>
<p>Muchos clásicos acaban en manos del Estado por dos caminos: herencias sin herederos, en las que el Estado hereda todos los bienes, coches incluidos, y decomisos judiciales. En ambos casos se suelen vender en subasta pública. En el BOE se han anunciado, por ejemplo, subastas de motos y coches antiguos procedentes de herencias recibidas por el Estado.</p>
<ul class="check">
<li><strong>Si compras uno en subasta:</strong> comprueba en el informe de la DGT si ya figura como histórico. Si no, o si tiene la ITV caducada, tendrás que ir por la vía ordinaria (grupo B), con informe de un Servicio Técnico de Vehículos Históricos e inspección en ITV.</li>
<li><strong>Si guardas un clásico en un taller o depósito:</strong> la Ley de Tráfico permite tratar como residuo un vehículo que, tras una avería o un accidente, se deja en un recinto y su titular no lo retira en dos meses. Antes de enviarlo al desguace la Administración tiene que requerirte para que lo retires. Atiende siempre esas notificaciones y mantén al día tu domicilio en la DGT.</li>
</ul>
<p>Todo el detalle está en nuestra <a href="/guias/vehiculos-propiedad-estado.html">guía sobre vehículos que pasan a ser del Estado</a>.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Mi coche de 30 años es histórico automáticamente?</h3>
<p>No. Tener 30 años es un requisito, pero hay que solicitar el cambio a histórico. Mientras tanto sigue siendo un vehículo ordinario, con su ITV y su etiqueta.</p>
<h3>¿Puedo usar un histórico para ir a trabajar a diario?</h3>
<p>No. Su uso está limitado a ocasiones puntuales, hasta 96 días al año.</p>
""",
        fuentes=(
            "Real Decreto 892/2024, Reglamento de Vehículos Históricos (BOE de 18 de septiembre de 2024); "
            "información de la DGT sobre vehículos históricos; Ley Reguladora de las Haciendas Locales; artículo 106 de la Ley sobre Tráfico (RDL 6/2015); anuncios de subasta de la Dirección General del Patrimonio del Estado en el BOE"
        ),
    ),
    Guia(
        slug="vehiculos-propiedad-estado",
        publicada="2026-12-14",
        titulo="Cuándo un vehículo pasa a ser propiedad del Estado: abandono, decomiso y herencias",
        descripcion=(
            "Los casos en que un coche o una moto pasa a manos de la Administración: abandono en el depósito, "
            "decomiso judicial, herencia sin herederos. Qué se hace con ellos y cómo comprar uno en subasta."
        ),
        entradilla=(
            "Un vehículo puede acabar en manos del Estado aunque nadie lo venda: porque su dueño lo deja "
            "en el depósito, porque un juez lo decomisa o porque su titular muere sin herederos. Te explicamos "
            "qué dice la ley en cada caso, qué hace después la Administración y cómo se compran estos vehículos."
        ),
        calculadora=("Comparar una pieza de desguace con una nueva", "/pieza-desguace-o-nueva.html"),
        cuerpo="""
<h2>Las cuatro vías</h2>
<div class="table-wrap"><table>
<tr><th>Vía</th><th>Norma</th><th>Qué pasa con el vehículo</th></tr>
<tr><td>Abandono</td><td>Artículo 106 de la Ley sobre Tráfico (RDL 6/2015)</td><td>Se desguaza en un CAT o se adjudica a los servicios de vigilancia del tráfico.</td></tr>
<tr><td>Decomiso penal</td><td>Código Penal; Ley 17/2003 del Fondo de bienes decomisados</td><td>Pasa al Estado con la sentencia firme y normalmente se subasta.</td></tr>
<tr><td>Herencia sin herederos</td><td>Código Civil (arts. 956 a 958); Ley 33/2003 del Patrimonio de las Administraciones Públicas</td><td>El Estado hereda y vende los bienes, normalmente en subasta.</td></tr>
<tr><td>Contrabando y aduanas</td><td>Normativa aduanera</td><td>La Agencia Tributaria los subasta.</td></tr>
</table></div>

<h2>1. Vehículos abandonados</h2>
<p>La Ley sobre Tráfico permite a la Administración tratar un vehículo como residuo y mandarlo a un centro autorizado de tratamiento (CAT) para descontaminarlo y destruirlo en tres casos:</p>
<ul class="check">
<li>Lleva <strong>más de dos meses en el depósito</strong> después de haber sido inmovilizado o retirado de la vía pública, y su titular no ha presentado alegaciones.</li>
<li>Lleva <strong>más de un mes estacionado en el mismo sitio</strong> con desperfectos que le impiden moverse por sí mismo, o sin matrícula.</li>
<li>Tras una <strong>avería o un accidente</strong>, se ha dejado en un recinto y su titular no lo ha retirado en dos meses.</li>
</ul>
<p>Antes de ordenar el traslado, la Administración tiene que requerir al titular para que retire el vehículo en el plazo de un mes. Si la notificación personal no es posible, se publica en el Tablón Edictal Único del BOE: por eso conviene tener al día el domicilio que figura en la DGT.</p>
<p>La ley permite una alternativa al desguace: <strong>adjudicar el vehículo a los servicios de vigilancia del tráfico</strong> (policía local o Guardia Civil de Tráfico, según quién lo retiró). En ese caso se inscribe el cambio de titular en el Registro de Vehículos y queda anotado que fue adjudicado por esta vía.</p>
<p>Los gastos de grúa y de depósito corren a cargo del titular, según la ordenanza fiscal de cada ayuntamiento. Dejar el coche en el depósito no los anula.</p>

<h2>2. Vehículos decomisados por un juez</h2>
<p>Cuando un vehículo se ha usado para cometer un delito o procede de él, el juez puede decomisarlo. Con la sentencia firme pasa a ser propiedad del Estado.</p>
<ul class="check">
<li><strong>Narcotráfico:</strong> los vehículos decomisados por tráfico de drogas y delitos relacionados entran en el Fondo de bienes decomisados (Ley 17/2003), que gestiona la Delegación del Gobierno para el Plan Nacional sobre Drogas. Lo que se obtiene en las subastas vuelve al Fondo y se dedica a la prevención y la lucha contra las drogas. Según el Ministerio de Sanidad, entre 1996 y 2023 se decomisaron 20.521 vehículos, y en 2023 fueron casi el 41 % de todos los bienes decomisados. Un convenio con la DGT agiliza los trámites del Registro de Vehículos.</li>
<li><strong>Otros delitos:</strong> la Oficina de Recuperación y Gestión de Activos (ORGA), del Ministerio de Justicia, localiza, conserva y, si el juez se lo encarga, vende los bienes intervenidos o decomisados, por subasta pública o a través de una entidad especializada.</li>
</ul>

<h2>3. Herencias sin herederos</h2>
<p>Si una persona muere sin testamento y sin parientes con derecho a heredar, el Código Civil llama al Estado como heredero. La Delegación de Economía y Hacienda de la provincia instruye el expediente y la Dirección General del Patrimonio del Estado lo resuelve. Los bienes, coches y motos incluidos, suelen venderse en subasta pública, anunciada en el BOE y en la web del Ministerio de Hacienda. Por esta vía salen a la venta a veces vehículos clásicos.</p>

<h2>4. Contrabando y aduanas</h2>
<p>La Agencia Tributaria subasta, entre otros bienes, vehículos decomisados en procedimientos aduaneros. Quien se adjudica un vehículo matriculado en España tiene que comunicarlo a la Jefatura de Tráfico en el plazo de diez días desde la adjudicación.</p>

<h2>Cómo comprar un vehículo del Estado</h2>
<ul class="check">
<li><strong>Dónde mirar:</strong> el Portal de Subastas del BOE, la web de subastas del Plan Nacional sobre Drogas, la de la ORGA en el Ministerio de Justicia, la sección de subastas de la Agencia Tributaria y los anuncios de Patrimonio del Estado del Ministerio de Hacienda.</li>
<li><strong>Se venden tal cual:</strong> normalmente sin garantía y con un día de exposición para verlos. Revisa el pliego de condiciones.</li>
<li><strong>Pide un informe de la DGT</strong> con la matrícula antes de pujar: ITV, cargas, embargos y si el vehículo tiene alguna anotación.</li>
<li><strong>Cuenta los gastos:</strong> impuestos de la transmisión, traslado y, a menudo, los gastos de la propia subasta corren a cargo del comprador.</li>
<li><strong>Haz el cambio de titular</strong> en la DGT en el plazo que marque el pliego.</li>
</ul>

<h2>Preguntas frecuentes</h2>
<h3>¿Me pueden quitar el coche si lo dejo mucho tiempo aparcado en la calle?</h3>
<p>Solo si lleva más de un mes en el mismo sitio y además tiene desperfectos que le impiden moverse o le faltan las placas. Un coche en buen estado y con matrícula no entra en ese supuesto, aunque la ordenanza municipal puede limitar el tiempo de estacionamiento por otras razones.</p>
<h3>¿Puedo recuperar mi coche del depósito después de dos meses?</h3>
<p>Mientras no se haya ordenado su tratamiento como residuo o su adjudicación, sí, pagando las tasas. Lo más seguro es responder al requerimiento en cuanto llegue.</p>
<h3>¿El Estado usa los coches decomisados?</h3>
<p>La Ley de Tráfico permite adjudicar los vehículos abandonados a los servicios de vigilancia del tráfico. Los decomisados por un juez se suelen vender en subasta.</p>
""",
        fuentes=(
            "Artículo 106 de la Ley sobre Tráfico (Real Decreto Legislativo 6/2015) e Instrucción VEH 2022/26 de la DGT; "
            "Ley 17/2003 del Fondo de bienes decomisados y datos del Ministerio de Sanidad (2024); Real Decreto 948/2015 "
            "de la Oficina de Recuperación y Gestión de Activos; Código Civil y Ley 33/2003 del Patrimonio de las "
            "Administraciones Públicas; anuncios de subasta de la Agencia Tributaria"
        ),
    ),
    Guia(
        slug="ano-matricula-coche",
        publicada="2026-12-19",
        titulo="Año de una matrícula: qué letras se asignaban cada año en España",
        descripcion=(
            "Tabla orientativa de las letras de matrícula que se asignaban cada año desde 2001, cómo leer una "
            "placa del sistema actual y por qué la placa no siempre indica la antigüedad real del coche."
        ),
        entradilla=(
            "Las tres letras de una matrícula española del sistema actual avanzan en orden, así que permiten "
            "estimar cuándo se asignó la placa. Aquí tienes la tabla año por año y los casos en los que esa "
            "estimación no sirve."
        ),
        calculadora=("Calcular la fecha de mi matrícula", "/calculadora-fecha-matricula.html"),
        fuentes=(
            "Reglamento General de Vehículos (Real Decreto 2822/1998), anexo XVIII sobre placas de matrícula, y "
            "series de matriculación publicadas; las fechas de la tabla son estimaciones de AutoCalc"
        ),
        cuerpo=f"""
<h2>Cómo es una matrícula del sistema actual</h2>
<p>Desde septiembre de 2000, las matrículas ordinarias españolas son nacionales: <strong>cuatro números y tres letras</strong>, sin código de provincia. Las letras son solo consonantes y no se usan la Ñ ni la Q, para evitar confusiones. Eso deja 20 letras posibles: B, C, D, F, G, H, J, K, L, M, N, P, R, S, T, V, W, X, Y y Z.</p>
<p>La serie empezó en <strong>0000 BBB</strong> y avanza siempre en el mismo orden: primero los números de 0000 a 9999 y, cuando se agotan, la última letra pasa a la siguiente (BBB, BBC, BBD…). Por eso, cuanto más «avanzadas» son las letras, más reciente es la placa.</p>

<h2>Tabla: letras que se asignaban cada año</h2>
<p>La tabla indica, para enero de cada año, por qué combinación iban aproximadamente las matrículas nuevas. Está calculada con los mismos puntos de referencia que nuestra calculadora, interpolando entre ellos, así que puede desviarse algunas semanas.</p>
{_tabla_matriculas()}
<p>Ejemplo: una placa con las letras <strong>JBB</strong> se asignó hacia finales de 2014, porque está entre la combinación de enero de 2014 y la de enero de 2015.</p>

<h2>Cuándo la matrícula no dice la edad del coche</h2>
<ul class="check">
<li><strong>Coches importados:</strong> al matricularse en España reciben una placa nueva, aunque el coche tenga años. La fecha de la placa es la de su llegada, no la de fabricación.</li>
<li><strong>Rematriculaciones:</strong> si un vehículo vuelve a matricularse, la placa actual no refleja su primera matriculación.</li>
<li><strong>Otras placas:</strong> los ciclomotores llevan una C delante, los vehículos históricos una H y los de alquiler, remolques o diplomáticos tienen series propias. La tabla solo vale para las placas ordinarias.</li>
</ul>
<p>Para trámites (ITV, distintivo ambiental, impuestos, compraventa) la fecha que cuenta es la de <strong>primera matriculación</strong> que aparece en el permiso de circulación o en el informe del vehículo de la DGT.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo saber el año exacto de un coche por la matrícula?</h3>
<p>Solo de forma aproximada, y únicamente si la placa es la primera que tuvo. El dato exacto está en el permiso de circulación o en el informe de vehículo de la DGT.</p>
<h3>¿La matrícula decide cuándo pasa la ITV?</h3>
<p>No. La ITV se calcula desde la fecha de primera matriculación, no desde las letras de la placa.</p>
<h3>¿Y la etiqueta ambiental?</h3>
<p>Depende del combustible, de la norma Euro y de la fecha de matriculación. Se consulta por matrícula en la web de la DGT.</p>
""",
    ),
    Guia(
        slug="tabla-equivalencias-neumaticos",
        publicada="2026-12-19",
        titulo="Tabla de equivalencias de neumáticos: medidas parecidas a las más comunes",
        descripcion=(
            "Medidas de neumático con casi el mismo diámetro que 205/55 R16, 225/45 R17, 195/65 R15 y otras "
            "medidas habituales, calculadas con el criterio del ±3 % de la ITV."
        ),
        entradilla=(
            "Si buscas otra medida para tu coche, el primer filtro es el diámetro exterior. Esta tabla reúne, "
            "para las medidas más montadas en España, las alternativas cuyo diámetro se separa menos de un "
            "1,5 %, la mitad del margen que se admite."
        ),
        calculadora=("Comprobar mi medida en la calculadora", "/calculadora-equivalencia-neumaticos.html"),
        cuerpo=f"""
<h2>Cómo leer la tabla</h2>
<p>Para cada medida de la ficha técnica calculamos su diámetro exterior (llanta más dos veces la altura del flanco) y buscamos medidas con anchos cercanos, perfiles habituales y llantas de una pulgada menos, igual o una más. Solo mostramos las que se separan <strong>menos de un 1,5 %</strong>: dejan margen frente al límite del ±3 % y el velocímetro apenas varía.</p>
{_tabla_neumaticos()}
<p>La cifra entre paréntesis es la diferencia de diámetro respecto a la medida original. Un valor positivo significa una rueda algo más grande: el coche irá un poco más rápido de lo que marca el cuadro.</p>

<h2>Antes de comprar: tres comprobaciones</h2>
<ol class="check">
<li><strong>Índice de carga y código de velocidad</strong> iguales o superiores a los de la ficha técnica. La tabla no los comprueba.</li>
<li><strong>Llanta:</strong> si cambia el diámetro de la llanta, necesitas otras llantas, y el ancho y el bombín deben ser adecuados para el coche.</li>
<li><strong>Espacio en el paso de rueda:</strong> un neumático más ancho puede rozar al girar o con el coche cargado.</li>
</ol>
<p>Si la medida que quieres ya figura en la ficha técnica o en el certificado de conformidad, no hay nada que justificar. En caso de duda, pregunta en tu estación ITV antes de montar. Lo explicamos con más detalle en la guía de <a href="/guias/neumaticos-equivalentes-itv.html">neumáticos equivalentes en la ITV</a>.</p>

<h2>Presión: lo que cambia con otra medida</h2>
<p>Con otra medida, la presión recomendada puede cambiar. Usa la del fabricante para la medida que montes y compruébala en frío, al menos una vez al mes y antes de un viaje largo.</p>
{_amazon("manometro+presion+neumaticos", "Ver manómetros y compresores de neumáticos en Amazon")}
""",
    ),
    Guia(
        slug="convertir-coche-glp-gnc",
        publicada="2026-12-21",
        titulo="Convertir un coche a GLP o GNC: requisitos, ITV, etiqueta ECO y cuándo compensa",
        descripcion=(
            "Qué coches se pueden pasar a gas, por qué es una reforma que se legaliza en la ITV, cuándo da "
            "derecho a la etiqueta ECO y cómo calcular en cuántos kilómetros se recupera la inversión."
        ),
        entradilla=(
            "Adaptar un coche de gasolina para que funcione también con gas abarata cada kilómetro y, si el "
            "coche cumple ciertas normas de emisiones, permite pasar de la etiqueta C a la ECO. Pero no vale "
            "cualquier coche ni cualquier taller, y la inversión solo se recupera con kilómetros."
        ),
        calculadora=("Calcular si me compensa el GLP", "/comparador-gasolina-diesel-hibrido-electrico.html"),
        fuentes=(
            "Reglamento CEPE/ONU n.º 115 (sistemas de adaptación a GLP y GNC), Reglamentos CEPE/ONU n.º 67 y "
            "n.º 110 (componentes), Manual de Reformas de Vehículos del Ministerio de Industria y clasificación "
            "de distintivos ambientales de la DGT, en sus versiones vigentes"
        ),
        cuerpo="""
<h2>GLP y GNC no son lo mismo</h2>
<div class="table-wrap"><table>
<tr><th>Aspecto</th><th>GLP (autogás)</th><th>GNC (gas natural comprimido)</th></tr>
<tr><td>Qué es</td><td>Mezcla de propano y butano, en estado líquido a baja presión</td><td>Metano a muy alta presión</td></tr>
<tr><td>Depósito</td><td>Suele ir en el hueco de la rueda de repuesto (toroidal) o en el maletero</td><td>Bombonas más grandes y pesadas, normalmente en el maletero o bajo el piso</td></tr>
<tr><td>Gasolineras en España</td><td>Muchas más; es la opción habitual para transformar un coche</td><td>Bastantes menos; más propio de flotas y coches que ya vienen de fábrica con gas</td></tr>
<tr><td>Norma del sistema de adaptación</td><td colspan="2">Reglamento CEPE/ONU n.º 115 (parte I para GLP, parte II para GNC)</td></tr>
<tr><td>Norma de los componentes</td><td>Reglamento CEPE/ONU n.º 67</td><td>Reglamento CEPE/ONU n.º 110</td></tr>
</table></div>
<p>En los dos casos el coche queda <strong>bifuel</strong>: conserva el depósito de gasolina y arranca y puede circular con ella, así que la autonomía total aumenta.</p>

<h2>Qué coches se pueden transformar</h2>
<ul class="check">
<li><strong>Tiene que existir un sistema de adaptación homologado para tu motor</strong> (Reglamento n.º 115). Si no hay kit homologado para ese motor concreto, no hay transformación legal posible.</li>
<li><strong>Gasolina, sobre todo.</strong> Los motores de gasolina son los que mejor se adaptan. Los de inyección directa también tienen kits, pero suelen ser más caros y no existen para todos.</li>
<li><strong>Diésel, en casos concretos.</strong> Existen sistemas de doble combustible para diésel, mucho menos habituales; pregunta al instalador si hay uno homologado para tu motor.</li>
<li><strong>Estado del motor.</strong> Un motor con consumo de aceite, fallos de encendido o válvulas tocadas no es buen candidato: el gas los agrava.</li>
</ul>

<h2>Es una reforma: así se legaliza</h2>
<p>Instalar un sistema de gas es una <strong>reforma de vehículo</strong> recogida en el Manual de Reformas de Vehículos. No basta con montarlo: hay que pasar por la ITV y que se anote en la ficha técnica.</p>
<ol class="check">
<li><strong>Instalación en un taller autorizado</strong>, con el sistema homologado para tu motor.</li>
<li><strong>Documentación del instalador:</strong> el certificado de taller y la documentación del sistema y los componentes que pida el Manual de Reformas para ese código.</li>
<li><strong>Inspección en la ITV</strong> como reforma, con la documentación anterior.</li>
<li><strong>Anotación en la ficha técnica</strong> y, si corresponde, cambio de distintivo ambiental en la DGT.</li>
<li><strong>Aviso a la aseguradora</strong> de la modificación.</li>
</ol>
<p>Circular con una instalación sin legalizar puede costar la ITV desfavorable y dar problemas con el seguro en caso de siniestro.</p>

<h2>Cuándo da la etiqueta ECO</h2>
<p>Según la clasificación de la DGT, los turismos de gasolina adaptados a GLP o GNC obtienen la etiqueta <strong>ECO</strong> si ya cumplían los requisitos de la <strong>etiqueta C</strong>, es decir, si están homologados como <strong>Euro 4, Euro 5 o Euro 6</strong>; en la práctica, la mayoría de los matriculados desde 2006 y algunos anteriores. En los diésel, el requisito equivalente es la Euro 6.</p>
<div class="table-wrap"><table>
<tr><th>Coche antes de transformar</th><th>Tras adaptarlo a gas</th></tr>
<tr><td>Gasolina Euro 4, 5 o 6 (etiqueta C)</td><td>Puede pasar a ECO</td></tr>
<tr><td>Diésel Euro 6 (etiqueta C)</td><td>Puede pasar a ECO</td></tr>
<tr><td>Gasolina anterior a Euro 4 (etiqueta B o sin etiqueta)</td><td>Se puede transformar, pero no gana la etiqueta ECO</td></tr>
</table></div>
<p>La etiqueta se consulta por matrícula en la web de la DGT una vez anotada la reforma. Si el motivo de la transformación es entrar en una zona de bajas emisiones, comprueba primero que tu coche cumple la norma Euro necesaria: lo verás en la ficha técnica o en el certificado de conformidad. Lo explicamos en la calculadora de <a href="/calculadora-caballos-fiscales.html">etiqueta y caballos fiscales</a>.</p>

<h2>Cuándo compensa: la cuenta de los kilómetros</h2>
<p>La transformación se paga una vez; el ahorro llega con cada kilómetro. Para saber cuándo se recupera:</p>
<p class="formula">Kilómetros para recuperar la inversión = coste de la transformación ÷ ahorro por kilómetro</p>
<p class="formula">Ahorro por kilómetro = (consumo de gasolina × precio de la gasolina − consumo de GLP × precio del GLP) ÷ 100</p>
<p>Ten en cuenta que un motor a gas gasta más litros que con gasolina (el GLP tiene menos energía por litro), así que el ahorro real es menor que la simple diferencia de precio en el surtidor. Usa los precios actuales de tu zona y el consumo que te indique el instalador para tu coche.</p>
<p><strong>Ejemplo con cifras redondas:</strong> si con gasolina gastas 7 l/100 km a 1,60 €/l (11,20 € cada 100 km) y con GLP 8,5 l/100 km a 0,90 €/l (7,65 € cada 100 km), ahorras 3,55 € cada 100 km. Una transformación de 1.800 € se recuperaría en unos 50.700 km: algo más de tres años haciendo 15.000 km al año. Son cifras de ejemplo, no precios actuales: haz la cuenta con los tuyos en la calculadora.</p>
<ul class="check">
<li><strong>Compensa más</strong> si haces muchos kilómetros al año, vas a quedarte el coche varios años o necesitas la etiqueta ECO para entrar en una zona de bajas emisiones.</li>
<li><strong>Compensa menos</strong> si haces pocos kilómetros, el coche es muy antiguo o tienes poca oferta de GLP cerca.</li>
</ul>

<h2>Lo que cambia en el día a día</h2>
<ul class="check">
<li><strong>Maletero o rueda de repuesto:</strong> el depósito suele ocupar el hueco de la rueda; quedarás con un kit antipinchazos.</li>
<li><strong>Mantenimiento propio del sistema de gas:</strong> filtros y revisiones según el instalador.</li>
<li><strong>Aparcamientos:</strong> algunos aparcamientos subterráneos limitan la entrada a vehículos de gas; mira la señalización.</li>
<li><strong>Repostaje:</strong> el GLP no está en todas las gasolineras, y el GNC en muchas menos. Busca las de tu ruta habitual antes de decidir.</li>
</ul>

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo instalarlo yo o en cualquier taller?</h3>
<p>No. Debe hacerlo un taller autorizado, con un sistema homologado para tu motor, y la reforma se legaliza en la ITV.</p>
<h3>¿Pierdo la garantía del fabricante?</h3>
<p>Depende del fabricante y de la garantía que ofrezca el instalador sobre su trabajo. Consúltalo antes, sobre todo en coches recientes.</p>
<h3>¿Cambia el impuesto de circulación?</h3>
<p>Algunos ayuntamientos bonifican el IVTM según el combustible o la etiqueta. Depende de la ordenanza de cada municipio.</p>
""",
    ),
    Guia(
        slug="que-neumaticos-lleva-mi-coche",
        publicada="2026-12-22",
        titulo="Qué neumáticos lleva mi coche: dónde mirar la medida y cómo leerla",
        descripcion=(
            "Cómo saber la medida de neumáticos de tu coche: ficha técnica (código L.2), pegatina de la puerta "
            "y flanco del neumático. Con tablas de índice de carga y código de velocidad."
        ),
        entradilla=(
            "La medida que manda es la de la ficha técnica, no la que lleva puesta el coche: puede que un dueño "
            "anterior la cambiara. Te explicamos dónde encontrarla, qué significa cada número y qué tienes que "
            "respetar al comprar neumáticos nuevos."
        ),
        calculadora=("Comprobar si otra medida es equivalente", "/calculadora-equivalencia-neumaticos.html"),
        fuentes=(
            "Real Decreto 750/2010 y apéndice de la DGT sobre los códigos de la ficha técnica (L.2, dimensiones de los "
            "neumáticos); Real Decreto 920/2017, anexo I, apartado 5.2.3 (neumáticos en la ITV); Reglamento CEPE/ONU "
            "n.º 30 (marcado, índices de carga y códigos de velocidad)"
        ),
        cuerpo=f"""
<h2>Dónde mirar, por orden de fiabilidad</h2>
<ol class="check">
<li><strong>Ficha técnica (tarjeta ITV), código L.2.</strong> Recoge las dimensiones de los neumáticos con su índice de carga y su código de velocidad mínimos. Es la referencia que usa la ITV.</li>
<li><strong>Observaciones de la ficha técnica.</strong> Muchos coches admiten más de una medida, y las alternativas suelen anotarse ahí. Si la que quieres aparece, puedes montarla sin más trámite.</li>
<li><strong>Pegatina de presiones.</strong> Suele estar en el marco de la puerta del conductor o en la tapa del depósito. Indica las medidas de fábrica y la presión de cada eje, con el coche vacío y cargado.</li>
<li><strong>Manual del coche.</strong> Útil para la presión, la rueda de repuesto y el uso de cadenas.</li>
<li><strong>Flanco del neumático.</strong> Dice lo que el coche lleva ahora, que no siempre es lo que debería llevar.</li>
</ol>
<p>Buscar solo por marca y modelo no basta: un mismo coche puede salir de fábrica con dos o tres medidas según el motor y el acabado. Un buscador por modelo orienta, pero confirma siempre el resultado con tu ficha.</p>

<h2>Cómo leer la medida: 205/55 R16 91V</h2>
<div class="table-wrap"><table>
<tr><th>Parte</th><th>Qué significa</th></tr>
<tr><td><strong>205</strong></td><td>Anchura nominal del neumático, en milímetros</td></tr>
<tr><td><strong>55</strong></td><td>Perfil: la altura del flanco es el 55 % de la anchura</td></tr>
<tr><td><strong>R</strong></td><td>Construcción radial, la de casi todos los turismos</td></tr>
<tr><td><strong>16</strong></td><td>Diámetro de la llanta, en pulgadas</td></tr>
<tr><td><strong>91</strong></td><td>Índice de carga: 615 kg por neumático</td></tr>
<tr><td><strong>V</strong></td><td>Código de velocidad: hasta 240 km/h</td></tr>
</table></div>
<p>Si además lees <strong>XL</strong> o <em>Extra Load</em>, es un neumático reforzado: con la misma medida soporta más peso, a una presión mayor. Si tu ficha pide un índice que solo existe en versión reforzada, tendrás que comprarla así.</p>

<h2>Índice de carga: cuántos kilos aguanta</h2>
<div class="table-wrap"><table>
<tr><th>Índice</th><th>Kilos por neumático</th><th>Índice</th><th>Kilos por neumático</th></tr>
<tr><td>82</td><td>475</td><td>94</td><td>670</td></tr>
<tr><td>84</td><td>500</td><td>95</td><td>690</td></tr>
<tr><td>86</td><td>530</td><td>97</td><td>730</td></tr>
<tr><td>88</td><td>560</td><td>98</td><td>750</td></tr>
<tr><td>91</td><td>615</td><td>100</td><td>800</td></tr>
<tr><td>92</td><td>630</td><td>103</td><td>875</td></tr>
</table></div>

<h2>Código de velocidad</h2>
<div class="table-wrap"><table>
<tr><th>Letra</th><th>Velocidad máxima</th><th>Letra</th><th>Velocidad máxima</th></tr>
<tr><td>Q</td><td>160 km/h</td><td>V</td><td>240 km/h</td></tr>
<tr><td>S</td><td>180 km/h</td><td>W</td><td>270 km/h</td></tr>
<tr><td>T</td><td>190 km/h</td><td>Y</td><td>300 km/h</td></tr>
<tr><td>H</td><td>210 km/h</td><td></td><td></td></tr>
</table></div>
<p>La H va entre la T y la V, fuera del orden alfabético: es un despiste habitual al comparar neumáticos. En carga y en velocidad puedes montar un valor igual o superior al de la ficha, nunca inferior.</p>

<h2>La fecha de fabricación</h2>
<p>Al final del código <strong>DOT</strong> del flanco hay cuatro cifras: las dos primeras son la semana y las dos últimas, el año. <strong>2325</strong> significa semana 23 de 2025. Míralo si compras neumáticos de segunda mano o un coche con pocos kilómetros: la goma envejece aunque quede dibujo.</p>

<h2>Lo que revisan en la ITV</h2>
<ul class="check">
<li>Que la medida, el índice de carga y el código de velocidad correspondan a la ficha o sean equivalentes.</li>
<li>Que los dos neumáticos de un mismo eje sean del mismo tamaño y construcción.</li>
<li>Que no haya cortes, deformaciones ni cables a la vista, y que el dibujo llegue al mínimo de 1,6 mm.</li>
<li>Que el neumático no roce con otras piezas y esté bien montado.</li>
<li>Que el sistema de control de presión, si el coche lo lleva, funcione.</li>
</ul>

<h2>¿Y si el coche lleva otra medida?</h2>
<p>Si acabas de comprar un coche usado y el flanco no coincide con la ficha, no tiene por qué ser ilegal. Compara las dos medidas en la <a href="/calculadora-equivalencia-neumaticos.html">calculadora de equivalencias</a>: si el diámetro se separa menos de un 3 % y los índices son iguales o superiores, puede ser un neumático equivalente. Tienes los requisitos completos en la guía de <a href="/guias/neumaticos-equivalentes-itv.html">neumáticos equivalentes en la ITV</a> y ejemplos ya calculados en la <a href="/guias/tabla-equivalencias-neumaticos.html">tabla de equivalencias</a>.</p>

<h2>La presión correcta</h2>
<p>Usa la de la pegatina o el manual, no la cifra «MAX» del flanco: esa es el límite del neumático, no la recomendada para tu coche. Mídela en frío, al menos una vez al mes y antes de un viaje con carga.</p>
{_amazon("inflador+portatil+coche+manometro+digital", "Ver infladores portátiles con manómetro en Amazon")}

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo saber la medida por la matrícula?</h3>
<p>Algunas tiendas permiten buscar por matrícula y proponen medidas para esa versión del coche. Sirve como pista; antes de pagar, compáralas con el código L.2 de tu ficha.</p>
<h3>¿Pueden ser distintos los neumáticos delanteros y traseros?</h3>
<p>Entre ejes, sí: algunos coches llevan de fábrica medidas distintas delante y detrás. Lo que no puede cambiar es el tamaño dentro del mismo eje.</p>
<h3>¿Tengo que cambiar los cuatro a la vez?</h3>
<p>No es obligatorio, pero cámbialos al menos por parejas del mismo eje. En un coche con tracción total, consulta el manual: algunos fabricantes limitan la diferencia de desgaste entre ejes.</p>
""",
    ),
    Guia(
        slug="leer-codigo-averia-obd2",
        publicada="2026-12-22",
        titulo="Cómo leer un código de avería OBD2: qué significa cada letra y qué hacer después",
        descripcion=(
            "Dónde está el conector OBD2, cómo leer un código como P0420 paso a paso, qué lector necesitas y por "
            "qué no conviene borrar los códigos justo antes de la ITV."
        ),
        entradilla=(
            "Se enciende el testigo del motor y el coche parece ir bien. Con un lector sencillo puedes saber qué "
            "ha registrado la centralita antes de ir al taller. El código no te dice qué pieza cambiar, pero sí "
            "por dónde empezar a mirar."
        ),
        calculadora=("Consultar un código frecuente", "/codigos-averia-obd2.html"),
        fuentes=(
            "Directiva 98/69/CE (diagnóstico a bordo en turismos); normas ISO 15031-6 y SAE J2012 (estructura de los "
            "códigos de avería); Real Decreto 920/2017, anexo I, apartado 8.2 (lectura del diagnóstico a bordo en la "
            "ITV) y AECA-ITV"
        ),
        cuerpo=f"""
<h2>Primero, el testigo: ¿puedo seguir circulando?</h2>
<div class="table-wrap"><table>
<tr><th>Lo que ves</th><th>Qué hacer</th></tr>
<tr><td>Testigo del motor <strong>fijo</strong>, el coche va normal</td><td>Puedes conducir con suavidad, pero lee el código y revísalo pronto</td></tr>
<tr><td>Testigo del motor <strong>parpadeando</strong></td><td>Suele indicar fallos de encendido que pueden dañar el catalizador: reduce la marcha y para en cuanto sea seguro</td></tr>
<tr><td>Testigo <strong>rojo</strong> de aceite o de temperatura</td><td>Para en un lugar seguro y apaga el motor. No sigas para leer el código</td></tr>
<tr><td>Pérdida de potencia, humo, olor a quemado o ruidos</td><td>No sigas circulando: llama a la asistencia</td></tr>
</table></div>
<p>El significado exacto de cada testigo está en el manual de tu coche.</p>

<h2>¿Tiene mi coche conector OBD2?</h2>
<p>En Europa, el sistema se llama EOBD y llegó con la Directiva 98/69/CE. Como regla práctica, lo llevan los turismos de <strong>gasolina desde 2001</strong> y los <strong>diésel desde 2004</strong>. Algunos modelos anteriores tienen el mismo conector, pero no siempre responden a un lector genérico.</p>
<p>Es una toma de 16 contactos con forma de trapecio. Suele estar bajo el volante, a veces detrás de una tapa, junto a la caja de fusibles o en la consola central.</p>

<h2>Leer el código paso a paso</h2>
<ol class="check">
<li>Aparca, apaga el motor y enchufa el lector en la toma.</li>
<li>Pon el contacto. Muchos lectores funcionan sin arrancar el motor.</li>
<li>Elige la lectura de códigos (<em>Read codes</em> o DTC).</li>
<li><strong>Apunta todos los códigos</strong>, también los pendientes, y los datos congelados (<em>freeze frame</em>) si aparecen: guardan la temperatura, las revoluciones y la velocidad en el momento del fallo.</li>
<li>Quita el contacto y desenchufa el lector.</li>
</ol>
<p>No consultes el lector ni el móvil mientras conduces. Y no dejes un adaptador enchufado siempre: puede gastar batería y, si es inalámbrico, deja abierto un acceso al coche.</p>

<h2>Qué significa cada carácter</h2>
<p>Un código tiene una letra y cuatro caracteres. Tomemos <strong>P0420</strong>:</p>
<div class="table-wrap"><table>
<tr><th>Posición</th><th>En P0420</th><th>Opciones</th></tr>
<tr><td>1.ª: sistema</td><td><strong>P</strong>, motor y transmisión</td><td>P (motor y transmisión), B (carrocería), C (chasis: ABS, dirección), U (red de comunicación)</td></tr>
<tr><td>2.ª: tipo</td><td><strong>0</strong>, genérico</td><td>En los P: 0 y 2 son comunes a todas las marcas, 1 es propio del fabricante y 3 se reparte entre ambos</td></tr>
<tr><td>3.ª: zona</td><td><strong>4</strong>, control de emisiones</td><td>1 y 2: aire y combustible; 3: encendido; 4: emisiones; 5: velocidad y ralentí; 6: centralita; 7, 8 y 9: transmisión</td></tr>
<tr><td>4.ª y 5.ª: fallo</td><td><strong>20</strong></td><td>El fallo concreto: aquí, eficiencia del catalizador por debajo del umbral</td></tr>
</table></div>
<p>Los que empiezan por <strong>P1</strong> cambian de una marca a otra. Búscalos junto a la marca, el modelo y el motor, porque el mismo número puede significar cosas distintas.</p>

<h2>Códigos frecuentes y qué comprobar primero</h2>
<div class="table-wrap"><table>
<tr><th>Código</th><th>Qué detecta</th><th>Por dónde empezar</th></tr>
<tr><td><strong>P0171</strong></td><td>Mezcla pobre (banco 1)</td><td>Entradas de aire, caudalímetro y presión de combustible</td></tr>
<tr><td><strong>P0300</strong></td><td>Fallos de encendido en varios cilindros</td><td>Bujías, bobinas, inyección y compresión</td></tr>
<tr><td><strong>P0401</strong></td><td>Caudal insuficiente de la EGR</td><td>Conductos, válvula, sensores y cableado</td></tr>
<tr><td><strong>P0420</strong></td><td>Eficiencia baja del catalizador</td><td>Fugas de escape, sondas lambda y fallos de encendido, antes que el catalizador</td></tr>
<tr><td><strong>P2002</strong></td><td>Eficiencia baja del filtro de partículas</td><td>Sensor de presión diferencial, fugas y condiciones de regeneración</td></tr>
<tr><td><strong>P0299</strong></td><td>Presión del turbo por debajo de lo esperado</td><td>Manguitos, fugas y control del turbo</td></tr>
</table></div>

<h2>El error más caro: cambiar la pieza que nombra el código</h2>
<p>La centralita detecta un valor fuera de rango, no una pieza rota. Un código de la sonda lambda puede venir de la sonda, de su cableado o de una fuga de escape que altera la lectura. Antes de comprar nada, busca el síntoma, revisa conectores y manguitos, y pide un diagnóstico si no lo ves claro. Mira <a href="/guias/cuanto-cuestan-recambios-coche.html">cuánto cuesta cada recambio</a> y, si al final toca cambiar una pieza cara, compara en la calculadora de <a href="/pieza-desguace-o-nueva.html">desguace o recambio nuevo</a>.</p>

<h2>Borrar códigos y pasar la ITV</h2>
<p>En los turismos <strong>Euro 5 y Euro 6</strong>, la estación también lee el sistema de diagnóstico a bordo. Una avería en el control de emisiones puede suponer un defecto grave y una inspección desfavorable.</p>
<p>Borrar los códigos la víspera no arregla nada. El fallo vuelve si la causa sigue ahí y, además, el borrado reinicia los autodiagnósticos del coche, que necesitan varios trayectos para completarse; el lector de la estación puede verlo. Lo sensato es reparar, borrar, circular unos días con normalidad y volver a leer. Repasa el resto de puntos en la <a href="/revision-pre-itv.html">lista pre-ITV</a>.</p>

<h2>Qué lector necesitas</h2>
<ul class="check">
<li><strong>Lector con pantalla:</strong> lee y borra códigos sin móvil ni aplicaciones. Es lo más sencillo para tener en casa.</li>
<li><strong>Adaptador Bluetooth o wifi:</strong> funciona con una aplicación y muestra datos en directo. Comprueba que sea compatible con tu teléfono; con iPhone, muchos adaptadores Bluetooth clásicos no sirven.</li>
<li><strong>Equipo multisistema:</strong> más caro. Hace falta para ABS, airbag o códigos propios de la marca, que un lector básico no suele leer.</li>
</ul>
<p>Antes de comprar, confirma que admite tu marca, motor y año.</p>
{_amazon("lector+obd2+coche", "Ver lectores OBD2 en Amazon")}

<h2>Preguntas frecuentes</h2>
<h3>¿Un coche eléctrico tiene códigos OBD2?</h3>
<p>Guarda averías, pero la norma EOBD se pensó para las emisiones de motores de combustión. Un lector genérico puede no mostrar nada útil: necesitarás uno compatible con ese modelo.</p>
<h3>¿Y si el testigo se apaga solo?</h3>
<p>El fallo puede ser intermitente. El código suele quedar guardado un tiempo, así que léelo igualmente.</p>
<h3>¿Puedo leerlo gratis?</h3>
<p>Algunos talleres y tiendas de recambios hacen una lectura básica gratis o a bajo precio. Pregunta antes si incluye el diagnóstico o solo la lectura del código.</p>
""",
    ),
    Guia(
        slug="cuanto-cuestan-recambios-coche",
        publicada="2026-12-25",
        revisada="2026-12-27",
        titulo="Cuánto cuestan los recambios del coche: precios de más de 30 piezas",
        descripcion=(
            "Precio central y horquilla habitual de filtros, frenos, amortiguadores, embrague, alternador y más, "
            "sacados de un catálogo real y renovados cada día, con cuentas de taller."
        ),
        entradilla=(
            "¿Es caro lo que te piden por cambiar el alternador? Para saberlo hay que separar la pieza de la mano de "
            "obra. Aquí tienes lo que cuesta cada recambio en una tienda, cuánto sube al montarlo y qué te tiene que "
            "poner por escrito el taller."
        ),
        calculadora=("Comparar una pieza nueva con una de desguace", "/pieza-desguace-o-nueva.html"),
        fuentes=(
            "Catálogo de AUTODOC España, tratado a diario por AutoCalc; estudio de GiPA para Ganvam sobre el precio de la "
            "mano de obra (junio de 2026); OCU, encuesta de talleres (28 de abril de 2026); Real Decreto 1457/1986, "
            "artículos 9, 14, 15 y 16; Reglamento (UE) 461/2010, prorrogado por el Reglamento (UE) 2023/822; "
            "Ayuntamiento de Madrid, derechos en los talleres"
        ),
        cuerpo=f"""
<h2>De dónde salen estos precios</h2>
<p>Cada noche leemos el catálogo de AUTODOC{_texto_catalogo()} y agrupamos las piezas por familia. De cada una damos dos datos:</p>
<ul class="check">
<li><strong>Precio central:</strong> la mitad de las referencias cuesta menos y la otra mitad, más. Representa mejor lo normal que una media, que se dispara con cuatro piezas de lujo.</li>
<li><strong>Lo habitual:</strong> la horquilla en la que cae la mitad de las referencias, sin el cuarto más barato ni el más caro.</li>
</ul>
<p>Son precios de venta por internet, sin el envío. La pieza de tu coche puede quedar fuera: un utilitario tira hacia abajo y un todoterreno o un premium, hacia arriba. Los enlaces de las tablas llevan a AUTODOC y son de afiliado: si compras, la tienda puede pagarnos una comisión y a ti te cuesta lo mismo.</p>

<h2>Mantenimiento</h2>
{_tabla_recambios(
    ("Filtro de aceite", "Filtro de aceite", "filtro de aceite"),
    ("Filtro de aire", "Filtro de aire", "filtro de aire"),
    ("Filtro de habitáculo", "Filtro de habitáculo", "filtro de habitáculo"),
    ("Filtro de combustible", "Filtro de combustible", "filtro de combustible"),
    ("Bujías", "Bujías", "bujías"),
    ("Escobillas", "Escobillas limpiaparabrisas", "escobillas limpiaparabrisas"),
    ("Correa auxiliar", "Correa de alternador", "correa de alternador"),
)}
<p>Las bujías se suelen vender sueltas: un motor de cuatro cilindros lleva cuatro, y algunos, ocho.</p>

<h2>Frenos, suspensión y dirección</h2>
{_tabla_recambios(
    ("Pastillas de freno", "Pastillas de freno", "pastillas de freno"),
    ("Disco de freno", "Discos de freno", "discos de freno"),
    ("Pinza de freno", "Pinza de freno", "pinza de freno"),
    ("Zapatas de freno", "Zapatas de freno", "zapatas de freno"),
    ("Tambor de freno", "Tambor de freno", "tambor de freno"),
    ("Bombín de freno", "Bombín de freno", "bombín de freno"),
    ("Latiguillo de freno", "Latiguillos de freno", "latiguillos de freno"),
    ("Cable del freno de mano", "Cable de freno de mano", "cable de freno de mano"),
    ("Sensor ABS", "Sensor ABS", "sensor abs"),
    ("Amortiguador", "Amortiguadores", "amortiguadores"),
    ("Copela", "Copela de amortiguador", "copela de amortiguador"),
    ("Muelle", "Muelles", "muelles suspensión"),
    ("Brazo de suspensión", "Brazo de suspensión", "brazo de suspensión"),
    ("Bieleta", "Bieleta de suspensión", "bieleta de suspensión"),
    ("Silentblock del brazo", "Silentblock de brazo de suspensión", "silentblock brazo de suspensión"),
    ("Rótula de suspensión", "Rótula de suspensión", "rótula de suspensión"),
    ("Rótula de dirección", "Rótula de dirección", "rótula de dirección"),
    ("Rótula axial", "Rótula axial de dirección", "rótula axial"),
    ("Rodamiento de rueda", "Rodamiento de rueda", "rodamiento de rueda"),
    ("Palier", "Palier", "palier"),
    ("Junta homocinética", "Junta homocinética", "junta homocinética"),
)}
<p>Los discos, los amortiguadores y los muelles se cambian <strong>por parejas</strong>, los dos del mismo eje. Mira si el precio es por unidad o por juego antes de comparar.</p>

<h2>Motor, embrague y refrigeración</h2>
{_tabla_recambios(
    ("Kit de distribución con bomba de agua", "Kit de distribución con bomba de agua", "kit de distribución con bomba de agua"),
    ("Correa de distribución sola", "Correa de distribución", "correa de distribución"),
    ("Cadena de distribución", "Cadena de distribución", "cadena de distribución"),
    ("Kit de embrague", "Kit de embrague", "kit de embrague"),
    ("Soporte de motor", "Soporte de motor", "soporte de motor"),
    ("Bomba de agua", "Bomba de agua", "bomba de agua"),
    ("Termostato", "Termostato refrigerante", "termostato"),
    ("Radiador", "Radiador", "radiador motor"),
    ("Bomba de combustible", "Bomba de combustible", "bomba de combustible"),
)}
<p>En el embrague, comprueba si el kit trae el volante bimasa: es lo que explica buena parte de la diferencia entre unos y otros.</p>

<h2>Eléctrica, sensores y climatización</h2>
{_tabla_recambios(
    ("Alternador", "Alternador", "alternador"),
    ("Motor de arranque", "Motor de arranque", "motor de arranque"),
    ("Bobina de encendido", "Bobina", "bobina de encendido"),
    ("Calentador diésel", "Bujías de precalentamiento", "bujías de precalentamiento"),
    ("Sonda lambda", "Sonda lambda (NOx, O2)", "sonda lambda"),
    ("Caudalímetro", "Caudalímetro", "caudalímetro"),
    ("Compresor de aire acondicionado", "Compresor de aire acondicionado", "compresor aire acondicionado"),
    ("Condensador de aire acondicionado", "Condensador de aire acondicionado", "condensador aire acondicionado"),
    ("Ventilador del habitáculo", "Ventilador de habitáculo", "ventilador habitáculo"),
    ("Radiador de calefacción", "Radiador de calefacción", "radiador de calefacción"),
    ("Motor del limpiaparabrisas", "Motor del limpiaparabrisas", "motor limpiaparabrisas"),
    ("Faro antiniebla", "Faros antiniebla", "faros antiniebla"),
    ("Amortiguador del maletero", "Amortiguador de maletero", "amortiguador maletero"),
)}

<h2>Escape y anticontaminación</h2>
{_tabla_recambios(
    ("Silenciador trasero", "Silencioso", "silenciador"),
    ("Válvula EGR", "Válvula EGR", "válvula egr"),
    ("Catalizador", "Catalizador", "catalizador"),
    ("Filtro de partículas", "Filtro de partículas (FAP)", "filtro de partículas"),
)}
<p>Antes de cambiar una de estas, asegúrate de que es la culpable: una fuga de escape o un sensor dan el mismo aviso por mucho menos dinero. Te lo contamos en <a href="/guias/leer-codigo-averia-obd2.html">cómo leer un código de avería</a>.</p>

<h2>De la pieza a la factura: cuánto sube al montarla</h2>
<p>Un estudio de GiPA para Ganvam de junio de 2026 sitúa la hora de mano de obra en unos {TARIFA_INDEPENDIENTE} € en el taller independiente y {TARIFA_OFICIAL} € en el oficial. Con esas tarifas, la cuenta queda así:</p>
{_tabla_montaje("alternador", "radiador", "egr", "distribucion", "embrague")}
<p>Las horas son orientativas y cambian mucho de un motor a otro. El total incluye el líquido o los consumibles que suelen ir con la pieza, redondeado a 5 €. El estudio no aclara si las tarifas llevan IVA, así que pregunta siempre por el precio final.</p>
<p>Es normal que el taller cobre la pieza algo más cara que una tienda de internet: la busca, responde de ella y se la queda si no encaja. Lo que no es normal es que no quiera decirte qué pieza es.</p>

<h2>Cómo comparar dos presupuestos</h2>
<ol class="check">
<li><strong>Pide la marca y la referencia</strong> de cada pieza. Con ellas miras su precio en un minuto.</li>
<li><strong>Separa piezas, horas e IVA.</strong> Dos presupuestos con el mismo total pueden esconder una pieza buena con pocas horas, o al revés.</li>
<li><strong>Pregunta si la pieza es original o equivalente.</strong> Algunas equivalentes salen de la misma empresa que surte a la marca, sin su logotipo.</li>
<li><strong>Comprueba qué más entra:</strong> alineado, purga de frenos, carga de gas, líquidos y reciclaje.</li>
</ol>

<h2>Lo que el taller te debe por ley</h2>
<div class="table-wrap"><table>
<tr><th>Derecho</th><th>Qué significa</th></tr>
<tr><td>Presupuesto por escrito</td><td>Vale 12 días hábiles como mínimo. Si no lo aceptas, solo pueden cobrarte lo que costó hacerlo</td></tr>
<tr><td>Avisarte de lo que aparezca</td><td>Si encuentran otra avería, te lo dicen con su precio y no la reparan sin tu permiso</td></tr>
<tr><td>Piezas nuevas</td><td>Las usadas o reconstruidas necesitan tu conformidad por escrito. En frenos, suspensión y dirección no se pueden montar usadas</td></tr>
<tr><td>Las piezas viejas</td><td>Puedes pedir que te las den: es la forma de ver que las han cambiado</td></tr>
<tr><td>Factura con detalle</td><td>Operaciones, piezas, horas y precio de la hora, por separado</td></tr>
<tr><td>Garantía</td><td>3 meses o 2.000 km para la reparación, lo que llegue antes. Si la pieza tiene más plazo, manda el de la pieza</td></tr>
</table></div>

<h2>Lo que puedes cambiar en casa</h2>
<p>El filtro de habitáculo, el de aire y las escobillas no necesitan elevador y, en muchos coches, ni herramientas. Es donde más se nota la diferencia: la pieza cuesta poco y casi todo lo que pagas en el taller es el rato. Mira en el manual cómo se saca cada uno y compra por marca, modelo, motor y año.</p>
{_amazon("filtro+habitaculo+coche+carbon+activo", "Ver filtros de habitáculo en Amazon")}
<p>Los frenos, la suspensión, la dirección y el airbag, mejor en un taller: un fallo ahí no te deja tirado, te deja sin control del coche.</p>
{_tienda("norauto", "https://www.norauto.es/e/cita-taller.html", "Pedir cita en un taller Norauto")}

<h2>Preguntas frecuentes</h2>
<h3>¿Puedo llevar yo la pieza al taller?</h3>
<p>Pregúntalo antes. Algunos la montan y otros prefieren poner la suya, porque si la que llevas falla responden de su trabajo, pero no de la pieza. Si la compras tú, guarda la factura: una pieza nueva tiene tres años de garantía legal.</p>
<h3>¿Cómo sé que la pieza es la de mi coche?</h3>
<p>Por el número de bastidor o por la referencia grabada en la pieza vieja. El modelo y el año no bastan: un mismo coche puede llevar dos frenos distintos según el motor.</p>
<h3>¿Pierdo la garantía del coche si no voy al taller oficial?</h3>
<p>No por ese motivo. El Reglamento (UE) 461/2010, en vigor hasta mayo de 2028, permite hacer el mantenimiento en un taller independiente si se sigue el plan de la marca y se usan piezas de calidad equivalente. Guarda las facturas. Según la OCU, una revisión cuesta de media 249 € en un taller oficial y unos 200 € en uno multimarca.</p>
<h3>¿Compensa una pieza de desguace?</h3>
<p>En faros, retrovisores, puertas o alternadores, muchas veces sí. Compara las dos opciones, con su montaje, en la calculadora de <a href="/pieza-desguace-o-nueva.html">desguace o recambio nuevo</a>.</p>
""",
    ),
    Guia(
        slug="neumaticos-invierno-all-season-cadenas",
        publicada="2026-12-29",
        titulo="Neumáticos de invierno, all season o cadenas: qué vale ahora en la nieve y qué compensa",
        descripcion=(
            "Qué cambió en 2026: el M+S ya no basta, hace falta el 3PMSF, y en varios tramos de autovía no valen "
            "las cadenas en rojo. Con precios diarios de verano y all season por medida."
        ),
        entradilla=(
            "Para la nieve cuentan los neumáticos con el símbolo 3PMSF, una montaña de tres picos con un copo. Los hay de "
            "invierno y all season. Las cadenas siguen siendo útiles, pero este invierno hay tramos de autovía donde no "
            "te dejan pasar con ellas en estado rojo."
        ),
        calculadora=("Ver precios de mi medida", "/calculadora-equivalencia-neumaticos.html"),
        fuentes=(
            "Orden PJC/528/2026, de 26 de mayo (BOE del 29 de mayo de 2026), que modifica el anexo VII del Reglamento "
            "General de Vehículos; nota de la DGT y el Ministerio del Interior sobre los estados de vialidad (19 de "
            "noviembre de 2026); revista Tráfico y Seguridad Vial "
            "de la DGT (diciembre de 2022 y de 2024); catálogos de Norauto y Neumaticos.es, tratados a diario por AutoCalc"
        ),
        cuerpo=f"""
<h2>Qué te conviene, en una tabla</h2>
<div class="table-wrap"><table>
<tr><th>Si tú…</th><th>Mira primero</th><th>Por qué</th></tr>
<tr><td>Casi nunca ves nieve</td><td>Los neumáticos que llevas y unas cadenas en el maletero</td><td>Es lo que menos cuesta. A cambio, tienes que saber montarlas y no sirven en todos los tramos</td></tr>
<tr><td>Subes a la montaña unas cuantas veces al año</td><td>All season con 3PMSF</td><td>Un solo juego para todo el año y cumples sin parar a poner cadenas</td></tr>
<tr><td>Vives o trabajas donde nieva y hiela a menudo</td><td>Invierno con 3PMSF</td><td>Es el que mejor agarra con frío y nieve. Necesitas otro juego para el verano</td></tr>
</table></div>
<p>Ir con neumáticos de invierno no es obligatorio en toda España ni durante todo el invierno. Lo que hay son restricciones en carreteras y días concretos, y ahí es donde tienes que cumplir.</p>

<h2>El M+S ya no basta: busca la montaña con el copo</h2>
<p>La Orden PJC/528/2026, en vigor desde el 30 de mayo de 2026, define qué es un neumático especial para la nieve. Tiene que llevar en el flanco <strong>las dos marcas</strong>:</p>
<ul class="check">
<li><strong>M+S</strong> (también M&amp;S o M.S). La pone el fabricante por su cuenta.</li>
<li><strong>3PMSF</strong>, el dibujo de una montaña de tres picos con un copo dentro. Indica que el neumático ha superado una prueba de agarre en nieve.</li>
</ul>
<p>En un coche, una furgoneta o una camper de hasta 3.500 kg tienen que llevarlo <strong>las cuatro ruedas</strong> para cumplir con las restricciones por nieve. Poner dos solo en el eje que tira no vale. Fuera de las zonas y los días con restricciones, la orden sí permite tipos distintos en cada eje.</p>
<p><strong>«All season» en el nombre no garantiza nada.</strong> Unos llevan el 3PMSF y otros no. Antes de pagar, búscalo en la ficha del modelo o pregúntalo en la tienda. Si ya los tienes puestos, mira el flanco.</p>

<h2>Los colores de la carretera han cambiado</h2>
<p>El «nivel verde» ya no existe. Desde noviembre de 2026 la DGT usa los mismos colores que los avisos de la AEMET:</p>
<div class="table-wrap"><table>
<tr><th>Estado</th><th>Qué significa</th></tr>
<tr><td><strong>Amarillo</strong> (afectado)</td><td>La circulación empieza a verse afectada</td></tr>
<tr><td><strong>Naranja</strong> (dificultado)</td><td>Hay restricciones y limitaciones</td></tr>
<tr><td><strong>Rojo</strong> (adverso)</td><td>Restricciones más duras que en naranja</td></tr>
<tr><td><strong>Negro</strong> (intransitable)</td><td>Carretera cortada para todos</td></tr>
</table></div>
<p>Lo que puedes hacer en cada momento lo dicen los paneles y las señales. Si la nieve dificulta la circulación en una autopista o autovía, circula por el carril derecho y no adelantes: el izquierdo tiene que quedar libre para las quitanieves y las emergencias.</p>

<h2>Dónde no te sirven las cadenas</h2>
<p>En estos tramos, que encadenan varios túneles, con estado rojo <strong>solo pasan los vehículos con neumáticos de invierno</strong>. Las cadenas están prohibidas:</p>
<div class="table-wrap"><table>
<tr><th>Autovía</th><th>Provincia</th><th>Kilómetros</th></tr>
<tr><td>A-6</td><td>Lugo</td><td>406,3 a 455</td></tr>
<tr><td>A-23</td><td>Huesca</td><td>374,5 a 395,1</td></tr>
<tr><td>A-67</td><td>Cantabria</td><td>135,4 a 175,2</td></tr>
</table></div>
<p>Es la lista de la nota oficial del 19 de noviembre y puede haber cambiado. Antes de salir, mira el mapa de tráfico de la DGT (eTraffic) o llama al 011.</p>

<h2>Cuánto más cuesta un all season</h2>
{_comparativa_temporada()}
<p>Dos avisos para leer bien la tabla. Son las ofertas más baratas, casi siempre de marcas económicas, y no comparan el mismo modelo. Y las tiendas no nos dicen en sus datos si cada neumático lleva el 3PMSF: compruébalo en su ficha. Si no ves tu medida es porque hoy no podemos asegurar cuál es la más barata de cada tipo; búscala en la <a href="/calculadora-equivalencia-neumaticos.html">calculadora de neumáticos</a> o en los <a href="/precio-neumaticos.html">precios por medida</a>.</p>
{_tienda("neumaticoses", "https://www.neumaticos.es/neumaticos/coche/neumaticos-4-estaciones", "Ver neumáticos all season en Neumaticos.es")}

<h2>Y el juego de invierno</h2>
<p>Con dos juegos, cada uno se gasta solo la parte del año que lo usas, así que no pagas el doble de goma. Lo que sí añades es desmontar y montar dos veces al año y un sitio donde guardar cuatro ruedas. Pide ese precio en tu taller antes de decidir: es lo que inclina la balanza.</p>
<p>Los de verano pierden agarre por debajo de 7 °C, según la asociación del sector que cita la revista de la DGT (Afane). Por eso el de invierno también ayuda con asfalto frío y mojado, no solo con nieve. En los meses de calor, vuelve a los de verano.</p>
{_tienda("neumaticoses", "https://www.neumaticos.es/neumaticos/coche/neumaticos-invierno", "Ver neumáticos de invierno en Neumaticos.es")}

<h2>Si eliges cadenas</h2>
<ol class="check">
<li><strong>Mira el manual del coche.</strong> Dice en qué eje van y si caben. Con algunas llantas no hay hueco para cadenas metálicas y necesitas otro tipo.</li>
<li><strong>Cómpralas para tu medida exacta,</strong> la que pone el flanco. Si no la tienes clara, te explicamos <a href="/guias/que-neumaticos-lleva-mi-coche.html">cómo leerla</a>.</li>
<li><strong>Móntalas una vez en casa,</strong> en seco y con luz. En el arcén, de noche y nevando, no es el momento de aprender.</li>
<li><strong>Quítalas en cuanto no haya nieve.</strong> Sobre asfalto limpio están prohibidas, y además se rompen.</li>
</ol>
<p>Lleva en la misma bolsa unos guantes, una linterna y el chaleco. Para montarlas, para donde no estorbes a las quitanieves.</p>
{_amazon("cadenas+nieve+coche", "Ver cadenas de nieve en Amazon")}

<h2>Preguntas frecuentes</h2>
<h3>¿Con neumáticos de invierno tengo que llevar cadenas?</h3>
<p>No para cumplir: con 3PMSF en las cuatro ruedas puedes seguir donde se pidan cadenas. Con la carretera en negro no pasa nadie, lleves lo que lleves.</p>
<h3>¿Un 4x4 se libra?</h3>
<p>No. La orden habla de los neumáticos, no de la tracción. Un 4x4 arranca mejor en la nieve, pero no frena mejor.</p>
<h3>¿Puedo montar un código de velocidad más bajo?</h3>
<p>En un neumático de nieve con las dos marcas, sí, con dos condiciones: que no baje de 160 km/h (letra Q), si tu coche corre más que eso, y que lleves a la vista, dentro del coche, un aviso con la velocidad máxima del neumático. El índice de carga no se puede rebajar.</p>
<h3>¿Y si en la ficha técnica no pone nada de invierno?</h3>
<p>No hace falta. Lo que tiene que coincidir es la medida o ser <a href="/guias/neumaticos-equivalentes-itv.html">equivalente</a>.</p>
<h3>¿Cuánto dibujo tienen que tener?</h3>
<p>El mínimo legal en un coche es de 1,6 mm, también en los de nieve. Con tan poco dibujo apenas agarran en ella, así que no apures.</p>
""",
    ),
)

ESTILO = """
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0}
.wrap{width:min(860px,calc(100% - 32px));margin:auto}
.hero{padding:44px 0 30px}.eyebrow{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;font-weight:800}
h1{font-size:clamp(1.9rem,4.4vw,3rem);margin:.5rem 0 1rem}.lead{font-size:1.1rem;color:#34414a;max-width:760px}
h2{line-height:1.2;letter-spacing:-.02em;margin-top:2.2rem}h3{line-height:1.3;margin-top:1.4rem}
.check{padding-left:1.3rem}.check li{margin:.5rem 0}
table{width:100%;border-collapse:collapse;background:#fffef9;margin:16px 0}th,td{text-align:left;padding:10px 12px;border:1px solid #d5d2c7;vertical-align:top}.table-wrap{overflow-x:auto}
.formula{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;background:#fffef9;border:1px solid #202a31;padding:12px 14px;font-size:.98rem}
.cta{display:inline-block;padding:12px 16px;text-decoration:none;font-weight:800;margin:8px 8px 0 0}
.fuentes{font-size:.85rem;color:#4a5962;margin-top:2.5rem;border-top:1px solid #d5d2c7;padding-top:1rem}
footer{margin-top:46px;color:#cbd5e1;padding:26px 0;font-size:.9rem}footer a{color:#fff}
.card time{display:block;font-size:.82rem;color:#5a6670}
.lista-guias{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));margin:24px 0}
.lista-guias a{display:block;padding:18px;text-decoration:none;color:inherit}.lista-guias strong{display:block;font-size:1.05rem;margin-bottom:6px}
"""


def _pagina(titulo: str, descripcion: str, url: str, cuerpo: str, dominio: str, verificacion: str,
            tipo: str = "article", medir: bool = False, script_anuncios: str = "",
            robots: str = "index,follow,max-image-preview:large") -> str:
    meta_verif = (f'<meta name="google-site-verification" content="{escape(verificacion, quote=True)}">'
                  if verificacion else "")
    # Solo las guías miden visitas y clics; las páginas legales no cargan analítica.
    configurar = f" · {BOTON_CONFIGURAR}" if medir else ""
    aviso = aviso_consentimiento(dominio) if medir else ""
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} | AutoCalc España</title>
<meta name="description" content="{escape(descripcion, quote=True)}">
<link rel="canonical" href="{escape(url, quote=True)}">
<meta name="robots" content="{robots}">
{meta_verif}
<meta name="google-adsense-account" content="ca-pub-1754459878527476">
{script_anuncios}
<meta property="og:type" content="{tipo}">
<meta property="og:title" content="{escape(titulo, quote=True)}">
<meta property="og:description" content="{escape(descripcion, quote=True)}">
<meta property="og:url" content="{escape(url, quote=True)}">
<meta property="og:locale" content="es_ES">
<style>{ESTILO}</style>
</head>
<body>
<header><a href="{dominio}/">AutoCalc España</a></header>
<main>
{cuerpo}
</main>
<footer><div class="wrap">
<p>AutoCalc España · <a href="/guias/">Guías</a> · <a href="/quienes-somos.html">Quiénes somos</a> · <a href="/aviso-legal.html">Aviso legal</a> · <a href="/privacidad-cookies.html">Privacidad y cookies</a>{configurar}</p>
<p>Información orientativa. Comprueba siempre la ficha técnica de tu vehículo y la normativa vigente.</p>
</div></footer>
{aviso}
</body>
</html>
"""


def con_anuncios(cuerpo: str, anuncio: str, al_final: bool = True) -> str:
    """Un anuncio antes del tercer apartado y otro al final. Sin anuncio configurado, el texto no cambia."""
    if not anuncio:
        return cuerpo
    partes = cuerpo.split("<h2>")
    if len(partes) > 3:
        cuerpo = "<h2>".join(partes[:3]) + anuncio + "<h2>" + "<h2>".join(partes[3:])
    return cuerpo + anuncio if al_final else cuerpo


def _articulo(g: Guia, dominio: str, anuncio: str = "") -> str:
    url = f"{dominio}/guias/{g.slug}.html"
    ld = (
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article",'
        f'"headline":{_json(g.titulo)},"description":{_json(g.descripcion)},"inLanguage":"es-ES",'
        f'"datePublished":"{g.publicada}","dateModified":"{g.fecha}",'
        f'"mainEntityOfPage":{_json(url)},"author":{{"@type":"Person","name":"José Javier Martínez Campano",'
        f'"url":"https://josejm.es"}},"publisher":{{"@type":"Organization","name":"AutoCalc España","url":{_json(dominio + "/")}}}}}'
        "</script>"
    )
    texto, enlace = g.calculadora
    publicada = f'Publicada el <time datetime="{g.publicada}">{fecha_larga(g.publicada)}</time>'
    if g.revisada:
        publicada += f' · revisada el <time datetime="{g.revisada}">{fecha_larga(g.revisada)}</time>'
    return f"""<section class="hero"><div class="wrap">
<p class="eyebrow">{publicada}</p>
<h1>{escape(g.titulo)}</h1>
<p class="lead">{escape(g.entradilla)}</p>
<a class="cta" href="{enlace}">{escape(texto)} →</a>
</div></section>
<article class="wrap">
{con_anuncios(g.cuerpo, anuncio)}
<p><a class="cta" href="{enlace}">{escape(texto)} →</a></p>
{boletin.acceso_guias()}
<p class="fuentes">Fuentes: {escape(g.fuentes)}. Esta guía es informativa: la decisión final sobre un vehículo concreto corresponde a la estación ITV, la DGT o el ayuntamiento, según el caso.</p>
</article>
{ld}"""


def _json(texto: str) -> str:
    import json

    return json.dumps(texto, ensure_ascii=False)


def fechas_guias() -> dict[str, str]:
    """{archivo: fecha} para el lastmod del sitemap."""
    fechas = {f"guias/{g.slug}.html": g.fecha for g in GUIAS}
    return fechas | {"guias/index.html": max(fechas.values())}


def ultimas(cuantas: int = 3) -> list[Guia]:
    """Las guías publicadas o revisadas más tarde; a igual fecha, la última del archivo."""
    return sorted(reversed(GUIAS), key=lambda g: g.fecha, reverse=True)[:cuantas]


def _tarjeta(g: Guia, con_fecha: bool = False) -> str:
    fecha = f'<time datetime="{g.fecha}">{fecha_larga(g.fecha)}</time>' if con_fecha else ""
    return (f'<a class="card" href="/guias/{g.slug}.html">{fecha}<strong>{escape(g.titulo)}</strong>'
            f"<span>{escape(g.descripcion)}</span></a>")


def bloque_novedades() -> str:
    """Las tres últimas guías, para la portada."""
    tarjetas = "".join(
        f'<a href="/guias/{g.slug}.html" class="block bg-white p-4 rounded-xl border border-slate-200">'
        f'<time datetime="{g.fecha}" class="text-xs text-slate-600">{fecha_larga(g.fecha)}</time>'
        f'<strong class="block text-sm mt-1 text-slate-900">{escape(g.titulo)}</strong></a>'
        for g in ultimas()
    )
    return (f'<section id="novedades" class="my-6 no-print" aria-labelledby="titulo-novedades">'
            f'<h2 id="titulo-novedades" class="text-lg font-bold mb-3 text-slate-900">Lo último en las guías</h2>'
            f'<div class="grid grid-cols-1 md:grid-cols-3 gap-4">{tarjetas}</div>'
            f'<p class="mt-3 text-sm"><a href="/guias/" class="underline">Ver todas las guías</a></p></section>')


def _indice(dominio: str) -> str:
    por_slug = {g.slug: g for g in GUIAS}
    bloques = ['<h2 id="novedades">Lo último</h2>\n<div class="lista-guias">'
               + "".join(_tarjeta(g, con_fecha=True) for g in ultimas(2)) + "</div>"]
    for clave, tema, guias in GUIAS_POR_TEMA:
        tarjetas = "".join(_tarjeta(por_slug[slug]) for slug, _, _ in guias)
        bloques.append(f'<h2 id="{clave}">{escape(tema)}</h2>\n<div class="lista-guias">{tarjetas}</div>')
    temas = "\n".join(bloques)
    return f"""<section class="hero"><div class="wrap">
<p class="eyebrow">Guías prácticas</p>
<h1>Guías para entender los números de tu coche</h1>
<p class="lead">Explicamos, con la normativa española delante, lo que hay detrás de cada calculadora. Elige un tema: neumáticos, averías y recambios, combustible y motor, o matrículas y trámites.</p>
</div></section>
<section class="wrap">{temas}
<p>¿Echas en falta alguna guía? Escríbenos desde <a href="/quienes-somos.html">Quiénes somos</a>.</p></section>"""


def publicar_pagina_texto(output_dir: str, archivo: str, titulo: str, descripcion: str, entradilla: str,
                          cuerpo: str, dominio: str, verificacion: str = "",
                          robots: str = "index,follow,max-image-preview:large") -> None:
    """Página informativa (quiénes somos, aviso legal, privacidad, error 404) sin calculadoras."""
    import os

    url = f"{dominio}/{archivo}"
    contenido = f"""<section class="hero"><div class="wrap">
<h1>{escape(titulo)}</h1>
<p class="lead">{escape(entradilla)}</p>
</div></section>
<article class="wrap">
{cuerpo}
</article>"""
    html = _pagina(titulo, descripcion, url, contenido, dominio, verificacion, tipo="website", robots=robots)
    with open(os.path.join(output_dir, archivo), "w", encoding="utf-8") as f:
        f.write(aplicar_marca(html, archivo))


def publicar_guias(output_dir: str, dominio: str, verificacion: str = "", script_anuncios: str = "",
                   anuncio: str = "") -> list[tuple[str, str, str]]:
    """Escribe las guías y devuelve las entradas para el sitemap (archivo, url, título)."""
    import os

    carpeta = os.path.join(output_dir, "guias")
    os.makedirs(carpeta, exist_ok=True)
    entradas = []
    for g in GUIAS:
        url = f"{dominio}/guias/{g.slug}.html"
        html = _pagina(g.titulo, g.descripcion, url, _articulo(g, dominio, anuncio), dominio, verificacion, medir=True,
                       script_anuncios=script_anuncios)
        with open(os.path.join(carpeta, f"{g.slug}.html"), "w", encoding="utf-8") as f:
            f.write(aplicar_marca(html, f"guias/{g.slug}.html"))
        entradas.append((f"guias/{g.slug}.html", url, g.titulo))
    url = f"{dominio}/guias/"
    html = _pagina("Guías prácticas", "Guías por temas: neumáticos e ITV, averías y precios de recambios, combustible y elección de motor, matrículas y trámites.",
                   url, _indice(dominio), dominio, verificacion, tipo="website", medir=True, script_anuncios=script_anuncios)
    with open(os.path.join(carpeta, "index.html"), "w", encoding="utf-8") as f:
        f.write(aplicar_marca(html, "guias/"))
    entradas.insert(0, ("guias/index.html", url, "Guías prácticas de AutoCalc España"))
    return entradas
