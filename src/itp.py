"""Impuesto de transmisiones (ITP) y valor fiscal de un coche usado: porcentajes, reglas y calculadora.

Tipos por comunidad: Ministerio de Hacienda, «Tributación Autonómica. Medidas 2026», capítulo IV, y las
cuotas fijas, de las páginas de cada agencia o de la norma citada. La misma tabla alimenta la calculadora
(JavaScript) y el texto de la página, y scripts/test_itp.py comprueba que las dos cuentas coinciden.
"""

import json
import math
from dataclasses import dataclass
from html import escape

ANIO = 2026
ORDEN = "Orden HAC/1501/2025"
ORDEN_URL = "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2025-26357"
HACIENDA_URL = "https://www.hacienda.gob.es/sgfal/financiacionterritorial/autonomica/capitulo-iv-tributacion-autonomica-2026.pdf"
TASA_DGT = 55.70  # tasa 1.5, cambio de titularidad

# Años de uso cumplidos → porcentaje del precio medio (anexo IV): hasta 1 año, más de 1 y hasta 2…
PORCENTAJES = (100, 84, 67, 56, 47, 39, 34, 28, 24, 19, 17, 13, 10)


@dataclass(frozen=True)
class Fija:
    """Cuota fija: más de `desde` años (o `desde` cumplidos si `incluye`), hasta `hasta`, y por debajo de `valor`."""

    desde: int
    tramos: tuple[tuple[int, int], ...]  # (cilindrada máxima, euros); 0 = sin límite
    hasta: int = 0
    incluye: bool = False
    valor: int = 0


@dataclass(frozen=True)
class Comunidad:
    clave: str
    nombre: str
    tipo: float
    modelo: str = "620"
    potente: float = 0  # tipo con más de 15 caballos fiscales
    cero: float | None = None  # con etiqueta 0 emisiones
    eco: float | None = None
    fijas: tuple[Fija, ...] = ()
    nota: str = ""


COMUNIDADES = (
    Comunidad("an", "Andalucía", 4, "621", potente=8, cero=1),
    Comunidad("ar", "Aragón", 4, fijas=(Fija(10, ((1000, 0), (1500, 20), (2000, 30))),), nota="Con más de 10 años y hasta 1.000 cm³ no hay que presentar nada."),
    Comunidad("as", "Asturias", 4, potente=8),
    Comunidad("ib", "Illes Balears", 4, "621", potente=8, cero=0, eco=2),
    Comunidad("cn", "Canarias", 5.5, fijas=(Fija(10, ((1000, 40), (1500, 70), (2000, 115))),)),
    Comunidad("cb", "Cantabria", 6, "621", nota="Los turismos de más de 10 años tienen cuotas fijas según la cilindrada, que aquí no aplicamos: confírmalas en la Agencia Cántabra de Administración Tributaria."),
    Comunidad("cm", "Castilla-La Mancha", 6),
    Comunidad("cl", "Castilla y León", 5, potente=8),
    Comunidad("ct", "Cataluña", 5, cero=0, fijas=(Fija(10, ((0, 0),), incluye=True, valor=40000),),
              nota="Con 10 años o más no hay que presentar el impuesto, salvo que el precio de tablas sea de 40.000 € o más o el coche sea histórico."),
    Comunidad("ce", "Ceuta", 4, nota="Los residentes tienen una bonificación del 50 %, que aquí no restamos."),
    Comunidad("vc", "Comunitat Valenciana", 6, fijas=(Fija(5, ((1500, 120), (2000, 180), (0, 280)), hasta=12, valor=20000), Fija(12, ((1500, 40), (2000, 60), (0, 140)), valor=20000)),
              nota="Pagan el 8 % los coches que valgan 20.000 € o más y los de hasta 5 años con más de 2.000 cm³."),
    Comunidad("ex", "Extremadura", 6, "623"),
    Comunidad("ga", "Galicia", 3, cero=0, fijas=(Fija(15, ((1199, 22), (1599, 38)), incluye=True),)),
    Comunidad("ri", "La Rioja", 4),
    Comunidad("md", "Madrid", 4),
    Comunidad("ml", "Melilla", 4, nota="Los residentes tienen una bonificación del 50 %, que aquí no restamos."),
    Comunidad("mu", "Murcia", 4, fijas=(Fija(12, ((1000, 0), (1500, 30), (2000, 50), (0, 75))),), nota="Con más de 12 años y hasta 1.000 cm³ no hay que presentar nada."),
    Comunidad("na", "Navarra", 4, nota="Tiene hacienda propia y usa sus tablas de precios. Con más de 10 años puede estar exento: confírmalo en la Hacienda Foral."),
    Comunidad("pv", "País Vasco", 4, nota="Cada diputación publica sus precios medios: usa los de Araba, Bizkaia o Gipuzkoa."),
)
POR_CLAVE = {c.clave: c for c in COMUNIDADES}


