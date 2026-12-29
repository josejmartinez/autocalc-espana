"""Una página de gasolineras por provincia, con el precio escrito en la página.

Los datos los prepara dos veces al día `.github/workflows/gasolineras.yml` con la lista del Ministerio
(rust/autocalc-feeds/src/gasolineras.rs). El buscador en directo, con descuentos y horarios, sigue en
/gasolineras/ (src/carburantes.py). Sin datos, estas páginas no se publican. Cada una
dice la hora de sus precios: si un día falla la descarga, se queda la anterior con su fecha.
"""

import csv
import io
import json
import math
import os
import re
import unicodedata
from datetime import date
from functools import cache
from html import escape

import boletin
from carburantes import PROVINCIAS
from guias import _pagina, fecha_larga
from marca import aplicar_marca

DATOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "feeds")
FUENTE = "https://geoportalgasolineras.es/"
PRINCIPALES = (("gasolina95", "Gasolina 95", "gasolina 95"), ("diesel", "Diésel", "diésel"))
OTROS = (("gasolina98", "Gasolina 98"), ("dieselplus", "Diésel prémium"), ("dieselrenovable", "Diésel renovable"), ("glp", "GLP"))
COLOR = {"gasolina95": "#0284c7", "diesel": "#b45309"}
DEPOSITO = 50
# Sin IVA y con otros impuestos a los carburantes: sus precios no se comparan sin más con el resto.
APARTE = {"35": "Canarias", "38": "Canarias", "51": "Ceuta", "52": "Melilla"}

# Mapa de mosaico: código, letras de la antigua matrícula, columna y fila.
MOSAICO = (
    ("15", "C", 1, 1), ("27", "LU", 2, 1), ("33", "O", 3, 1), ("39", "S", 4, 1), ("48", "BI", 5, 1), ("20", "SS", 6, 1),
    ("36", "PO", 1, 2), ("32", "OU", 2, 2), ("24", "LE", 3, 2), ("34", "P", 4, 2), ("09", "BU", 5, 2), ("01", "VI", 6, 2),
    ("31", "NA", 7, 2), ("22", "HU", 8, 2), ("25", "L", 9, 2), ("17", "GI", 10, 2),
    ("49", "ZA", 3, 3), ("47", "VA", 4, 3), ("40", "SG", 5, 3), ("26", "LO", 6, 3), ("42", "SO", 7, 3), ("50", "Z", 8, 3),
    ("43", "T", 9, 3), ("08", "B", 10, 3),
    ("37", "SA", 3, 4), ("05", "AV", 4, 4), ("28", "M", 5, 4), ("19", "GU", 6, 4), ("44", "TE", 7, 4), ("12", "CS", 8, 4),
    ("10", "CC", 4, 5), ("45", "TO", 5, 5), ("16", "CU", 6, 5), ("46", "V", 7, 5), ("07", "IB", 10, 5),
    ("06", "BA", 4, 6), ("13", "CR", 5, 6), ("02", "AB", 6, 6), ("03", "A", 7, 6),
    ("21", "H", 3, 7), ("41", "SE", 4, 7), ("14", "CO", 5, 7), ("23", "J", 6, 7), ("30", "MU", 7, 7),
    ("38", "TF", 1, 8), ("35", "GC", 2, 8), ("11", "CA", 4, 8), ("29", "MA", 5, 8), ("18", "GR", 6, 8), ("04", "AL", 7, 8),
    ("51", "CE", 4, 9), ("52", "ML", 6, 9),
)
# De más barata a más cara: un solo tono, de claro a oscuro, y el texto que se lee encima.
TONOS = (("#e0f2fe", "#202a31"), ("#bae6fd", "#202a31"), ("#7dd3fc", "#202a31"), ("#0369a1", "#ffffff"), ("#0c4a6e", "#ffffff"))

