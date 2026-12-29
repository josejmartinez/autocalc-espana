"""Mapa de tráfico: gasolineras, puntos de recarga, cámaras, incidencias, radares, ITV, Norauto y «Mi ruta».

El motor es src/mapa.js, con Leaflet servido desde casa (src/terceros). Qué se pide en directo y qué no:
  - gasolineras: el navegador al Ministerio, con la misma parte de carburantes.py que usa el buscador;
  - incidencias y rutas: el navegador a workers/trafico, que las pasa de la DGT y del IGN;
  - cámaras: su sitio, en data/feeds/mapa; la imagen, de la DGT cuando se abre;
  - puntos de recarga, radares, ITV, tiendas y áreas: data/feeds/mapa, que renueva mapa.yml.
"""

import hashlib
import json
import os
import shutil
from collections import Counter
from functools import cache
from html import escape

import boletin
import carburantes
import gasolineras
from guias import _pagina, fecha_larga
from marca import aplicar_marca
from patrocinadores import ESTILO_TIENDAS

ARCHIVO = "mapa-trafico.html"
AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(os.path.dirname(AQUI), "data", "feeds", "mapa")
PUENTE = "https://autocalc-trafico.javierprimero.workers.dev"
LEAFLET = "leaflet-1.9.4"

# Clave, nombre del botón, color y si sale encendida la primera vez (también en mapa.js).
CAPAS = (
    ("gasolina", "Gasolineras", "#166534"), ("cargadores", "Recarga eléctrica", "#0f766e"), ("camaras", "Cámaras DGT", "#1d4ed8"),
    ("incidencias", "Cortes y avisos", "#b91c1c"), ("parados", "Vehículos parados", "#dc2626"), ("radares", "Radares", "#b91c1c"),
    ("areas", "Áreas de servicio", "#075985"), ("itv", "ITV", "#6d28d9"), ("norauto", "Norauto", "#0b2a6b"),
)
ENCENDIDAS = ("gasolina", "camaras", "incidencias", "parados")


def _leer(nombre: str) -> dict:
    with open(os.path.join(CARPETA, nombre + ".json"), encoding="utf-8") as f:
        return json.load(f)


@cache
def cargar() -> dict | None:
    """Los ficheros del mapa, o None si falta alguno: sin ellos no se publica la página."""
    try:
        return {n: _leer(n) for n in ("camaras", "radares", "cargadores", "lugares")}
    except (OSError, ValueError):
        return None


def guion() -> str:
    with open(os.path.join(AQUI, "mapa.js"), encoding="utf-8") as f:
        return f.read().replace("/*NUCLEO_GASOLINERAS*/", carburantes.nucleo())


def _con_huella(output_dir: str, nombre: str, texto: str) -> str:
    """Escribe el fichero en /app con su huella en el nombre y devuelve la dirección."""
    base, extension = nombre.rsplit(".", 1)
    ruta = f"/app/{base}.{hashlib.sha256(texto.encode()).hexdigest()[:10]}.{extension}"
    with open(os.path.join(output_dir, ruta.lstrip("/")), "w", encoding="utf-8") as f:
        f.write(texto)
    return ruta


def _tercero(nombre: str) -> str:
    with open(os.path.join(AQUI, "terceros", nombre), encoding="utf-8") as f:
        return f.read()


def datos_pagina(datos: dict, norauto: str) -> dict:
    """Lo que el mapa necesita antes de pedir nada: cada provincia con su precio medio y dónde está."""
    resumen = (gasolineras.cargar() or ({"provincias": {}}, {}))[0]["provincias"]
    zonas = datos["cargadores"]["provincias"]
    provincias = []
    for codigo, nombre, lat, lon in carburantes.PROVINCIAS:
        zona = zonas.get(codigo, {"sitios": 0, "rapidos": 0, "caja": [lat - .1, lon - .1, lat + .1, lon + .1]})
        provincias.append([codigo, nombre, lat, lon, resumen.get(codigo, {}).get("medias", {}), zona["sitios"], zona["rapidos"], zona["caja"]])
    return {"puente": PUENTE, "norauto": norauto, "guiaInvierno": "/guias/neumaticos-invierno-all-season-cadenas.html", "provincias": provincias}


def _miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _caja_sitio(ident: str, etiqueta: str, ejemplo: str, clase: str = "") -> str:
    return (f'<div class="mapa-campo {clase}"><label for="{ident}">{etiqueta}</label>'
            f'<input id="{ident}" type="text" autocomplete="off" enterkeyhint="search" placeholder="{ejemplo}" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="{ident}-lista">'
            f'<ul id="{ident}-lista" class="mapa-sugerencias" role="listbox" aria-label="Sugerencias" hidden></ul></div>')