def _n(x: float, decimales: int = 0) -> str:
    return f"{x:,.{decimales}f}".replace(",", "·").replace(".", ",").replace("·", ".")


def _pct(x: float) -> str:
    return (_n(x, 1) if x % 1 else _n(x)) + "\u00a0%"


def porcentaje(meses: float) -> int:
    """Porcentaje del precio de tablas con esos meses de uso: hasta 12 el primero, más de 12 el segundo…"""
    return PORCENTAJES[min(12, max(0, math.ceil(meses / 12) - 1))]


def calcular(clave: str, meses: float, tablas: float, pagado: float, cc: int, potente: bool = False, etiqueta: str = "") -> tuple[float, float, str]:
    """(base, impuesto, cómo sale). Es la misma cuenta que la función calcularITP del navegador."""
    c = POR_CLAVE[clave]
    base = max(tablas * porcentaje(meses) / 100, pagado)
    if etiqueta == "0" and c.cero is not None:
        return base, base * c.cero / 100, "cero"
    if etiqueta == "eco" and c.eco is not None:
        return base, base * c.eco / 100, "eco"
    for f in c.fijas:
        viejo = meses >= f.desde * 12 if f.incluye else meses > f.desde * 12
        # Cataluña mira el precio de tablas; la Comunitat Valenciana, el valor por el que se paga.
        if not viejo or (f.hasta and meses > f.hasta * 12) or (f.valor and (tablas if c.clave == "ct" else base) >= f.valor):
            continue
        for maximo, euros in f.tramos:
            if not maximo or cc <= maximo:
                return base, euros, "fija"
    if c.clave == "vc" and (base >= 20000 or (meses <= 60 and cc > 2000)):
        return base, base * 0.08, "tipo"
    tipo = c.potente if potente and c.potente else c.tipo
    return base, base * tipo / 100, "tipo"


def _campo(ident: str, rotulo: str, control: str) -> str:
    return f'<div><label for="{ident}" class="block text-xs font-medium text-slate-600 mb-1">{rotulo}</label>{control}</div>'


def bloque() -> str:
    clase = "w-full p-2 border rounded-lg font-bold bg-white text-xs"
    numero = 'type="number" inputmode="decimal" min="0" oninput="calcularITP()"'
    opciones = "".join(f'<option value="{c.clave}"{" selected" if c.clave == "md" else ""}>{escape(c.nombre)}</option>' for c in COMUNIDADES)
    campos = "".join((
        _campo("itp-ccaa", "Dónde vive quien compra", f'<select id="itp-ccaa" onchange="calcularITP()" class="{clase}">{opciones}</select>'),
        _campo("itp-fecha", "Primera matriculación", f'<input type="date" id="itp-fecha" value="2018-06-15" onchange="calcularITP()" class="{clase}">'),
        _campo("itp-tablas", "Precio en las tablas de Hacienda (€)", f'<input id="itp-tablas" {numero} value="24000" step="100" class="{clase}">'),
        _campo("itp-pagado", "Precio que has pagado (€)", f'<input id="itp-pagado" {numero} value="8500" step="100" class="{clase}">'),
        _campo("itp-cc", "Cilindrada (cm³)", f'<input id="itp-cc" {numero} value="1498" step="1" class="{clase}">'),
        _campo("itp-cvf", "Caballos fiscales", f'<input id="itp-cvf" {numero} value="11.2" step="0.01" class="{clase}">'),
        _campo("itp-etiqueta", "Etiqueta de la DGT", f'<select id="itp-etiqueta" onchange="calcularITP()" class="{clase}"><option value="">B, C o sin etiqueta</option><option value="eco">ECO</option><option value="0">0 emisiones</option></select>'),
    ))
    return f"""<div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">Impuesto y valor fiscal de un coche usado</h2>
                <p class="text-xs text-slate-500 mb-4">Para una compra entre particulares. Hacienda cobra por el precio más alto de los dos: el que has pagado o el de sus tablas, rebajado por la edad del coche. <a href="{ORDEN_URL}" class="underline" rel="noopener">Busca tu modelo en las tablas</a> (anexo I) y copia su precio.</p>
                <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">{campos}</div>
                <div id="res-itp" class="mt-4 p-4 bg-slate-50 rounded-xl border border-slate-200" aria-live="polite"></div>
                <p class="text-xs text-slate-500 mt-3">Orientativo, para turismos y todoterrenos no históricos. No incluye la gestoría. Presenta el impuesto en la agencia tributaria de tu comunidad.</p>
            </div>"""


