"""Gasolineras de toda España con los descuentos de cada uno, y el precio que usan las calculadoras.

El navegador pide los precios al Ministerio en el momento de verlos (los renueva cada media hora);
aquí no se guarda ninguno. Los descuentos, la zona y la gasolinera elegida se quedan en el navegador.
El precio de partida, antes de elegir zona, es el medio de España de data/feeds/carburantes.json (cada
semana, del boletín de la Comisión Europea, con rust/autocalc-feeds) o, si no está, el de catalogo.py.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from html import escape

from catalogo import FECHA_PRECIOS_CARBURANTE, PRECIO_GASOLEO_A, PRECIO_GASOLINA_95

ARCHIVO_MEDIAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "feeds", "carburantes.json")
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")

# Código del INE (el que usa el Ministerio), nombre y capital, para saber qué provincias pedir con «Cerca de mí».
PROVINCIAS: tuple[tuple[str, str, float, float], ...] = (
    ("15", "A Coruña", 43.37, -8.40), ("02", "Albacete", 38.99, -1.86), ("03", "Alicante", 38.35, -0.48),
    ("04", "Almería", 36.84, -2.46), ("01", "Araba/Álava", 42.85, -2.67), ("33", "Asturias", 43.36, -5.85),
    ("05", "Ávila", 40.66, -4.70), ("06", "Badajoz", 38.88, -6.97), ("08", "Barcelona", 41.39, 2.17),
    ("48", "Bizkaia", 43.26, -2.93), ("09", "Burgos", 42.34, -3.70), ("10", "Cáceres", 39.48, -6.37),
    ("11", "Cádiz", 36.53, -6.29), ("39", "Cantabria", 43.46, -3.81), ("12", "Castellón", 39.99, -0.04),
    ("51", "Ceuta", 35.89, -5.31), ("13", "Ciudad Real", 38.99, -3.93), ("14", "Córdoba", 37.89, -4.78),
    ("16", "Cuenca", 40.07, -2.14), ("20", "Gipuzkoa", 43.32, -1.98), ("17", "Girona", 41.98, 2.82),
    ("18", "Granada", 37.18, -3.60), ("19", "Guadalajara", 40.63, -3.16), ("21", "Huelva", 37.26, -6.95),
    ("22", "Huesca", 42.14, -0.41), ("07", "Illes Balears", 39.57, 2.65), ("23", "Jaén", 37.77, -3.79),
    ("26", "La Rioja", 42.47, -2.45), ("35", "Las Palmas", 28.12, -15.43), ("24", "León", 42.60, -5.57),
    ("25", "Lleida", 41.62, 0.62), ("27", "Lugo", 43.01, -7.56), ("28", "Madrid", 40.42, -3.70),
    ("29", "Málaga", 36.72, -4.42), ("52", "Melilla", 35.29, -2.94), ("30", "Murcia", 37.99, -1.13),
    ("31", "Navarra", 42.81, -1.65), ("32", "Ourense", 42.34, -7.86), ("34", "Palencia", 42.01, -4.53),
    ("36", "Pontevedra", 42.43, -8.64), ("37", "Salamanca", 40.97, -5.66),
    ("38", "Santa Cruz de Tenerife", 28.47, -16.25), ("40", "Segovia", 40.95, -4.12), ("41", "Sevilla", 37.39, -5.99),
    ("42", "Soria", 41.76, -2.46), ("43", "Tarragona", 41.12, 1.24), ("44", "Teruel", 40.35, -1.11),
    ("45", "Toledo", 39.86, -4.02), ("46", "Valencia", 39.47, -0.38), ("47", "Valladolid", 41.65, -4.72),
    ("49", "Zamora", 41.50, -5.74), ("50", "Zaragoza", 41.65, -0.88),
)

# Zonas que quedan más cerca de otras cuatro capitales que de la suya: La Línea, Fraga, la Siberia
# extremeña, el Rincón de Ademuz y Miranda de Ebro con Treviño.
ZONAS_APARTADAS = (("11", 36.17, -5.35), ("22", 41.52, 0.35), ("06", 38.98, -5.05), ("46", 40.06, -1.29), ("09", 42.70, -2.85))


@dataclass(frozen=True)
class Combustible:
    clave: str
    nombre: str
    campo: str  # nombre del precio en la respuesta del Ministerio
    unidad: str = "L"  # el gas y el hidrógeno se venden por kilo
    # Número de producto del Ministerio. Solo en los que se venden en pocas gasolineras: de esos se
    # puede pedir la lista de toda España; de la gasolina o el gasóleo serían unos 5 MB.
    producto: int | None = None


GRUPOS_COMBUSTIBLE: tuple[tuple[str, tuple[Combustible, ...]], ...] = (
    ("Gasolina", (
        Combustible("gasolina95", "Gasolina 95", "Precio Gasolina 95 E5"),
        Combustible("gasolina95plus", "Gasolina 95 prémium", "Precio Gasolina 95 E5 Premium"),
        Combustible("gasolina98", "Gasolina 98", "Precio Gasolina 98 E5"),
        Combustible("gasolinarenovable", "Gasolina renovable", "Precio Gasolina Renovable", producto=28),
        Combustible("gasolina95e10", "Gasolina 95 E10", "Precio Gasolina 95 E10"),
        Combustible("gasolina98e10", "Gasolina 98 E10", "Precio Gasolina 98 E10"),
        Combustible("e25", "Gasolina E25", "Precio Gasolina 95 E25"),
        Combustible("e85", "Gasolina E85", "Precio Gasolina 95 E85"),
        Combustible("bioetanol", "Bioetanol", "Precio Bioetanol", producto=16),
    )),
    ("Diésel", (
        Combustible("diesel", "Gasóleo A (diésel)", "Precio Gasoleo A"),
        Combustible("dieselplus", "Gasóleo prémium", "Precio Gasoleo Premium"),
        Combustible("dieselrenovable", "Diésel renovable (HVO)", "Precio Diésel Renovable", producto=27),
        Combustible("biodiesel", "Biodiésel", "Precio Biodiesel", producto=8),
        Combustible("gasoleob", "Gasóleo B (agrícola)", "Precio Gasoleo B"),
    )),
    ("Gas e hidrógeno", (
        Combustible("glp", "GLP (autogás)", "Precio Gases licuados del petróleo", producto=17),
        Combustible("gnc", "GNC (gas natural)", "Precio Gas Natural Comprimido", "kg", 18),
        Combustible("biognc", "Biogás comprimido (bioGNC)", "Precio Biogas Natural Comprimido", "kg", 31),
        Combustible("gnl", "GNL (gas natural licuado)", "Precio Gas Natural Licuado", "kg", 19),
        Combustible("biognl", "Biogás licuado (bioGNL)", "Precio Biogas Natural Licuado", "kg", 32),
        Combustible("hidrogeno", "Hidrógeno", "Precio Hidrogeno", "kg", 22),
    )),
    ("Aditivos", (Combustible("adblue", "AdBlue", "Precio Adblue"),)),
)
COMBUSTIBLES = tuple(c for _, grupo in GRUPOS_COMBUSTIBLE for c in grupo)

# Consumo de ejemplo al elegir combustible en el comparador, por 100 km. Son puntos de partida
# redondos para un turismo medio: la calculadora pide cambiarlos por los del coche.
CONSUMO_EJEMPLO = {
    "gasolina95": 6.8, "gasolina95plus": 6.8, "gasolina98": 6.6, "gasolinarenovable": 6.8, "gasolina95e10": 6.9,
    "gasolina98e10": 6.7, "e25": 7.2, "e85": 9, "bioetanol": 9.5, "diesel": 4.7, "dieselplus": 4.7,
    "dieselrenovable": 4.9, "biodiesel": 5.1, "glp": 8.3, "gnc": 4.5, "biognc": 4.5, "hidrogeno": 1, "electricidad": 17,
}

# Con qué rótulos vale cada descuento. Solo la marca: el importe lo pone cada uno, porque cambia
# con cada promoción, tarjeta o contrato.
MARCAS = (
    ("repsol", "Repsol, Campsa y Petronor", ("repsol", "campsa", "petronor")),
    ("moeve", "Moeve y Cepsa", ("moeve", "cepsa")),
    ("bp", "BP", ("bp",)),
    ("galp", "Galp", ("galp",)),
    ("shell", "Shell", ("shell",)),
    ("carrefour", "Carrefour", ("carrefour",)),
    ("alcampo", "Alcampo", ("alcampo",)),
    ("plenergy", "Plenergy", ("plenergy", "plenoil")),
    ("ballenoil", "Ballenoil", ("ballenoil",)),
    ("petroprix", "Petroprix", ("petroprix",)),
    ("todas", "Todas las gasolineras", ()),
    ("otra", "Otra (escribe el rótulo)", ()),
)


def precios_partida(ruta: str = ARCHIVO_MEDIAS) -> tuple[float, float, str, str]:
    """(gasolina 95, gasóleo A, fecha escrita, fuente): el último boletín leído o lo anotado en catalogo.py."""
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        gasolina, gasoleo = (float(d["medias"][k]) for k in ("gasolina95", "diesel"))
        anio, mes, dia = (int(x) for x in d["fecha"].split("-"))
        if 0.5 <= gasolina <= 5 and 0.5 <= gasoleo <= 5:
            return gasolina, gasoleo, f"{dia} de {_MESES[mes - 1]} de {anio}", "la Comisión Europea"
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        pass
    return PRECIO_GASOLINA_95, PRECIO_GASOLEO_A, FECHA_PRECIOS_CARBURANTE, "el Ministerio"


def _opciones(pares, elegida: str = "") -> str:
    return "".join(
        f'<option value="{escape(v, quote=True)}"{" selected" if v == elegida else ""}>{escape(t)}</option>' for v, t in pares
    )


def opciones_combustible(elegido: str = "", calculo: bool = False) -> str:
    """<option> por grupos. En las calculadoras (`calculo`) entra la electricidad y sale lo que no mueve un turismo."""
    fuera = {"gasoleob", "adblue", "gnl", "biognl"} if calculo else set()
    grupos = [(nombre, [(c.clave, c.nombre) for c in lista if c.clave not in fuera]) for nombre, lista in GRUPOS_COMBUSTIBLE]
    if calculo:
        grupos.append(("Eléctrico", [("electricidad", "Electricidad")]))
    return "".join(f'<optgroup label="{escape(n)}">{_opciones(pares, elegido)}</optgroup>' for n, pares in grupos if pares)


def seccion() -> str:
    campo = "w-full p-2.5 border rounded-lg font-bold bg-white text-sm"
    etiqueta = "block text-xs font-medium text-slate-600 mb-1"
    return f"""            <div id="gasolineras" class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">2C. Gasolineras más baratas hoy, con tus descuentos</h2>
                <p class="text-xs text-slate-500 mb-4">Precios oficiales del Ministerio, que los renueva cada media hora. Elige tu zona, añade tus tarjetas o aplicaciones y ordenamos por lo que pagas tú. También puedes <a class="ac-enlace" href="/mapa-trafico.html">verlas en el mapa</a> o buscar la que te compensa en una ruta.</p>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div><label for="gas-provincia" class="{etiqueta}">Provincia</label>
                        <select id="gas-provincia" onchange="elegirProvincia()" class="{campo}"><option value="">Elige…</option><option value="ES">Toda España</option>{_opciones((p[0], p[1]) for p in PROVINCIAS)}</select></div>
                    <div><label for="gas-municipio" class="{etiqueta}">Municipio</label>
                        <select id="gas-municipio" onchange="elegirMunicipio()" class="{campo}" disabled><option value="">Toda la provincia</option></select></div>
                    <div><label for="gas-combustible" class="{etiqueta}">Combustible</label>
                        <select id="gas-combustible" onchange="elegirCombustible()" class="{campo}">{opciones_combustible("gasolina95")}</select></div>
                    <div><label for="gas-litros" class="{etiqueta}"><span data-unidad-larga="surtidor">Litros</span> que echas</label>
                        <input type="number" inputmode="decimal" id="gas-litros" value="50" min="1" max="200" oninput="elegirLitros()" class="{campo}"></div>
                </div>
                <div class="flex flex-wrap gap-2 mt-3">
                    <button type="button" onclick="gasolinerasCerca()" class="bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs px-3 py-2 rounded-lg transition">Cerca de mí</button>
                    <button type="button" onclick="actualizarGasolineras(true)" class="bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs px-3 py-2 rounded-lg transition">Actualizar precios</button>
                    <label class="inline-flex items-center gap-2 text-sm font-semibold text-slate-800 px-2 py-1.5"><input type="checkbox" id="gas-abiertas" onchange="elegirAbiertas()" class="w-4 h-4 accent-amber-500"> Solo abiertas ahora</label>
                </div>
                <details id="mis-descuentos" class="mt-4 bg-slate-50 border border-slate-200 rounded-xl p-4">
                    <summary class="font-bold text-sm text-slate-900">Mis descuentos <span id="gas-cuenta"></span></summary>
                    <p class="text-xs text-slate-600 mt-3">Pon los que tengas de verdad: tarjeta, aplicación, club o banco. Si varios valen en la misma gasolinera, se suman. Lo que te devuelven en saldo cuenta igual que lo que te quitan al pagar. Los céntimos por litro no se aplican al gas ni al hidrógeno, que se venden por kilo.</p>
                    <form onsubmit="event.preventDefault(); anadirDescuento()" class="grid grid-cols-2 md:grid-cols-4 gap-3 mt-3 items-end">
                        <div class="col-span-2 md:col-span-1"><label for="desc-marca" class="{etiqueta}">Dónde vale</label>
                            <select id="desc-marca" onchange="mostrarRotulo()" class="{campo}">{_opciones((m[0], m[1]) for m in MARCAS)}</select></div>
                        <div id="desc-caja-rotulo" class="col-span-2 md:col-span-1 hidden"><label for="desc-rotulo" class="{etiqueta}">Rótulo de la gasolinera</label>
                            <input type="text" id="desc-rotulo" maxlength="40" class="{campo}"></div>
                        <div><label for="desc-valor" class="{etiqueta}">Cuánto</label>
                            <input type="number" inputmode="decimal" id="desc-valor" min="0.1" max="60" step="0.1" class="{campo}"></div>
                        <div><label for="desc-tipo" class="{etiqueta}">En qué</label>
                            <select id="desc-tipo" class="{campo}"><option value="c">Cént. por litro</option><option value="p">% del total</option></select></div>
                        <button type="submit" class="col-span-2 md:col-span-1 bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs px-3 py-2 rounded-lg transition">Añadir descuento</button>
                    </form>
                    <p id="desc-aviso" role="status" class="text-xs font-semibold text-slate-700 mt-2"></p>
                    <ul id="desc-lista" class="mt-2 text-sm"></ul>
                    <button type="button" id="desc-copiar" onclick="copiarDescuentos()" class="hidden mt-2 text-xs underline text-slate-700" style="padding:4px 0;text-align:left">Copiar enlace para llevarlos a otro dispositivo</button>
                    <p class="text-xs text-slate-500 mt-2">Se guardan solo en este navegador.</p>
                </details>
                <div id="contenedor-gasolineras" class="mt-4 text-sm text-slate-700"></div>
            </div>
