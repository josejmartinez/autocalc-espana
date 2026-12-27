#!/usr/bin/env python3
"""Escribe el HTML del boletín semanal, listo para guardarlo como borrador en Brevo.

    python3 src/build.py && python3 scripts/correo_boletin.py --salida boletin.html \
        [--guia slug] [--combustible "Frase con su fuente y su fecha."]

No envía nada. Los precios salen de public/datos/taller.json (los mismos que enseña la web) y todos los
enlaces van a autocalc.es, nunca a una tienda. Brevo cambia {{ contact.MEDIDA }} por la medida de cada
suscriptor, que el formulario guarda siempre como «205/55 R16».
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from guias import GUIAS, Guia, fecha_larga, ultimas  # noqa: E402
from marca import TINTA  # noqa: E402

WEB = "https://autocalc.es"
HABITUALES = ("175/65 R14", "185/65 R15", "195/65 R15", "205/55 R16", "225/45 R17", "225/40 R18")
AZUL = "#0369a1"  # el azul de los enlaces de la web: se lee con texto blanco encima
P = 'style="margin:0 0 16px;font-size:16px;line-height:1.7;color:#333333;"'
H2 = 'style="margin:0 0 12px;font-size:22px;line-height:1.3;color:#202a31;"'
FILA = "padding-top:{0}px;padding-right:32px;padding-bottom:{1}px;padding-left:32px;"


def _euros(v: float) -> str:
    return f"{v:.2f}".replace(".", ",").removesuffix(",00") + " €"


def _pagina(medida: str) -> str:
    return "equivalencia-neumaticos-" + re.sub(r"\W+", "-", medida.lower()) + ".html"


def precios(publico: Path) -> tuple[str, dict[str, float]]:
    """La fecha y el precio más bajo de las medidas que tienen página propia."""
    d = json.loads((publico / "datos" / "taller.json").read_text(encoding="utf-8"))
    medidas = {}
    for clave, precio in d["neumaticos"].items():
        ancho, perfil, llanta = clave.split("-")
        medida = f"{ancho}/{perfil} R{llanta}"
        if (publico / _pagina(medida)).exists():
            medidas[medida] = float(precio)
    return d["fecha"], medidas


def _boton(texto: str, url: str) -> str:
    return (
        '<table role="presentation" align="center" cellspacing="0" cellpadding="0" border="0"><tr>'
        f'<td align="center" style="background-color:{AZUL};border-radius:4px;padding:14px 28px;">'
        f'<a href="{url}" target="_blank" style="display:block;font-size:16px;font-weight:bold;color:#FFFFFF;'
        f'text-decoration:none;">{texto}</a></td></tr></table>'
    )


def _linea_medida(medidas: dict[str, float]) -> str:
    """Una frase para cada suscriptor, según la medida que dejó escrita (o ninguna)."""
    ramas = "".join(
        f'{{% {"if" if i == 0 else "elif"} contact.MEDIDA == "{m}" %}}Tu medida, {m}: desde {_euros(p)} por neumático.'
        for i, (m, p) in enumerate(sorted(medidas.items()))
    )
    return (
        f"{ramas}{{% elif contact.MEDIDA %}}Tu medida es {{{{ contact.MEDIDA }}}}: en la web tienes su precio de hoy."
        "{% else %}Estas son las medidas más habituales. Busca la tuya en la web.{% endif %}"
    )


def _tabla(medidas: dict[str, float]) -> str:
    celda = "padding:9px 0;border-bottom:1px solid #d5d2c7;font-size:16px;line-height:1.5;"
    return "".join(
        f'<tr><td style="{celda}"><a href="{WEB}/{_pagina(m)}" style="color:{AZUL};">{m}</a></td>'
        f'<td align="right" style="{celda}color:#202a31;font-weight:bold;">desde {_euros(medidas[m])}</td></tr>'
        for m in HABITUALES
        if m in medidas
    )


def correo(guia: Guia, publico: Path, combustible: str = "") -> str:
    dia, medidas = precios(publico)
    if not medidas:
        raise SystemExit("No hay precios de neumáticos: el boletín no se escribe a medias.")
    previo = f"Neumáticos desde {_euros(min(medidas.values()))}, con los precios del {fecha_larga(dia)}."
    bloque_combustible = (
        f'<tr><td style="{FILA.format(8, 24)}"><h2 {H2}>El combustible</h2><p {P}>{escape(combustible)}</p>'
        f'<p style="margin:0;font-size:16px;line-height:1.7;"><a href="{WEB}/?tab=consumo" style="color:{AZUL};">'
        "Busca la gasolinera más barata cerca de ti</a></p></td></tr>"
        if combustible
        else ""
    )
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(guia.titulo)}</title>
<style>
body{{margin:0;padding:0;-webkit-text-size-adjust:100%}}table{{border-collapse:collapse}}img{{border:0;display:block}}
</style>
</head>
<body style="margin:0;padding:0;background-color:#efede5;font-family:Arial, Helvetica, sans-serif;">
<div style="display:none;max-height:0;overflow:hidden;">{previo}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td align="center" style="padding:0 10px;">
<table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;width:100%;background-color:#FFFFFF;">
<tr><td style="background-color:{TINTA};{FILA.format(16, 16)}"><table role="presentation" cellspacing="0" cellpadding="0" border="0"><tr>
<td><img src="{WEB}/icono-192.png" alt="" width="44" height="44" style="width:44px;height:44px;"></td>
<td style="padding-left:12px;font-size:20px;font-weight:bold;color:#FFFFFF;">AutoCalc España</td></tr></table></td></tr>
<tr><td style="{FILA.format(32, 24)}">
<h1 style="margin:0 0 16px;font-size:28px;line-height:1.25;color:#202a31;">{escape(guia.titulo)}</h1>
<p {P}>{escape(guia.descripcion)}</p>
{_boton("Leer la guía", f"{WEB}/guias/{guia.slug}.html")}
</td></tr>
<tr><td style="{FILA.format(8, 24)}">
<h2 {H2}>El neumático más barato</h2>
<p {P}>{_linea_medida(medidas)}</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">{_tabla(medidas)}</table>
<p style="margin:12px 0 0;font-size:13px;line-height:1.6;color:#565d64;">Precio más bajo por neumático en las tiendas que comparamos, sin montaje, a {fecha_larga(dia)}. Puede haber cambiado.</p>
</td></tr>
{bloque_combustible}
<tr><td style="background-color:#F4F4F4;{FILA.format(28, 28)}text-align:center;">
<p style="margin:0 0 8px;font-size:12px;line-height:1.6;color:#555555;">Recibes este correo porque te apuntaste en autocalc.es. Las páginas que enlaza pueden llevar enlaces de afiliado.</p>
<p style="margin:0 0 8px;font-size:12px;line-height:1.6;color:#555555;">AutoCalc España</p>
<p style="margin:0;font-size:12px;line-height:1.6;"><a href="{{{{ unsubscribe }}}}" style="text-decoration:none;"><span style="color:#555555;text-decoration:underline;">Darme de baja</span></a> &nbsp;·&nbsp; <a href="{WEB}/privacidad-cookies.html" style="text-decoration:none;"><span style="color:#555555;text-decoration:underline;">Privacidad</span></a> &nbsp;·&nbsp; <a href="{WEB}/aviso-legal.html" style="text-decoration:none;"><span style="color:#555555;text-decoration:underline;">Aviso legal</span></a></p>
</td></tr>
</table>
</td></tr></table>
</body>
</html>
"""
    comprobar(html)
    return html