ESTILO = """
.gas-cifras{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin:22px 0;padding:0;list-style:none}
.gas-cifras li{padding:14px 16px;background:#fffef9;border:1px solid #202a31}
.gas-cifras strong{display:block;font-size:1.65rem;line-height:1.15;letter-spacing:-.03em;font-weight:900}.gas-cifras span{display:block;font-size:.86rem;color:#4a5962}
.gas-precio{white-space:nowrap;font-weight:800;font-variant-numeric:tabular-nums}
.gas-tabla td small{display:block;color:#4a5962;font-size:.84rem;line-height:1.4}
.gas-mosaico{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:3px;max-width:640px;margin:18px 0 10px;padding:0;list-style:none}
.gas-mosaico a{display:flex;flex-direction:column;align-items:center;justify-content:center;aspect-ratio:1;text-decoration:none;font-size:.7rem;line-height:1.25;font-variant-numeric:tabular-nums}
.gas-mosaico b{font-size:.86rem;font-weight:900}.gas-mosaico a:hover,.gas-mosaico a:focus-visible,.gas-mosaico a[aria-current]{outline:3px solid #202a31;outline-offset:-1px;position:relative}
@media(min-width:560px){.gas-mosaico a{font-size:.82rem}.gas-mosaico b{font-size:1.02rem}}
.gas-leyenda{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:.86rem;color:#34414a;margin:6px 0}
.gas-leyenda i{display:inline-block;width:18px;height:4px;margin-right:6px;vertical-align:middle}.gas-leyenda i.gas-cuadro{width:14px;height:14px;border:1px solid #8a969d}
.gas-grafico{position:relative;margin:14px 0;padding:12px;background:#fffef9;border:1px solid #202a31}
.gas-tabla{width:100%;border-collapse:collapse}.gas-tabla th,.gas-tabla td{text-align:left;padding:9px 10px;border-top:1px solid #d5d2c7;vertical-align:top}.table-wrap table{margin:0!important}
@media(max-width:600px){.gas-grafico svg{font-size:22px}.gas-menos{display:none}}
.gas-grafico{max-width:760px}.gas-grafico svg{display:block;width:100%;height:auto;touch-action:pan-y}
.gas-globo{position:absolute;top:8px;pointer-events:none;background:#202a31;color:#fff;font-size:.82rem;line-height:1.45;padding:7px 10px;white-space:nowrap}
.gas-globo b{display:block;font-weight:700}.gas-lista{columns:3 190px;padding-left:1.2rem}.gas-lista li{margin:.3rem 0;break-inside:avoid}
"""

# Al pasar el ratón o el dedo (o con las flechas) se lee el valor de cada semana.
SCRIPT = """
document.querySelectorAll('.gas-grafico').forEach(function(caja){
  var svg=caja.querySelector('svg'),d=JSON.parse(caja.querySelector('script').textContent),globo=caja.querySelector('.gas-globo'),raya=svg.querySelector('.gas-raya'),i=d.x.length-1;
  function pinta(n){
    i=Math.max(0,Math.min(d.x.length-1,n));raya.setAttribute('x1',d.x[i]);raya.setAttribute('x2',d.x[i]);raya.style.display='';
    globo.textContent='';var b=document.createElement('b');b.textContent=d.fechas[i];globo.appendChild(b);
    d.series.forEach(function(s){if(!s.v[i])return;var p=document.createElement('div');p.textContent=s.v[i]+' \\u20ac/L \\u00b7 '+s.n;globo.appendChild(p);});
    globo.hidden=false;var ancho=caja.clientWidth,x=d.x[i]/d.ancho*svg.clientWidth+12;
    globo.style.left=Math.max(4,Math.min(ancho-globo.offsetWidth-4,x+(x>ancho/2?-globo.offsetWidth-10:10)))+'px';
  }
  function quita(){raya.style.display='none';globo.hidden=true;}
  svg.addEventListener('pointermove',function(e){var r=svg.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*d.ancho,n=0;d.x.forEach(function(v,k){if(Math.abs(v-x)<Math.abs(d.x[n]-x))n=k;});pinta(n);});
  svg.addEventListener('pointerleave',quita);svg.addEventListener('blur',quita);svg.addEventListener('focus',function(){pinta(i);});
  svg.addEventListener('keydown',function(e){if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();pinta(i+(e.key==='ArrowLeft'?-1:1));}});
});
"""

NOMBRES = {p[0]: p[1] for p in PROVINCIAS}


def slug_nombre(nombre: str) -> str:
    plano = unicodedata.normalize("NFD", nombre.split("/")[0]).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plano).strip("-")


def slug(codigo: str) -> str:
    return slug_nombre(NOMBRES[codigo])


def ruta(codigo: str) -> str:
    return f"/gasolineras/{slug(codigo)}.html"