def _formulario_ruta() -> str:
    return f"""<form id="ruta" autocomplete="off">
<h2>Mi ruta: kilómetros, gasto y qué hay en el camino</h2>
<div class="ruta-campos">
{_caja_sitio("ruta-de", "Origen", "Aranjuez", "ruta-largo")}
{_caja_sitio("ruta-a", "Destino", "Valencia", "ruta-largo")}
<div class="mapa-campo ruta-corto"><label for="ruta-combustible">Combustible</label><select id="ruta-combustible">{carburantes.opciones_combustible("gasolina95", calculo=True)}</select></div>
<div class="mapa-campo ruta-corto"><label for="ruta-consumo" id="ruta-consumo-texto">Consumo (L/100 km)</label><input id="ruta-consumo" type="number" inputmode="decimal" min="0.1" max="100" step="0.1" value="6.8"></div>
<div class="mapa-campo ruta-corto" id="ruta-luz" hidden><label for="ruta-precio-luz">Lo que pagas (€/kWh)</label><input id="ruta-precio-luz" type="number" inputmode="decimal" min="0.01" max="5" step="0.01" value="0.45"></div>
</div>
<div class="ruta-botones"><button type="submit" class="mapa-boton mapa-boton-fuerte">Ver mi ruta</button><button type="button" class="mapa-boton" id="ruta-aqui">Salgo de aquí</button><button type="button" class="mapa-boton" id="ruta-girar">Cambiar sentido</button>
<label><input type="checkbox" id="ruta-vuelta"> Ida y vuelta</label></div>
<p id="ruta-aviso" class="mapa-aviso" role="status"></p>
</form>"""


def _mapa() -> str:
    botones = "".join(
        f'<button type="button" data-capa="{clave}" aria-pressed="{"true" if clave in ENCENDIDAS else "false"}" style="--c:{color}"><i aria-hidden="true"></i>{nombre}</button>'
        for clave, nombre, color in CAPAS
    )
    return f"""<div class="mapa-barra">
<form id="mapa-busca" role="search" autocomplete="off">{_caja_sitio("mapa-buscar", "Buscar un sitio o una carretera", "Toledo, A-6…")}<button type="submit" class="mapa-boton">Buscar</button></form>
<button type="button" class="mapa-boton" id="mapa-cerca">Cerca de mí</button>
<div class="mapa-campo" id="mapa-elige-gas"><label for="mapa-combustible">Combustible</label><select id="mapa-combustible">{carburantes.opciones_combustible("gasolina95")}</select></div>
<div class="mapa-campo" id="mapa-elige-carga" hidden><label for="mapa-potencia">Potencia de recarga</label><select id="mapa-potencia"><option value="0">Todas</option><option value="50">50 kW o más</option><option value="150">150 kW o más</option></select></div>
<div class="mapa-campo"><label for="mapa-fondo">Fondo</label><select id="mapa-fondo"><option value="claro">Claro</option><option value="detalle">Detallado</option><option value="satelite">Satélite</option></select></div>
</div>
<div class="mapa-capas" role="group" aria-label="Qué se ve en el mapa">{botones}</div>
<p id="mapa-aviso" class="mapa-aviso" role="status"></p>
<div id="mapa-caja" class="no-print"><div id="mapa" role="application" aria-label="Mapa de tráfico de España"></div><button type="button" class="mapa-boton" id="mapa-grande" aria-pressed="false">Pantalla completa</button></div>
<p id="mapa-estado" aria-live="polite">Cargando el mapa…</p>
<noscript><p>El mapa necesita JavaScript. Las <a href="/gasolineras/">gasolineras por provincia</a> se ven sin él.</p></noscript>
<div id="ruta-resultado"></div>
<section id="mapa-camaras" aria-label="Cámaras" hidden></section>
<div id="mapa-lista"></div>"""


def _vias(camaras: list) -> str:
    """Las carreteras con más cámaras: cada botón enseña las suyas, una detrás de otra."""
    cuenta = Counter(c[3] for c in camaras if c[3])
    return "".join(
        f'<li><button type="button" class="mapa-boton" data-carretera="{escape(via, quote=True)}">{escape(via)} <small>({n})</small></button></li>'
        for via, n in sorted(cuenta.most_common(28), key=lambda v: -v[1])
    )


