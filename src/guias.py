"""Guías prácticas de AutoCalc España.

Cada guía explica, con datos de la normativa española, lo que hay detrás de una
calculadora del sitio y enlaza a ella. Se publican en /guias/<slug>.html y en el
índice /guias/. El contenido es propio; las cifras legales se indican con su norma.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from marca import aplicar_marca

ACTUALIZADO = "diciembre de 2026"


@dataclass(frozen=True)
class Guia:
    slug: str
    titulo: str
    descripcion: str
    entradilla: str
    calculadora: tuple[str, str]  # (texto del botón, enlace)
    cuerpo: str


GUIAS: tuple[Guia, ...] = (
    Guia(
        slug="neumaticos-equivalentes-itv",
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
        calculadora=("Calcular la equivalencia de mis neumáticos", "/?tab=itv#sec-itv"),
        cuerpo="""
<h2>Qué se considera un neumático equivalente</h2>
<p>La referencia es siempre la medida que aparece en la ficha técnica (tarjeta ITV) o en el certificado de conformidad del vehículo. El Reglamento General de Vehículos admite montar otra medida sin tramitar una reforma cuando el nuevo neumático cumple a la vez tres condiciones:</p>
<ol class="check">
<li><strong>Índice de carga igual o superior</strong> al del neumático de la ficha técnica.</li>
<li><strong>Código de velocidad igual o superior</strong> al de la ficha técnica.</li>
<li><strong>Mismo diámetro exterior</strong>, con una tolerancia de ±3 %. Además, el perfil de la llanta tiene que corresponder al neumático que se monta.</li>
</ol>
<p>Si falla cualquiera de las tres, el cambio deja de ser una equivalencia y pasa a ser una <strong>reforma</strong> que debe legalizarse en una estación ITV según el Manual de Reformas de Vehículos, con su documentación y anotación en la ficha técnica.</p>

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
<p>La regla general es igual o superior. Hay casos particulares para neumáticos de invierno: consúltalos en tu estación ITV antes de montarlos.</p>
<h3>¿Quién decide si es equivalente?</h3>
<p>La estación ITV en la inspección. Las calculadoras, también la nuestra, son una comprobación previa orientativa.</p>
""",
    ),
    Guia(
        slug="caballos-fiscales",
        titulo="Caballos fiscales (CVF): qué son, cómo se calculan y para qué sirven",
        descripcion=(
            "La potencia fiscal no es la potencia del motor: es un valor para el impuesto de circulación. "
            "Fórmulas oficiales para gasolina, diésel y eléctricos, con ejemplos."
        ),
        entradilla=(
            "Los caballos fiscales aparecen en la ficha técnica y deciden cuánto pagas de impuesto de "
            "circulación, pero no miden la fuerza del motor. Te explicamos de dónde salen y cómo calcularlos."
        ),
        calculadora=("Calcular los caballos fiscales de un coche", "/?tab=dgt#sec-dgt"),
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
        titulo="Cuánto cuesta un viaje en coche: cómo calcular el combustible y ahorrar",
        descripcion=(
            "La fórmula del gasto en combustible de un viaje, cómo saber tu consumo real y qué hace "
            "que suba. Con ejemplo de cálculo y consejos para gastar menos."
        ),
        entradilla=(
            "El coste en combustible de un viaje se calcula con tres datos: kilómetros, consumo y precio del "
            "litro. El que más se suele equivocar es el consumo; aquí te explicamos cómo medir el tuyo."
        ),
        calculadora=("Calcular el coste de mi viaje", "/?tab=consumo#sec-consumo"),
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
    ),
    Guia(
        slug="diesel-hibrido-o-glp",
        titulo="¿Diésel, gasolina, híbrido o GLP? Cómo saber qué coche te compensa",
        descripcion=(
            "Qué cuenta de verdad al elegir motor: kilómetros al año, tipo de trayecto, precio de compra, "
            "etiqueta ambiental de la DGT y coste por kilómetro. Con un método paso a paso."
        ),
        entradilla=(
            "No hay un motor mejor para todo el mundo. Lo que decide es cuántos kilómetros haces, por dónde "
            "y cuánto más cuesta el coche al comprarlo. Así puedes calcular cuándo se recupera la diferencia."
        ),
        calculadora=("Comparar diésel, híbrido y GLP con mis datos", "/?tab=amortizacion#sec-amortizacion"),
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
<li>Ahorro al año = (coste por km de la opción cara de comprar − coste por km de la otra) × kilómetros al año, en valor absoluto.</li>
<li>Años para recuperar la diferencia = diferencia de precio de compra ÷ ahorro al año.</li>
</ol>
<p>Ejemplo orientativo: si un híbrido cuesta 3.000 € más que su versión de gasolina y te ahorra 2 litros cada 100 km con el litro a 1,55 €, ahorras 3,10 € cada 100 km. Haciendo 15.000 km al año son 465 € al año, y la diferencia se recupera en unos seis años y medio. Con 30.000 km al año, en algo más de tres.</p>
<p>Conviene añadir al cálculo el mantenimiento, el seguro y el valor de reventa, que también cambian según el motor.</p>

<h2>Las etiquetas ambientales de la DGT</h2>
<div class="table-wrap"><table>
<tr><th>Etiqueta</th><th>A quién se da (turismos)</th></tr>
<tr><td>0 emisiones</td><td>Eléctricos y enchufables con al menos 40 km de autonomía eléctrica.</td></tr>
<tr><td>ECO</td><td>Híbridos no enchufables, enchufables con menos de 40 km de autonomía y coches de gas (GLP o gas natural).</td></tr>
<tr><td>C</td><td>Gasolina matriculados desde 2006 y diésel desde septiembre de 2015 (normas Euro 4, 5 y 6 en gasolina; Euro 6 en diésel).</td></tr>
<tr><td>B</td><td>Gasolina matriculados desde 2001 y diésel desde 2006.</td></tr>
</table></div>
<p>Los coches sin etiqueta tienen cada vez más restricciones en las zonas de bajas emisiones de las grandes ciudades. Comprueba la etiqueta exacta de un coche concreto con su matrícula en la sede electrónica de la DGT.</p>

<h2>El caso del GLP</h2>
<p>El autogás suele costar bastante menos por litro que la gasolina, aunque el motor gasta algo más de GLP que de gasolina. Da etiqueta ECO y muchos coches de GLP pueden funcionar también con gasolina. La pega es encontrar surtidores en algunas zonas; revisa los que tienes cerca antes de decidir.</p>

<h2>Preguntas frecuentes</h2>
<h3>¿Sigue compensando el diésel?</h3>
<p>Para quien hace muchos kilómetros por carretera puede seguir siendo la opción más barata por kilómetro, pero ten en cuenta las restricciones de acceso y el precio de compra.</p>
<h3>¿Y un eléctrico?</h3>
<p>Depende sobre todo de dónde puedas cargar. Con carga en casa el coste por kilómetro suele ser muy bajo; nuestra calculadora de carga te ayuda a estimarlo.</p>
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
.lista-guias{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));margin:24px 0}
.lista-guias a{display:block;padding:18px;text-decoration:none;color:inherit}.lista-guias strong{display:block;font-size:1.05rem;margin-bottom:6px}
"""