def _e(precio: float, decimales: int = 3) -> str:
    return f"{precio:.{decimales}f}".replace(".", ",")


def _miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


@cache
def cargar(carpeta: str = DATOS) -> tuple[dict, dict] | None:
    """(resumen, histórico), o None si todavía no hay datos completos."""
    try:
        with open(os.path.join(carpeta, "gasolineras.json"), encoding="utf-8") as f:
            resumen = json.load(f)
        with open(os.path.join(carpeta, "gasolineras-historico.json"), encoding="utf-8") as f:
            historico = json.load(f)
    except (OSError, ValueError):
        return None
    if set(resumen.get("provincias", {})) != set(NOMBRES) or not historico:
        return None
    return resumen, historico


def _cuando(fecha: str) -> str:
    return f"{fecha_larga(fecha[:10])} a las {fecha[11:].lstrip('0') if fecha[11:13] != '00' else fecha[12:]}"


def _hace(historico: dict, zona: str, clave: int, hoy: str, dias: int) -> float | None:
    """La media de hace unos días: el día justo o, si falta, el más cercano con tres de margen."""
    objetivo = date.fromisoformat(hoy).toordinal() - dias
    cerca = sorted((abs(date.fromisoformat(f).toordinal() - objetivo), f) for f in historico if historico[f].get(zona, [None, None])[clave])
    return historico[cerca[0][1]][zona][clave] if cerca and cerca[0][0] <= 3 else None


def _cambio(ahora: float, antes: float | None, cuando: str) -> str:
    if antes is None:
        return ""
    centimos = round((ahora - antes) * 100, 1)
    if abs(centimos) < 0.1:
        return f"igual que {cuando}"
    return f"{_e(abs(centimos), 1)} céntimos {'más' if centimos > 0 else 'menos'} que {cuando}"


# --------------------------------------------------------------------------- piezas