def _tabla_provincias(datos: dict) -> str:
    camaras = Counter(gasolineras.slug_nombre(c[6]) for c in datos["camaras"]["camaras"])
    alias = {"guipuzcoa": "gipuzkoa", "alava": "araba", "vizcaya": "bizkaia"}
    camaras = Counter({alias.get(k, k): n for k, n in camaras.items()})
    zonas, filas = datos["cargadores"]["provincias"], []
    for codigo, nombre, *_ in sorted(carburantes.PROVINCIAS, key=lambda p: gasolineras.slug(p[0])):
        zona = zonas.get(codigo, {"sitios": 0, "rapidos": 0})
        n = camaras.get(gasolineras.slug(codigo), 0)
        filas.append(f'<tr><th scope="row"><a href="{gasolineras.ruta(codigo)}">{escape(nombre)}</a></th><td>{n or "—"}</td><td>{_miles(zona["sitios"])}</td><td>{_miles(zona["rapidos"])}</td></tr>')
    return ('<div class="table-wrap"><table><thead><tr><th scope="col">Provincia</th><th scope="col">Cámaras de la DGT</th><th scope="col">Sitios de recarga</th>'
            f'<th scope="col">De 50 kW o más</th></tr></thead><tbody>{"".join(filas)}</tbody></table></div>')