def script() -> str:
    datos = {c.clave: {
        "n": c.nombre, "t": c.tipo, "m": c.modelo, "p": c.potente, "c": c.cero, "e": c.eco, "nota": c.nota,
        "f": [{"d": f.desde, "h": f.hasta, "i": f.incluye, "v": f.valor, "x": f.tramos} for f in c.fijas],
    } for c in COMUNIDADES}
    return _SCRIPT.replace("__ITP__", json.dumps(datos, ensure_ascii=False, separators=(",", ":"))).replace(
        "__PORCENTAJES__", json.dumps(PORCENTAJES)).replace("__TASA__", str(TASA_DGT))


_SCRIPT = r"""
        // Impuesto de transmisiones de un coche usado (src/itp.py; la misma cuenta está allí en Python).
        const ITP = __ITP__;
        const ITP_PORCENTAJES = __PORCENTAJES__;
        const ITP_TASA_DGT = __TASA__;

        // Meses de uso. Entre un aniversario y el siguiente queda en «y medio», para distinguir «más de» y «cumplidos».
        function itpMeses(fecha, hoy = new Date()) {
            const [a, m, d] = fecha.split('-').map(Number);
            const meses = (hoy.getFullYear() - a) * 12 + hoy.getMonth() + 1 - m;
            return meses + Math.sign(hoy.getDate() - d) / 2;
        }

        function itpCuota(clave, meses, tablas, pagado, cc, potente, etiqueta) {
            const c = ITP[clave];
            const parte = ITP_PORCENTAJES[Math.min(12, Math.max(0, Math.ceil(meses / 12) - 1))];
            const fiscal = tablas * parte / 100;
            const base = Math.max(fiscal, pagado);
            const con = (tipo, como) => ({ parte, fiscal, base, tipo, como, cuota: base * tipo / 100 });
            if (etiqueta === '0' && c.c !== null) return con(c.c, 'cero');
            if (etiqueta === 'eco' && c.e !== null) return con(c.e, 'eco');
            for (const f of c.f) {
                const viejo = f.i ? meses >= f.d * 12 : meses > f.d * 12;
                if (!viejo || (f.h && meses > f.h * 12) || (f.v && (clave === 'ct' ? tablas : base) >= f.v)) continue;
                const tramo = f.x.find(([maximo]) => !maximo || cc <= maximo);
                if (tramo) return { parte, fiscal, base, tipo: null, como: 'fija', cuota: tramo[1] };
            }
            if (clave === 'vc' && (base >= 20000 || (meses <= 60 && cc > 2000))) return con(8, 'tipo');
            return con(potente && c.p ? c.p : c.t, 'tipo');
        }

        function calcularITP() {
            const caja = document.getElementById('res-itp');
            if (!caja) return;
            const valor = id => leerNumeroCampo(id);
            const fecha = document.getElementById('itp-fecha').value;
            const tablas = valor('itp-tablas'), pagado = valor('itp-pagado'), cc = valor('itp-cc'), cvf = valor('itp-cvf');
            const meses = /^\d{4}-\d{2}-\d{2}$/.test(fecha) ? itpMeses(fecha) : NaN;
            if (!(meses >= 0) || !(tablas >= 0) || !(pagado >= 0) || !(cc >= 0) || !(cvf >= 0) || tablas + pagado === 0) {
                caja.innerHTML = '<p class="text-sm">Rellena la fecha, los dos precios y la cilindrada.</p>';
                return;
            }
            const clave = document.getElementById('itp-ccaa').value, c = ITP[clave];
            const r = itpCuota(clave, meses, tablas, pagado, cc, cvf > 15, document.getElementById('itp-etiqueta').value);
            const euros = (n, d = 2) => n.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always' }) + ' €';
            const ficha = (rotulo, texto, pie = '') => `<div class="bg-white p-3 rounded-lg border border-slate-200"><span class="block text-xs text-slate-500">${rotulo}</span><strong class="text-lg">${texto}</strong><span class="block text-xs text-slate-500">${pie}</span></div>`;
            const porque = r.como === 'fija' ? 'cuota fija por edad y cilindrada' : `${r.tipo.toLocaleString('es-ES')} % de ${euros(r.base)}` + (r.como === 'cero' ? ', por la etiqueta 0' : r.como === 'eco' ? ', por la etiqueta ECO' : '');
            caja.innerHTML = '<div class="grid grid-cols-1 sm:grid-cols-3 gap-3">'
                + ficha('Impuesto en ' + c.n, euros(r.cuota), porque)
                + ficha('Valor fiscal del coche', euros(r.fiscal), `${r.parte} % del precio de tablas`)
                + ficha('Impuesto y tasa de Tráfico', euros(r.cuota + ITP_TASA_DGT), `la tasa son ${euros(ITP_TASA_DGT)}`)
                + '</div><p class="text-xs text-slate-600 mt-3">'
                + (r.como === 'fija' ? '' : r.fiscal > pagado ? 'Has pagado menos que el valor de tablas, así que el impuesto se calcula sobre el de tablas. ' : 'Has pagado más que el valor de tablas, así que el impuesto se calcula sobre tu precio. ')
                + `Se presenta con el modelo ${c.m}. ${c.nota}</p>`;
        }
"""