def _pagina(titulo: str, descripcion: str, url: str, cuerpo: str, dominio: str, verificacion: str,
            tipo: str = "article") -> str:
    meta_verif = (f'<meta name="google-site-verification" content="{escape(verificacion, quote=True)}">'
                  if verificacion else "")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} | AutoCalc España</title>
<meta name="description" content="{escape(descripcion, quote=True)}">
<link rel="canonical" href="{escape(url, quote=True)}">
<meta name="robots" content="index,follow,max-image-preview:large">
{meta_verif}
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
<p>AutoCalc España · <a href="/guias/">Guías</a> · <a href="/quienes-somos.html">Quiénes somos</a> · <a href="/aviso-legal.html">Aviso legal</a> · <a href="/privacidad-cookies.html">Privacidad y cookies</a></p>
<p>Información orientativa. Comprueba siempre la ficha técnica de tu vehículo y la normativa vigente.</p>
</div></footer>
</body>
</html>
"""


def _articulo(g: Guia, dominio: str) -> str:
    url = f"{dominio}/guias/{g.slug}.html"
    ld = (
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article",'
        f'"headline":{_json(g.titulo)},"description":{_json(g.descripcion)},"inLanguage":"es-ES",'
        f'"mainEntityOfPage":{_json(url)},"author":{{"@type":"Person","name":"José Javier Martínez Campano",'
        f'"url":"https://josejm.es"}},"publisher":{{"@type":"Organization","name":"AutoCalc España","url":{_json(dominio + "/")}}}}}'
        "</script>"
    )
    texto, enlace = g.calculadora
    return f"""<section class="hero"><div class="wrap">
