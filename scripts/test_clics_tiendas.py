"""El evento clic_tienda reconoce cada tienda y solo se envía con la analítica aceptada."""

import html
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from medicion import GA_ID, script_clics  # noqa: E402

PUBLIC = os.path.join(BASE, "public")
REDES = re.compile(r"^https://(?:[\w-]+\.)*(?:awin1\.com|effiliation\.com|amazon\.es|tidd\.ly)/")

NODE = r"""
const {script, ga, enlaces} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const oyentes = {}, enviados = [];
globalThis.window = globalThis;
globalThis.location = {href: 'https://autocalc.es/guias/x.html', pathname: '/guias/x.html'};
globalThis.document = {addEventListener: (t, f) => { (oyentes[t] ||= []).push(f); }};
(0, eval)(script);
const pulsar = (href, tipo = 'click', button = 0) => {
  const a = {href, id: 'cta-x', closest: s => s.startsWith('a') ? a : {id: 'sec-itv'}};
  (oyentes[tipo] || []).forEach(f => f({type: tipo, button, target: a}));
  return a.href;
};
const amazon = 'https://www.amazon.es/s?k=x&tag=y', fallos = [];
const espera = (n, texto) => { if (enviados.length !== n) fallos.push(texto + ': ' + enviados.length); };
pulsar(amazon); espera(0, 'sin decidir no se envía');
globalThis.gtag = (...a) => enviados.push(a);
pulsar(amazon); espera(0, 'sin permiso explícito no se envía');
globalThis['ga-disable-' + ga] = false;
pulsar(amazon); espera(1, 'aceptada, se envía');
pulsar(amazon, 'auxclick', 1); espera(2, 'botón central, se envía');
pulsar(amazon, 'auxclick', 2); espera(2, 'botón derecho, no');
pulsar('https://autocalc.es/guias/'); pulsar('https://www.boe.es/'); espera(2, 'enlaces que no son tiendas, no');
globalThis['ga-disable-' + ga] = true;
pulsar(amazon); espera(2, 'retirado el permiso, no se envía');
// Procedencia: página, calculadora y botón en el identificador de cada red, una sola vez.
const igual = (obtenido, esperado) => { if (obtenido !== esperado) fallos.push(obtenido + ' en vez de ' + esperado); };
const awin = 'https://www.awin1.com/cread.php?awinmid=1&awinaffid=2&ued=https%3A%2F%2Fx.es%2F%3Fa%3D1';
const effi = 'https://track.effiliation.com/servlet/effi.redir?id_compteur=23335562&url=https%3A%2F%2Fwww.norauto.es%2F';
igual(pulsar(awin, 'pointerdown'), awin.replace('?awinmid', '?clickref=x.itv.cta-x&awinmid'));
igual(pulsar(pulsar(awin)), awin.replace('?awinmid', '?clickref=x.itv.cta-x&awinmid'));
igual(pulsar(effi, 'contextmenu'), effi.replace('23335562', '23335562&effi_id=x.itv.cta-x'));
igual(pulsar(amazon), amazon);
globalThis.location = {href: 'https://autocalc.es/', pathname: '/'};
igual(pulsar(effi), effi.replace('23335562', '23335562&effi_id=portada.itv.cta-x'));
console.log(JSON.stringify({fallos, primero: enviados[0], tiendas: enlaces.map(e => [e, acTiendaDeEnlace(e)])}));
"""


def main() -> None:
    assert GA_ID, "Falta google_analytics_id"
    # Un test anterior regenera public/ solo con build.py; la guía de cargadores se publica aparte.
    subprocess.run([sys.executable, os.path.join(BASE, "scripts", "build_ev_guide.py")], cwd=BASE, check=True)
    enlaces, con_script = set(), 0
    for carpeta, _, archivos in os.walk(PUBLIC):
        for nombre in archivos:
            if not nombre.endswith(".html"):
                continue
            ruta = os.path.relpath(os.path.join(carpeta, nombre), PUBLIC)
            texto = open(os.path.join(PUBLIC, ruta), encoding="utf-8").read()
            tiendas = {html.unescape(h) for h in re.findall(r'href="(https://[^"]+)"', texto) if REDES.match(html.unescape(h))}
            enlaces |= tiendas
            mide = "clic_tienda" in texto
            con_script += mide
            if mide:
                assert "Aceptar analítica" in texto and "Configurar cookies" in texto, f"{ruta}: mide sin aviso"
                assert not re.search(r'<script[^>]+src="https://www\.googletagmanager', texto), f"{ruta}: carga GA4 sin permiso"
            if tiendas:
                assert mide, f"{ruta}: tiene tiendas y no mide los clics"
            if ruta.startswith("guias") or ruta == "index.html":
                assert mide, f"{ruta}: no mide los clics a tiendas"
    for archivo in ("recambios-ean.json",):
        datos = json.load(open(os.path.join(BASE, "data", "feeds", archivo), encoding="utf-8"))["data"]
        enlaces |= {o["url"] for pieza in datos for o in pieza["offers"]}
    neumaticos = os.path.join(BASE, "data", "feeds", "neumaticos")
    for archivo in os.listdir(neumaticos):
        datos = json.load(open(os.path.join(neumaticos, archivo), encoding="utf-8"))["data"]
        enlaces |= {o["url"] for o in datos["offers"]}
    entrada = json.dumps({"script": script_clics(), "ga": GA_ID, "enlaces": sorted(enlaces)})
    r = subprocess.run(["node", "-e", NODE], input=entrada, text=True, capture_output=True, check=False)
    assert r.returncode == 0, r.stderr
    salida = json.loads(r.stdout)
    assert not salida["fallos"], salida["fallos"]
    assert salida["primero"] == ["event", "clic_tienda", {"tienda": "amazon", "pagina": "/guias/x.html", "seccion": "itv"}]
    sin_nombre = [e for e, t in salida["tiendas"] if not t or t.endswith("-otra")]
    assert not sin_nombre, f"Enlaces de afiliado sin tienda reconocida: {sin_nombre[:5]}"
    nombres = sorted({t for _, t in salida["tiendas"]})
    print(f"OK clics: {con_script} páginas miden; {len(enlaces)} enlaces de {len(nombres)} tiendas: {', '.join(nombres)}")


if __name__ == "__main__":
    main()
