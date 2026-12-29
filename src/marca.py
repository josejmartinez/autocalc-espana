"""Marca de AutoCalc España: logo «A!» sobre azul cielo, en la línea de la «C!» de
CONTALLER y la «Q!» de QCONTA.

Las letras son trazos de Fira Sans Black (licencia OFL), así el icono se ve igual
en cualquier navegador aunque no tenga esa tipografía.
"""

import os
import shutil

import calculadoras

AZUL_CIELO = "#0ea5e9"
TINTA = "#202a31"

# Icono girado: pestaña del navegador y cabecera de la web.
LOGO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><g transform="rotate(-6 32.0 32.0)"><rect x="6.3" y="6.3" width="51.4" height="51.4" fill="#0ea5e9"/><path fill="#fff" d="M31.33 45.53 30.25 40.12H23.65L22.60 45.53H14.0L22.12 17.66H31.97L40.06 45.53ZM24.81 34.36H29.09L26.93 23.43Z"/><path fill="#202a31" d="M50.00 17.66 48.95 34.72H42.71L41.67 17.66ZM49.95 42.21Q49.95 43.89 48.75 45.11Q47.55 46.33 45.83 46.33Q44.11 46.33 42.91 45.11Q41.71 43.89 41.71 42.21Q41.71 40.52 42.91 39.30Q44.11 38.08 45.83 38.08Q47.55 38.08 48.75 39.30Q49.95 40.52 49.95 42.21Z"/></g></svg>'

# Versión recta a sangre: pantalla de inicio del móvil (iPhone y Android la recortan).
LOGO_PLANO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180"><g><rect width="180" height="180" fill="#0ea5e9"/><path fill="#fff" d="M88.16 127.59 85.16 112.58H66.80L63.91 127.59H40.0L62.58 50.17H89.94L112.41 127.59ZM70.03 96.56H81.93L75.92 66.19Z"/><path fill="#202a31" d="M140.0 50.17 137.10 97.56H119.75L116.86 50.17ZM139.88 118.36Q139.88 123.03 136.55 126.42Q133.21 129.82 128.43 129.82Q123.64 129.82 120.31 126.42Q116.97 123.03 116.97 118.36Q116.97 113.69 120.31 110.30Q123.64 106.90 128.43 106.90Q133.21 106.90 136.55 110.30Q139.88 113.69 139.88 118.36Z"/></g></svg>'

def _imagen_compartir() -> str:
    """Etiquetas de la imagen que sale al compartir un enlace (WhatsApp, redes, buscadores)."""
    import json

    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    dominio = f"https://{cfg['custom_domain']}" if cfg.get("use_custom_domain") else cfg["domain"].rstrip("/")
    return (
        f'<meta property="og:image" content="{dominio}/compartir.png">\n'
        '    <meta property="og:image:width" content="1200">\n'
        '    <meta property="og:image:height" content="630">\n'
        '    <meta property="og:image:alt" content="AutoCalc España: calculadoras del coche">\n'
        '    <meta name="twitter:card" content="summary_large_image">'
    )


ICONOS_HEAD = (
    '<link rel="icon" type="image/svg+xml" href="/favicon.svg">\n'
    '    <link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
    f'    <meta name="theme-color" content="{TINTA}">\n'
    '    <link rel="manifest" href="/manifest.webmanifest">\n'
    f'    {_imagen_compartir()}'
)

ESTATICO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estatico")


def logo_cabecera(clases: str = "w-8 h-8 sm:w-9 sm:h-9") -> str:
    """Logo para la cabecera; decorativo porque el nombre del sitio va al lado."""
    return f'<img src="/favicon.svg" alt="" width="36" height="36" class="shrink-0 {clases}">'


def hoja_estilos() -> tuple[str, str]:
    """(nombre publicado, contenido) de la hoja de estilos de las calculadoras.

    Se compila con scripts/compilar_estilos.sh y se sirve desde el propio dominio: antes la
    generaba cdn.tailwindcss.com en cada visita, más lenta y con una conexión a un tercero
    antes de que el visitante eligiera nada. El nombre lleva la huella para poder guardarla en caché.
    """
    import hashlib

    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estilos", "tailwind.css")
    with open(ruta, encoding="utf-8") as f:
        css = f.read()
    return f"calculadoras.{hashlib.sha256(css.encode()).hexdigest()[:10]}.css", css