def comprobar(html: str) -> None:
    """Lo que estropearía un envío entero: etiquetas sin cerrar, baja ausente, tiendas o tamaño."""
    fallos = []
    completo, html = html, re.sub(r"<style>.*?</style>", "", html, flags=re.S)  # el «100%}» del CSS no es de Brevo
    if html.count("{{") != html.count("}}") or html.count("{%") != html.count("%}"):
        fallos.append("etiquetas de Brevo sin cerrar")
    if html.count("{% if ") != html.count("{% endif %}") or "{#" in html:
        fallos.append("condiciones de Brevo mal escritas")
    if "{{ unsubscribe }}" not in html:
        fallos.append("falta el enlace de baja")
    domicilio = json.loads((RAIZ / "config.json").read_text(encoding="utf-8")).get("titular_domicilio")
    if domicilio and domicilio.split(",")[0].lower() in html.lower():
        fallos.append("lleva el domicilio particular, que no va en los correos")
    if ajenos := [u for u in re.findall(r'(?:href|src)="([^"]*)"', html) if not u.startswith((WEB + "/", "{{ unsubscribe"))]:
        fallos.append(f"enlaces fuera de autocalc.es: {ajenos}")
    if len(completo.encode()) > 60_000:
        fallos.append("pesa demasiado: Gmail corta los correos a partir de 102 KB")
    if fallos:
        raise SystemExit("Boletín no válido: " + "; ".join(fallos))


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--salida", type=Path, required=True)
    a.add_argument("--guia", help="slug de la guía de la semana; por defecto, la última")
    a.add_argument("--combustible", default="", help="frase sobre el precio del combustible, con fuente y fecha")
    a.add_argument("--publico", type=Path, default=RAIZ / "public")
    args = a.parse_args()
    guia = next((g for g in GUIAS if g.slug == args.guia), None) if args.guia else ultimas(1)[0]
    if guia is None:
        raise SystemExit(f"No existe la guía {args.guia}")
    dia, _ = precios(args.publico)
    if (atraso := (date.today() - date.fromisoformat(dia)).days) > 7:
        raise SystemExit(f"Los precios tienen {atraso} días: genera la web antes de escribir el boletín.")
    html = correo(guia, args.publico, args.combustible.strip())
    args.salida.write_text(html, encoding="utf-8")
    print(f"[OK] {args.salida}: «{guia.titulo}», {len(html.encode()) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
