"""Marca de AutoCalc España: logo «A!» sobre azul cielo, en la línea de la «C!» de
CONTALLER y la «Q!» de QCONTA.

Las letras son trazos de Fira Sans Black (licencia OFL), así el icono se ve igual
en cualquier navegador aunque no tenga esa tipografía.
"""

import os
import shutil

AZUL_CIELO = "#0ea5e9"
TINTA = "#202a31"

# Icono girado: pestaña del navegador y cabecera de la web.
LOGO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><g transform="rotate(-6 32.0 32.0)"><rect x="6.3" y="6.3" width="51.4" height="51.4" fill="#0ea5e9"/><path fill="#fff" d="M31.33 45.53 30.25 40.12H23.65L22.60 45.53H14.0L22.12 17.66H31.97L40.06 45.53ZM24.81 34.36H29.09L26.93 23.43Z"/><path fill="#202a31" d="M50.00 17.66 48.95 34.72H42.71L41.67 17.66ZM49.95 42.21Q49.95 43.89 48.75 45.11Q47.55 46.33 45.83 46.33Q44.11 46.33 42.91 45.11Q41.71 43.89 41.71 42.21Q41.71 40.52 42.91 39.30Q44.11 38.08 45.83 38.08Q47.55 38.08 48.75 39.30Q49.95 40.52 49.95 42.21Z"/></g></svg>'

# Versión recta a sangre: pantalla de inicio del móvil (iPhone y Android la recortan).
LOGO_PLANO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180"><g><rect width="180" height="180" fill="#0ea5e9"/><path fill="#fff" d="M88.16 127.59 85.16 112.58H66.80L63.91 127.59H40.0L62.58 50.17H89.94L112.41 127.59ZM70.03 96.56H81.93L75.92 66.19Z"/><path fill="#202a31" d="M140.0 50.17 137.10 97.56H119.75L116.86 50.17ZM139.88 118.36Q139.88 123.03 136.55 126.42Q133.21 129.82 128.43 129.82Q123.64 129.82 120.31 126.42Q116.97 123.03 116.97 118.36Q116.97 113.69 120.31 110.30Q123.64 106.90 128.43 106.90Q133.21 106.90 136.55 110.30Q139.88 113.69 139.88 118.36Z"/></g></svg>'

ICONOS_HEAD = (
    '<link rel="icon" type="image/svg+xml" href="/favicon.svg">\n'
    '    <link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
    f'    <meta name="theme-color" content="{TINTA}">'
)

ESTATICO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estatico")


def logo_cabecera(clases: str = "w-8 h-8 sm:w-9 sm:h-9") -> str:
    """Logo para la cabecera; decorativo porque el nombre del sitio va al lado."""
    return f'<img src="/favicon.svg" alt="" width="36" height="36" class="shrink-0 {clases}">'


def publicar_marca(output_dir: str) -> None:
    """Escribe favicon.svg, el icono recto y el icono PNG para el móvil."""
    with open(os.path.join(output_dir, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(LOGO_SVG)
    with open(os.path.join(output_dir, "icono-a.svg"), "w", encoding="utf-8") as f:
        f.write(LOGO_PLANO_SVG)
    shutil.copyfile(os.path.join(ESTATICO_DIR, "apple-touch-icon.png"),
                    os.path.join(output_dir, "apple-touch-icon.png"))