def grafico(historico: dict, zona: str, nombre: str) -> str:
    """Doce meses de gasolina y diésel: un punto por semana, y el de hoy."""
    fechas = sorted(f for f in historico if zona in historico[f])
    if len(fechas) < 8:
        return ""
    ultimo = date.fromisoformat(fechas[-1]).toordinal()
    fechas = [f for f in fechas if (n := ultimo - date.fromisoformat(f).toordinal()) <= 366 and (n == 0 or date.fromisoformat(f).weekday() == 0)]
    if len(fechas) < 8:
        return ""
    dias = [date.fromisoformat(f).toordinal() for f in fechas]
    valores = [[historico[f][zona][k] for f in fechas] for k in range(2)]
    planos = [v for serie in valores for v in serie if v]
    if not planos:
        return ""
    ancho, alto, izq, der, arriba, abajo = 640, 300, 58, 66, 14, 32
    paso = 0.05 if max(planos) - min(planos) <= 0.3 else 0.1
    bajo, alto_v = math.floor(min(planos) / paso) * paso, math.ceil(max(planos) / paso) * paso
    x = [izq + (d - dias[0]) / (dias[-1] - dias[0]) * (ancho - izq - der) for d in dias]

    def y(v: float) -> float:
        return arriba + (alto_v - v) / (alto_v - bajo) * (alto - arriba - abajo)

    rejilla = "".join(
        f'<line x1="{izq}" x2="{ancho - der}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#dedbd0"/><text x="{izq - 7}" y="{y(v) + 4:.1f}" text-anchor="end">{_e(v, 2)}</text>'
        for v in (bajo + paso * i for i in range(round((alto_v - bajo) / paso) + 1))
    )
    meses, anterior = "", None
    for f, px in zip(fechas, x):
        if anterior and f[:7] != anterior and int(f[5:7]) % 2 == 1 and px < ancho - der - 12:
            texto = "ene feb mar abr may jun jul ago sep oct nov dic".split()[int(f[5:7]) - 1]
            meses += f'<text{"" if f[5:7] in ("01", "05", "09") else " class=gas-menos"} x="{px:.0f}" y="{alto - 8}" text-anchor="middle">{texto}</text>'
        anterior = f[:7]
    lineas, finales = "", []
    for k, (clave, *_) in enumerate(PRINCIPALES):
        puntos = [(px, y(v)) for px, v in zip(x, valores[k]) if v]
        if len(puntos) < 2:
            continue
        lineas += (f'<path d="M{" L".join(f"{a:.1f} {b:.1f}" for a, b in puntos)}" fill="none" stroke="{COLOR[clave]}" stroke-width="2" stroke-linejoin="round"/>'
                   f'<circle cx="{puntos[-1][0]:.1f}" cy="{puntos[-1][1]:.1f}" r="4" fill="{COLOR[clave]}" stroke="#fffef9" stroke-width="2"/>')
        finales.append([puntos[-1][1] + 5, _e([v for v in valores[k] if v][-1])])
    finales.sort()
    if len(finales) == 2 and finales[1][0] - finales[0][0] < 22:
        finales[1][0] = finales[0][0] + 22
    rotulos = "".join(f'<text x="{ancho - der + 9}" y="{py:.1f}" font-weight="700">{r}</text>' for py, r in finales)
    datos = json.dumps({
        "ancho": ancho, "x": [round(v, 1) for v in x], "fechas": [fecha_larga(f) for f in fechas],
        "series": [{"n": PRINCIPALES[k][1], "v": [_e(v) if v else "" for v in valores[k]]} for k in range(2)],
    }, ensure_ascii=False, separators=(",", ":"))
    filas, visto = "", set()
    for f in reversed(fechas):
        if f[:7] in visto:
            continue
        visto.add(f[:7])
        filas += f"<tr><th scope=\"row\">{fecha_larga(f)}</th>" + "".join(f"<td>{_e(v) + ' €' if v else '—'}</td>" for v in historico[f][zona]) + "</tr>"
    leyenda = "".join(f'<span><i style="background:{COLOR[c]}"></i>{r}</span>' for c, r, _ in PRINCIPALES)
    return (
        f'<div class="gas-leyenda">{leyenda}<span>€ por litro, media de cada lunes</span></div>'
        + f'<div class="gas-grafico"><svg viewBox="0 0 {ancho} {alto}" role="img" tabindex="0" aria-label="Precio medio de la gasolina 95 y del diésel en {escape(nombre)} durante el último año. Los datos están en la tabla siguiente." '
        f'font-family="Inter,system-ui,sans-serif" font-size="14" fill="#34414a">{rejilla}{meses}{lineas}{rotulos}<line class="gas-raya" y1="{arriba}" y2="{alto - abajo}" stroke="#202a31" style="display:none"/></svg>'
        f'<div class="gas-globo" hidden></div><script type="application/json">{datos}</script></div>'
        f'<details><summary>Ver los datos mes a mes</summary><div class="table-wrap"><table><thead><tr><th scope="col">Día</th><th scope="col">Gasolina 95</th><th scope="col">Diésel</th></tr></thead><tbody>{filas}</tbody></table></div></details>'
    )


