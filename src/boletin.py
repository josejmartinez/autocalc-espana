"""Alta al boletín semanal: un formulario propio que envía a Brevo.

Sin scripts ni cookies de terceros: hasta que se pulsa «Apuntarme», Brevo no recibe nada. Mientras
`boletin_formulario` esté vacío en config.json, ni el formulario ni su texto de privacidad se publican.
En Brevo, el formulario tiene que tener la doble confirmación, los atributos MEDIDA (texto) e ITV (fecha) y,
como páginas de confirmación, las dos de PAGINAS.
"""

from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

# La dirección de envío que da Brevo en Formularios > Compartir > HTML.
_DIRECCION = re.compile(r"https://[a-z0-9]+\.sibforms\.com/serve/[A-Za-z0-9_-]+={0,2}")


# (archivo, título, entradilla, texto): adonde lleva Brevo al enviar el alta y al confirmarla.
PAGINAS = (
    ("boletin-enviado.html", "Mira tu correo", "Falta un paso para recibir el boletín.",
     "<p>Te hemos enviado un correo desde <strong>boletin@autocalc.es</strong>. Ábrelo y pulsa «Confirmar mi alta»: hasta entonces no te apuntamos.</p>"
     "<p>Si no lo ves en unos minutos, busca en la carpeta de correo no deseado.</p>"),
    ("boletin-confirmado.html", "Ya estás apuntado al boletín", "Te escribiremos una vez a la semana.",
     "<p>Y si nos dejaste la fecha, te avisaremos un mes antes de tu ITV.</p>"
     "<p>Para darte de baja, usa el enlace que va al final de cada correo.</p>"),
)


def direccion(cfg: dict | None = None) -> str:
    cfg = cfg or json.loads((Path(__file__).resolve().parents[1] / "config.json").read_text(encoding="utf-8"))
    url = str(cfg.get("boletin_formulario") or "").strip()
    if url and not _DIRECCION.fullmatch(url):
        raise ValueError("config.json boletin_formulario: tiene que ser la dirección de envío del formulario de Brevo")
    return url


def seccion(url: str | None = None) -> str:
    url = direccion() if url is None else url
    if not url:
        return ""
    campo = "w-full p-2.5 border rounded-lg font-bold bg-white text-sm"
    etiqueta = "block text-xs font-medium text-slate-600 mb-1"
    return f"""<section id="boletin" class="my-6 p-5 bg-white border border-slate-200 rounded-2xl no-print" aria-labelledby="titulo-boletin">
            <h2 id="titulo-boletin" class="text-lg font-bold text-slate-900">Te avisamos de la ITV y de los precios</h2>
            <p class="text-sm text-slate-600 mt-1">Un correo a la semana: el neumático más barato de tu medida, si sube o baja el combustible y la guía nueva. Y si nos dejas la fecha, un aviso un mes antes de tu ITV.</p>
            <form id="form-boletin" action="{escape(url, quote=True)}" method="post" class="mt-3" onsubmit="return prepararBoletin()">
                <div class="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
                    <div><label for="bol-correo" class="{etiqueta}">Correo electrónico</label>
                        <input type="email" id="bol-correo" name="EMAIL" required maxlength="254" autocomplete="email" class="{campo}"></div>
                    <div><label for="bol-medida" class="{etiqueta}">Neumático (opcional)</label>
                        <input type="text" id="bol-medida" name="MEDIDA" maxlength="24" autocomplete="off" placeholder="205/55 R16" class="{campo}"></div>
                    <div><label for="bol-itv" class="{etiqueta}">Próxima ITV (opcional)</label>
                        <input type="date" id="bol-itv" class="{campo}"><input type="hidden" id="bol-itv-envio" name="ITV"></div>
                </div>
                <div class="hidden" aria-hidden="true"><input type="text" name="email_address_check" tabindex="-1" autocomplete="off"></div>
                <input type="hidden" name="locale" value="es"><input type="hidden" name="html_type" value="simple">
                <label class="flex items-start gap-2 mt-3 text-sm text-slate-700"><input type="checkbox" id="bol-acepto" name="OPT_IN" value="1" required class="w-4 h-4 mt-1 accent-amber-500">
                    <span>Quiero recibir el boletín de AutoCalc, que puede llevar publicidad y enlaces de afiliado. He leído la <a href="/privacidad-cookies.html#boletin" class="underline">información de privacidad</a>.</span></label>
                <button type="submit" class="mt-3 bg-slate-800 hover:bg-slate-700 text-white font-bold text-sm px-4 py-2 rounded-lg">Apuntarme</button>
                <p id="bol-aviso" role="status" class="text-xs text-slate-600 mt-2">Te llegará un correo para confirmar. La baja está en todos los correos, con un clic.</p>
            </form>
        </section>"""