<p class="eyebrow">Guía práctica · actualizada en {ACTUALIZADO}</p>
<h1>{escape(g.titulo)}</h1>
<p class="lead">{escape(g.entradilla)}</p>
<a class="cta" href="{enlace}">{escape(texto)} →</a>
</div></section>
<article class="wrap">
{g.cuerpo}
<p><a class="cta" href="{enlace}">{escape(texto)} →</a></p>
<p class="fuentes">Fuentes: Reglamento General de Vehículos (Real Decreto 2822/1998) y Manual de Reformas de Vehículos del Ministerio de Industria, en su versión vigente. Esta guía es informativa: la decisión final sobre un vehículo concreto corresponde a la estación ITV, la DGT o el ayuntamiento, según el caso.</p>
</article>
{ld}"""


def _json(texto: str) -> str:
    import json

    return json.dumps(texto, ensure_ascii=False)


def _indice(dominio: str) -> str:
    tarjetas = "".join(
        f'<a class="card" href="/guias/{g.slug}.html"><strong>{escape(g.titulo)}</strong>'
        f"<span>{escape(g.descripcion)}</span></a>"
        for g in GUIAS
    )
    return f"""<section class="hero"><div class="wrap">
<p class="eyebrow">Guías prácticas</p>
<h1>Guías para entender los números de tu coche</h1>
<p class="lead">Explicamos, con la normativa española delante, lo que hay detrás de cada calculadora: equivalencias de neumáticos, caballos fiscales, coste de los viajes y qué motor compensa.</p>
</div></section>
<section class="wrap"><div class="lista-guias">{tarjetas}</div>
<p>¿Echas en falta alguna guía? Escríbenos desde <a href="/quienes-somos.html">Quiénes somos</a>.</p></section>"""


def publicar_guias(output_dir: str, dominio: str, verificacion: str = "") -> list[tuple[str, str, str]]:
    """Escribe las guías y devuelve las entradas para el sitemap (archivo, url, título)."""
    import os

    carpeta = os.path.join(output_dir, "guias")
    os.makedirs(carpeta, exist_ok=True)
    entradas = []
    for g in GUIAS:
        url = f"{dominio}/guias/{g.slug}.html"
        html = _pagina(g.titulo, g.descripcion, url, _articulo(g, dominio), dominio, verificacion)
        with open(os.path.join(carpeta, f"{g.slug}.html"), "w", encoding="utf-8") as f:
            f.write(aplicar_marca(html, f"guias/{g.slug}.html"))
        entradas.append((f"guias/{g.slug}.html", url, g.titulo))
    url = f"{dominio}/guias/"
    html = _pagina("Guías prácticas", "Guías sobre neumáticos e ITV, caballos fiscales, coste de los viajes y elección de motor.",
                   url, _indice(dominio), dominio, verificacion, tipo="website")
    with open(os.path.join(carpeta, "index.html"), "w", encoding="utf-8") as f:
        f.write(aplicar_marca(html, "guias/"))
    entradas.insert(0, ("guias/index.html", url, "Guías prácticas de AutoCalc España"))
    return entradas
