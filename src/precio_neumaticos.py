"""Página «Precio de los neumáticos por medida»: datos propios, sacados cada día de los catálogos de las tiendas.

El precio «desde» de cada tienda es el de su oferta más barata en esa medida (data/feeds/neumaticos/<medida>.json
guarda siempre la más barata de cada una). No se compara el mismo modelo entre tiendas, y la página lo dice.
"""

import json
import os
from datetime import datetime, timezone
from html import escape

import boletin
from catalogo import MEDIDAS_ESPANA
from guias import _pagina, fecha_larga
from marca import aplicar_marca

DATOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "feeds")
ARCHIVO = "precio-neumaticos.html"
TIENDAS = (("norauto", "Norauto"), ("neumaticos", "Neumaticos.es"))
MIN_OFERTAS = 50

ESTILO = """
.pn-tabla td,.pn-tabla th{font-variant-numeric:tabular-nums}.pn-tabla th small{font-weight:400;display:block;color:#4a5962;font-size:.84rem;line-height:1.4}.pn-tabla .n{white-space:nowrap;font-weight:700}
.pn-barras{list-style:none;padding:16px;margin:16px 0;background:#fffef9;border:1px solid #202a31;display:grid;gap:9px}
.pn-barras li{display:grid;grid-template-columns:78px 1fr;align-items:center;gap:10px}.pn-barras span{display:flex;align-items:center;gap:8px;font-weight:700;white-space:nowrap}
.pn-barras i{display:block;height:18px;background:#0284c7;border-radius:0 4px 4px 0}.table-wrap table{margin:0!important}
"""


def _e(x: float, decimales: int = 2) -> str:
    return f"{x:,.{decimales}f}".replace(",", "·").replace(".", ",").replace("·", ".")


def cargar(carpeta: str = DATOS) -> tuple[str, list[dict]]:
    """(fecha AAAA-MM-DD, medidas con lo más barato de cada tienda), de menor a mayor llanta."""
    with open(os.path.join(carpeta, "neumaticos.json"), encoding="utf-8") as f:
        fecha = datetime.fromtimestamp(json.load(f)["generated_at_unix"], timezone.utc).date().isoformat()
    coches: dict[tuple[int, int, int], str] = {}
    for a, p, l, *_, texto in MEDIDAS_ESPANA:
        coches.setdefault((a, p, l), texto)
    medidas = []
    for (a, p, l), texto in coches.items():
        try:
            with open(os.path.join(carpeta, "neumaticos", f"{a}-{p}-{l}.json"), encoding="utf-8") as f:
                d = json.load(f)["data"]
        except OSError:
            continue
        desde: dict[str, float] = {}
        for o in d["offers"]:
            desde[o["merchant"]] = min(desde.get(o["merchant"], float("inf")), o["price_eur"])
        if d["offer_count"] >= MIN_OFERTAS and all(t in desde for t, _ in TIENDAS):
            medidas.append({"medida": (a, p, l), "coches": texto, "ofertas": d["offer_count"], "desde": desde, "minimo": min(desde.values())})
    return fecha, sorted(medidas, key=lambda m: (m["medida"][2], m["medida"][0], m["medida"][1]))


def por_llanta(medidas: list[dict]) -> list[tuple[int, float, int]]:
    """(llanta, media del precio más bajo de sus medidas, cuántas). Solo con tres medidas o más."""
    grupos: dict[int, list[float]] = {}
    for m in medidas:
        grupos.setdefault(m["medida"][2], []).append(m["minimo"])
    return [(l, sum(v) / len(v), len(v)) for l, v in sorted(grupos.items()) if len(v) >= 3]