def acceso_guias(url: str | None = None) -> str:
    """Al final de cada guía: lleva al formulario de la portada."""
    if not (direccion() if url is None else url):
        return ""
    return (
        '<h2>Te avisamos de tu ITV</h2><p>Un correo a la semana con la guía nueva y el neumático más barato de tu '
        'medida. Y si nos dejas la fecha, un aviso un mes antes de tu ITV.</p>'
        '<p><a class="cta" href="/#boletin">Apuntarme al boletín →</a></p>'
    )


def script(url: str | None = None) -> str:
    return _SCRIPT if (direccion() if url is None else url) else ""


_SCRIPT = r"""
        // Lo que ya está en «Mi coche» sale escrito, a la vista, y se puede borrar antes de enviar.
        function rellenarBoletin() {
            const n = mcNeumatico(miCoche.neumatico);
            for (const [id, v] of [['bol-medida', n && `${n.ancho}/${n.perfil} R${n.llanta}`], ['bol-itv', miCoche.itv]]) {
                const campo = document.getElementById(id);
                if (v && !campo.value) campo.value = v;
            }
        }

        function prepararBoletin() {
            const medida = document.getElementById('bol-medida'), itv = document.getElementById('bol-itv').value;
            const n = mcNeumatico(medida.value), aviso = document.getElementById('bol-aviso');
            if (medida.value.trim() && !n) {
                aviso.textContent = 'Escribe el neumático como 205/55 R16, o déjalo vacío.';
                medida.focus();
                return false;
            }
            // Solo la medida, sin índices, y la fecha como la pide Brevo: día-mes-año.
            if (n) medida.value = `${n.ancho}/${n.perfil} R${n.llanta}`;
            document.getElementById('bol-itv-envio').value = mcFecha(itv) ? itv.split('-').reverse().join('-') : '';
            aviso.textContent = 'Mira tu correo: hay que confirmar el alta con el botón que te enviamos.';
            return true;
        }
"""


def privacidad(contacto: str, url: str | None = None) -> str:
    """Apartado de la política de privacidad; vacío si el boletín no está en marcha."""
    if not (direccion() if url is None else url):
        return ""
    return f"""
        <h3 id="boletin">Boletín por correo</h3>
        <p>Si te apuntas, tratamos tu correo y, solo si los escribes, la medida de tu neumático y la fecha de tu próxima ITV, para enviarte el boletín semanal y el aviso de la ITV. El boletín puede llevar publicidad y enlaces de afiliado. También vemos si abres los correos y qué enlaces pulsas, para saber qué interesa.</p>
        <p>La base legal es tu consentimiento, que confirmas desde un correo antes de recibir nada. Lo retiras cuando quieras con el enlace de baja de cada envío o escribiendo a {contacto}. Guardamos los datos hasta que te des de baja; después, solo lo necesario para acreditar el alta y la baja y no volver a escribirte.</p>
        <p>El envío lo hace <strong>Brevo</strong> (Francia), como encargado del tratamiento. Brevo también puede usar algunos de esos datos por su cuenta para proteger su plataforma del fraude, según <a href="https://www.brevo.com/es/legal/privacypolicy/" rel="noopener" target="_blank">su política de privacidad</a>. No cedemos tu correo a nadie más ni a las tiendas.</p>
"""