"""


def nota_precio(campo: str, nombre: str = "") -> str:
    """De dónde sale el precio de un campo; el script la cambia cuando hay uno más fresco."""
    gasolina, gasoleo, fecha, fuente = precios_partida()
    es_gasoleo = campo == "prec-b"
    precio = f"{gasoleo if es_gasoleo else gasolina:.2f}".replace(".", ",")
    combustible = "gasóleo A" if es_gasoleo else "gasolina 95"
    prefijo = f"<strong>{escape(nombre)}:</strong> " if nombre else ""
    return (f'<p class="mt-2 text-xs text-slate-500">{prefijo}<span data-nota-precio="{campo}">Media de España del {fecha} '
            f"({combustible}, {precio} €/L), según {fuente}.</span></p>")


def enlace_gasolineras() -> str:
    return ('<p class="mt-2 text-xs text-slate-500"><a class="ac-enlace" href="/gasolineras/" onclick="return irAGasolineras()">'
            "Usa el precio de tu gasolinera, con tus descuentos</a>.</p>")


def nucleo() -> str:
    """La parte sin página: descuentos guardados, horarios, precios del Ministerio y distancias. La usa el mapa."""
    return script().split("// --- Hasta aquí, lo que comparte con el mapa")[0].rstrip()


def script() -> str:
    datos = {
        "__GAS_PROVINCIAS__": [[p[0], p[1]] for p in PROVINCIAS],
        "__GAS_PUNTOS__": [[p[0], p[2], p[3]] for p in PROVINCIAS] + [list(z) for z in ZONAS_APARTADAS],
        "__GAS_COMBUSTIBLES__": {
            c.clave: {"nombre": c.nombre, "campo": c.campo, "unidad": c.unidad} | ({"producto": c.producto} if c.producto else {})
            for c in COMBUSTIBLES
        },
        "__GAS_CONSUMOS__": CONSUMO_EJEMPLO,
        "__GAS_PARTIDA__": {"gasolina95": precios_partida()[0], "diesel": precios_partida()[1]},
        "__GAS_MARCAS__": {c: {"nombre": n, "rotulos": list(r)} for c, n, r in MARCAS},
    }
    js = _SCRIPT
    for marca, valor in datos.items():
        js = js.replace(marca, json.dumps(valor, ensure_ascii=False, separators=(",", ":")))
    return js


_SCRIPT = r"""
        // 2C. Gasolineras: precios del Ministerio en directo, con los descuentos de cada uno (src/carburantes.py).
        // Las dos direcciones oficiales del mismo servicio: si una falla, se prueba la otra.
        const GAS_SERVIDORES = ['https://sedeaplicaciones.minetur.gob.es', 'https://energia.serviciosmin.gob.es'];
        const GAS_RUTA = '/ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/';
        const GAS_CLAVE = 'autocalc_carburante_v1';
        const GAS_PROVINCIAS = __GAS_PROVINCIAS__;
        const GAS_PUNTOS = __GAS_PUNTOS__;
        const GAS_COMBUSTIBLES = __GAS_COMBUSTIBLES__;
        const GAS_MARCAS = __GAS_MARCAS__;
        const GAS_CONSUMOS = __GAS_CONSUMOS__;
        const GAS_PARTIDA = __GAS_PARTIDA__;
        const GAS_UNIDADES = { L: ['Litros', 'litros'], kg: ['Kilos', 'kilos'], kWh: ['kWh', 'kWh'] };
        const gasUnidad = c => c === 'electricidad' ? 'kWh' : GAS_COMBUSTIBLES[c].unidad;
        const GAS_VIGENCIA_MS = 15 * 60 * 1000;
        const gasCache = new Map();
        let gasPosicion = null, gasVisibles = 10, gasTurno = 0, gasIniciada = false;

        function gasDescuentoValido(d) {
            if (!d || typeof d !== 'object' || !GAS_MARCAS[d.marca] || !['c', 'p'].includes(d.tipo)) return false;
            if (!Number.isFinite(d.valor) || d.valor <= 0 || d.valor > (d.tipo === 'c' ? 60 : 30)) return false;
            return d.marca !== 'otra' || (typeof d.rotulo === 'string' && gasNormal(d.rotulo).length > 0 && d.rotulo.length <= 40);
        }

        function gasLeer() {
            let g = {};
            try { g = JSON.parse(localStorage.getItem(GAS_CLAVE)) || {}; } catch (e) {}
            const litros = Number(g.litros);
            return {
                provincia: g.provincia === 'ES' || GAS_PROVINCIAS.some(p => p[0] === g.provincia) ? g.provincia : '',
                municipio: /^\d{1,5}$/.test(g.municipio) ? g.municipio : '',
                combustible: GAS_COMBUSTIBLES[g.combustible] ? g.combustible : 'gasolina95',
                viaje: g.viaje === 'electricidad' || GAS_COMBUSTIBLES[g.viaje] ? g.viaje : GAS_COMBUSTIBLES[g.combustible] ? g.combustible : 'gasolina95',
                litros: litros >= 1 && litros <= 200 ? litros : 50,
                kilos: Number(g.kilos) >= 1 && Number(g.kilos) <= 200 ? Number(g.kilos) : 5,
                abiertas: g.abiertas === true,
                favorita: g.favorita && /^\d{1,6}$/.test(g.favorita.id) && GAS_PROVINCIAS.some(p => p[0] === g.favorita.provincia) ? g.favorita : null,
                descuentos: Array.isArray(g.descuentos) ? g.descuentos.filter(gasDescuentoValido).slice(0, 20) : []
            };
        }

        let gas = gasLeer();

        function gasGuardar() {
            // Si el navegador no deja guardar, la elección vale mientras la página siga abierta.
            try { localStorage.setItem(GAS_CLAVE, JSON.stringify(gas)); } catch (e) {}
        }

        function gasNormal(texto) {
            return String(texto || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        }

        function gasNumero(texto, minimo, maximo) {
            if (typeof texto !== 'string' || !/^-?\d{1,3}(?:[.,]\d+)?$/.test(texto.trim())) return null;
            const n = Number(texto.trim().replace(',', '.'));
            return n >= minimo && n <= maximo ? n : null;
        }

        // Los rótulos llegan como «E.S. REPSOL ARANJUEZ»: se busca la palabra entera.
        function gasDescuentosDe(rotulo) {
            const texto = ` ${gasNormal(rotulo)} `;
            return gas.descuentos.filter(d => d.marca === 'todas' ||
                (d.marca === 'otra' ? [gasNormal(d.rotulo)] : GAS_MARCAS[d.marca].rotulos).some(r => texto.includes(` ${r} `)));
        }

        function gasMiPrecio(precio, rotulo, unidad = 'L') {
            let menos = 0;
            for (const d of gasDescuentosDe(rotulo)) menos += d.tipo === 'p' ? precio * d.valor / 100 : unidad === 'L' ? d.valor / 100 : 0;
            return Math.round(Math.max(0, precio - menos) * 1000) / 1000;
        }

        // «L-V: 06:00-22:00; S: 08:00-14:00 y 16:00-20:00; D: 24H» → por día (0 = lunes), los tramos en
        // minutos. Un tramo puede pasar de 1440: cierra de madrugada. null si el horario no se entiende.
        function gasHorario(texto) {
            const semana = Array.from({ length: 7 }, () => []);
            const partes = String(texto || '').toUpperCase().split(';').filter(p => p.trim());
            for (const parte of partes) {
                const m = /^\s*([LMXJVSD](?:\s*[-,]\s*[LMXJVSD])*)\s*:\s*(.+)$/.exec(parte);
                if (!m) return null;
                const tramos = /^24\s*H/.test(m[2]) ? [[0, 1440]] : [...m[2].matchAll(/(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})/g)].map(t => {
                    const abre = t[1] * 60 + +t[2], cierra = t[3] * 60 + +t[4];
                    return [abre, cierra > abre ? cierra : cierra + 1440];
                });
                if (!tramos.length || tramos.some(t => t[0] >= 1440 || t[1] - t[0] > 1440)) return null;
                for (const grupo of m[1].replace(/\s/g, '').split(',')) {
                    const desde = 'LMXJVSD'.indexOf(grupo[0]), hasta = 'LMXJVSD'.indexOf(grupo[grupo.length - 1]);
                    for (let i = 0; i <= (hasta - desde + 7) % 7; i++) semana[(desde + i) % 7].push(...tramos);
                }
            }
            return partes.length ? semana : null;
        }

        // Día de la semana y minuto en la hora de la gasolinera: en Canarias es una menos.
        function gasAhora(canarias, fecha = new Date()) {
            const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', {
                timeZone: canarias ? 'Atlantic/Canary' : 'Europe/Madrid', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
            }).formatToParts(fecha).map(x => [x.type, x.value]));
            return [['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].indexOf(p.weekday), p.hour * 60 + +p.minute];
        }

        // { abierta: true | false | null, texto }. null: horario sin publicar o que no se entiende.
        function gasEstado(horario, [dia, minuto]) {
            const semana = gasHorario(horario);
            if (!semana) return { abierta: null, texto: '' };
            const hora = m => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
            const vigente = [[(dia + 6) % 7, minuto + 1440], [dia, minuto]].flatMap(([d, m]) => semana[d].filter(t => m >= t[0] && m < t[1]))
                .sort((a, b) => b[1] - a[1])[0];
            if (vigente) {
                const sigue = vigente[1] === 1440 && semana[(dia + 1) % 7].some(t => t[0] === 0);
                return { abierta: true, texto: sigue ? 'Abierta ahora' : `Abierta ahora, hasta las ${hora(vigente[1])}` };
            }
            const luego = semana[dia].map(t => t[0]).filter(m => m > minuto).sort((a, b) => a - b)[0];
            const manana = semana[(dia + 1) % 7].map(t => t[0]).sort((a, b) => a - b)[0];
            return { abierta: false, texto: 'Cerrada ahora' + (luego !== undefined ? `, abre a las ${hora(luego)}` : manana !== undefined ? `, abre mañana a las ${hora(manana)}` : '') };
        }

        // `producto`: en la lista de un solo combustible el precio viene en «PrecioProducto».
        function gasEstaciones(datos, producto) {
            const lista = datos.ListaEESSPrecio || [];
            // Los nombres de los campos han cambiado de tildes alguna vez: se comparan sin ellas.
            const campos = new Map(Object.keys(lista[0] || {}).map(k => [gasNormal(k), k]));
            const leer = Object.entries(GAS_COMBUSTIBLES).map(([clave, c]) => [clave, campos.get(gasNormal(c.campo)), c.unidad === 'kg' ? 60 : 10]);
            return lista.filter(e => (e['Tipo Venta'] || 'P') === 'P').map(e => {
                const precios = {};
                for (const [clave, campo, maximo] of leer) {
                    const p = gasNumero(campo ? e[campo] : null, 0.3, maximo);
                    if (p !== null) precios[clave] = p;
                }
                if (producto) {
                    const p = gasNumero(e.PrecioProducto, 0.3, GAS_COMBUSTIBLES[producto].unidad === 'kg' ? 60 : 10);
                    if (p !== null) precios[producto] = p;
                }
                return {
                    id: String(e.IDEESS || ''), rotulo: String(e['Rótulo'] || 'Sin rótulo').trim(),
                    direccion: String(e['Dirección'] || '').trim(), municipio: String(e.Municipio || '').trim(),
                    idMunicipio: String(e.IDMunicipio || ''), provincia: String(e.IDProvincia || '').padStart(2, '0'),
                    horario: String(e.Horario || '').trim(),
                    lat: gasNumero(e.Latitud, 25, 45), lon: gasNumero(e['Longitud (WGS84)'], -20, 6), precios
                };
            });
        }

        // `id`: una provincia («28») o un combustible en toda España («ES-gnc»).
        async function gasPedir(id, forzar) {
            const guardada = gasCache.get(id);
            if (guardada && !forzar && Date.now() - guardada.leida < GAS_VIGENCIA_MS) return guardada;
            const producto = id.startsWith('ES-') ? id.slice(3) : '';
            const ruta = GAS_RUTA + (producto ? 'FiltroProducto/' + GAS_COMBUSTIBLES[producto].producto : 'FiltroProvincia/' + id);
            for (const servidor of GAS_SERVIDORES) {
                const corte = new AbortController();
                const reloj = setTimeout(() => corte.abort(), 15000);
                try {
                    const r = await fetch(servidor + ruta, { signal: corte.signal, headers: { Accept: 'application/json' } });
                    if (!r.ok) continue;
                    const datos = await r.json();
                    if (!Array.isArray(datos.ListaEESSPrecio)) continue;
                    const lista = gasEstaciones(datos, producto);
                    // Una provincia sin gasolineras es una respuesta rota; un combustible raro puede no venderse.
                    if (!lista.length && !producto) continue;
                    const nueva = { fecha: String(datos.Fecha || ''), leida: Date.now(), lista };
                    gasCache.set(id, nueva);
                    return nueva;
                } catch (e) {
                    // Sin respuesta a tiempo o respuesta rota: se prueba el siguiente.
                } finally { clearTimeout(reloj); }
            }
            throw new Error('El Ministerio no responde');
        }

        function gasDistancia(a, b, c, d) {
            const r = Math.PI / 180;
            const h = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
            return 12742 * Math.asin(Math.sqrt(h));
        }

        // Con la posición se piden hasta cuatro provincias, por si estás cerca de un límite.
        function gasProvinciasCerca(lat, lon) {
            const orden = GAS_PUNTOS.map(p => [p[0], gasDistancia(lat, lon, p[1], p[2])]).sort((a, b) => a[1] - b[1]);
            return [...new Set(orden.filter(p => p[1] <= orden[0][1] + 60).map(p => p[0]))].slice(0, 4);
        }

        const gasMedia = valores => valores.length ? valores.reduce((a, b) => a + b, 0) / valores.length : null;
        const gasEuros = (v, unidad) => `${num(v, 3)} €/${unidad}`;

        function gasHora(fecha) {
            const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4}) (\d{1,2}):(\d{2})/.exec(fecha);
            if (!m) return 'de hoy';
            const hoy = new Date();
            const esHoy = +m[1] === hoy.getDate() && +m[2] === hoy.getMonth() + 1 && +m[3] === hoy.getFullYear();
            return (esHoy ? 'de hoy a las ' : `del ${m[1]}/${m[2]} a las `) + `${m[4]}:${m[5]}`;
        }

        // --- Hasta aquí, lo que comparte con el mapa (nucleo) ---

        // Qué listas hacen falta para la zona elegida. Con un combustible de pocas gasolineras, toda España.
        function gasZona() {
            const comb = gas.combustible, raro = Boolean(GAS_COMBUSTIBLES[comb].producto);
            if (gasPosicion) return raro ? ['ES-' + comb] : gasProvinciasCerca(...gasPosicion);
            if (gas.provincia === 'ES') return raro ? ['ES-' + comb] : [];
            return gas.provincia ? [gas.provincia] : [];
        }

        async function actualizarGasolineras(forzar) {
            const caja = document.getElementById('contenedor-gasolineras');
            const turno = ++gasTurno;
            const zona = gasZona();
            const pedir = [...new Set([...zona, ...(gas.favorita ? [gas.favorita.provincia] : [])])];
            gasPintarUnidades();
            if (!caja) {
                // Página sin la lista: solo hace falta el precio para el cálculo.
            } else if (!zona.length) {
                gasPintarMunicipios([]);
                caja.innerHTML = `<p class="p-4 bg-slate-50 border border-slate-200 rounded-xl">${gas.provincia === 'ES'
                    ? `${escaparHTML(GAS_COMBUSTIBLES[gas.combustible].nombre)} se vende en miles de gasolineras: elige una provincia o pulsa «Cerca de mí». «Toda España» sirve para los que se venden en pocas, como el gas, el hidrógeno o los renovables.`
                    : 'Elige tu provincia o pulsa «Cerca de mí». La próxima vez saldrá sola.'}</p>`;
            } else if (!caja.querySelector('ol') || zona.some(id => !gasCache.has(id))) {
                caja.innerHTML = '<p class="p-4 text-slate-600">Pidiendo los precios al Ministerio…</p>';
            }
            const respuestas = await Promise.allSettled(pedir.map(id => gasPedir(id, forzar === true)));
            if (turno !== gasTurno) return;
            if (caja && zona.length) gasPintar(zona, respuestas.slice(0, zona.length).some(r => r.status === 'rejected'));
            gasAplicarPrecios();
            // Lo elegido en las calculadoras que no se vende en la zona: su media de toda España.
            const faltan = gasFaltan(zona);
            if (!faltan.length) return;
            await Promise.allSettled(faltan.map(id => gasPedir(id, forzar === true)));
            if (turno === gasTurno) gasAplicarPrecios();
        }

        function gasDeZona(zona) {
            const vistas = new Map();
            for (const id of zona) for (const e of (gasCache.get(id)?.lista || [])) vistas.set(e.id, e);
            return [...vistas.values()];
        }

        function gasPintar(zona, fallo) {
            const caja = document.getElementById('contenedor-gasolineras');
            const todas = gasDeZona(zona);
            gasPintarMunicipios(todas);
            const comb = gas.combustible, unidad = gasUnidad(comb), espana = zona[0].startsWith('ES-');
            const ahora = [gasAhora(false), gasAhora(true)];
            let lista = todas.filter(e => e.precios[comb]).map(e => ({
                ...e, estado: gasEstado(e.horario, ahora[['35', '38'].includes(e.provincia) ? 1 : 0]), surtidor: e.precios[comb], mio: gasMiPrecio(e.precios[comb], e.rotulo, unidad),
                km: gasPosicion && e.lat !== null && e.lon !== null ? gasDistancia(...gasPosicion, e.lat, e.lon) : null
            }));
            // Sin ningún horario que entender no se filtra: decir que están todas cerradas sería mentira.
            const filtra = gas.abiertas && lista.some(e => e.estado.abierta !== null);
            const sinHorario = filtra && lista.some(e => e.estado.abierta === null);
            if (filtra) lista = lista.filter(e => e.estado.abierta);
            let donde = 'en toda España', porCercania = false;
            if (gasPosicion && espana) {
                // De lo que se vende en pocas, lo que importa es cuál tienes más cerca.
                lista = lista.filter(e => e.km !== null).sort((a, b) => a.km - b.km);
                porCercania = true;
            } else if (gasPosicion) {
                const cerca = r => lista.filter(e => e.km !== null && e.km <= r);
                const radio = [10, 25, 50].find(r => cerca(r).length >= 5) || 50;
                lista = cerca(radio);
                donde = `a menos de ${radio} km de ti`;
            } else if (!espana) {
                if (gas.municipio) lista = lista.filter(e => e.idMunicipio === gas.municipio);
                donde = gas.municipio ? 'en ' + (todas.find(e => e.idMunicipio === gas.municipio)?.municipio || 'tu municipio')
                    : 'en ' + (GAS_PROVINCIAS.find(p => p[0] === gas.provincia)?.[1] || 'la provincia');
            }
            const aviso = fallo ? '<p role="alert" class="p-3 mb-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900">El Ministerio no responde ahora mismo. Pulsa «Actualizar precios» en un rato, o escribe el precio a mano en la calculadora.</p>' : '';
            if (!lista.length) {
                caja.innerHTML = aviso || `<p class="p-4 bg-slate-50 border border-slate-200 rounded-xl">No hay ninguna gasolinera${filtra ? ' abierta ahora' : ''} con ${escaparHTML(GAS_COMBUSTIBLES[comb].nombre)} ${escaparHTML(donde)}. ${filtra ? 'Quita «Solo abiertas ahora» para verlas todas. ' : ''}${!espana && GAS_COMBUSTIBLES[comb].producto ? '<button type="button" data-gas-espana class="underline font-bold" style="padding:4px 0">Buscar en toda España</button>' : espana ? '' : 'Prueba con otra zona.'}</p>`;
                return;
            }
            if (!porCercania) lista.sort((a, b) => a.mio - b.mio || (a.km ?? 0) - (b.km ?? 0) || a.surtidor - b.surtidor);
            const media = gasMedia(lista.map(e => e.surtidor));
            const litros = gas[gasCantidad()];
            const fecha = zona.map(id => gasCache.get(id)?.fecha).find(Boolean) || '';
            const ahorro = porCercania ? 0 : (media - lista[0].mio) * litros;
            const cantidad = `${num(litros, Number.isInteger(litros) ? 0 : 1)} ${unidad}`;
            const filas = lista.slice(0, gasVisibles).map((e, i) => {
                const enUso = gas.favorita?.id === e.id;
                const rebaja = Math.round((e.surtidor - e.mio) * 1000) / 10;
                const mapa = e.lat !== null && e.lon !== null ? `<a class="underline" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${e.lat},${e.lon}">Cómo llegar<span class="sr-only"> a ${escaparHTML(e.rotulo)}</span></a>` : '';
                return `<li class="py-3 border-t border-slate-200">
                    ${i === 0 ? `<p class="text-xs font-bold text-emerald-800">${porCercania ? 'La que tienes más cerca' : 'La más barata para ti'}</p>` : ''}
                    <div class="flex items-start justify-between gap-3">
                        <div class="min-w-0">
                            <p class="font-bold text-slate-900">${escaparHTML(e.rotulo)}</p>
                            <p class="text-xs text-slate-600">${escaparHTML(e.direccion)}${e.municipio ? ', ' + escaparHTML(e.municipio) : ''}${e.km !== null ? ` · a ${num(e.km, 1)} km` : ''}</p>
                            <p class="text-xs text-slate-600">${e.estado.texto ? `<strong class="${e.estado.abierta ? 'text-emerald-800' : 'text-rose-800'}">${e.estado.texto}</strong> · ` : ''}${escaparHTML(e.horario)}</p>
                        </div>
                        <div class="text-right shrink-0">
                            <p class="text-lg font-extrabold text-slate-900">${gasEuros(e.mio, unidad)}</p>
                            ${rebaja > 0 ? `<p class="text-xs text-emerald-800 font-semibold">${gasEuros(e.surtidor, unidad)} − ${num(rebaja, 1)} cént.</p>` : ''}
                            <p class="text-xs text-slate-600">${cantidad}: ${num(e.mio * litros, 2)} €</p>
                        </div>
                    </div>
                    <p class="text-xs mt-1 flex flex-wrap items-center gap-3">${mapa}<button type="button" class="underline font-semibold" style="padding:4px 0" aria-pressed="${enUso}" data-gas-usar="${escaparHTML(e.id)}">${enUso ? 'En uso en tus cálculos · quitar' : 'Usar en mis cálculos'}<span class="sr-only"> (${escaparHTML(e.rotulo)})</span></button></p>
                </li>`;
            }).join('');
            caja.innerHTML = `${aviso}<p class="font-semibold text-slate-900">${num(lista.length, 0)} ${lista.length === 1 ? 'gasolinera' : 'gasolineras'}${filtra ? (lista.length === 1 ? ' abierta ahora' : ' abiertas ahora') : ''} con ${escaparHTML(GAS_COMBUSTIBLES[comb].nombre)} ${escaparHTML(donde)}. Media: ${gasEuros(media, unidad)}.${ahorro >= 0.5 ? ` En la primera ahorras ${num(ahorro, 2)} € al echar ${cantidad}.` : ''}</p>
                <p class="text-xs text-slate-500 mb-2">Datos oficiales ${escaparHTML(gasHora(fecha))}. Sin las de venta restringida, como cooperativas y flotas. En festivos el horario puede cambiar.${sinHorario ? ' Las que no publican su horario no aparecen.' : ''}${gas.abiertas && !filtra ? ' El Ministerio no da ahora el horario, así que salen todas.' : ''}${comb === 'gasoleob' ? ' El gasóleo B solo se puede usar en maquinaria autorizada: en un coche está prohibido.' : ''}</p>
                <ol>${filas}</ol>
                ${lista.length > gasVisibles ? '<button type="button" data-gas-mas class="mt-2 text-sm font-bold underline">Ver más gasolineras</button>' : ''}`;
        }

        function gasPintarMunicipios(todas) {
            const sel = document.getElementById('gas-municipio');
            if (!sel) return;
            sel.disabled = Boolean(gasPosicion) || !todas.length || gas.provincia === 'ES';
            if (gasPosicion || gas.provincia === 'ES') { sel.innerHTML = `<option value="">${gasPosicion ? 'Cerca de mí' : 'Toda España'}</option>`; return; }
            const municipios = [...new Map(todas.map(e => [e.idMunicipio, e.municipio]))].sort((a, b) => a[1].localeCompare(b[1], 'es'));
            if (gas.municipio && todas.length && !municipios.some(m => m[0] === gas.municipio)) { gas.municipio = ''; gasGuardar(); }
            sel.innerHTML = '<option value="">Toda la provincia</option>' + municipios.map(m => `<option value="${escaparHTML(m[0])}">${escaparHTML(m[1])}</option>`).join('');
            sel.value = gas.municipio;
        }

        const GAS_CAMPOS = [['precio-litro', 'viaje'], ['real-precio', 'viaje'], ['prec-a', 'comb-a'], ['prec-b', 'comb-b']];
        const gasElegido = de => de === 'viaje' ? gas.viaje : document.getElementById(de)?.value || 'gasolina95';

        function gasFaltan(zona) {
            const enZona = gasDeZona(zona);
            return [...new Set(GAS_CAMPOS.filter(([id]) => hay(id)).map(([, de]) => gasElegido(de)))]
                .filter(c => GAS_COMBUSTIBLES[c]?.producto && !enZona.some(e => e.precios[c])).map(c => 'ES-' + c);
        }

        // De dónde sale el precio de un combustible: tu gasolinera, tu zona, toda España o el de partida.
        function gasPrecioDe(c) {
            if (c === 'electricidad') return { precio: null, texto: 'Pon lo que pagas por kWh: en casa, el de tu contrato; en la calle, el del punto de carga.' };
            const fav = gas.favorita && gasCache.get(gas.favorita.provincia)?.lista.find(e => e.id === gas.favorita.id);
            if (fav?.precios[c]) return {
                precio: gasMiPrecio(fav.precios[c], fav.rotulo, gasUnidad(c)),
                texto: `Precio ${gasHora(gasCache.get(gas.favorita.provincia).fecha)} en ${fav.rotulo} (${fav.municipio})${gasDescuentosDe(fav.rotulo).length ? ', con tus descuentos' : ''}.`
            };
            const zona = gasZona().filter(id => !id.startsWith('ES-') && gasCache.has(id));
            const deZona = gasDeZona(zona).filter(e => e.precios[c] && (gasPosicion || !gas.municipio || e.idMunicipio === gas.municipio));
            if (deZona.length) return { precio: gasMedia(deZona.map(e => e.precios[c])), texto: `Media de tu zona ${gasHora(gasCache.get(zona[0]).fecha)}, según el Ministerio.` };
            const espana = gasCache.get('ES-' + c);
            if (espana?.lista.length) return { precio: gasMedia(espana.lista.filter(e => e.precios[c]).map(e => e.precios[c])), texto: `Media de España ${gasHora(espana.fecha)}, según el Ministerio.` };
            if (GAS_PARTIDA[c]) return { precio: GAS_PARTIDA[c], texto: '' };
            return { precio: null, texto: `Elige tu provincia en «Gasolineras» para ver el precio, o escríbelo.` };
        }

        // El precio llega a las calculadoras sin pisar lo que hayas escrito.
        function gasAplicarPrecios() {
            for (const [id, de] of GAS_CAMPOS) {
                const campo = document.getElementById(id);
                if (!campo) continue;
                const c = gasElegido(de), { precio, texto } = gasPrecioDe(c);
                if (!campo.dataset.tocado) {
                    if (precio !== null) campo.value = precio.toFixed(3);
                    else if (c === 'electricidad') campo.value = '0.200';
                    else campo.value = '';
                }
                document.querySelectorAll(`[data-nota-precio="${id}"]`).forEach(n => {
                    if (!n.dataset.partida) n.dataset.partida = n.textContent;
                    n.textContent = campo.dataset.tocado ? 'Precio escrito por ti.' : texto || n.dataset.partida;
                });
            }
            calcularConsumo();
            calcularConsumoReal();
            calcularAmortizacion();
        }

        // Litros, kilos o kWh, según el combustible de cada calculadora.
        function gasPintarUnidades() {
            const de = { surtidor: gasUnidad(gas.combustible), viaje: gasUnidad(gas.viaje), a: gasUnidad(gasElegido('comb-a')), b: gasUnidad(gasElegido('comb-b')) };
            const cantidad = document.getElementById('gas-litros');
            if (cantidad && cantidad !== document.activeElement) cantidad.value = gas[gasCantidad()];
            document.querySelectorAll('[data-unidad]').forEach(n => { n.textContent = de[n.dataset.unidad]; });
            document.querySelectorAll('[data-unidad-larga]').forEach(n => { n.textContent = GAS_UNIDADES[de[n.dataset.unidadLarga]][0]; });
        }

        // Consumo de ejemplo del combustible elegido, si no has escrito el tuyo. 740 km es el recorrido de ejemplo.
        function gasEjemploViaje() {
            const consumo = mcConsumo(gas.viaje);
            for (const [id, valor] of [['litros-100', consumo], ['real-litros', consumo * 7.4]]) {
                const campo = document.getElementById(id);
                if (!campo) continue;
                const tuyo = campo.dataset.tocado || (id === 'real-litros' && document.getElementById('real-km')?.dataset.tocado);
                if (consumo && !tuyo) campo.value = Number(valor.toFixed(1));
            }
        }

        function elegirCombustibleViaje() {
            if (hay('comb-viaje')) gas.viaje = document.getElementById('comb-viaje').value;
            gasEjemploViaje();
            if (GAS_COMBUSTIBLES[gas.viaje]) {
                gas.combustible = gas.viaje;
                if (hay('gas-combustible')) document.getElementById('gas-combustible').value = gas.viaje;
            }
            gasSoltar(['precio-litro', 'real-precio']);
            gasGuardar();
            gasTrasElegir();
        }

        function elegirCombustibleComparador(lado) {
            const consumo = document.getElementById('cons-' + lado), c = gasElegido('comb-' + lado);
            if (!consumo.dataset.tocado && GAS_CONSUMOS[c]) consumo.value = lado === 'a' ? mcConsumo(c) : GAS_CONSUMOS[c];
            gasSoltar(['prec-' + lado]);
            gasTrasElegir();
        }

        const gasSoltar = campos => campos.forEach(id => { delete document.getElementById(id)?.dataset.tocado; });

        // Primero lo que ya se sabe, para no esperar; luego, lo que haya que pedir.
        function gasTrasElegir() {
            gasPintarUnidades();
            gasAplicarPrecios();
            actualizarGasolineras();
        }

        function gasUsar(id) {
            const quitar = gas.favorita?.id === id;
            const e = [...gasCache.values()].flatMap(c => c.lista).find(x => x.id === id);
            gas.favorita = quitar || !e ? null : { id, provincia: e.provincia };
            gasGuardar();
            gasSoltar(GAS_CAMPOS.map(c => c[0]));
            actualizarGasolineras();
        }

        function elegirProvincia() {
            gasPosicion = null; gasVisibles = 10;
            gas.provincia = document.getElementById('gas-provincia').value;
            gas.municipio = '';
            gasGuardar();
            actualizarGasolineras();
        }
        function elegirMunicipio() {
            gasVisibles = 10;
            gas.municipio = document.getElementById('gas-municipio').value;
            gasGuardar();
            actualizarGasolineras();
        }
        function elegirCombustible() {
            gasVisibles = 10;
            gas.combustible = document.getElementById('gas-combustible').value;
            const enViaje = document.getElementById('comb-viaje');
            // AdBlue y gasóleo B se buscan, pero no mueven el coche del viaje.
            if (GAS_CONSUMOS[gas.combustible]) {
                gas.viaje = gas.combustible;
                if (enViaje) enViaje.value = gas.viaje;
                gasEjemploViaje();
                gasSoltar(['precio-litro', 'real-precio']);
            }
            gasGuardar();
            actualizarGasolineras();
        }
        function elegirAbiertas() {
            gasVisibles = 10;
            gas.abiertas = document.getElementById('gas-abiertas').checked;
            gasGuardar();
            actualizarGasolineras();
        }

        // Un depósito de gas o hidrógeno lleva pocos kilos: se recuerdan aparte de los litros.
        const gasCantidad = () => gasUnidad(gas.combustible) === 'kg' ? 'kilos' : 'litros';

        function elegirLitros() {
            const litros = leerNumeroCampo('gas-litros');
            if (litros === null || litros < 1 || litros > 200) return;
            gas[gasCantidad()] = litros;
            gasGuardar();
            if (gasCache.size) actualizarGasolineras();
        }

        // La posición solo se usa aquí, para medir distancias: ni se guarda ni se envía.
        function gasolinerasCerca() {
            const caja = document.getElementById('contenedor-gasolineras');
            const sinPosicion = () => { caja.innerHTML = '<p role="alert" class="p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900">No hemos podido saber dónde estás. Da permiso de ubicación a la página o elige tu provincia.</p>'; };
            if (!navigator.geolocation) return sinPosicion();
            caja.innerHTML = '<p class="p-4 text-slate-600">Buscando dónde estás…</p>';
            navigator.geolocation.getCurrentPosition(p => {
                gasPosicion = [p.coords.latitude, p.coords.longitude];
                gasVisibles = 10;
                document.getElementById('gas-provincia').value = '';
                actualizarGasolineras();
            }, sinPosicion, { timeout: 15000, maximumAge: 300000 });
        }

        function mostrarRotulo() {
            document.getElementById('desc-caja-rotulo').classList.toggle('hidden', document.getElementById('desc-marca').value !== 'otra');
        }

        const gasNombreDescuento = d => (d.marca === 'otra' ? d.rotulo : GAS_MARCAS[d.marca].nombre) + ': ' +
            num(d.valor, Number.isInteger(d.valor) ? 0 : 1) + (d.tipo === 'c' ? ' cént./L' : ' %');

        function pintarDescuentos() {
            document.getElementById('gas-cuenta').textContent = gas.descuentos.length ? `(${gas.descuentos.length})` : '';
            document.getElementById('desc-lista').innerHTML = gas.descuentos.map((d, i) => `<li class="flex items-center justify-between gap-3 py-2 border-t border-slate-200"><span>${escaparHTML(gasNombreDescuento(d))}</span><button type="button" class="text-xs underline font-semibold" data-gas-quitar="${i}">Quitar<span class="sr-only"> ${escaparHTML(gasNombreDescuento(d))}</span></button></li>`).join('');
            document.getElementById('desc-copiar').classList.toggle('hidden', !gas.descuentos.length);
        }

        function gasAvisoDescuento(texto) { document.getElementById('desc-aviso').textContent = texto; }

        function gasSumarDescuentos(nuevos) {
            let sumados = 0;
            for (const d of nuevos.filter(gasDescuentoValido)) {
                if (gas.descuentos.length >= 20 || gas.descuentos.some(x => gasNombreDescuento(x) === gasNombreDescuento(d))) continue;
                gas.descuentos.push(d);
                sumados++;
            }
            if (sumados) gasGuardar();
            pintarDescuentos();
            return sumados;
        }

        function anadirDescuento() {
            const d = { marca: document.getElementById('desc-marca').value, valor: leerNumeroCampo('desc-valor'), tipo: document.getElementById('desc-tipo').value };
            if (d.marca === 'otra') d.rotulo = document.getElementById('desc-rotulo').value.trim();
            if (!gasDescuentoValido(d)) {
                gasAvisoDescuento(d.marca === 'otra' && !d.rotulo ? 'Escribe el rótulo de la gasolinera.' : 'Pon entre 0,1 y 60 céntimos por litro, o hasta un 30 %.');
                return;
            }
            const sumado = gasSumarDescuentos([d]);
            gasAvisoDescuento(sumado ? 'Añadido: ' + gasNombreDescuento(d) + '.' : 'Ese descuento ya lo tienes.');
            if (sumado) {
                document.getElementById('desc-valor').value = '';
                actualizarGasolineras();
            }
        }

        // Los descuentos viajan detrás de la almohadilla del enlace: esa parte no se envía al servidor.
        function gasDescuentosATexto() {
            return gas.descuentos.map(d => `${d.marca}~${d.valor}${d.tipo}${d.marca === 'otra' ? '~' + d.rotulo.replace(/[~|]/g, ' ') : ''}`).join('|');
        }
        function gasDescuentosDeTexto(texto) {
            return String(texto || '').split('|').slice(0, 20).map(trozo => {
                const [marca, importe, rotulo] = trozo.split('~');
                const m = /^(\d{1,2}(?:\.\d+)?)([cp])$/.exec(importe || '');
                return m ? { marca, valor: Number(m[1]), tipo: m[2], ...(marca === 'otra' ? { rotulo } : {}) } : null;
            }).filter(gasDescuentoValido);
        }
        async function copiarDescuentos() {
            const enlace = `${location.origin}/gasolineras/#${new URLSearchParams({ descuentos: gasDescuentosATexto() })}`;
            try {
                await navigator.clipboard.writeText(enlace);
                gasAvisoDescuento('Enlace copiado. Ábrelo en el otro dispositivo y se cargarán solos.');
            } catch (e) { gasAvisoDescuento('Copia este enlace: ' + enlace); }
        }
        function gasLeerEnlace() {
            const texto = new URLSearchParams(location.hash.slice(1)).get('descuentos');
            if (!texto) return;
            const sumados = gasSumarDescuentos(gasDescuentosDeTexto(texto));
            history.replaceState(null, '', location.pathname + location.search);
            document.getElementById('mis-descuentos').open = true;
            gasAvisoDescuento(sumados ? `Descuentos cargados desde el enlace: ${sumados}.` : 'El enlace no traía descuentos nuevos.');
        }

        function irAGasolineras() {
            if (!hay('gasolineras')) return true;
            cambiarTab('consumo');
            document.getElementById('gasolineras').scrollIntoView();
            return false;
        }

        // Se llama al abrir una calculadora que usa el precio del combustible.
        function iniciarGasolineras() {
            if (gasIniciada) return;
            gasIniciada = true;
            const listado = hay('gasolineras');
            // Desde la página de una provincia: /gasolineras/?provincia=28&combustible=diesel
            const pedido = new URLSearchParams(location.search), zona = pedido.get('provincia');
            if (listado && GAS_PROVINCIAS.some(p => p[0] === zona)) {
                if (gas.provincia !== zona) gas.municipio = '';
                gas.provincia = zona;
                if (GAS_COMBUSTIBLES[pedido.get('combustible')]) gas.combustible = pedido.get('combustible');
            }
            // Desde una ruta del mapa: /calculadora-coste-viaje.html?km=346
            const km = Number(pedido.get('km'));
            if (hay('km-viaje') && km >= 1 && km <= 20000) document.getElementById('km-viaje').value = Math.round(km);
            if (listado) {
                document.getElementById('gas-provincia').value = gas.provincia;
                document.getElementById('gas-combustible').value = gas.combustible;
                document.getElementById('gas-abiertas').checked = gas.abiertas;
            }
            if (hay('comb-viaje')) document.getElementById('comb-viaje').value = gas.viaje;
            if (gas.viaje !== 'gasolina95' || miCoche.consumo) gasEjemploViaje();
            ['precio-litro', 'real-precio', 'prec-a', 'prec-b', 'cons-a', 'cons-b', 'litros-100', 'real-litros', 'real-km'].forEach(id => {
                document.getElementById(id)?.addEventListener('input', e => { e.target.dataset.tocado = '1'; });
            });
            document.getElementById('contenedor-gasolineras')?.addEventListener('click', e => {
                const usar = e.target.closest('[data-gas-usar]');
                if (usar) gasUsar(usar.dataset.gasUsar);
                else if (e.target.closest('[data-gas-espana]')) {
                    document.getElementById('gas-provincia').value = 'ES';
                    elegirProvincia();
                }
                else if (e.target.closest('[data-gas-mas]')) { gasVisibles += 20; actualizarGasolineras(); }
            });
            document.getElementById('desc-lista')?.addEventListener('click', e => {
                const quitar = e.target.closest('[data-gas-quitar]');
                if (!quitar) return;
                gas.descuentos.splice(Number(quitar.dataset.gasQuitar), 1);
                gasGuardar();
                pintarDescuentos();
                gasAvisoDescuento('Descuento quitado.');
                if (gasCache.size) actualizarGasolineras();
            });
            // Al volver a la página o cada cuarto de hora, precios nuevos sin tener que pulsar nada.
            const refrescar = () => {
                if (!document.hidden && gasCache.size && [...gasCache.values()].some(c => Date.now() - c.leida >= GAS_VIGENCIA_MS)) actualizarGasolineras();
            };
            document.addEventListener('visibilitychange', refrescar);
            setInterval(refrescar, 60000);
            if (listado) {
                pintarDescuentos();
                gasLeerEnlace();
                window.addEventListener('hashchange', gasLeerEnlace);
            }
            actualizarGasolineras();
        }
"""
