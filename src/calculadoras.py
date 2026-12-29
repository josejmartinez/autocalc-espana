"""Una página por calculadora, cada una con su dirección, su explicación y sus ejemplos.

La portada sigue teniendo todas juntas, pero un buscador solo puede enseñar una dirección por búsqueda:
quien busca «caballos fiscales» debe caer en la calculadora de caballos fiscales. Cada página lleva solo
su bloque de la plantilla (las marcas <!--calc:clave--> de build.py) y un texto propio: nada se repite
de una a otra ni de las guías, que explican el tema con más detalle y se enlazan.

Para añadir una: márcala en la plantilla y apúntala en PAGINAS. El menú y la lista de la portada salen de aquí.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from html import escape

import itp


@dataclass(frozen=True)
class Pagina:
    clave: str
    archivo: str
    seccion: str  # pestaña de la portada a la que pertenece
    bloques: tuple[str, ...]  # marcas de la plantilla que se quedan
    grupo: str
    icono: str
    menu: str
    titulo: str
    descripcion: str
    h1: str
    entradilla: str
    resumen: str  # una línea en la lista de la portada
    texto: Callable[["Datos"], str]
    preguntas: tuple[tuple[str, str], ...]
    guias: tuple[str, ...] = ()
    candidatas: bool = False  # tabla de medidas candidatas (solo neumáticos)

    @property
    def ruta(self) -> str:
        return "/" + self.archivo.removesuffix("index.html")


@dataclass(frozen=True)
class Datos:
    """Lo que las páginas calculan al generarse, para no escribir cifras a mano."""

    gasolina: float
    gasoleo: float
    fecha_precios: str
    fuente_precios: str
    rutas: list
    medidas: list
    en_venta: dict
    diametro: Callable[[int, int, int], float]
    averias: list = field(default_factory=list)
    zonas: str = ""


def _n(valor: float, decimales: int = 0, signo: bool = False) -> str:
    texto = f"{valor:{'+' if signo else ''},.{decimales}f}"
    return texto.replace(",", "·").replace(".", ",").replace("·", ".").replace("-", "−")


def _h2(texto: str) -> str:
    return f'<h2 class="text-base font-bold text-slate-900 mt-6">{texto}</h2>'


def _junto(celda: str) -> str:
    """Que una cifra no se separe de su unidad ni una medida de su llanta al partir la línea."""
    return re.sub(r"(?<=\d) (?=€|mm|cm³|km|kWh|L/|R\d)|(?<=desde) (?=\d)", "\u00a0", celda)


def _tabla(titulo: str, cabecera: tuple[str, ...], filas: list[tuple[str, ...]], ancho: int = 420) -> str:
    """Tabla con su título accesible. Las celdas llegan ya en HTML."""
    th = "".join(f'<th scope="col" class="py-2 pr-3">{c}</th>' for c in cabecera)
    tr = "".join(
        '<tr class="border-t border-slate-200">'
        + f'<th scope="row" class="py-2 pr-3 text-left align-top font-semibold">{_junto(f[0])}</th>'
        + "".join(f'<td class="py-2 pr-3 align-top">{_junto(c)}</td>' for c in f[1:]) + "</tr>"
        for f in filas
    )
    return (
        f'<div class="overflow-x-auto" tabindex="0" role="region" aria-label="{escape(titulo, quote=True)}, se desplaza en horizontal">'
        f'<table class="w-full text-xs text-slate-700" style="min-width:{ancho}px"><caption class="sr-only">{escape(titulo)}</caption>'
        f'<thead><tr class="text-left text-slate-500">{th}</tr></thead><tbody>{tr}</tbody></table></div>'
    )


def _lista(*puntos: str) -> str:
    return '<ul class="list-disc list-inside space-y-1">' + "".join(f"<li>{p}</li>" for p in puntos) + "</ul>"


# --------------------------------------------------------------------------- neumáticos

def _equivalencia(d: Datos) -> str:
    filas, vistas = [], set()
    for a1, p1, l1, a2, p2, l2, coches in d.medidas:
        if (a1, p1, l1) in vistas or len(filas) >= 14:
            continue
        vistas.add((a1, p1, l1))
        d1, d2 = d.diametro(a1, p1, l1), d.diametro(a2, p2, l2)
        precio = d.en_venta.get((a2, p2, l2), (None,))[0]
        filas.append((
            f"{a1}/{p1} R{l1}",
            f'<a class="underline" rel="nofollow" href="/calculadora-equivalencia-neumaticos.html?a1={a1}&amp;p1={p1}&amp;l1={l1}&amp;a2={a2}&amp;p2={p2}&amp;l2={l2}">{a2}/{p2} R{l2}</a>',
            f"{_n(d1, 1)} → {_n(d2, 1)} mm", f"{_n((d2 - d1) / d1 * 100, 2, True)} %",
            f"desde {_n(precio, 2)} €" if precio else "—", escape(coches),
        ))
    return (
        _h2("Qué comprueba la calculadora")
        + "<p>Compara la medida de tu ficha técnica con la que quieres montar en los cuatro puntos que mira la estación:</p>"
        + _lista(
            "<strong>Diámetro exterior:</strong> no puede cambiar más de un 3 %, ni hacia arriba ni hacia abajo.",
            "<strong>Índice de carga:</strong> igual o mayor que el de la ficha.",
            "<strong>Código de velocidad:</strong> igual o mayor que el de la ficha.",
            "<strong>Ancho de llanta:</strong> te decimos el intervalo orientativo; el exacto lo da el fabricante del neumático.",
        )
        + _h2("Cambios habituales, ya calculados")
        + "<p>Medidas corrientes en España y un cambio frecuente para cada una. Pulsa la nueva para ver el cálculo completo y los precios.</p>"
        + _tabla("Cambios de medida habituales", ("De serie", "Cambio", "Diámetro", "Variación", "Precio de hoy", "La llevan, por ejemplo"), filas, 640)
        + '<p class="text-xs text-slate-500">El precio es el más bajo por unidad de la medida nueva en las tiendas asociadas, sin montaje. Que la variación quepa en el 3 % no asegura que el neumático entre sin rozar.</p>'
        + _h2("Si no cumple")
        + "<p>Puedes elegir otra medida de la tabla de candidatas, que ya están filtradas por diámetro, o legalizar el cambio como reforma. "
        "Antes, mira si la medida aparece en la ficha técnica o en el certificado de conformidad: si está ahí, no hay nada que justificar.</p>"
    )


def _et(d: Datos) -> str:
    base_j, base_et = 7.0, 40
    filas = []
    for j, et in ((7.0, 30), (7.5, 45), (7.5, 35), (8.0, 45), (8.0, 35), (8.5, 40)):
        medio = (j - base_j) * 25.4 / 2
        dentro, fuera, vias = medio - (base_et - et), medio + (base_et - et), (base_et - et) * 2
        filas.append((f"{_n(j, 1)}J ET{et}", f"{_n(dentro, 1, True)} mm", f"{_n(fuera, 1, True)} mm", f"{_n(vias, 0, True)} mm"))
    return (
        _h2("Qué es el ET de una llanta")
        + "<p>El ET (del alemán <em>Einpresstiefe</em>), también llamado bombeo u <em>offset</em>, son los milímetros que hay entre el centro de la llanta y la cara que se apoya en el buje. "
        "Va grabado en la propia llanta, por ejemplo «7Jx16 ET45».</p>"
        + _lista(
            "<strong>Menos ET</strong>: la rueda sale hacia fuera y se acerca a la aleta.",
            "<strong>Más ET</strong>: la rueda se mete y se acerca a la suspensión.",
            "<strong>Llanta más ancha</strong> con el mismo ET: crece la mitad hacia cada lado.",
        )
        + _h2("Ejemplos partiendo de una llanta 7J ET40")
        + _tabla("Efecto de cambiar de llanta", ("Llanta nueva", "Hacia la suspensión", "Hacia la aleta", "Ancho de vías"), filas)
        + '<p class="text-xs text-slate-500">Con signo más, la rueda ocupa más sitio por ese lado; con signo menos, deja hueco.</p>'
        + _h2("¿Y si pongo separadores?")
        + "<p>Un separador resta su grosor al ET. Con uno de 10 mm, una llanta ET45 se comporta como si fuera ET35: la rueda sale 10 mm y el ancho de vías crece 20 mm entre los dos lados. "
        "Los separadores y los cambios de llanta pueden ser una reforma, así que pregunta en tu estación ITV antes de comprarlos.</p>"
        + _h2("Mide antes de comprar")
        + "<p>El cálculo compara dos llantas entre sí; no sabe cuánto hueco queda en tu coche. Gira el volante a tope y mide con la rueda puesta la distancia a la aleta, al amortiguador y a los latiguillos, y repítelo con el coche cargado.</p>"
    )


# --------------------------------------------------------------------------- combustible

def _viaje(d: Datos) -> str:
    filas = []
    for origen, destino, km, l100 in d.rutas:
        if any(f[0].startswith(f"{destino} – {origen}") for f in filas):
            continue
        filas.append((
            f"{origen} – {destino}",
            f'<a class="underline" rel="nofollow" href="/calculadora-coste-viaje.html?km={km}&amp;l100={l100}">{_n(km)} km</a>',
            f"{_n(km * l100 / 100 * d.gasolina, 2)} €", f"{_n(km * 4.9 / 100 * d.gasoleo, 2)} €",
        ))
    return (
        _h2("Cuánto cuesta el combustible en los viajes más habituales")
        + f"<p>Solo ida y sin peajes, con el precio medio de España del {escape(d.fecha_precios)} según {escape(d.fuente_precios)}: {_n(d.gasolina, 3)} €/L la gasolina 95 y {_n(d.gasoleo, 3)} €/L el gasóleo A. "
        "Pulsa los kilómetros para poner tu consumo y tu gasolinera.</p>"
        + _tabla("Coste de combustible por trayecto", ("Trayecto", "Distancia", "Gasolina", "Diésel"), filas)
        + '<p class="text-xs text-slate-500">Consumos de ejemplo: de 5,4 a 6,2 L/100 km en gasolina, según la ruta, y 4,9 en diésel. Las distancias son por carretera, redondeadas.</p>'
        + _h2("Qué cuenta y qué no")
        + _lista(
            "<strong>Combustible y peajes</strong> son lo que pagas en el viaje, y lo que se reparte entre los ocupantes.",
            "<strong>Desgaste</strong> es una estimación aparte: neumáticos, aceite y revisiones que se acercan con cada kilómetro.",
            "<strong>El tiempo</strong> no incluye paradas ni atascos.",
        )
        + _h2("Tres formas de gastar menos")
        + _lista(
            "Reposta antes de entrar en la autopista: las áreas de servicio suelen ser más caras. Mira <a class=\"underline\" href=\"/gasolineras/\">las gasolineras de tu zona</a>.",
            "Quita la baca y el cofre si no los usas.",
            "Baja de 120 a 110 km/h: en 300 km tardas unos 14 minutos más.",
        )
    )


def _consumo(d: Datos) -> str:
    filas = [(f"{_n(l, 1)} L/100 km", f"{_n(100 / l, 1)} km/L", f"{_n(l * d.gasolina, 2)} €", f"{_n(l * 150 * d.gasolina)} €")
             for l in (4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 8.0, 9.0, 10.0, 12.0)]
    return (
        _h2("La cuenta")
        + "<p>Litros que han entrado, por 100, entre los kilómetros recorridos. Si entran 42,5 litros después de 740 km: 42,5 × 100 ÷ 740 = <strong>5,7 L/100 km</strong>.</p>"
        + _h2("Cómo medirlo bien")
        + _lista(
            "Llena hasta que salte el surtidor y pon a cero el cuentakilómetros parcial.",
            "Gasta al menos medio depósito: con pocos litros, un pequeño error cambia mucho el resultado.",
            "Vuelve a llenar, mejor en el mismo surtidor, y apunta los litros del recibo.",
            "Repítelo en dos o tres repostajes y quédate con la media.",
        )
        + _h2("De litros a los 100 a kilómetros por litro")
        + _tabla("Equivalencia de consumos y coste", ("Consumo", "Equivale a", "Cada 100 km", "15.000 km al año"), filas)
        + f'<p class="text-xs text-slate-500">Coste con la gasolina 95 a {_n(d.gasolina, 3)} €/L, media de España del {escape(d.fecha_precios)}.</p>'
        + _h2("Si gasta más que antes")
        + "<p>Empieza por lo barato: presión de los neumáticos en frío, filtro del aire y peso que llevas en el maletero. Si el consumo sube de golpe y además se enciende el testigo del motor, "
        "<a class=\"underline\" href=\"/codigos-averia-obd2.html\">lee el código de avería</a> antes de cambiar piezas.</p>"
    )


def _gasolineras(d: Datos) -> str:
    import gasolineras  # aquí dentro: guias.py y marca.py ya importan este módulo

    return (
        gasolineras.bloque_nacional()
        + _h2("De dónde salen los precios")
        + "<p>Los publica el Ministerio para la Transición Ecológica con lo que declara cada estación, y los renueva cada media hora. Tu navegador los pide en el momento: no son una copia de ayer. "
        "No salen las gasolineras de venta restringida, como cooperativas o flotas.</p>"
        + _h2("Por qué ordenar con tus descuentos")
        + "<p>El precio del panel no es siempre el que pagas. Con una tarjeta que quita 8 céntimos por litro, una gasolinera a 1,55 € te sale a 1,47 € y adelanta a otra sin descuento a 1,49 €. "
        "Apunta tus tarjetas, clubes o aplicaciones una vez y la lista se ordena por lo que pagas tú. Se quedan en tu navegador.</p>"
        + _h2("¿Compensa ir a la más barata?")
        + f"<p>Ahorrar 5 céntimos en 50 litros son 2,50 €. Con un coche que gasta 6 L/100 km y la gasolina a {_n(d.gasolina, 2)} €, cada kilómetro de desvío cuesta unos {_n(6 / 100 * d.gasolina * 100, 0)} céntimos de combustible: "
        f"a partir de unos {_n(2.5 / (0.06 * d.gasolina) / 2, 0)} km de ida ya no ganas nada.</p>"
    )


def _itp(d: Datos) -> str:
    return itp.texto(_tabla, _h2, _lista)


def _motor(d: Datos) -> str:
    ejemplos = (("Gasolina", 6.8, d.gasolina, "L"), ("Diésel", 4.7, d.gasoleo, "L"), ("Híbrido (gasolina)", 4.8, d.gasolina, "L"),
                ("Eléctrico, carga en casa", 17, 0.15, "kWh"), ("Eléctrico, carga rápida", 17, 0.50, "kWh"))
    filas = [(n, f"{_n(c, 1)} {u}/100 km", f"{_n(p, 3 if u == 'L' else 2)} €/{u}", f"<strong>{_n(c * p, 2)} €</strong>", f"{_n(c * p * 150)} €") for n, c, p, u in ejemplos]
    return (
        _h2("Lo que cuesta la energía, motor a motor")
        + _tabla("Coste de energía por motor", ("Motor", "Consumo de ejemplo", "Precio", "Cada 100 km", "15.000 km al año"), filas, 560)
        + f'<p class="text-xs text-slate-500">Gasolina y gasóleo, media de España del {escape(d.fecha_precios)}. La electricidad es un ejemplo: pon la de tu contrato o la del cargador que uses. Los consumos son redondos, de un turismo medio.</p>'
        + _h2("Cómo leer el resultado")
        + "<p>El plazo de amortización es el tiempo que tarda el coche más caro en devolverte, con lo que ahorra, la diferencia de precio. Si te sale más largo que los años que piensas tenerlo, "
        "el barato de comprar es también el barato de usar.</p>"
        + _h2("Lo que casi nadie mete en la cuenta")
        + _lista(
            "<strong>El precio al venderlo.</strong> Puede pesar más que el combustible.",
            "<strong>Dónde vas a cargar.</strong> Un eléctrico que solo carga en postes rápidos pierde buena parte de su ventaja.",
            "<strong>La etiqueta ambiental</strong>, si entras en una zona de bajas emisiones.",
            "<strong>Tus kilómetros de verdad.</strong> Mira los de las dos últimas ITV y réstalos.",
        )
        + '<p>Si estás pensando en un eléctrico, la <a class="underline" href="/carga-vehiculo-electrico.html">calculadora de carga</a> te dice cuánto tarda y cuánto cuesta.</p>'
    )


# --------------------------------------------------------------------------- matrículas e impuestos

def _matricula(d: Datos) -> str:
    return (
        _h2("Cómo se calcula")
        + "<p>Desde septiembre de 2000 las letras avanzan en el mismo orden para toda España, de BBB en adelante. Sabiendo por qué letras se iba en cada fecha, se puede situar cualquier placa entre dos puntos. "
        "El resultado es el mes aproximado, con un margen de unas semanas.</p>"
        + _h2("Cada cuánto pasa la ITV un turismo")
        + _tabla("Frecuencia de la ITV en turismos", ("Edad del coche", "Inspección"), [
            ("Menos de 4 años", "Exento; la primera, al cumplir los 4"),
            ("De 4 a 10 años", "Cada 2 años"),
            ("Más de 10 años", "Cada año"),
        ], 300)
        + "<p>Cuenta desde la fecha de primera matriculación, no desde las letras. Furgonetas, motos, taxis y autocaravanas tienen otros plazos.</p>"
        + _h2("Si vas a comprar un usado")
        + _lista(
            "Compara la fecha que sale aquí con la del permiso de circulación. Si la placa es mucho más nueva, el coche es importado o se ha rematriculado: pregunta por qué.",
            "Pide el informe del vehículo a la DGT: dice si tiene cargas, cuántos dueños ha tenido y qué kilómetros se anotaron en cada ITV.",
            'Mira si el desgaste cuadra con la edad: los neumáticos llevan su semana y su año de fabricación en el flanco.',
        )
    )


def _cvf(d: Datos) -> str:
    def cvf(cc: int, cil: int) -> float:
        return 0.08 * (cc / cil) ** 0.6 * cil

    tramos = ((8, "Menos de 8", 12.62), (12, "De 8 a 11,99", 34.08), (16, "De 12 a 15,99", 71.94), (20, "De 16 a 19,99", 89.61), (1e9, "20 o más", 112.00))
    filas = []
    for cc, cil in ((999, 3), (1199, 3), (1242, 4), (1395, 4), (1498, 4), (1598, 4), (1798, 4), (1968, 4), (2143, 4), (2993, 6)):
        v = cvf(cc, cil)
        filas.append((f"{_n(cc)} cm³, {cil} cilindros", _n(v, 2), next(t[1] for t in tramos if v < t[0])))
    return (
        _h2("Caballos fiscales de los motores más vistos")
        + _tabla("Caballos fiscales por motor", ("Motor", "CVF", "Tramo del impuesto"), filas)
        + "<p>Calculados con la fórmula para motores de cuatro tiempos. El dato que vale es el de la ficha técnica de tu coche.</p>"
        + _h2("Cuánto se paga de impuesto de circulación")
        + "<p>La ley fija una cuota para cada tramo y cada ayuntamiento la puede subir hasta el doble. Estos son los límites para un turismo:</p>"
        + _tabla("Cuota del IVTM para turismos", ("Caballos fiscales", "Mínimo al año", "Máximo al año"),
                 [(t, f"{_n(c, 2)} €", f"{_n(c * 2, 2)} €") for _, t, c in tramos], 320)
        + '<p class="text-xs text-slate-500">Fuente: <a class="underline" href="https://www.boe.es/buscar/act.php?id=BOE-A-2004-4214" target="_blank" rel="noopener">Ley de Haciendas Locales, artículo 95</a>. '
        "Muchos ayuntamientos descuentan parte a eléctricos, híbridos e históricos: mira la ordenanza del tuyo.</p>"
        + _h2("Por qué un motor pequeño con turbo paga menos")
        + "<p>La fórmula solo mira la cilindrada y el número de cilindros, no la potencia. Por eso un 1.0 turbo de 110 CV puede pagar menos que un 1.6 antiguo de 75 CV.</p>"
    )


# --------------------------------------------------------------------------- averías e ITV

def _obd(d: Datos) -> str:
    fichas = "".join(
        f'<h3 id="{escape(a["codigo"].lower())}" class="font-bold text-slate-900 mt-4">{escape(a["titulo"])}</h3>'
        f'<p><strong>Qué puede ser:</strong> {escape(a["causa"])}</p><p><strong>Por dónde empezar:</strong> {escape(a["solucion"])}</p>'
        for a in d.averias
    )
    return (
        _h2("Los códigos más frecuentes, uno a uno")
        + '<p>El código dice qué valor se ha salido de lo normal, no qué pieza está rota. ' + " · ".join(
            f'<a class="underline" href="#{escape(a["codigo"].lower())}">{escape(a["codigo"])}</a>' for a in d.averias) + "</p>"
        + fichas
        + _h2("¿Afecta a la ITV?")
        + "<p>Con el testigo del motor encendido, cuenta con problemas: en los turismos Euro 5 y Euro 6 la estación también lee el sistema de diagnóstico. "
        "Borrar el código la víspera no sirve, porque el coche tarda varios trayectos en volver a comprobarse y el lector lo ve.</p>"
    )


def _checklist(d: Datos) -> str:
    return (
        _h2("Qué llevar el día de la inspección")
        + _lista(
            "Permiso de circulación y ficha técnica, en papel o en la aplicación miDGT.",
            "El seguro en vigor: la estación lo comprueba.",
            "Si has cambiado algo del coche, la documentación de la reforma.",
        )
        + _h2("Cuándo pedir cita")
        + "<p>Puedes pasarla hasta un mes antes sin perder la fecha: la siguiente se cuenta desde el vencimiento, no desde el día en que vas. En verano y a fin de mes suele haber menos huecos.</p>"
        + _h2("Si sale desfavorable")
        + "<p>Tienes dos meses para arreglarlo y volver, y mientras solo puedes circular para ir al taller y a la estación. Si el resultado es negativo, por un defecto muy grave, el coche sale en grúa.</p>"
        + '<p>¿No quieres que se te pase? <a class="underline" href="/#boletin">Déjanos la fecha y te avisamos un mes antes</a>.</p>'
    )


def _desguace(d: Datos) -> str:
    return (
        _h2("Qué piezas compensa comprar usadas")
        + _tabla("Piezas usadas según el riesgo", ("Tipo", "Usada", "Por qué"), [
            ("Faros, retrovisores, cristales, molduras", "Sí", "Se ve si están bien y no se gastan por dentro"),
            ("Puertas, capós, paragolpes, llantas", "Sí", "Si son del mismo color, te ahorras además la pintura"),
            ("Alternador, motor de arranque, compresor", "Depende", "Pide garantía por escrito: no sabes cuánto han trabajado"),
            ("Embrague, correas, bomba de agua", "No", "Lo caro es la mano de obra: si falla, la pagas dos veces"),
            ("Frenos, suspensión, dirección", "No", "El taller no puede montarlas usadas"),
        ], 520)
        + _h2("Qué preguntar al desguace")
        + _lista(
            "La referencia de la pieza, no solo el modelo del coche: cambia de un año a otro.",
            "De qué coche sale, con cuántos kilómetros y por qué se dio de baja.",
            "El plazo de garantía y quién paga los portes si no funciona.",
        )
        + d.zonas
    )


# --------------------------------------------------------------------------- lista de páginas

PAGINAS: tuple[Pagina, ...] = (
    Pagina(
        "equivalencia", "calculadora-equivalencia-neumaticos.html", "itv", ("itv", "indices"), "Neumáticos", "◎", "Equivalencia ITV",
        "Calculadora de equivalencia de neumáticos para la ITV (±3 %)",
        "Compara la medida de tu ficha técnica con la que quieres montar: diámetro, carga, velocidad y llanta. Con medidas equivalentes y su precio de hoy.",
        "Calculadora de equivalencia de neumáticos",
        "Escribe la medida de tu ficha técnica y la que quieres montar. Verás si cumple lo que mira la ITV y cuánto cuesta.",
        "Si otra medida pasa la ITV y a qué precio", _equivalencia,
        (
            ("¿Cuánto puede variar el diámetro de un neumático para la ITV?", "Hasta un 3 % respecto a la medida de la ficha técnica, por arriba o por abajo. Además, el índice de carga y el código de velocidad tienen que ser iguales o mayores."),
            ("¿Puedo montar una medida más ancha?", "Sí, si el diámetro, la carga y la velocidad cumplen y la llanta la admite. Comprueba también que no roce al girar ni con el coche cargado."),
            ("¿Tengo que llevar la misma medida en las cuatro ruedas?", "En cada eje, sí: las dos ruedas con el mismo neumático. Entre el eje delantero y el trasero solo pueden cambiar si el coche está homologado así."),
        ),
        ("neumaticos-equivalentes-itv", "tabla-equivalencias-neumaticos", "que-neumaticos-lleva-mi-coche"), True,
    ),
    Pagina(
        "et", "calculadora-et-llantas.html", "itv", ("et",), "Neumáticos", "◉", "ET y ancho de llanta",
        "Calculadora de ET de llantas: cuánto sobresale la rueda",
        "Compara dos llantas por ancho y ET (offset) y mira cuánto se acerca la rueda a la aleta y a la suspensión, y cuánto cambia el ancho de vías.",
        "Calculadora de ET y ancho de llanta",
        "Pon la llanta de serie y la nueva. Te decimos cuántos milímetros se mueve la rueda hacia cada lado.",
        "Cuánto sobresale o se mete una llanta", _et,
        (
            ("¿Dónde veo el ET de mi llanta?", "Grabado en la propia llanta, por la cara interior o entre los radios, junto al ancho: por ejemplo, 7Jx16 ET45. También aparece en el catálogo del fabricante."),
            ("¿Cuánto puedo cambiar el ET?", "No hay una cifra que valga para todos: depende del hueco que tenga tu coche y de lo que admita la homologación. Pregunta en la estación ITV antes de comprar."),
            ("¿El ET puede ser negativo?", "Sí. Es habitual en algunos todoterrenos: la cara de apoyo queda hacia dentro y la rueda sobresale mucho."),
        ),
        ("neumaticos-equivalentes-itv",),
    ),
    Pagina(
        "viaje", "calculadora-coste-viaje.html", "consumo", ("viaje",), "Combustible y energía", "⛽", "Coste de un viaje",
        "Calculadora de gasolina para un viaje: coste, peajes y reparto",
        "Calcula cuánto te cuesta un viaje en coche: combustible, peajes, desgaste, tiempo y lo que toca a cada ocupante, con el precio de tu gasolinera.",
        "Cuánto cuesta un viaje en coche",
        "Kilómetros, consumo y precio del litro: con eso sale el combustible, el total con peajes y lo que paga cada uno.",
        "Combustible, peajes y lo que paga cada uno", _viaje,
        (
            ("¿Cuánta gasolina gasto en 100 km?", "Lo que marque tu consumo: un turismo de gasolina suele moverse entre 5 y 8 litros. Multiplícalo por el precio del litro y tienes el coste de 100 km."),
            ("¿Cómo reparto el viaje entre los que vamos?", "Suma combustible y peajes y divide entre los ocupantes. El desgaste del coche se suele dejar aparte, porque lo paga el dueño con el tiempo."),
            ("¿Sirve para un coche eléctrico o de gas?", "Sí. Elige el combustible y la calculadora cambia los litros por kilos o kilovatios hora."),
        ),
        ("coste-viaje-coche",),
    ),
    Pagina(
        "consumo", "calculadora-consumo-combustible.html", "consumo", ("consumo",), "Combustible y energía", "∅", "Consumo real",
        "Calculadora de consumo: litros a los 100 km de tu coche",
        "Calcula el consumo real de tu coche con los litros que echas y los kilómetros recorridos. Con tabla para pasar de L/100 km a km por litro.",
        "Calcula el consumo real de tu coche",
        "Llena el depósito, haz kilómetros y vuelve a llenar. Con los litros y la distancia sale tu consumo de verdad.",
        "Litros a los 100 km, con el depósito lleno", _consumo,
        (
            ("¿Cómo se calcula el consumo por cada 100 km?", "Multiplica por 100 los litros repostados y divide entre los kilómetros recorridos desde el lleno anterior."),
            ("¿Es fiable el ordenador de a bordo?", "Orienta, pero puede desviarse. Compáralo con el método del depósito lleno en dos o tres repostajes y sabrás cuánto se equivoca el tuyo."),
            ("¿Por qué gasto más de lo que dice la ficha?", "Porque la cifra oficial sale de una prueba igual para todos. El frío, la ciudad, la velocidad y la carga hacen que en la calle casi siempre sea mayor."),
        ),
        ("coste-viaje-coche",),
    ),
    Pagina(
        "gasolineras", "gasolineras/index.html", "consumo", ("gasolineras",), "Combustible y energía", "▣", "Gasolineras baratas",
        "Gasolineras más baratas hoy, cerca de ti y con tus descuentos",
        "Encuentra la gasolinera más barata de tu zona con los precios oficiales del Ministerio, tus tarjetas de descuento y las que están abiertas ahora.",
        "Gasolineras más baratas hoy",
        "Precios oficiales, renovados cada media hora. Añade tus tarjetas y ordenamos por lo que pagas tú.",
        "La más barata para ti, con tus descuentos", _gasolineras,
        (
            ("¿Cada cuánto cambian los precios?", "El Ministerio actualiza la lista cada media hora con lo que declaran las estaciones."),
            ("¿Puedo ver solo las que están abiertas?", "Sí, marca «Solo abiertas ahora». Usamos el horario que publica cada gasolinera; en festivos puede cambiar."),
            ("¿Salen GLP, gas natural o hidrógeno?", "Sí, junto con AdBlue, gasóleo B y los combustibles renovables. Los que se venden en pocas estaciones se pueden buscar en toda España."),
        ),
        ("coste-viaje-coche", "combustibles-renovables"),
    ),
    Pagina(
        "motor", "comparador-gasolina-diesel-hibrido-electrico.html", "amortizacion", ("motor",), "Combustible y energía", "⚖", "Qué motor compensa",
        "Gasolina, diésel, híbrido o eléctrico: comparador de coste real",
        "Compara dos coches con tus kilómetros: gasto anual en energía y mantenimiento, y cuántos años tardas en recuperar la diferencia de precio.",
        "¿Gasolina, diésel, híbrido o eléctrico?",
        "Mete tus kilómetros y los dos coches que dudas. Te decimos cuál sale más barato y en cuánto tiempo.",
        "Cuál sale más barato con tus kilómetros", _motor,
        (
            ("¿A partir de cuántos kilómetros compensa un diésel?", "Depende de la diferencia de precio y de lo que cueste cada combustible ese mes. Pon tus datos: el resultado te dice en cuántos años la recuperas."),
            ("¿Un híbrido gasta menos siempre?", "Donde más ahorra es en ciudad y con atascos, porque recupera energía al frenar. En autopista la ventaja se reduce."),
            ("¿Qué incluye el mantenimiento?", "Lo que tú pongas al año para cada coche: revisiones, aceite, frenos y neumáticos. Es un dato de ejemplo que conviene cambiar."),
        ),
        ("diesel-hibrido-o-glp", "convertir-coche-glp-gnc", "coches-hidrogeno"),
    ),
    Pagina(
        "matricula", "calculadora-fecha-matricula.html", "dgt", ("matricula",), "Matrícula e impuestos", "▤", "Año por la matrícula",
        "De qué año es un coche por su matrícula: calculadora",
        "Escribe las letras de la matrícula y mira en qué mes y año se asignó, la edad del coche y cada cuánto le toca la ITV.",
        "De qué año es un coche por su matrícula",
        "Bastan las tres letras. Te decimos el mes aproximado, la edad y cuándo le toca la ITV.",
        "Mes, edad e ITV con las tres letras", _matricula,
        (
            ("¿Se puede saber el dueño por la matrícula?", "No con esta calculadora ni gratis. Los datos del titular solo los da la DGT, y hay que justificar el motivo."),
            ("¿Vale para matrículas antiguas con provincia?", "No. Las anteriores a septiembre de 2000, como M-1234-AB, llevaban un orden distinto en cada provincia."),
            ("¿Guardáis la matrícula que escribo?", "No. El cálculo se hace en tu navegador y no se envía a ningún sitio."),
        ),
        ("ano-matricula-coche", "vehiculos-historicos"),
    ),
    Pagina(
        "cvf", "calculadora-caballos-fiscales.html", "dgt", ("cvf",), "Matrícula e impuestos", "§", "Caballos fiscales",
        "Calculadora de caballos fiscales (CVF) e impuesto de circulación",
        "Calcula los caballos fiscales de tu coche con la cilindrada y los cilindros, el tramo del impuesto de circulación y una orientación de la etiqueta.",
        "Calculadora de caballos fiscales",
        "Con la cilindrada y los cilindros salen los CVF y el tramo que usa tu ayuntamiento para cobrar el impuesto de circulación.",
        "CVF, impuesto de circulación y etiqueta", _cvf,
        (
            ("¿Cómo paso de CV a caballos fiscales?", "No se puede: miden cosas distintas. Los fiscales salen de la cilindrada y los cilindros, no de la potencia del motor."),
            ("¿Cuántos caballos fiscales tiene un eléctrico?", "Los que salen de dividir entre 5,152 su potencia efectiva en kW, que es la que aguanta 30 minutos y es menor que la anunciada."),
            ("¿Dónde pago el impuesto de circulación?", "En el ayuntamiento donde esté domiciliado el vehículo según el permiso de circulación, una vez al año."),
        ),
        ("caballos-fiscales", "vehiculos-historicos"),
    ),
    Pagina(
        "itp", "calculadora-itp-coche-segunda-mano.html", "dgt", (), "Matrícula e impuestos", "€", "Impuesto de un usado (ITP)",
        "Calculadora de ITP y valor venal de un coche usado, 2026",
        "Cuánto se paga de impuesto de transmisiones (ITP) al comprar un coche de segunda mano en tu comunidad, y su valor fiscal según las tablas de Hacienda.",
        "Calculadora de ITP y valor fiscal de un coche usado",
        "El impuesto que paga quien compra a un particular, con el valor de las tablas de Hacienda y las reglas de tu comunidad.",
        "Lo que pagas al comprar a un particular", _itp, itp.PREGUNTAS,
        ("ano-matricula-coche", "vehiculos-historicos"),
    ),
    Pagina(
        "obd", "codigos-averia-obd2.html", "preitv", ("obd",), "Averías y recambios", "⚠", "Códigos OBD2",
        "Códigos de avería OBD2: qué significan y por dónde empezar",
        "Consulta los códigos OBD2 más frecuentes (P0401, P0420, P2002, P0299…): qué detectan, causas posibles, qué revisar primero y si afectan a la ITV.",
        "Códigos de avería OBD2",
        "Elige el código que te da el lector. Verás qué detecta, por dónde empezar y qué pieza no cambiar a ciegas.",
        "Qué significa el código y qué revisar", _obd,
        (
            ("¿Puedo borrar el código y ya está?", "El testigo se apaga, pero si la causa sigue ahí vuelve a encenderse. Primero repara y después borra."),
            ("¿Qué lector necesito?", "Para leer y borrar códigos del motor basta uno genérico. Para airbag, ABS o códigos de la marca hace falta uno más completo o el del taller."),
            ("¿Mi coche tiene toma OBD2?", "Como regla práctica, los de gasolina desde 2001 y los diésel desde 2004. Suele estar bajo el volante."),
        ),
        ("leer-codigo-averia-obd2", "cuanto-cuestan-recambios-coche"),
    ),
    Pagina(
        "checklist", "revision-pre-itv.html", "preitv", ("checklist",), "Averías y recambios", "✓", "Revisión pre-ITV",
        "Qué miran en la ITV: lista para revisar el coche en casa",
        "Repasa en casa lo que miran en la ITV: luces, neumáticos, frenos, escobillas y documentación. Marca cada punto y sabrás qué te falta.",
        "Revisión pre-ITV en casa",
        "Diez minutos con el coche parado. Marca lo que vayas comprobando y arregla antes lo barato.",
        "Lo que miran, para repasarlo en casa", _checklist,
        (
            ("¿Puedo pasar la ITV antes de que caduque?", "Sí, hasta un mes antes, y conservas la fecha de vencimiento."),
            ("¿Qué pasa si circulo con la ITV caducada?", "Es una infracción con multa, y en caso de accidente puede darte problemas con el seguro. Pide cita cuanto antes."),
            ("¿Cuánto cuesta la ITV?", "Cambia con la comunidad autónoma, el combustible y el tipo de vehículo. Mira la tarifa en la web de la estación antes de pedir cita: dentro de la misma provincia puede haber diferencias."),
        ),
        ("neumaticos-equivalentes-itv", "leer-codigo-averia-obd2"),
    ),
    Pagina(
        "desguace", "pieza-desguace-o-nueva.html", "desguace", ("desguace",), "Averías y recambios", "♻", "Desguace o nuevo",
        "¿Pieza de desguace o nueva? Calculadora con mano de obra",
        "Compara el coste total de una pieza usada y una nueva, con montaje, pintura y el riesgo de que falle. Con precios reales de recambio nuevo.",
        "¿Pieza de desguace o nueva?",
        "Elige la pieza y quién la monta. Verás el total con cada una y lo que pierdes si la usada sale mala.",
        "El total con montaje, usada y nueva", _desguace,
        (
            ("¿Una pieza usada tiene garantía?", "Si la vende una empresa, sí: tres años, o el plazo que pactéis, nunca menos de uno. Entre particulares no hay esa garantía."),
            ("¿El taller puede negarse a montar mi pieza?", "Sí. Y si la monta, responde de su trabajo, pero no de la pieza que le llevas."),
            ("¿Cómo sé la referencia exacta?", "Está grabada o en una pegatina en la propia pieza. Si no se lee, pídela en el concesionario o en una tienda con el número de bastidor."),
        ),
        ("cuanto-cuestan-recambios-coche",),
    ),
)

POR_CLAVE = {p.clave: p for p in PAGINAS}
# Página que sustituye a cada pestaña de la portada en los enlaces de fuera de ella.
DE_SECCION = {"itv": "equivalencia", "consumo": "viaje", "amortizacion": "motor", "dgt": "matricula", "preitv": "checklist", "desguace": "desguace"}

_BLOQUE = re.compile(r"[ \t]*<!--calc:([\w-]+)-->\n?(.*?)[ \t]*<!--/calc:\1-->\n?", re.S)


def recortar(plantilla: str, pagina: Pagina | None) -> str:
    """La plantilla con todas las calculadoras (portada) o solo con las de una página."""
    marcas = [m.group(1) for m in _BLOQUE.finditer(plantilla)]
    if len(marcas) != len(set(marcas)) or plantilla.count("<!--calc:") != len(marcas):
        raise ValueError("Marcas <!--calc:…--> mal puestas en la plantilla")
    if pagina is None:
        return _BLOQUE.sub(lambda m: m.group(2), plantilla)
    faltan = set(pagina.bloques) - set(marcas)
    if faltan:
        raise ValueError(f"{pagina.clave}: no están en la plantilla {sorted(faltan)}")
    html = _BLOQUE.sub(lambda m: m.group(2) if m.group(1) in pagina.bloques else "", plantilla)
    # Fuera las secciones que se han quedado vacías, y a la vista la que queda.
    html = re.sub(
        r'[ \t]*<!-- =+ SECCIÓN \d[^\n]*\n[ \t]*<section id="sec-(\w+)" class="space-y-6(?: hidden)?">.*?</section>\n',
        lambda m: m.group(0).replace(" hidden\">", "\">", 1) if m.group(1) == pagina.seccion else "", html, flags=re.S,
    )
    # Lo que solo pinta algo en otras calculadoras.
    html = re.sub(
        r'[ \t]*<a id="cta-[^>]*data-solo="([^"]*)".*?</a>\n',
        lambda m: m.group(0) if pagina.seccion in m.group(1).split() else "", html, flags=re.S,
    )
    # «2A.», «4B.»: la numeración solo tiene sentido con todas juntas.
    return re.sub(r"(<h2 [^>]*>)\d[A-C]?\. ", r"\1", html)


@dataclass(frozen=True)
class PaginaDatos:
    """Una página de datos que va en el menú con las calculadoras de su tema."""

    archivo: str
    grupo: str
    icono: str
    menu: str
    resumen: str

    @property
    def ruta(self) -> str:
        return "/" + self.archivo


DE_DATOS = (
    PaginaDatos("mapa-trafico.html", "Combustible y energía", "🗺", "Mapa de tráfico y rutas", "Gasolineras, cargadores, cámaras de la DGT y cortes en directo"),
    PaginaDatos("precio-neumaticos.html", "Neumáticos", "≡", "Precio por medida", "Lo más barato de cada medida, por tienda"),
)


def grupos() -> list[tuple[str, list[Pagina | PaginaDatos]]]:
    """Las páginas agrupadas por tema, en el orden de PAGINAS, y al final las de datos."""
    salida: dict[str, list[Pagina | PaginaDatos]] = {}
    for p in (*PAGINAS, *DE_DATOS):
        salida.setdefault(p.grupo, []).append(p)
    return list(salida.items())


def lista_portada() -> str:
    """Todas las calculadoras, con enlace a su página. Para la portada y la página 404."""
    bloques = "".join(
        f'<div><h3>{escape(grupo)}</h3><ul>' + "".join(
            f'<li><a href="{p.ruta}"><strong>{escape(p.menu)}</strong><span>{escape(p.resumen)}</span></a></li>' for p in paginas
        ) + "</ul></div>"
        for grupo, paginas in grupos()
    )
    return f'<nav id="calculadoras" class="ac-indice" aria-label="Todas las calculadoras"><h2>Todas las calculadoras</h2><div class="ac-indice-rejilla">{bloques}</div></nav>'


def relacionadas(pagina: Pagina, titulos_guias: dict[str, str]) -> str:
    """Guías del tema y calculadoras del mismo grupo: es lo que une las páginas entre sí."""
    enlaces = [(f"/guias/{g}.html", titulos_guias[g]) for g in pagina.guias]
    enlaces += [(p.ruta, p.h1) for p in PAGINAS if p.grupo == pagina.grupo and p is not pagina]
    enlaces += [(p.ruta, f"{p.menu}: {p.resumen[0].lower()}{p.resumen[1:]}") for p in DE_DATOS if p.grupo == pagina.grupo]
    return _h2("Sigue por aquí") + _lista(*(f'<a class="underline" href="{u}">{escape(t)}</a>' for u, t in enlaces))


def averias_de_plantilla(plantilla: str) -> list[dict[str, str]]:
    """El diccionario OBD2 vive en el JavaScript; aquí se lee para escribirlo también en la página."""
    bloque = re.search(r"const DICCIONARIO_OBD = \{(.*?)\n        \};", plantilla, re.S).group(1)
    averias = []
    for m in re.finditer(r'"([PBCU]\d{4})": \{(.*?)\n            \}', bloque, re.S):
        campos = dict(re.findall(r'(\w+): "([^"]*)"', m.group(2)))
        averias.append({"codigo": m.group(1), **campos})
    if not averias:
        raise ValueError("No se ha podido leer el diccionario OBD2 de la plantilla")
    return averias


ESTILO_INDICE = """
.ac-indice{scroll-margin-top:76px}
.ac-indice{margin:24px 0;padding:18px;background:#fffef9;border:1px solid var(--ac-tinta,#202a31);box-shadow:4px 4px 0 var(--ac-tinta,#202a31)}
.ac-indice h2{margin:0 0 12px;font-size:18px;font-weight:900}
.ac-indice h3{margin:0 0 6px;font:800 11px/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.13em;text-transform:uppercase;color:#565d64}
.ac-indice-rejilla{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}
.ac-indice ul{margin:0;padding:0;list-style:none}
.ac-indice a{display:block;padding:9px 0;border-top:1px solid #d5d2c7;color:#202a31;text-decoration:none}
.ac-indice a:hover strong{text-decoration:underline}
.ac-indice strong{display:block;font-size:14px}
.ac-indice span{display:block;font-size:13px;line-height:1.4;color:#4a5962}
"""