def texto(tabla, titulo, lista) -> str:
    """El texto de la página. Recibe las piezas de src/calculadoras.py para no repetir su maquetación."""
    def reglas(c: Comunidad) -> str:
        partes = []
        if c.potente:
            partes.append(f"{_pct(c.potente)} con más de 15 caballos fiscales")
        if c.cero is not None:
            partes.append(f"{_pct(c.cero)} con etiqueta 0")
        if c.eco is not None:
            partes.append(f"{_pct(c.eco)} con etiqueta ECO")
        for f in c.fijas:
            if c.clave == "ct":
                continue
            edad = f"{f.desde} años o más" if f.incluye else f"de {f.desde} a {f.hasta} años" if f.hasta else f"más de {f.desde} años"
            partes.append(f"{edad}: " + ", ".join(f"{e} €" + (f" hasta {_n(m)} cm³" if m else " el resto") for m, e in f.tramos))
        frases = [p[0].upper() + p[1:] + "." for p in partes] + ([c.nota] if c.nota else [])
        return " ".join(frases) or "Sin reglas especiales."

    edades = ["Hasta 1 año"] + [f"Más de {i} y hasta {i + 1}" for i in range(1, 12)] + ["Más de 12 años"]
    ejemplo = 24000
    return (
        titulo("Cuánto se paga en cada comunidad")
        + "<p>Paga quien compra, y en la comunidad donde vive. Estos son los tipos de "
        + f"{ANIO} para turismos y todoterrenos:</p>"
        + tabla("Impuesto de transmisiones de coches usados por comunidad", ("Comunidad", "Tipo", "Reglas especiales"),
                [(escape(c.nombre), _pct(c.tipo), escape(reglas(c))) for c in COMUNIDADES], 300)
        + f'<p class="text-xs text-slate-500">Fuentes: <a class="underline" href="{HACIENDA_URL}" rel="noopener">Ministerio de Hacienda, Tributación Autonómica {ANIO}</a>, y agencias tributarias autonómicas. Las comunidades cambian estas reglas cada año: confirma la tuya antes de pagar.</p>'
        + titulo("Cómo se calcula el valor fiscal o venal")
        + f'<p>Hacienda publica cada año el precio medio de cada modelo nuevo, en la <a class="underline" href="{ORDEN_URL}" rel="noopener">{ORDEN}</a>. Ese precio se multiplica por un porcentaje que baja con la edad:</p>'
        + tabla("Porcentaje del precio de tablas según la edad del coche", ("Edad", "Porcentaje", f"Un coche de {_n(ejemplo)} €"),
                [(e, f"{p} %", f"{_n(ejemplo * p / 100)} €") for e, p in zip(edades, PORCENTAJES)], 420)
        + "<p>Es el valor que usa Hacienda. El valor venal que te da un seguro después de un siniestro puede salir de otras tablas, así que no tienen por qué coincidir.</p>"
        + titulo("Qué hacer después de firmar")
        + lista(
            "<strong>Quien compra</strong> presenta el impuesto en su comunidad y pide el cambio de titular en Tráfico. Hazlo todo antes de 30 días desde el contrato.",
            "<strong>Quien vende</strong> avisa a Tráfico de la venta cuanto antes, para que las multas de después no le lleguen a él.",
            "<strong>Antes de firmar</strong>, pide el informe del vehículo a la DGT: con un embargo o una reserva de dominio no se puede cambiar el titular.",
        )
    )


PREGUNTAS = (
    ("¿Quién paga el impuesto, quien compra o quien vende?", "Quien compra. Quien vende no paga este impuesto, pero si gana dinero con la venta tiene que declararlo en la renta."),
    ("¿Y si compro el coche en un concesionario o compraventa?", "No pagas este impuesto. El precio lleva IVA y te dan una factura, que es lo que presentas en Tráfico."),
    ("¿Puedo poner en el contrato un precio más bajo?", "No sirve de nada: Hacienda compara tu precio con el de sus tablas y cobra por el más alto. Además, declarar un precio falso puede acabar en sanción."),
    ("¿Cuánto cuesta el cambio de titular en Tráfico?", f"La tasa de la DGT es de {_n(TASA_DGT, 2)} € para un turismo. Si lo hace una gestoría, suma sus honorarios."),
)