def mosaico(resumen: dict, actual: str = "") -> str:
    """Mapa de España en cuadros, uno por provincia, con la media de la gasolina 95."""
    precios = {c: z["medias"].get("gasolina95") for c, z in resumen["provincias"].items()}
    orden = sorted(p for c, p in precios.items() if p and c not in APARTE)
    cortes = [orden[len(orden) * i // 5] for i in range(1, 5)]
    celdas = ""
    for codigo, letras, col, fila in MOSAICO:
        p = precios[codigo]
        fondo, tinta = TONOS[sum(p >= c for c in cortes)] if p else ("#e7e5dc", "#202a31")
        dato = f"{_e(p)} € por litro" if p else "sin dato"
        celdas += (
            f'<li style="grid-column:{col};grid-row:{fila}"><a href="{ruta(codigo)}" style="background:{fondo};color:{tinta}" title="{escape(NOMBRES[codigo])}: {dato}" '
            f'aria-label="{escape(NOMBRES[codigo])}: {dato}"{" aria-current=page" if codigo == actual else ""}><b>{letras}</b>{_e(p, 2) if p else "—"}</a></li>'
        )
    limites = [f"menos de {_e(cortes[0])} €"] + [f"desde {_e(c)} €" for c in cortes]
    leyenda = "".join(f'<span><i class="gas-cuadro" style="background:{TONOS[i][0]}"></i>{limites[i]}</span>' for i in range(5))
    return f'<ul class="gas-mosaico">{celdas}</ul><div class="gas-leyenda">{leyenda}</div>'


def _tabla_baratas(zona: dict, clave: str) -> str:
    filas = "".join(
        f'<tr><td class="gas-precio">{_e(g["precio"])} €</td><td><strong>{escape(g["rotulo"])}</strong><small>{escape(g["direccion"])}</small></td>'
        f'<td>{escape(g["municipio"])}<small>{escape(_horario(g["horario"]))}</small></td></tr>'
        for g in zona["baratas"][clave]
    )
    return (f'<div class="table-wrap"><table class="gas-tabla"><thead><tr><th scope="col">Precio</th><th scope="col">Gasolinera</th><th scope="col">Municipio y horario</th></tr></thead>'
            f"<tbody>{filas}</tbody></table></div>")


def _horario(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto).strip()
    if texto.upper() == "L-D: 24H":
        return "Abierta 24 horas"
    return texto.replace("24H", "24 h")


def _tabla_grupos(grupos: list[dict], cabecera: str) -> str:
    def celda(g: dict, clave: str) -> str:
        if clave not in g["medias"]:
            return "<td>—</td>"
        return f'<td><span class="gas-precio">{_e(g["medias"][clave])} €</span><small>desde {_e(g["minimos"][clave])} €</small></td>'

    filas = "".join(f'<tr><th scope="row">{escape(g["nombre"])}</th><td>{_miles(g["estaciones"])}</td>{celda(g, "gasolina95")}{celda(g, "diesel")}</tr>' for g in grupos)
    return (f'<div class="table-wrap"><table class="gas-tabla"><thead><tr><th scope="col">{cabecera}</th><th scope="col">Gasolineras</th><th scope="col">Gasolina 95, media</th>'
            f'<th scope="col">Diésel, media</th></tr></thead><tbody>{filas}</tbody></table></div>')


def vecinas(codigo: str, cuantas: int = 6) -> list[str]:
    """Las provincias con la capital más cerca, sin cruzar el mar."""
    puntos = {p[0]: (p[2], p[3]) for p in PROVINCIAS}
    grupo = lambda c: "canarias" if c in ("35", "38") else "baleares" if c == "07" else "africa" if c in ("51", "52") else "peninsula"  # noqa: E731
    la, lo = puntos[codigo]
    distancia = lambda c: math.hypot(puntos[c][0] - la, (puntos[c][1] - lo) * math.cos(math.radians(la)))  # noqa: E731
    return sorted((c for c in puntos if c != codigo and grupo(c) == grupo(codigo)), key=distancia)[:cuantas]


def _cifras(zona: dict, codigo: str, resumen: dict, historico: dict) -> str:
    hoy = resumen["fecha"][:10]
    fichas = ""
    for k, (clave, rotulo, _) in enumerate(PRINCIPALES):
        media = zona["medias"].get(clave)
        if not media:
            continue
        semana = _cambio(media, _hace(historico, codigo, k, hoy, 7), "hace una semana")
        fichas += f"<li><span>{rotulo}, precio medio</span><strong>{_e(media)} €</strong><span>{semana}</span></li>"
        ahorro = (media - zona["minimos"][clave]) * DEPOSITO
        fichas += f"<li><span>{rotulo}, la más barata</span><strong>{_e(zona['minimos'][clave])} €</strong><span>{_e(ahorro, 2)} € menos por {DEPOSITO} litros que la media</span></li>"
    return f'<ul class="gas-cifras">{fichas}</ul>'


def _comparacion(zona: dict, espana: dict, nombre: str, puesto: int | None, codigo: str) -> str:
    """Una frase con lo que distingue a la provincia; cada una dice cosas distintas porque salen de sus datos."""
    frases = []
    for clave, _, texto in PRINCIPALES:
        if clave in zona["medias"]:
            c = round((zona["medias"][clave] - espana["medias"][clave]) * 100, 1)
            frases.append(f"{'la' if clave == 'gasolina95' else 'el'} {texto} cuesta " + ("lo mismo que" if abs(c) < 0.1 else f"{_e(abs(c), 1)} céntimos {'más' if c > 0 else 'menos'} por litro que") + " en el conjunto de España")
    s = "De media, " + " y ".join(frases) + "."
    if puesto:
        s += f" Entre las 48 provincias de la península y Baleares, es la {puesto}.ª más barata en gasolina 95." if puesto > 1 else " Es la provincia más barata de la península y Baleares en gasolina 95."
    if codigo in APARTE:
        s += f" En {APARTE[codigo]} los carburantes llevan otros impuestos, así que el precio no se compara sin más con el de la península."
    municipios = [m for m in zona["municipios"] if "gasolina95" in m["medias"]]
    if len(municipios) >= 4:
        barato, caro = min(municipios, key=lambda m: m["medias"]["gasolina95"]), max(municipios, key=lambda m: m["medias"]["gasolina95"])
        s += (f" De los municipios con tres gasolineras o más, el más barato de media es {escape(barato['nombre'])} ({_e(barato['medias']['gasolina95'])} €)"
              f" y el más caro, {escape(caro['nombre'])} ({_e(caro['medias']['gasolina95'])} €).")
    return f"<p>{s}</p>"


def _tabla_otros(zona: dict) -> str:
    filas = "".join(
        f'<tr><th scope="row">{n}</th><td class="gas-precio">{_e(zona["medias"][c])} €</td><td class="gas-precio">{_e(zona["minimos"][c])} €</td><td>{_miles(zona["venden"][c])}</td></tr>'
        for c, n in OTROS if c in zona["medias"]
    )
    return ('<div class="table-wrap"><table><thead><tr><th scope="col">Combustible</th><th scope="col">Media</th><th scope="col">El más barato</th><th scope="col">Gasolineras que lo venden</th></tr></thead>'
            f"<tbody>{filas}</tbody></table></div>") if filas else ""


def _puestos(resumen: dict) -> dict[str, int]:
    precios = sorted((z["medias"]["gasolina95"], c) for c, z in resumen["provincias"].items() if c not in APARTE and "gasolina95" in z["medias"])
    return {c: i for i, (_, c) in enumerate(precios, start=1)}


def _provincia(codigo: str, resumen: dict, historico: dict, dominio: str, anuncio: str) -> tuple[str, str, str]:
    zona, nombre = resumen["provincias"][codigo], NOMBRES[codigo]
    cuando = _cuando(resumen["fecha"])
    buscador = f"/gasolineras/?provincia={codigo}#gasolineras"
    primera, primer_diesel = (zona["baratas"][c][0] for c, *_ in PRINCIPALES)
    descripcion = (f"Las gasolineras más baratas de {nombre}: gasolina 95 desde {_e(zona['minimos']['gasolina95'])} € y diésel desde {_e(zona['minimos']['diesel'])} €. "
                   "Precio medio, municipios, marcas y evolución.")
    cerca = "".join(
        f'<li><a href="{ruta(c)}">{escape(NOMBRES[c])}</a> · <span class="gas-precio">{_e(resumen["provincias"][c]["medias"]["gasolina95"])} €</span></li>' for c in vecinas(codigo)
    )
    evolucion = grafico(historico, codigo, nombre)
    partes = [
        _cifras(zona, codigo, resumen, historico),
        _comparacion(zona, resumen["espana"], nombre, _puestos(resumen).get(codigo), codigo),
        f'<h2 id="gasolina">Gasolina 95 más barata en {escape(nombre)}</h2>', _tabla_baratas(zona, "gasolina95"),
        f'<h2 id="diesel">Diésel más barato en {escape(nombre)}</h2>', _tabla_baratas(zona, "diesel"),
        f'<p>¿Tienes tarjeta o aplicación de alguna marca? <a href="{buscador}">Pon tus descuentos</a> y la lista se ordena por lo que pagas tú. También puedes <a href="/mapa-trafico.html#provincia={codigo}">verlas en el mapa</a>, con los cortes y las cámaras de la DGT.</p>',
        anuncio,
        f"<h2 id=\"evolucion\">Cómo ha cambiado el precio en un año</h2>{evolucion}" if evolucion else "",
        f'<h2 id="municipios">Precio por municipio</h2>{_tabla_grupos(zona["municipios"], "Municipio")}<p>Municipios con tres gasolineras o más, de más a menos gasolineras.</p>' if zona["municipios"] else "",
        f'<h2 id="marcas">Precio por marca</h2>{_tabla_grupos(zona["marcas"], "Marca")}<p>Precio del panel, sin tarjetas ni descuentos. Marcas con tres gasolineras o más en la provincia.</p>' if zona["marcas"] else "",
        f"<h2>Otros combustibles</h2>{_tabla_otros(zona)}" if _tabla_otros(zona) else "",
        f'<h2>Provincias cercanas</h2><ul class="gas-lista">{cerca}</ul><p>Media de la gasolina 95. <a href="/gasolineras/#mapa">Ver el mapa de toda España</a> · <a href="/calculadora-coste-viaje.html">Calcular cuánto cuesta un viaje</a></p>' if cerca else "",
        boletin.acceso_guias(),
        f'<p class="fuentes">Precios del {cuando}, hora de la península. Fuente: <a href="{FUENTE}" rel="noopener">Ministerio para la Transición Ecológica, Geoportal de gasolineras</a>, con {_miles(zona["estaciones"])} gasolineras de venta al público en {escape(nombre)}. '
        "Renovamos esta página dos veces al día; el buscador pide los precios en el momento. Comprueba el del surtidor antes de repostar.</p>",
    ]
    migas = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Gasolineras", "item": f"{dominio}/gasolineras/"},
        {"@type": "ListItem", "position": 2, "name": nombre, "item": dominio + ruta(codigo)}]}
    cuerpo = f"""<section class="hero"><div class="wrap">
<p class="eyebrow"><a href="/gasolineras/">Gasolineras</a> · {cuando}</p>
<h1>Gasolineras más baratas en {escape(nombre)}</h1>
<p class="lead">La gasolina 95 más barata está a {_e(primera['precio'])} € en {escape(primera['municipio'])}, y el diésel, a {_e(primer_diesel['precio'])} € en {escape(primer_diesel['municipio'])}. Llenar {DEPOSITO} litros de gasolina allí sale {_e((zona['medias']['gasolina95'] - primera['precio']) * DEPOSITO, 2)} € más barato que en una gasolinera de precio medio.</p>
<a class="cta" href="{buscador}">Ver las abiertas ahora, con mis descuentos →</a>
</div></section>
<article class="wrap">
{"".join(p + chr(10) for p in partes if p)}</article>
<style>{ESTILO}</style>
<script>{SCRIPT}</script>
<script type="application/ld+json">{json.dumps(migas, ensure_ascii=False)}</script>"""
    return f"Gasolineras más baratas en {nombre} hoy", descripcion, cuerpo