def publicar(output_dir: str, dominio: str, verificacion: str = "", script_anuncios: str = "", anuncio: str = "", norauto: str = "",
             tiendas: str = "", aviso: str = "") -> list[tuple[str, str, str]]:
    datos = cargar()
    if not datos:
        return []
    destino = os.path.join(output_dir, "datos", "mapa")
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(CARPETA, destino)
    os.makedirs(os.path.join(output_dir, "app"), exist_ok=True)
    with open(os.path.join(AQUI, "mapa.css"), encoding="utf-8") as f:
        # Las imágenes que nombra la hoja de Leaflet son del marcador y del selector que no usamos.
        estilos = _con_huella(output_dir, "mapa.css", _tercero("leaflet.css") + ESTILO_TIENDAS + f.read())
    leaflet = _con_huella(output_dir, f"{LEAFLET}.js", _tercero("leaflet.js").replace("//# sourceMappingURL=leaflet.js.map", ""))
    motor = _con_huella(output_dir, "mapa.js", guion())

    camaras, radares, recarga, lugares = (datos[n] for n in ("camaras", "radares", "cargadores", "lugares"))
    n_camaras, n_radares, n_centros = len(camaras["camaras"]), len(radares["fijos"]) + len(radares["tramos"]), sum(map(len, lugares["tiendas"].values()))
    titulo = "Mapa de tráfico: cámaras DGT, gasolineras, cargadores y radares"
    descripcion = (f"Mapa de España con {_miles(n_camaras)} cámaras de la DGT, cortes e incidencias en directo, precio de las gasolineras, {_miles(recarga['sitios'])} sitios de recarga y "
                   "radares. Calcula tu ruta y su gasto.")
    preguntas = (
        ("¿Cada cuánto se actualiza?", "Los precios de las gasolineras los renueva el Ministerio cada media hora, y los cortes y avisos de la DGT llegan con uno o dos minutos de retraso. "
         "Cada cámara cambia su imagen a los pocos minutos. Los puntos de recarga, los radares, las ITV y las áreas de servicio los repasamos dos veces por semana."),
        ("¿Por qué no salen cámaras ni avisos en Cataluña y el País Vasco?", "Allí el tráfico no lo lleva la DGT: sus cámaras e incidencias las publican el Servei Català de Trànsit y el Gobierno Vasco. "
         "Las gasolineras, los puntos de recarga, las ITV y las rutas sí salen."),
        ("¿Se ve si un punto de recarga está libre?", "Todavía no: el registro oficial dice dónde está, qué potencia y qué conectores tiene, pero no si está ocupado ni cuánto cobra. Míralo en la aplicación del operador antes de ir."),
        ("¿Cómo elegís dónde repostar en la ruta?", "Miramos las gasolineras a menos de 3 km del camino y sumamos al precio, con tus descuentos, lo que gastas en el desvío. "
         "Gana la que deja la cuenta más baja, no la que tiene el precio más bajo."),
    )
    cuerpo = f"""<section class="hero mapa-hero"><div class="mapa-ancho">
<h1>Mapa de tráfico, gasolineras y cargadores</h1>
<p class="lead">Precios del surtidor, cortes de la DGT y {_miles(n_camaras)} cámaras en el mismo mapa. Pon tu ruta y te decimos cuánto gastas y dónde compensa parar.</p>
<a class="mapa-boton mapa-salto" href="#mapa-caja">Ir al mapa ↓</a>
</div></section>
<div class="mapa-ancho">
{_formulario_ruta()}
{_mapa()}
</div>
<article class="wrap">
<h2 id="carreteras">Cámaras por carretera</h2>
<p>Pulsa una carretera y verás sus cámaras en orden, kilómetro a kilómetro. También puedes escribir cualquier otra en el buscador.</p>
<ul class="mapa-vias">{_vias(camaras["camaras"])}</ul>
{tiendas}
{anuncio}
<h2>Qué puedes ver</h2>
<ul class="check">
<li><strong>Gasolineras</strong>: el precio de cada una para tu combustible, con <a href="/gasolineras/#mis-descuentos">tus descuentos</a> ya restados. En verde, la cuarta parte más barata de lo que tienes en pantalla.</li>
<li><strong>Recarga eléctrica</strong>: {_miles(recarga["sitios"])} sitios con {_miles(recarga["tomas"])} tomas; {_miles(recarga["rapidos"])} llegan a 50 kW o más.</li>
<li><strong>Cámaras de la DGT</strong>: la imagen de ese momento, y botones para pasar a la siguiente de la misma carretera.</li>
<li><strong>Cortes y avisos</strong>: accidentes, obras, retenciones, nieve y desprendimientos.</li>
<li><strong>Vehículos parados</strong>: los puntos rojos son coches detenidos que comunica la plataforma conectada de la DGT, que recibe entre otros los avisos de las balizas V16.</li>
<li><strong>Radares</strong>: {len(radares["fijos"])} fijos y {len(radares["tramos"])} de tramo, del inventario que publica la DGT con fecha del {fecha_larga(radares["fecha"])}. Puede haber alguno más nuevo.</li>
<li><strong>Áreas de servicio, ITV y Norauto</strong>: {_miles(len(lugares["areas"]))} áreas de servicio o descanso, {len(lugares["itv"])} estaciones de ITV y {n_centros} centros Norauto.</li>
</ul>
<h2>Preguntas frecuentes</h2>
{"".join(f"<h3>{p}</h3><p>{r}</p>" for p, r in preguntas)}
<h2>Cámaras y recarga por provincia</h2>
{_tabla_provincias(datos)}
<p>Pulsa una provincia para ver sus gasolineras más baratas. ¿Vas en eléctrico? <a href="/carga-vehiculo-electrico.html">Calcula cuánto tardas en cargar</a>.</p>
{boletin.acceso_guias()}
<p class="fuentes">Fuentes: <a href="https://nap.dgt.es/" rel="noopener">Punto de Acceso Nacional de la DGT</a> (cámaras, incidencias y radares) y Ministerio para la Transición Ecológica (precios y puntos de recarga, del {fecha_larga(recarga["fecha"])}). Mapa y rutas: CC BY 4.0 scne.es, Instituto Geográfico Nacional y CartoCiudad.
ITV, áreas de servicio y centros Norauto: © colaboradores de <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a>, licencia ODbL. Es información orientativa: manda siempre la señalización, y no mires el mapa mientras conduces.</p>
{aviso}
</article>
<link rel="stylesheet" href="{estilos}">
<script type="application/json" id="mapa-datos">{json.dumps(datos_pagina(datos, norauto), ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>
<script src="{leaflet}" defer></script>
<script src="{motor}" defer></script>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in preguntas]}, ensure_ascii=False)}</script>"""
    url = f"{dominio}/{ARCHIVO}"
    html = _pagina(titulo, descripcion, url, cuerpo, dominio, verificacion, tipo="website", medir=True, script_anuncios=script_anuncios)
    # La hoja va en la cabecera: si no, el mapa salta al colocarse.
    hoja = f'<link rel="stylesheet" href="{estilos}">'
    html = html.replace(hoja + "\n", "", 1).replace("</head>", f'{hoja}\n</head>', 1)
    with open(os.path.join(output_dir, ARCHIVO), "w", encoding="utf-8") as f:
        f.write(aplicar_marca(html, ARCHIVO))
    return [(ARCHIVO, url, titulo)]


def fechas() -> dict[str, str]:
    datos = cargar()
    return {ARCHIVO: datos["cargadores"]["fecha"]} if datos else {}