def publicar(output_dir: str, dominio: str, verificacion: str = "", script_anuncios: str = "", anuncio: str = "", aviso: str = "") -> list[tuple[str, str, str]]:
    fecha, medidas = cargar()
    if len(medidas) < 10:
        return []
    llantas = por_llanta(medidas)
    alto = max(v for _, v, _ in llantas)
    # La diferencia es entre la oferta más barata de una tienda y la de la otra, no entre neumáticos iguales.
    diferencias = sorted(max(m["desde"].values()) - min(m["desde"].values()) for m in medidas)
    mediana = diferencias[len(diferencias) // 2]
    barato, caro = min(medidas, key=lambda m: m["minimo"]), max(medidas, key=lambda m: m["minimo"])
    nombre = lambda m: "{}/{} R{}".format(*m["medida"])  # noqa: E731
    comunes = sorted(medidas, key=lambda m: -m["ofertas"])[:2]
    barras = "".join(
        f'<li><span>Llanta {l}</span><span><i style="width:{v / alto * 62:.0f}%"></i>{_e(v, 0)} €</span></li>' for l, v, _ in llantas
    )

    def fila(m: dict) -> str:
        a, p, l = m["medida"]
        enlace = f"/calculadora-equivalencia-neumaticos.html?a1={a}&amp;p1={p}&amp;l1={l}&amp;a2={a}&amp;p2={p}&amp;l2={l}"
        tiendas = "".join(f'<td class="n">{_e(m["desde"][t])} €</td>' for t, _ in TIENDAS)
        return (
                f'<tr><th scope="row"><a href="{enlace}">{nombre(m)}</a><small>{escape(m["coches"])}</small></th><td class="n">{_e(m["minimo"])} €</td>'
                f'<td class="n">{_e(m["minimo"] * 4, 0)} €</td>{tiendas}<td>{_e(m["ofertas"], 0)}</td></tr>'
        )

    titulo = "Precio de los neumáticos por medida en España"
    descripcion = (f"Cuánto cuesta un neumático en {len(medidas)} medidas habituales: {nombre(comunes[0])} desde {_e(comunes[0]['minimo'])} € y {nombre(comunes[1])} "
                   f"desde {_e(comunes[1]['minimo'])} €. Actualizado cada día.")
    migas = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Calculadoras", "item": f"{dominio}/"},
        {"@type": "ListItem", "position": 2, "name": titulo, "item": f"{dominio}/{ARCHIVO}"}]}
    cuerpo = f"""<section class="hero"><div class="wrap">
<p class="eyebrow">Precios del {fecha_larga(fecha)}</p>
<h1>{titulo}</h1>
<p class="lead">Lo más barato de cada medida, tienda por tienda. Cuatro ruedas {nombre(comunes[1])} salen desde {_e(comunes[1]['minimo'] * 4, 0)} €, sin montaje.</p>
<a class="cta" href="/calculadora-equivalencia-neumaticos.html">Ver los precios de mi medida →</a>
</div></section>
<article class="wrap">
<h2>Cuánto sube el precio con la llanta</h2>
<p>Media del neumático más barato de cada medida, por unidad:</p>
<ul class="pn-barras">{barras}</ul>
<p>Si el coche admite dos medidas en su ficha técnica, la de llanta más pequeña suele costar menos cada vez que toca cambiar ruedas. <a href="/calculadora-equivalencia-neumaticos.html">Comprueba si son equivalentes</a> antes de comprar.</p>
<h2>Cambia mucho de una tienda a otra</h2>
<p>En la mitad de las medidas, la oferta más barata de una tienda y la de la otra se separan {_e(mediana, 0)} € o más por rueda. No son el mismo neumático: cada tienda trabaja marcas distintas en la gama más económica. De la lista, la medida más barata es la {nombre(barato)} ({_e(barato['minimo'])} €) y la más cara, la {nombre(caro)} ({_e(caro['minimo'])} €).</p>
{anuncio}
<h2>Precio de cada medida</h2>
<div class="table-wrap"><table class="pn-tabla"><thead><tr><th scope="col">Medida y coches</th><th scope="col">Desde</th><th scope="col">Cuatro ruedas</th>{"".join(f'<th scope="col">{n}, desde</th>' for _, n in TIENDAS)}<th scope="col">Ofertas</th></tr></thead>
<tbody>{"".join(map(fila, medidas))}</tbody></table></div>
<p>Pulsa una medida para ver los modelos, con su carga, su velocidad y su etiqueta europea.</p>
<h2>Qué incluye y qué no</h2>
<ul class="check">
<li>Es el precio por neumático. El montaje, el equilibrado y la válvula van aparte.</li>
<li>Norauto suma la ecotasa al pagar, unos 2 € por rueda.</li>
<li>El más barato no siempre vale para tu coche: el índice de carga y el código de velocidad tienen que ser iguales o mayores que los de tu ficha técnica.</li>
</ul>
{boletin.acceso_guias()}
<p class="fuentes">Fuente: catálogos de Norauto y Neumaticos.es del {fecha_larga(fecha)}, medidas con {MIN_OFERTAS} ofertas o más. Son tiendas con las que tenemos acuerdo de afiliación: si compras desde nuestros enlaces podemos ganar una comisión, sin coste para ti. Puedes citar estos datos enlazando a esta página.</p>
{aviso}
</article>
<style>{ESTILO}</style>
<script type="application/ld+json">{json.dumps(migas, ensure_ascii=False)}</script>"""
    url = f"{dominio}/{ARCHIVO}"
    html = _pagina(titulo, descripcion, url, cuerpo, dominio, verificacion, tipo="website", medir=True, script_anuncios=script_anuncios)
    with open(os.path.join(output_dir, ARCHIVO), "w", encoding="utf-8") as f:
        f.write(aplicar_marca(html, ARCHIVO))
    return [(ARCHIVO, url, titulo)]