# --------------------------------------------------------------------------- publicación

def bloque_nacional() -> str:
    """Para /gasolineras/: medias, mapa, evolución y marcas de toda España."""
    datos = cargar()
    if not datos:
        return ""
    resumen, historico = datos
    espana, hoy = resumen["espana"], resumen["fecha"][:10]
    lista = "".join(f'<li><a href="{ruta(c)}">{escape(n)}</a></li>' for c, n, *_ in PROVINCIAS)
    evolucion = grafico(historico, "ES", "España")
    puestos = _puestos(resumen)
    orden = sorted(puestos, key=puestos.get)
    barata, cara = orden[0], orden[-1]
    media = lambda c: _e(resumen["provincias"][c]["medias"]["gasolina95"])  # noqa: E731
    cambios = [
        f"{'la' if c == 'gasolina95' else 'el'} {t}, a {_e(espana['medias'][c])} €" + (f" ({x})" if (x := _cambio(espana["medias"][c], _hace(historico, "ES", k, hoy, 7), "hace una semana")) else "")
        for k, (c, _, t) in enumerate(PRINCIPALES)
    ]
    return (
        f"<style>{ESTILO}</style>"
        f'<h2 id="mapa" class="text-base font-bold text-slate-900 mt-6">Precio de la gasolina por provincia</h2>'
        f"<p>Media de España: {' y '.join(cambios)}. Sin contar Canarias, Ceuta y Melilla, que tienen otros impuestos, la gasolina más barata está en "
        f'<a class="underline" href="{ruta(barata)}">{escape(NOMBRES[barata])}</a> ({media(barata)} €) y la más cara, en <a class="underline" href="{ruta(cara)}">{escape(NOMBRES[cara])}</a> ({media(cara)} €).</p>'
        + mosaico(resumen)
        + f'<p class="text-xs text-slate-500">Gasolina 95, media de cada provincia el {_cuando(resumen["fecha"])}. Pulsa una para ver sus gasolineras más baratas, sus municipios y sus marcas.</p>'
        '<p><a class="underline" href="/mapa-trafico.html">Ver todas las gasolineras en el mapa</a>, con cargadores, cortes y cámaras de la DGT, y calcular dónde repostar en tu ruta.</p>'
        + f'<details><summary class="font-bold">Lista de provincias</summary><ul class="gas-lista">{lista}</ul></details>'
        + (f'<h2 id="evolucion" class="text-base font-bold text-slate-900 mt-6">Cómo ha cambiado el precio en un año</h2>{evolucion}<script>{SCRIPT}</script>' if evolucion else "")
        + f'<h2 id="marcas" class="text-base font-bold text-slate-900 mt-6">Qué marcas son más baratas</h2>{_tabla_grupos(sorted(espana["marcas"], key=lambda m: m["medias"]["gasolina95"]), "Marca")}'
        '<p class="text-xs text-slate-500">Precio del panel, sin tarjetas ni descuentos, en toda España y de más barata a más cara. Marcas con 40 gasolineras o más.</p>'
        '<h2 id="datos" class="text-base font-bold text-slate-900 mt-6">Datos abiertos</h2>'
        '<p>Puedes usar estas medias en tu web, tu trabajo o tu noticia citando a AutoCalc España y al Ministerio: '
        '<a class="underline" href="/datos/gasolineras.csv">precio de hoy por provincia (CSV)</a> y <a class="underline" href="/datos/gasolineras-historico.csv">evolución del último año (CSV)</a>.</p>'
        f'<p class="text-xs text-slate-500">Fuente: <a class="underline" href="{FUENTE}" rel="noopener">Ministerio para la Transición Ecológica, Geoportal de gasolineras</a>. {_miles(espana["estaciones"])} gasolineras de venta al público.</p>'
    )


