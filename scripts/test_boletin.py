"""El boletín: apagado no deja rastro; encendido pide consentimiento y solo envía lo que se ve."""
import json
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "src"), str(BASE / "scripts")]
import boletin  # noqa: E402
import carburantes  # noqa: E402
import correo_boletin  # noqa: E402
import guias  # noqa: E402
import mi_coche  # noqa: E402

URL = "https://abc123.sibforms.com/serve/MUIFAbc_1-x=="
PRUEBA = r"""
const assert = require('node:assert');
globalThis.localStorage = { getItem: () => null };
const campos = {};
globalThis.document = { getElementById: id => campos[id] ??= { value: '', textContent: '', focus() { campos.foco = id; } } };
__SCRIPT__
miCoche = { neumatico: '205/55 R16 91V', itv: '2027-03-14' };
campos['bol-itv'] = { value: '2028-01-02' };
rellenarBoletin();
assert.equal(campos['bol-medida'].value, '205/55 R16');
assert.equal(campos['bol-itv'].value, '2028-01-02', 'no pisa lo escrito');
assert.equal(prepararBoletin(), true);
assert.equal(campos['bol-itv-envio'].value, '02-01-2028');
campos['bol-medida'].value = 'los de siempre';
assert.equal(prepararBoletin(), false);
assert.equal(campos.foco, 'bol-medida');
campos['bol-medida'].value = ''; campos['bol-itv'].value = '';
assert.equal(prepararBoletin(), true);
assert.equal(campos['bol-itv-envio'].value, '');
"""


class Campos(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.campos: dict[str, dict] = {}
        self.form: dict = {}

    def handle_starttag(self, etiqueta, atributos):
        a = dict(atributos)
        if etiqueta == "form":
            self.form = a
        if etiqueta in ("input", "select") and a.get("name"):
            self.campos[a["name"]] = a


def main() -> None:
    assert boletin.direccion({"boletin_formulario": URL}) == URL
    for mala in ("http://abc.sibforms.com/serve/x", "https://sibforms.com.malo.es/serve/x", "https://a.sibforms.com/serve/x\" onclick="):
        try:
            boletin.direccion({"boletin_formulario": mala})
        except ValueError:
            continue
        raise AssertionError(mala)

    assert boletin.seccion("") == boletin.script("") == boletin.privacidad("x", "") == ""
    lector = Campos()
    lector.feed(boletin.seccion(URL))
    assert lector.form["action"] == URL and lector.form["method"] == "post"
    assert set(lector.campos) == {"EMAIL", "MEDIDA", "ITV", "OPT_IN", "email_address_check", "locale", "html_type"}
    assert "required" in lector.campos["EMAIL"]
    acepto = lector.campos["OPT_IN"]
    assert "required" in acepto and "checked" not in acepto, "El consentimiento nunca viene marcado"
    assert 'href="/privacidad-cookies.html#boletin"' in boletin.seccion(URL)
    assert 'id="boletin"' in boletin.privacidad("x", URL)

    with tempfile.TemporaryDirectory() as carpeta:
        js = Path(carpeta) / "boletin.js"
        js.write_text(PRUEBA.replace("__SCRIPT__", carburantes.script() + mi_coche.script() + boletin.script(URL)), encoding="utf-8")
        r = subprocess.run(["node", str(js)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]

    # El correo semanal: se escribe entero, con el precio de la medida de cada uno y la baja.
    html = correo_boletin.correo(guias.ultimas(1)[0], BASE / "public", "Sube <2 %.")
    _, medidas = correo_boletin.precios(BASE / "public")
    assert f'contact.MEDIDA == "205/55 R16" %}}Tu medida, 205/55 R16: desde {correo_boletin._euros(medidas["205/55 R16"])}' in html
    assert "Sube &lt;2 %." in html and "Aranjuez" not in html
    for roto in (html.replace("{{ unsubscribe }}", "#"), html.replace("{% endif %}", ""), html + '<a href="https://tienda.example/">',
                 html + json.loads((BASE / "config.json").read_text(encoding="utf-8"))["titular_domicilio"]):
        try:
            correo_boletin.comprobar(roto)
        except SystemExit:
            continue
        raise AssertionError("el correo roto tenía que rechazarse")

    portada = (BASE / "public" / "index.html").read_text(encoding="utf-8")
    privacidad = (BASE / "public" / "privacidad-cookies.html").read_text(encoding="utf-8")
    activo = bool(boletin.direccion())
    assert ('id="form-boletin"' in portada) == activo == ('id="boletin"' in privacidad)
    assert "sibforms.com" not in portada or activo
    for pagina in ("index.html", "guias/caballos-fiscales.html", "carga-vehiculo-electrico.html"):
        assert ('class="ac-nav" href="/#boletin"' in (BASE / "public" / pagina).read_text(encoding="utf-8")) == activo, pagina
    for g in guias.GUIAS:
        assert ('class="cta" href="/#boletin"' in (BASE / "public" / "guias" / f"{g.slug}.html").read_text(encoding="utf-8")) == activo
    for archivo, *_ in boletin.PAGINAS:
        assert (BASE / "public" / archivo).exists() == activo
        assert not activo or "noindex" in (BASE / "public" / archivo).read_text(encoding="utf-8")
    print("OK boletín:", "en marcha" if activo else "apagado hasta tener el formulario de Brevo")


if __name__ == "__main__":
    main()