def enlace_estilos() -> str:
    return f'<link rel="stylesheet" href="/estilos/{hoja_estilos()[0]}">'


def publicar_estilos(output_dir: str) -> str:
    nombre, css = hoja_estilos()
    destino = os.path.join(output_dir, "estilos")
    os.makedirs(destino, exist_ok=True)
    for viejo in os.listdir(destino):
        os.remove(os.path.join(destino, viejo))
    with open(os.path.join(destino, nombre), "w", encoding="utf-8") as f:
        f.write(css)
    return nombre


def publicar_marca(output_dir: str) -> None:
    """Escribe favicon.svg, el icono recto y el icono PNG para el móvil."""
    with open(os.path.join(output_dir, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(LOGO_SVG)
    with open(os.path.join(output_dir, "icono-a.svg"), "w", encoding="utf-8") as f:
        f.write(LOGO_PLANO_SVG)
    for imagen in ("apple-touch-icon.png", "icono-192.png", "icono-512.png", "compartir.png"):
        shutil.copyfile(os.path.join(ESTATICO_DIR, imagen), os.path.join(output_dir, imagen))
    publicar_app(output_dir)


# Trabajador de servicio: siempre pide la página a la red y solo usa la copia guardada si no hay
# conexión. No toca nada de otros dominios (tiendas, Ministerio, Google).
SW_JS = r"""// AutoCalc España: funciona sin conexión con lo último que se haya visto.
const CACHE = 'autocalc-__VERSION__';
const BASICO = ['/', '/favicon.svg', '__ESTILOS__'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASICO)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('autocalc-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== self.location.origin) return;
  if (u.pathname.startsWith('/estilos/')) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
    return;
  }
  const clave = u.origin + u.pathname;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok && r.type === 'basic' && !r.redirected) {
      const copia = r.clone();
      e.waitUntil(caches.open(CACHE).then(c => c.put(clave, copia)));
    }
    return r;
  }).catch(() => caches.match(clave)
    .then(r => r || (e.request.mode === 'navigate' ? caches.match('/') : undefined))
    .then(r => r || Response.error())));
});
"""


def publicar_app(output_dir: str) -> None:
    """Manifiesto y trabajador de servicio: instalar AutoCalc en el móvil y usarlo sin conexión."""
    import hashlib
    import json

    manifiesto = {
        "name": "AutoCalc España",
        "short_name": "AutoCalc",
        "description": "Calculadoras del coche: neumáticos, viajes, matrículas, ITV, averías y recambios.",
        "lang": "es-ES",
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#efede5",
        "theme_color": TINTA,
        "categories": ["utilities", "auto"],
        "icons": [
            {"src": f"/icono-{lado}.png", "sizes": f"{lado}x{lado}", "type": "image/png", "purpose": uso}
            for lado in (192, 512) for uso in ("any", "maskable")
        ],
        "shortcuts": [
            {"name": p.menu, "url": p.ruta} for p in calculadoras.PAGINAS if p.clave in ("equivalencia", "gasolineras", "matricula", "obd")
        ],
    }
    with open(os.path.join(output_dir, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, ensure_ascii=False, indent=1)
    sw = SW_JS.replace("__ESTILOS__", f"/estilos/{hoja_estilos()[0]}")
    version = hashlib.sha256(sw.encode()).hexdigest()[:10]
    with open(os.path.join(output_dir, "sw.js"), "w", encoding="utf-8") as f:
        f.write(sw.replace("__VERSION__", version))


# ---------------------------------------------------------------------------
# Menú lateral, en la línea de QCONTA y CONTALLER: grupos con etiqueta, botón ☰
# para recogerlo en escritorio y cajón deslizante en el móvil.
# ---------------------------------------------------------------------------

CALCULADORAS = (
    ("itv", "Neumáticos y ET", "◎"),
    ("consumo", "Viajes y gasolineras", "⛽"),
    ("amortizacion", "¿Diésel, híbrido o GLP?", "⚖"),
    ("dgt", "Matrículas, CVF y DGT", "▤"),
    ("preitv", "Pre-ITV y fallos OBD2", "⚠"),
    ("desguace", "Desguace o nuevo", "♻"),
)

# Guías agrupadas por tema: (clave, título, ((slug, texto del menú, icono), …)).
# Lo usan el menú lateral (un desplegable por tema) y el índice /guias/. Una guía
# nueva se añade aquí y en guias.py; test_guias.py comprueba que no falte ninguna.
# El menú enseña las primeras MAX_MENU de cada tema (pon delante las que más interesen) y
# enlaza al índice, donde están todas.
MAX_MENU = 6
GUIAS_POR_TEMA = (
    ("neumaticos", "Neumáticos", (
        ("que-neumaticos-lleva-mi-coche", "Qué medida lleva mi coche", "◎"),
        ("neumaticos-equivalentes-itv", "Equivalentes en la ITV", "◎"),
        ("tabla-equivalencias-neumaticos", "Tabla de equivalencias", "◎"),
        ("neumaticos-invierno-all-season-cadenas", "Invierno, all season o cadenas", "❄"),
    )),
    ("averias", "Averías y recambios", (
        ("cuanto-cuestan-recambios-coche", "Qué cuesta cada recambio", "€"),
        ("leer-codigo-averia-obd2", "Leer un código OBD2", "⚠"),
    )),
    ("combustible", "Combustible y motor", (
        ("coste-viaje-coche", "Coste de un viaje", "⛽"),
        ("diesel-hibrido-o-glp", "¿Qué motor compensa?", "⚖"),
        ("convertir-coche-glp-gnc", "Pasar a GLP o GNC", "⛽"),
        ("coches-hidrogeno", "Coches de hidrógeno", "H₂"),
        ("combustibles-renovables", "Combustibles renovables", "♲"),
    )),
    ("matriculas", "Matrículas y trámites", (
        ("ano-matricula-coche", "Año de una matrícula", "▤"),
        ("caballos-fiscales", "Caballos fiscales", "▤"),
        ("vehiculos-historicos", "Vehículos históricos", "H"),
        ("vehiculos-propiedad-estado", "Vehículos del Estado", "⚖"),
    )),
)

GRUPOS_EXTRA = (
    ("Vehículo eléctrico", (
        ("carga-vehiculo-electrico.html", "Calculadora de carga", "⚡"),
        ("guia-cargadores-electricos.html", "Guía de cargadores", "🔌"),
    )),
    ("Información", (
        ("quienes-somos.html", "Quiénes somos", "☺"),
        ("aviso-legal.html", "Aviso legal", "§"),
        ("privacidad-cookies.html", "Privacidad y cookies", "🔒"),
    )),
)


def menu_lateral(pagina: str = "") -> str:
    """HTML del menú lateral. `pagina` es el archivo actual (para marcarlo activo).

    Las calculadoras van plegadas por tema, cada una con enlace a su página (src/calculadoras.py).
    """
    from html import escape

    import boletin

    filas = [
        '<aside id="ac-menu" class="ac-menu no-print" aria-label="Menú de AutoCalc">',
        '  <details class="ac-grupo" open><summary>Calculadoras</summary>',
    ]
    # Con el menú recogido no caben los temas: este icono lleva al índice de la portada.
    filas.append(
        '    <a class="ac-nav ac-recogida" href="/#calculadoras" title="Todas las calculadoras"><span class="ac-icono" aria-hidden="true">▦</span>'
        '<span class="ac-texto">Todas las calculadoras</span></a>'
    )
    for grupo, paginas in calculadoras.grupos():
        abierto = " open" if any(p.archivo == pagina for p in paginas) else ""
        filas.append(
            f'    <details class="ac-tema" name="ac-calc"{abierto}><summary>{escape(grupo)}'
            f' <span class="ac-cuenta">{len(paginas)}</span></summary>'
        )
        for p in paginas:
            actual = ' aria-current="page"' if p.archivo == pagina else ""
            filas.append(
                f'    <a class="ac-nav" href="{p.ruta}"{actual}><span class="ac-icono" aria-hidden="true">{p.icono}</span>'
                f'<span class="ac-texto">{escape(p.menu)}</span></a>'
            )
        filas.append("    </details>")
    if boletin.direccion():
        filas.append(
            '    <a class="ac-nav" href="/#boletin"><span class="ac-icono" aria-hidden="true">✉</span>'
            '<span class="ac-texto">Boletín y aviso de ITV</span></a>'
        )
    filas.append("  </details>")

    def enlace(href: str, texto: str, icono: str) -> str:
        actual = ' aria-current="page"' if href == pagina else ""
        return (
            f'    <a class="ac-nav" href="/{href}"{actual}>'
            f'<span class="ac-icono" aria-hidden="true">{icono}</span><span class="ac-texto">{escape(texto)}</span></a>'
        )

    # Las guías van plegadas por tema; solo se abre el tema de la guía que se está leyendo.
    filas.append('  <details class="ac-grupo" open><summary>Guías</summary>')
    filas.append(enlace("guias/", "Todas las guías", "☰"))
    for clave, tema, guias in GUIAS_POR_TEMA:
        abierto = " open" if any(f"guias/{slug}.html" == pagina for slug, _, _ in guias) else ""
        filas.append(
            f'    <details class="ac-tema" name="ac-tema"{abierto}><summary>{escape(tema)}'
            f' <span class="ac-cuenta">{len(guias)}</span></summary>'
        )
        a_la_vista = [g for i, g in enumerate(guias) if i < MAX_MENU or f"guias/{g[0]}.html" == pagina]
        filas.extend(enlace(f"guias/{slug}.html", texto, icono) for slug, texto, icono in a_la_vista)
        if len(guias) > MAX_MENU:
            filas.append(enlace(f"guias/#{clave}", f"Ver las {len(guias)}", "…"))
        filas.append("    </details>")
    filas.append("  </details>")
    for titulo, enlaces in GRUPOS_EXTRA:
        filas.append(f'  <details class="ac-grupo" open><summary>{escape(titulo)}</summary>')
        filas.extend(enlace(*e) for e in enlaces)
        filas.append("  </details>")
    filas.append('  <button type="button" id="ac-instalar" class="ac-instalar" hidden>Instalar en este dispositivo</button>')
    filas.append('  <p class="ac-menu-pie">Herramientas orientativas. Comprueba siempre la ficha técnica y las condiciones de cada tienda.</p>')
    filas.append("</aside>")
    return "\n".join(filas)


def tira_calculadoras(pagina: str = "") -> str:
    """Accesos rápidos bajo la cabecera.

    En la portada son las pestañas de las seis calculadoras y se ven siempre. En las demás páginas son
    enlaces a la página de cada calculadora, y solo salen en el móvil: allí el menú va escondido.
    """
    from html import escape

    if pagina != "index.html":
        enlaces = "".join(
            f'<a href="{p.ruta}"' + (' aria-current="page"' if p.archivo == pagina else "")
            + f'><span aria-hidden="true">{p.icono}</span> {escape(p.menu)}</a>'
            for p in (calculadoras.DE_DATOS[0], *calculadoras.PAGINAS)
        )
        return f'<nav class="ac-tira no-print" aria-label="Calculadoras">{enlaces}</nav>'
    enlaces = "".join(
        f'<a id="tab-{clave}" data-tab="{clave}" href="/?tab={clave}#sec-{clave}"><span aria-hidden="true">{icono}</span> {escape(texto)}</a>'
        for clave, texto, icono in TIRA
    )
    return f'<nav class="ac-tira ac-pestanas no-print" aria-label="Calculadoras">{enlaces}</nav>'


TIRA = (
    ("itv", "Neumáticos", "◎"),
    ("consumo", "Viajes", "⛽"),
    ("dgt", "Matrículas", "▤"),
    ("preitv", "Averías e ITV", "⚠"),
    ("desguace", "Recambios", "♻"),
    ("amortizacion", "Qué motor", "⚖"),
)

BOTON_COMPARTIR = (
    '<button type="button" id="btn-compartir" class="ac-boton ac-compartir">Compartir</button>'
)

BOTON_MENU = (
    '<button id="ac-menu-boton" class="ac-boton-menu no-print" type="button" aria-controls="ac-menu" '
    'aria-expanded="true" aria-label="Recoger el menú">☰ <span class="ac-boton-menu-texto">Menú</span></button>'
)

# Estilo común: papel, tinta, esquinas rectas y sombra dura, como CONTALLER y QCONTA.
ESTILO_APP = """
:root{--ac-papel:#efede5;--ac-blanco:#fffef9;--ac-tinta:#202a31;--ac-gris:#565d64;--ac-linea:#d5d2c7;
--ac-cielo:#0ea5e9;--ac-cielo-texto:#0369a1;--ac-sombra:4px 4px 0 var(--ac-tinta);--ac-menu-ancho:248px}
html,body{background:var(--ac-papel)!important}
body{color:var(--ac-tinta)!important;font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Arial,sans-serif!important}
[id^="sec-"],[id^="zonas-"],#boletin{scroll-margin-top:74px}
.ac-saltar{position:absolute;left:-999px;top:0;background:var(--ac-tinta);color:#fff;padding:8px 12px;z-index:100}
.ac-saltar:focus{left:8px}
.ac-topbar{position:sticky;top:0;z-index:40;display:flex;align-items:center;gap:12px;min-height:58px;padding:8px clamp(10px,2vw,22px);
background:var(--ac-tinta);color:#fff;border-bottom:3px solid var(--ac-cielo)}
.ac-topbar .ac-marca-enlace{display:flex;align-items:center;gap:10px;min-width:0;color:#fff;text-decoration:none}
.ac-topbar .ac-marca{font-size:clamp(18px,2.2vw,23px);font-weight:900;letter-spacing:-.05em;white-space:nowrap}
.ac-topbar .ac-lema{font:700 10px/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;
color:#c8d0d5;border-left:1px solid #4a5962;padding-left:10px;white-space:nowrap}
.ac-acciones{margin-left:auto;display:flex;gap:6px}
.ac-boton,.ac-boton-menu{display:inline-flex;align-items:center;gap:6px;border:1px solid #5b6a73;background:transparent;color:#fff;
font-family:inherit;font-size:12px;font-weight:800;line-height:1;padding:9px 11px;cursor:pointer;text-decoration:none;border-radius:0}
.ac-boton:hover,.ac-boton-menu:hover{background:#34414a}
.ac-boton.principal{background:var(--ac-cielo);border-color:var(--ac-cielo);color:#06202e}
.ac-boton.principal:hover{background:#38bdf8}
.ac-shell{display:grid;grid-template-columns:var(--ac-menu-ancho) minmax(0,1fr);align-items:start;flex:1 0 auto;width:100%}
.ac-shell.recogido{grid-template-columns:58px minmax(0,1fr)}
.ac-menu{position:sticky;top:61px;height:calc(100vh - 61px);overflow-y:auto;display:flex;flex-direction:column;gap:14px;
padding:16px 10px;background:#e7e5dc;border-right:2px solid var(--ac-tinta)}
.ac-grupo>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:6px 9px;margin-bottom:3px;
font:800 10.5px/1.2 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.13em;text-transform:uppercase;color:var(--ac-gris)}
.ac-grupo>summary::-webkit-details-marker{display:none}
.ac-grupo>summary::after{content:"+";font-size:15px;color:var(--ac-tinta)}
.ac-grupo[open]>summary::after{content:"−"}
.ac-nav{display:flex;align-items:center;gap:9px;padding:9px 10px;border:1px solid transparent;color:var(--ac-tinta);
font-size:13px;font-weight:700;line-height:1.2;text-decoration:none}
.ac-nav:hover{background:var(--ac-blanco);border-color:var(--ac-linea)}
.ac-nav.activo,.ac-nav[aria-current="page"]{background:var(--ac-tinta);color:#fff;box-shadow:inset 4px 0 0 var(--ac-cielo)}
.ac-tema>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:7px;padding:9px 10px;border:1px solid transparent;font-size:13px;font-weight:700;line-height:1.2}
.ac-tema>summary::-webkit-details-marker{display:none}
.ac-tema>summary:hover{background:var(--ac-blanco);border-color:var(--ac-linea)}
.ac-tema>summary::before{content:"▸";width:20px;flex:0 0 20px;text-align:center;font-size:12px}
.ac-tema[open]>summary::before{content:"▾"}
.ac-cuenta{margin-left:auto;font-size:11px;color:var(--ac-gris)}
.ac-tema>.ac-nav{margin-left:19px;padding:7px 8px;border-left:2px solid var(--ac-linea);font-size:12.5px}
.ac-nav.ac-recogida{display:none}
@media (min-width:901px){.ac-shell.recogido .ac-tema{display:none}.ac-shell.recogido .ac-nav.ac-recogida{display:flex}}
.ac-icono{width:20px;text-align:center;flex:0 0 20px;font-size:14px}
.ac-instalar{margin-top:auto;padding:11px 10px;border:1px solid var(--ac-tinta);background:var(--ac-cielo);color:#06202e;font:800 13px/1.2 inherit;font-family:inherit;cursor:pointer}
.ac-instalar[hidden]{display:none}.ac-shell.recogido .ac-instalar{display:none}
.ac-instalar:not([hidden])+.ac-menu-pie{margin-top:0}
.ac-tira{display:none}
@media (min-width:901px){.ac-pestanas{display:flex;gap:6px;padding:8px clamp(10px,2vw,22px);background:#e7e5dc;border-bottom:2px solid var(--ac-tinta)}
.ac-pestanas a{display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:0 13px;border:1px solid #b7b4aa;background:var(--ac-blanco);color:var(--ac-tinta);font-size:13px;font-weight:700;text-decoration:none}
.ac-pestanas a:hover{border-color:var(--ac-tinta)}.ac-pestanas a[aria-current="page"]{background:var(--ac-tinta);border-color:var(--ac-tinta);color:#fff}}
.ac-menu-pie{margin-top:auto;padding:12px 8px 0;border-top:1px solid #b7b4aa;font-size:11px;line-height:1.4;color:var(--ac-gris)}
.ac-shell.recogido .ac-menu{padding:12px 6px}
.ac-shell.recogido .ac-texto,.ac-shell.recogido .ac-menu-pie,.ac-shell.recogido .ac-grupo>summary{display:none}
.ac-shell.recogido .ac-nav{justify-content:center;padding:10px 4px}
.ac-shell.recogido .ac-grupo:not([open])>.ac-nav{display:flex}
.ac-contenido{min-width:0;display:flex;flex-direction:column;min-height:calc(100vh - 61px)}
.ac-cuerpo{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;width:100%;max-width:1240px;margin:0 auto;padding:0 clamp(10px,2vw,22px);flex:1 0 auto}
.ac-recomendado{display:none}
@media (min-width:1360px){.ac-cuerpo{grid-template-columns:minmax(0,1fr) 190px}.ac-recomendado{display:flex;flex-direction:column;gap:14px;position:sticky;top:85px;padding-top:24px}}
.ac-recomendado .autocalc-ad-sidebar{display:block!important;position:static!important;width:auto!important;max-height:none!important}
.ac-recomendado .autocalc-ad-sidebar>*{border:1px solid var(--ac-tinta)!important;border-radius:0!important;box-shadow:var(--ac-sombra)!important;background:var(--ac-blanco)!important}
.ac-velo{display:none}
@media (max-width:900px){
 .ac-shell,.ac-shell.recogido{display:block}
 .ac-menu{position:fixed;z-index:45;top:61px;left:0;bottom:0;width:min(300px,86vw);height:auto;transform:translateX(-105%);visibility:hidden;
 transition:transform .18s ease,visibility .18s;box-shadow:5px 0 0 var(--ac-tinta)}
 .ac-shell.abierto .ac-menu{transform:none;visibility:visible}
 .ac-shell.abierto .ac-velo{display:block;position:fixed;inset:61px 0 0 0;background:rgb(32 42 49 / 35%);z-index:44}
 .ac-shell.recogido .ac-texto,.ac-shell.recogido .ac-grupo>summary,.ac-shell.recogido .ac-menu-pie{display:revert}
 .ac-shell.recogido .ac-instalar:not([hidden]){display:block}
 .ac-tira{display:flex;gap:6px;overflow-x:auto;padding:8px 10px;background:#e7e5dc;border-bottom:1px solid var(--ac-linea);scrollbar-width:none}
 .ac-tira::-webkit-scrollbar{display:none}
 .ac-tira a{flex:0 0 auto;display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 12px;border:1px solid #b7b4aa;background:var(--ac-blanco);
 color:var(--ac-tinta);font-size:14px;font-weight:700;text-decoration:none;white-space:nowrap}
 .ac-tira a[aria-current="page"]{background:var(--ac-tinta);border-color:var(--ac-tinta);color:#fff}
 .ac-boton-menu,.ac-acciones .ac-compartir{min-height:40px;padding:9px 13px}
 .ac-topbar .ac-lema{display:none}
 .ac-acciones .ac-boton:not(.ac-compartir){display:none}
}
@media (max-width:520px){.ac-boton-menu-texto{display:none}.ac-topbar{gap:8px}}
@media (prefers-reduced-motion:reduce){.ac-menu{transition:none}}
@media print{.ac-topbar,.ac-menu,.ac-recomendado,.ac-velo{display:none!important}.ac-shell{display:block}}
.autocalc-ad-inline{width:100%;max-width:980px;margin:1.5rem auto}
.autocalc-ad-inline>p{margin:0 0 6px;font-size:12px;color:var(--ac-gris)}
.ac-nota { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px 18px; margin-top: 14px; padding: 12px 14px; background: #e8f4fb; border-left: 4px solid #0ea5e9; font-size: .875rem; line-height: 1.45; }
.ac-nota p { flex: 1 1 260px; margin: 0; }
.ac-nota .ac-enlace { text-decoration: underline; }
.ac-nota div { display: flex; flex-wrap: wrap; gap: 8px; }
.ac-nota div a { padding: 9px 13px; background: #202a31; color: #fff; font-size: .8125rem; font-weight: 800; text-align: center; }
.ac-nota div a:hover { background: #0369a1; }
.ac-nota .autocalc-affiliate-label { font-weight: 500; }
.ac-precio{display:inline-flex;align-items:center;justify-content:center;min-width:78px;padding:8px 10px;background:var(--ac-tinta);color:#fff!important;
font-weight:900;font-size:13px;font-family:inherit;text-decoration:none;border:1px solid var(--ac-tinta);cursor:pointer}
.ac-precio:hover{background:var(--ac-cielo-texto);border-color:var(--ac-cielo-texto)}
"""

# Script del menú: plegar (escritorio), cajón (móvil) y cambio de pestaña sin recargar.
SCRIPT_MENU = """
(function(){
  var shell=document.getElementById('ac-shell'),boton=document.getElementById('ac-menu-boton');
  if(!shell||!boton)return;
  var movil=function(){return window.matchMedia('(max-width:900px)').matches;};
  var guardar=function(v){try{localStorage.setItem('ac-menu-recogido',v?'1':'0');}catch(e){}};
  try{if(localStorage.getItem('ac-menu-recogido')==='1'&&!movil())shell.classList.add('recogido');}catch(e){}
  var sync=function(){
    var abierto=movil()?shell.classList.contains('abierto'):!shell.classList.contains('recogido');
    boton.setAttribute('aria-expanded',abierto?'true':'false');
    boton.setAttribute('aria-label',abierto?(movil()?'Cerrar el menú':'Recoger el menú'):'Abrir el menú');
  };
  var cerrarMovil=function(){if(shell.classList.contains('abierto')){shell.classList.remove('abierto');sync();}};
  boton.addEventListener('click',function(){
    if(movil()){shell.classList.toggle('abierto');}
    else{shell.classList.toggle('recogido');guardar(shell.classList.contains('recogido'));if(shell.classList.contains('recogido'))shell.querySelectorAll('.ac-grupo').forEach(function(d){d.open=true;});}
    sync();
  });
  var velo=shell.querySelector('.ac-velo');if(velo)velo.addEventListener('click',cerrarMovil);
  document.addEventListener('keydown',function(e){if(e.key==='Escape')cerrarMovil();});
  window.addEventListener('resize',sync);
  document.querySelectorAll('.ac-nav[data-tab],.ac-tira [data-tab]').forEach(function(a){
    a.addEventListener('click',function(e){
      var tab=a.getAttribute('data-tab');
      if(typeof window.cambiarTab==='function'&&document.getElementById('sec-'+tab)){
        e.preventDefault();window.cambiarTab(tab);
        try{history.replaceState(null,'',location.pathname+location.search.replace(/([?&])tab=[^&]*&?/,'$1').replace(/[?&]$/,'')+'#sec-'+tab);}catch(err){}
        var sec=document.getElementById('sec-'+tab);if(sec&&sec.scrollIntoView&&!a.closest('.ac-tira'))sec.scrollIntoView({block:'start'});
      }
      cerrarMovil();
    });
  });
  var actual=document.querySelector('.ac-tira a[aria-current="page"]');
  if(actual)actual.parentNode.scrollLeft=Math.max(0,actual.offsetLeft-actual.parentNode.offsetLeft-12);
  document.querySelectorAll('.ac-nav[href="/#boletin"]').forEach(function(a){a.addEventListener('click',cerrarMovil);});
  sync();
  // Compartir: el menú del móvil si existe; si no, se copia el enlace.
  var compartir=document.getElementById('btn-compartir');
  if(compartir)compartir.addEventListener('click',function(){
    var url=typeof window.enlaceCalculo==='function'?window.enlaceCalculo():location.origin+location.pathname;
    var aviso=function(t){compartir.textContent=t;setTimeout(function(){compartir.textContent='Compartir';},2500);};
    if(navigator.share&&movil()){navigator.share({title:document.title,url:url}).catch(function(){});return;}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(url).then(function(){aviso('Enlace copiado');},function(){window.prompt('Copia este enlace:',url);});}
    else window.prompt('Copia este enlace:',url);
  });
  // Instalar como aplicación: el botón solo sale si el navegador lo permite.
  var instalar=document.getElementById('ac-instalar'),oferta=null;
  window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();oferta=e;if(instalar)instalar.hidden=false;});
  window.addEventListener('appinstalled',function(){if(instalar)instalar.hidden=true;});
  if(instalar)instalar.addEventListener('click',function(){if(oferta){oferta.prompt();oferta=null;instalar.hidden=true;}});
  if('serviceWorker' in navigator&&location.protocol==='https:')window.addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').catch(function(){});});
})();
"""


# Ajustes para las páginas de texto (guía de cargadores, reseñas), que tienen su
# propio CSS: mismo papel, esquinas rectas y sombra dura que la calculadora.
ESTILO_PAGINA_TEXTO = """
body{font-size:16px;line-height:1.7}
.hero{background:var(--ac-papel)!important;border-bottom:2px solid var(--ac-tinta)!important}
.eyebrow{color:var(--ac-cielo-texto)!important;font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
h1{font-weight:900!important;letter-spacing:-.055em!important;line-height:1!important}
.card,.note,details.card{border-radius:0!important;background:var(--ac-blanco)!important;border:1px solid var(--ac-tinta)!important;box-shadow:var(--ac-sombra)!important}
.note{border-left:6px solid var(--ac-cielo)!important}
.table-wrap{border-radius:0!important;border:1px solid var(--ac-tinta)}th{background:#e7e5dc!important}
tr[id]{scroll-margin-top:140px}tr[id]:target td{background:#fef3c7}
.cta,.button,a.btn{border-radius:0!important;background:var(--ac-tinta)!important;color:#fff!important;border:1px solid var(--ac-tinta)!important}
.cta:hover,.button:hover{background:var(--ac-cielo-texto)!important}
footer{background:var(--ac-tinta)!important}
a{color:var(--ac-cielo-texto)}
"""


def aplicar_marca(html: str, pagina: str) -> str:
    """Pone la cabecera, el menú lateral y el estilo común a una página propia.

    Sustituye su primer <header>, envuelve el resto en el armazón del menú y
    añade iconos y estilos. Los enlaces son absolutos, así sirve también en
    subcarpetas como /resenas/.
    """
    import re

    if 'id="ac-menu"' in html:
        return html
    inicio = html.index("<header")
    fin = html.index("</header>", inicio) + len("</header>")
    cabecera = (
        '<a class="ac-saltar" href="#contenido">Saltar al contenido</a>\n'
        '<header class="ac-topbar no-print">\n'
        f"  {BOTON_MENU}\n"
        '  <a href="/" class="ac-marca-enlace" aria-label="AutoCalc España, inicio">\n'
        f"    {logo_cabecera('w-9 h-9')}\n"
        '    <span class="ac-marca">AutoCalc España</span>\n'
        '    <span class="ac-lema">Portal técnico del motor</span>\n'
        "  </a>\n"
        f'  <div class="ac-acciones">{BOTON_COMPARTIR}</div>\n'
        "</header>\n"
        f"{tira_calculadoras()}\n"
        '<div id="ac-shell" class="ac-shell">\n'
        f"{menu_lateral(pagina)}\n"
        '<div class="ac-velo" aria-hidden="true"></div>\n'
        '<div class="ac-contenido">'
    )
    html = html[:inicio] + cabecera + html[fin:]
    html = html.replace("<main>", '<main id="contenido">', 1)
    # Tablas anchas: se pueden desplazar también con el teclado.
    trozos = html.split('<div class="table-wrap">')
    html = trozos[0] + "".join(
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Tabla {n}, se desplaza en horizontal">{trozo}'
        for n, trozo in enumerate(trozos[1:], start=1)
    )
    cierre = html.index("</footer>") + len("</footer>")
    html = html[:cierre] + f"\n</div>\n</div>\n<script>{SCRIPT_MENU}</script>" + html[cierre:]
    html = re.sub(r'<meta name="theme-color"[^>]*>\n?', "", html, count=1)
    cabeza = f"{ICONOS_HEAD}\n<style id=\"ac-estilo-app\">{ESTILO_APP}{ESTILO_PAGINA_TEXTO}</style>\n"
    return html.replace("</head>", cabeza + "</head>", 1)