def _publicar_datos(output_dir: str, resumen: dict, historico: dict) -> None:
    carpeta = os.path.join(output_dir, "datos")
    os.makedirs(carpeta, exist_ok=True)

    def guardar(nombre: str, filas: list[list]) -> None:
        texto = io.StringIO()
        csv.writer(texto, lineterminator="\n").writerows(filas)
        with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as f:
            f.write(texto.getvalue())

    claves = [c for c, *_ in PRINCIPALES] + [c for c, _ in OTROS]
    guardar("gasolineras.csv", [["fecha", "codigo_ine", "provincia", "gasolineras", *(f"{c}_media" for c in claves), *(f"{c}_minimo" for c in claves)]] + [
        [resumen["fecha"], c, n, z["estaciones"], *(z["medias"].get(k, "") for k in claves), *(z["minimos"].get(k, "") for k in claves)]
        for c, n, z in [("ES", "España", resumen["espana"])] + [(c, n, resumen["provincias"][c]) for c, n in sorted(NOMBRES.items())]
    ])
    guardar("gasolineras-historico.csv", [["fecha", "codigo_ine", "provincia", "gasolina95_media", "diesel_media"]] + [
        [f, c, NOMBRES.get(c, "España"), *("" if v is None else v for v in historico[f][c])] for f in sorted(historico) for c in sorted(historico[f])
    ])


def publicar(output_dir: str, dominio: str, verificacion: str = "", script_anuncios: str = "", anuncio: str = "") -> list[tuple[str, str, str]]:
    """Escribe las 52 páginas y los datos abiertos. Devuelve las entradas del sitemap."""
    datos = cargar()
    if not datos:
        return []
    resumen, historico = datos
    os.makedirs(os.path.join(output_dir, "gasolineras"), exist_ok=True)
    entradas = []
    for codigo in NOMBRES:
        titulo, descripcion, cuerpo = _provincia(codigo, resumen, historico, dominio, anuncio)
        archivo = ruta(codigo).lstrip("/")
        html = _pagina(titulo, descripcion, dominio + ruta(codigo), cuerpo, dominio, verificacion, tipo="website", medir=True, script_anuncios=script_anuncios)
        with open(os.path.join(output_dir, archivo), "w", encoding="utf-8") as f:
            f.write(aplicar_marca(html, "gasolineras/index.html"))
        entradas.append((archivo, dominio + ruta(codigo), titulo))
    _publicar_datos(output_dir, resumen, historico)
    return entradas


def fechas() -> dict[str, str]:
    """{archivo: fecha} para el lastmod del sitemap."""
    datos = cargar()
    if not datos:
        return {}
    dia = datos[0]["fecha"][:10]
    return {ruta(c).lstrip("/"): dia for c in NOMBRES} | {"gasolineras/index.html": dia}
