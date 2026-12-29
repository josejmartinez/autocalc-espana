#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motor generador estático AutoCalc España v5.0
Incluye:
1. ITV Neumáticos (±3 %) + Calculadora de ET (offset) y separadores + Tablas de índices de carga/velocidad.
2. Coste de viaje con peajes/desgaste + Calculadora de consumo real L/100km + Buscador de gasolineras en vivo (API Ministerio).
3. Comparador TCO (Gasolina vs. Diésel vs. Híbrido vs. GLP) con impuestos y mantenimiento.
4. Datador de matrículas españolas (mes/año y edad) + Calculadora oficial BOE de caballos fiscales (CVF), IVTM, ITP y CO2.
5. Checklist pre-ITV de 6 puntos + Buscador interactivo de códigos de avería OBD2 + Plan de mantenimiento.
6. Comparador de pieza de desguace o nueva a igualdad de montaje (piezas y criterio en src/recambios.py).
"""

import hashlib
import os
import json
import re
import shutil
from datetime import date
from html import escape, unescape
from urllib.parse import quote, urlsplit
from catalogo import (
    GARGANTA_POR_ANCHO, HITOS_MATRICULA, IEDMT_TIPO_ALTO_AUTONOMICO, MEDIDAS_ESPANA,
    MODELOS_COCHES, RUTAS_ESPANA, ULTIMA_SERIE_MATRICULA, ZONAS_DESGUACES_ITV,
)
from carga_electrica import render_charge_page
import carburantes
import boletin
import calculadoras
import gasolineras
import mapa
import itp
import mi_coche
import precio_neumaticos
import recambios
from guias import GUIAS, bloque_novedades, fechas_guias, publicar_guias, publicar_pagina_texto
from recambios import AHORRO_MINIMO, TARIFA_INDEPENDIENTE, TARIFA_OFICIAL, datos_piezas, opciones_piezas
from ofertas import ESTILO_OFERTAS, SCRIPT_OFERTAS, bloque_ofertas
from patrocinadores import ESTILO_TIENDAS, SECCIONES as SECCIONES_TIENDAS, activos as patrocinadores_activos, bloque_seccion
from marca import (
    BOTON_COMPARTIR, BOTON_MENU, CALCULADORAS, ESTILO_APP, ICONOS_HEAD, SCRIPT_MENU, enlace_estilos, logo_cabecera, menu_lateral,
    publicar_estilos, publicar_marca, tira_calculadoras,
)
from medicion import script_clics

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "public")

with open(CONFIG_PATH, "r", encoding="utf-8-sig") as f:
    CFG = json.load(f)

GITHUB_PAGES_URL = CFG.get("github_pages_url", CFG.get("domain", "")).strip().rstrip("/")
CUSTOM_DOMAIN = CFG.get("custom_domain", "autocalc.es").strip().lower().rstrip(".")
USE_CUSTOM_DOMAIN = CFG.get("use_custom_domain", False) is True
INDEXNOW_KEY = str(CFG.get("indexnow_key", "") or "").strip()
if INDEXNOW_KEY and not re.fullmatch(r"[A-Fa-f0-9-]{8,128}", INDEXNOW_KEY):
    raise ValueError("indexnow_key debe tener entre 8 y 128 caracteres hexadecimales y guiones.")

if not GITHUB_PAGES_URL.startswith("https://"):
    raise ValueError("La URL de GitHub Pages debe ser HTTPS.")
if USE_CUSTOM_DOMAIN:
    if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", CUSTOM_DOMAIN):
        raise ValueError("custom_domain debe ser un nombre DNS válido, sin protocolo ni rutas.")
    DOMINIO = f"https://{CUSTOM_DOMAIN}"
else:
    DOMINIO = GITHUB_PAGES_URL

AMAZON_TAG = CFG["amazon_tag"]
SITE_NAME = CFG["site_name"]
EMAIL_CONTACTO = CFG["contact_email"]
TELEFONO_CONTACTO = str(CFG.get("contact_phone", "")).strip()
TITULAR_NOMBRE = str(CFG.get("titular_nombre", "")).strip()
TITULAR_NIF = str(CFG.get("titular_nif", "")).strip()
TITULAR_LOCALIDAD = str(CFG.get("titular_localidad", "")).strip()
TITULAR_DOMICILIO = str(CFG.get("titular_domicilio", "")).strip()
TITULAR_WEB = str(CFG.get("titular_web", "")).strip()
ADSENSE_CLIENT = CFG.get("adsense_client", "").strip()
ADSENSE_ADS_ENABLED = CFG.get("adsense_ads_enabled", False) is True
GOOGLE_ANALYTICS_ID = CFG.get("google_analytics_id", "").strip()
GOOGLE_CERTIFIED_CMP_CONFIGURED = CFG.get("google_certified_cmp_configured", False) is True
GOOGLE_SITE_VERIFICATION = CFG.get("google_site_verification", "").strip()
GOOGLE_SITE_VERIFICATION_TAG = (
    f'<meta name="google-site-verification" content="{escape(GOOGLE_SITE_VERIFICATION, quote=True)}" />'
    if GOOGLE_SITE_VERIFICATION else ""
)
# Identifica el sitio ante AdSense sin cargar anuncios ni cookies (necesario para su revisión).
ADSENSE_ACCOUNT_TAG = (
    f'<meta name="google-adsense-account" content="{escape(CFG.get("adsense_client", "").strip(), quote=True)}" />'
    if CFG.get("adsense_client", "").strip() else ""
)


AFFILIATE_LINK_TEMPLATES = CFG.get("affiliate_link_templates", {})
AWIN_PUBLISHER_ID = str(CFG.get("awin_publisher_id", "") or "").strip()
AWIN_ADVERTISER_IDS = CFG.get("awin_advertiser_ids", {})
AFFILIATE_FIXED_DEEPLINKS = CFG.get("affiliate_fixed_deeplinks", {})
AFFILIATE_PARTNER_DOMAINS = {
    "autodoc": ("autodoc.es",),
    "norauto": ("norauto.es",),
    "evdance": ("evdances.com",),
    "neumaticoses": ("neumaticos.es",),
    "motoblouz": ("motoblouz.es",),
}
AFFILIATE_PARTNER_LABELS = {
    "autodoc": "AUTODOC",
    "norauto": "Norauto",
    "evdance": "EVDANCE",
    "neumaticoses": "Neumaticos.es",
    "motoblouz": "Motoblouz",
}
AMAZON_DISCLOSURE = "En calidad de Afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplen los requisitos aplicables."

if not isinstance(AFFILIATE_LINK_TEMPLATES, dict):
    raise TypeError("affiliate_link_templates debe ser un objeto JSON con plantillas por comercio.")

unknown_affiliate_partners = set(AFFILIATE_LINK_TEMPLATES) - set(AFFILIATE_PARTNER_DOMAINS)
if unknown_affiliate_partners:
    raise ValueError("Comercios de afiliación desconocidos: " + ", ".join(sorted(unknown_affiliate_partners)))

if not isinstance(AFFILIATE_FIXED_DEEPLINKS, dict):
    raise TypeError("affiliate_fixed_deeplinks debe ser un objeto JSON por comercio.")
unknown_fixed_partners = set(AFFILIATE_FIXED_DEEPLINKS) - set(AFFILIATE_PARTNER_DOMAINS)
if unknown_fixed_partners:
    raise ValueError("Comercios desconocidos en affiliate_fixed_deeplinks: " + ", ".join(sorted(unknown_fixed_partners)))
for fixed_partner, fixed_links in AFFILIATE_FIXED_DEEPLINKS.items():
    if not isinstance(fixed_links, dict):
        raise TypeError(f"Los deeplinks de {fixed_partner} deben ser un objeto destino-URL.")
    for fixed_destination, fixed_tracking_url in fixed_links.items():
        destination_parts = urlsplit(str(fixed_destination))
        tracking_parts = urlsplit(str(fixed_tracking_url))
        allowed_destination_host = (destination_parts.hostname or "").lower()
        if (
            destination_parts.scheme != "https"
            or not any(
                allowed_destination_host == domain or allowed_destination_host.endswith("." + domain)
                for domain in AFFILIATE_PARTNER_DOMAINS[fixed_partner]
            )
            or tracking_parts.scheme != "https"
            or not tracking_parts.hostname
            or tracking_parts.username
            or tracking_parts.password
        ):
            raise ValueError(f"El deeplink fijo de {fixed_partner} debe usar destino del comercio y seguimiento HTTPS válido.")

if not isinstance(AWIN_ADVERTISER_IDS, dict):
    raise TypeError("awin_advertiser_ids debe ser un objeto JSON comercio -> awinmid.")
unknown_awin_partners = set(AWIN_ADVERTISER_IDS) - set(AFFILIATE_PARTNER_DOMAINS)
if unknown_awin_partners:
    raise ValueError("Comercios desconocidos en awin_advertiser_ids: " + ", ".join(sorted(unknown_awin_partners)))
if AWIN_PUBLISHER_ID and not AWIN_PUBLISHER_ID.isdigit():
    raise ValueError("awin_publisher_id debe ser numérico (awinaffid de tu cuenta Awin).")
for awin_partner, awin_mid in AWIN_ADVERTISER_IDS.items():
    awin_mid = str(awin_mid or "").strip()
    if not awin_mid:
        continue
    if not awin_mid.isdigit():
        raise ValueError(f"El awinmid de {awin_partner} debe ser numérico.")
    if not AWIN_PUBLISHER_ID:
        raise ValueError("Falta awin_publisher_id para generar los enlaces de Awin.")
    if str(AFFILIATE_LINK_TEMPLATES.get(awin_partner, "") or "").strip():
        raise ValueError(f"{awin_partner} tiene a la vez plantilla manual y awinmid; deja solo uno.")
    # Formato estándar de deeplink de Awin (cread.php con ued = destino codificado).
    AFFILIATE_LINK_TEMPLATES[awin_partner] = (
        f"https://www.awin1.com/cread.php?awinmid={awin_mid}"
        f"&awinaffid={AWIN_PUBLISHER_ID}&ued={{destination}}"
    )

for affiliate_partner, affiliate_template in AFFILIATE_LINK_TEMPLATES.items():
    if not isinstance(affiliate_template, str):
        raise TypeError(f"La plantilla de afiliación de {affiliate_partner} debe ser texto.")
    affiliate_template = affiliate_template.strip()
    AFFILIATE_LINK_TEMPLATES[affiliate_partner] = affiliate_template
    if affiliate_template and (
        not affiliate_template.startswith("https://")
        or "{destination}" not in affiliate_template
    ):
        raise ValueError(
            f"La plantilla de {affiliate_partner} debe comenzar por https:// "
            "e incluir el marcador literal {destination}, que se sustituye por la URL de destino codificada."
        )


PATROCINADORES_ACTIVOS = patrocinadores_activos(CFG)


def build_affiliate_url(partner, destination, templates=None, fixed_deeplinks=None):
    """Resolve a merchant-approved template or an exact, pre-generated deeplink."""
    selected_templates = AFFILIATE_LINK_TEMPLATES if templates is None else templates
    selected_fixed = AFFILIATE_FIXED_DEEPLINKS if fixed_deeplinks is None else fixed_deeplinks
    template = str(selected_templates.get(partner, "") or "").strip()
    if template:
        if not template.startswith("https://") or "{destination}" not in template:
            raise ValueError(f"Plantilla de afiliación no válida para {partner}.")
        return template.replace("{destination}", quote(destination, safe=""))
    fixed_link = selected_fixed.get(partner, {}).get(destination, "")
    return str(fixed_link or destination)


def apply_affiliate_links(markup, templates=None, fixed_deeplinks=None):
    """Mark genuine affiliate links as sponsored and leave untracked merchant links direct."""
    selected_templates = AFFILIATE_LINK_TEMPLATES if templates is None else templates
    selected_fixed = AFFILIATE_FIXED_DEEPLINKS if fixed_deeplinks is None else fixed_deeplinks

    def rewrite_anchor(match):
        attrs, body = match.group(1), match.group(2)
        href_match = re.search(r"""\bhref\s*=\s*(["'])(.*?)\1""", attrs, re.IGNORECASE | re.DOTALL)
        if not href_match:
            return match.group(0)

        href = unescape(href_match.group(2))
        try:
            host = (urlsplit(href).hostname or "").lower()
        except ValueError:
            return match.group(0)

        partner = next(
            (
                name for name, domains in AFFILIATE_PARTNER_DOMAINS.items()
                if any(host == domain or host.endswith("." + domain) for domain in domains)
            ),
            None,
        )
        is_amazon_affiliate = (
            (host == "amazon.es" or host.endswith(".amazon.es"))
            and re.search(r"(?:[?&]|&amp;)tag=", href, re.IGNORECASE) is not None
        )
        is_direct_paid_ad = re.search(r"""\bdata-autocalc-paid-ad(?:\s*=|\s|$)""", attrs, re.IGNORECASE) is not None
        if partner is None and not is_amazon_affiliate and not is_direct_paid_ad:
            return match.group(0)
        template = str(selected_templates.get(partner, "") or "").strip() if partner else ""
        fixed_link = str(selected_fixed.get(partner, {}).get(href, "") or "") if partner else ""
        is_affiliate = is_amazon_affiliate or bool(template) or bool(fixed_link)
        is_sponsored_link = is_affiliate or is_direct_paid_ad

        # Static URLs can be rewritten at build time. Dynamic JS template literals
        # are handled by buildPartnerUrl() when the user changes calculator inputs.
        if (
            partner
            and template
            and "{destination}" in template
            and (chr(36) + "{") not in href
            and "__" not in href
        ):
            tracked_href = template.replace("{destination}", quote(href, safe=""))
            attrs = (
                attrs[:href_match.start(2)]
                + escape(tracked_href, quote=True)
                + attrs[href_match.end(2):]
            )
        elif fixed_link:
            attrs = (
                attrs[:href_match.start(2)]
                + escape(fixed_link, quote=True)
                + attrs[href_match.end(2):]
            )

        rel_match = re.search(r"""\brel\s*=\s*(["'])(.*?)\1""", attrs, re.IGNORECASE | re.DOTALL)
        existing_rel = rel_match.group(2).split() if rel_match else []
        rel_tokens = [
            token for token in existing_rel
            if token.lower() not in {"sponsored", "noopener", "noreferrer", "nofollow"}
        ]
        rel_tokens.insert(0, "nofollow")
        if is_sponsored_link:
            rel_tokens.append("sponsored")
        if re.search(r"""\btarget\s*=\s*["']_blank["']""", attrs, re.IGNORECASE):
            # Sin «noreferrer»: Amazon y las redes comprueban desde qué web llega el clic.
            rel_tokens.append("noopener")
        rel_tokens = list(dict.fromkeys(rel_tokens))
        new_rel = 'rel="' + " ".join(rel_tokens) + '"'
        if rel_match:
            attrs = attrs[:rel_match.start()] + new_rel + attrs[rel_match.end():]
        else:
            attrs += " " + new_rel

        if is_affiliate and "Enlace de afiliado" not in body:
            body += '<span class="autocalc-affiliate-label block mt-1 text-[11px] font-semibold">Enlace de afiliado · puede generar comisión</span>'

        return "<a" + attrs + ">" + body + "</a>"

    # Also processes anchors created later via inline JavaScript template literals.
    return re.sub(r"<a\b([^>]*)>(.*?)</a\s*>", rewrite_anchor, markup, flags=re.IGNORECASE | re.DOTALL)


def affiliate_disclosure_for_other_merchants():
    active = [
        label for key, label in AFFILIATE_PARTNER_LABELS.items()
        if str(AFFILIATE_LINK_TEMPLATES.get(key, "") or "").strip()
        or bool(AFFILIATE_FIXED_DEEPLINKS.get(key, {}))
    ] + [p.nombre for p in PATROCINADORES_ACTIVOS]
    if active:
        names = ", ".join(active)
        return (
            "Los enlaces de afiliación de otros comercios actualmente configurados corresponden a: "
            + escape(names)
            + ". La remuneración depende de las condiciones del programa y de la compra atribuida."
        )
    return (
        "Solo enlazamos tiendas con las que tenemos un programa de afiliación aprobado; "
        "si alguno no está configurado, su enlace no se muestra."
    )

# inline: bajo la calculadora abierta. guia: dentro de cada guía, a mitad y al final.
DIRECT_AD_SLOT_NAMES = ("sidebar_left", "sidebar_right", "inline", "guia")
DIRECT_AD_SLOTS = CFG.get("direct_ad_slots", {})
ADSENSE_SLOT_IDS = CFG.get("adsense_slots", {})
if not isinstance(DIRECT_AD_SLOTS, dict):
    raise TypeError("direct_ad_slots debe ser un objeto JSON.")
if not isinstance(ADSENSE_SLOT_IDS, dict):
    raise TypeError("adsense_slots debe ser un objeto JSON.")
if set(DIRECT_AD_SLOTS) - set(DIRECT_AD_SLOT_NAMES):
    raise ValueError("direct_ad_slots contiene posiciones desconocidas.")
if set(ADSENSE_SLOT_IDS) - set(DIRECT_AD_SLOT_NAMES):
    raise ValueError("adsense_slots contiene posiciones desconocidas.")

def validate_commercial_contact(contact_email, adsense_ads_enabled=False, direct_slots=None):
    """Do not publish paid display ads until a real contact email is configured."""
    configured_slots = DIRECT_AD_SLOTS if direct_slots is None else direct_slots
    display_ads_enabled = bool(adsense_ads_enabled) or any(
        isinstance(slot, dict) and slot.get("enabled") is True
        for slot in configured_slots.values()
    )
    email = str(contact_email or "").strip()
    email_lower = email.lower()
    email_looks_real = (
        "@" in email
        and "." in email.rsplit("@", 1)[-1]
        and not any(marker in email_lower for marker in ("tudominio", "example", "changeme"))
    )
    if display_ads_enabled and not email_looks_real:
        raise RuntimeError(
            "Publicidad display bloqueada: completa config.json contact_email con un correo real "
            "del responsable antes de activar patrocinadores directos o AdSense."
        )
    return True


validate_commercial_contact(EMAIL_CONTACTO, ADSENSE_ADS_ENABLED, DIRECT_AD_SLOTS)


for ad_slot_name in DIRECT_AD_SLOT_NAMES:
    ad_slot_config = DIRECT_AD_SLOTS.get(ad_slot_name, {})
    if not isinstance(ad_slot_config, dict):
        raise TypeError(f"El espacio publicitario {ad_slot_name} debe ser un objeto.")
    if ad_slot_config.get("enabled") is True:
        for field in ("advertiser", "headline", "body", "image_url", "target_url"):
            if not isinstance(ad_slot_config.get(field, ""), str):
                raise TypeError(f"El campo {field} del espacio publicitario {ad_slot_name} debe ser texto.")
        if not ad_slot_config.get("advertiser", "").strip() or not ad_slot_config.get("headline", "").strip():
            raise ValueError(f"El espacio publicitario {ad_slot_name} necesita anunciante y titular.")
        target_url = urlsplit(ad_slot_config.get("target_url", "").strip())
        if target_url.scheme != "https" or not target_url.hostname or target_url.username or target_url.password:
            raise ValueError(f"El enlace del espacio publicitario {ad_slot_name} debe ser una URL HTTPS válida.")
        image_url = ad_slot_config.get("image_url", "").strip()
        if image_url:
            safe_local_image = image_url.startswith("/") and not image_url.startswith("//") and ".." not in image_url.split("/")
            if not safe_local_image:
                raise ValueError(f"La imagen del espacio publicitario {ad_slot_name} debe ser una ruta local segura del propio sitio.")
    adsense_slot_id = ADSENSE_SLOT_IDS.get(ad_slot_name, "")
    if not isinstance(adsense_slot_id, str):
        raise TypeError(f"El identificador AdSense de {ad_slot_name} debe ser texto.")
    if adsense_slot_id.strip() and not re.fullmatch(r"[0-9]{4,24}", adsense_slot_id.strip()):
        raise ValueError(f"El identificador AdSense de {ad_slot_name} debe contener solo dígitos.")



def render_ad_slot(slot_name, direct_slots=None, adsense_slots=None):
    """Render a direct sponsor or approved AdSense unit; keep unconfigured slots invisible."""
    if slot_name not in DIRECT_AD_SLOT_NAMES:
        raise ValueError(f"Posición publicitaria desconocida: {slot_name}")
    selected_direct_slots = DIRECT_AD_SLOTS if direct_slots is None else direct_slots
    selected_adsense_slots = ADSENSE_SLOT_IDS if adsense_slots is None else adsense_slots
    if slot_name.startswith("sidebar_"):
        side = "left" if slot_name.endswith("_left") else "right"
        wrapper_class = f"autocalc-ad-slot autocalc-ad-sidebar autocalc-ad-sidebar-{side} no-print"
    else:
        wrapper_class = "autocalc-ad-slot autocalc-ad-inline no-print"

    sponsor = selected_direct_slots.get(slot_name, {})
    if sponsor.get("enabled") is True:
        advertiser = escape(sponsor["advertiser"].strip())
        headline = escape(sponsor["headline"].strip())
        body = escape(sponsor.get("body", "").strip())
        target_url = escape(sponsor["target_url"].strip(), quote=True)
        image_url = sponsor.get("image_url", "").strip()
        image_html = ""
        if image_url:
            image_html = (
                f'<img src="{escape(image_url, quote=True)}" alt="{advertiser}" '
                'loading="lazy" class="w-full max-h-36 object-contain rounded-lg mb-2">'
            )
        body_html = f'<p class="mt-2 text-xs text-slate-600 leading-relaxed">{body}</p>' if body else ""
        return (
            f'<aside class="{wrapper_class}" aria-label="Publicidad de {advertiser}">'
            '<p class="text-[11px] uppercase tracking-wider text-slate-500 font-bold mb-2">Publicidad</p>'
            f'<a data-autocalc-paid-ad="true" href="{target_url}" target="_blank" '
            'rel="sponsored nofollow noopener" '
            'class="block bg-white border border-slate-200 rounded-xl p-3 shadow-sm hover:shadow-md transition">'
            f'{image_html}<span class="block text-sm font-extrabold text-slate-900">{headline}</span>'
            f'{body_html}<span class="block mt-3 text-xs font-bold text-amber-700">Ver oferta →</span>'
            '</a></aside>'
        )

    slot_id = str(selected_adsense_slots.get(slot_name, "") or "").strip()
    if ADSENSE_ADS_ENABLED and ADSENSE_CLIENT and GOOGLE_CERTIFIED_CMP_CONFIGURED and slot_id:
        # La altura se reserva para que la página no salte al llegar el anuncio.
        ad_style = "display:block;min-height:280px;width:100%;"
        if slot_name.startswith("sidebar_"):
            ad_style = "display:block;min-height:280px;width:100%;"
        return (
            f'<aside class="{wrapper_class}" aria-label="Publicidad">'
            '<p class="text-[11px] uppercase tracking-wider text-slate-500 font-bold mb-2">Publicidad</p>'
            f'<ins class="adsbygoogle" style="{ad_style}" data-ad-client="{escape(ADSENSE_CLIENT, quote=True)}" '
            f'data-ad-slot="{escape(slot_id, quote=True)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script>'
            '</aside>'
        )
    return ""


def render_affiliate_sidebar(slot_name, partner, headline, body, destination, templates=None, solo=""):
    """Render a sidebar affiliate promo only when the partner has an approved tracking template."""
    if slot_name not in {"sidebar_left", "sidebar_right"}:
        raise ValueError("Las promociones de afiliación solo pueden usar las posiciones laterales.")
    selected_templates = AFFILIATE_LINK_TEMPLATES if templates is None else templates
    if not str(selected_templates.get(partner, "") or "").strip():
        return ""
    href = escape(build_affiliate_url(partner, destination, selected_templates), quote=True)
    safe_headline = escape(headline)
    safe_body = escape(body)
    side = "left" if slot_name == "sidebar_left" else "right"
    wrapper_class = f"autocalc-ad-slot autocalc-ad-sidebar autocalc-ad-sidebar-{side} no-print"
    # `solo`: calculadoras en las que se muestra (vacío = en todas).
    atributo_solo = f' data-solo="{escape(solo, quote=True)}"' if solo else ""
    return (
        f'<aside class="{wrapper_class}"{atributo_solo} aria-label="Enlace afiliado de {safe_headline}">'
        '<p class="text-[11px] uppercase tracking-wider text-slate-500 font-bold mb-2">Recomendación comercial</p>'
        f'<a href="{href}" target="_blank" rel="sponsored nofollow noopener" '
        'class="block bg-white border border-slate-200 rounded-xl p-3 shadow-sm hover:shadow-md transition">'
        f'<span class="block text-sm font-extrabold text-slate-900">{safe_headline}</span>'
        f'<p class="mt-2 text-xs text-slate-600 leading-relaxed">{safe_body}</p>'
        '<span class="block mt-3 text-xs font-bold text-amber-700">Consultar oferta →</span>'
        '<span class="autocalc-affiliate-label block mt-1 text-[11px] font-semibold text-slate-500">Enlace de afiliado · puede generar comisión</span>'
        '</a></aside>'
    )


def render_sidebar_ad(slot_name, partner, headline, body, destination, solo=""):
    """Prefer a contracted sponsor or configured AdSense unit, then a tracked affiliate promo."""
    configured_ad = render_ad_slot(slot_name)
    if configured_ad:
        return configured_ad
    return render_affiliate_sidebar(slot_name, partner, headline, body, destination, solo=solo)


if ADSENSE_CLIENT and not (ADSENSE_CLIENT.startswith("ca-pub-") and ADSENSE_CLIENT[7:].isdigit()):
    raise ValueError("adsense_client debe tener el formato ca-pub- seguido del identificador numérico.")
if ADSENSE_ADS_ENABLED:
    if not ADSENSE_CLIENT:
        raise RuntimeError("Para activar anuncios, primero configura el identificador adsense_client.")
    if not GOOGLE_CERTIFIED_CMP_CONFIGURED:
        raise RuntimeError(
            "La publicación de anuncios AdSense está bloqueada hasta integrar y verificar una CMP certificada "
            "por Google compatible con TCF para el tráfico del EEE/Reino Unido/Suiza."
        )

ANCHOS_COMUNES = sorted(list(GARGANTA_POR_ANCHO.keys()))
PERFILES_COMUNES = [35, 40, 45, 50, 55, 60, 65, 70, 75]


def calcular_diametro(ancho, perfil, llanta):
    return (2.0 * ancho * (perfil / 100.0)) + (llanta * 25.4)


def url_norauto_medida(ancho, perfil, llanta):
    """Listado de Norauto para una medida. La antigua «/c/47595-neumaticos.html?q=» da error 404."""
    return f"https://www.norauto.es/t/neumatico/w-{ancho}-h-{perfil}-r-{llanta}.html"


def url_neumaticoses_medida(ancho, perfil, llanta):
    """Listado de Neumaticos.es para una medida (coche, 4x4 y furgoneta)."""
    return f"https://www.neumaticos.es/neumaticos/{ancho}-{perfil}-{llanta}/200+201+202"


def medidas_en_venta():
    """Medidas con ofertas en los catálogos de hoy: {(ancho, perfil, llanta): (precio mínimo, tiendas)}.

    Vacío si no hay catálogos (p. ej. en local): la tabla vuelve al cálculo puro.
    """
    ruta = os.path.join(BASE_DIR, "data", "feeds", "neumaticos.json")
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f).get("data") or {}
    except (OSError, ValueError):
        return {}
    medidas = {}
    for clave, m in datos.items():
        if re.fullmatch(r"\d{3}-\d{2}-\d{2}", clave) and float(m.get("min_price_eur") or 0) > 0:
            medidas[tuple(int(x) for x in clave.split("-"))] = (float(m["min_price_eur"]), tuple(m.get("merchants") or ()))
    return medidas


def rangos_neumaticos():
    """{"205-55-16": [p25, p75]}: entre qué precios está la mitad central de las ofertas de cada medida.

    El mínimo suele ser de una marca muy económica. Las medidas con pocas ofertas no lo llevan.
    """
    try:
        with open(os.path.join(BASE_DIR, "data", "feeds", "neumaticos.json"), encoding="utf-8") as f:
            datos = json.load(f).get("data") or {}
    except (OSError, ValueError):
        return {}
    return {
        clave: [m["p25_eur"], m["p75_eur"]]
        for clave, m in datos.items()
        if re.fullmatch(r"\d{3}-\d{2}-\d{2}", clave) and 0 < (m.get("p25_eur") or 0) <= (m.get("p75_eur") or 0)
    }


def candidatas_equivalentes(a_orig, p_orig, l_orig, en_venta, maximo=12):
    """Medidas a menos de un 3 % de diámetro. Con catálogo, solo las que se venden hoy.

    La calculadora repite este mismo criterio en el navegador (pintarCandidatas) para
    cualquier medida que escriba el visitante.
    """
    d_orig = calcular_diametro(a_orig, p_orig, l_orig)
    posibles = en_venta or {
        (a, p, l): (None, ()) for a in ANCHOS_COMUNES for p in PERFILES_COMUNES for l in range(13, 22)
    }
    filas = []
    for (a, p, l), (precio, tiendas) in posibles.items():
        # Los anchos acabados en 0 son de moto (y algunos de furgoneta): no se mezclan con turismos.
        if (a, p, l) == (a_orig, p_orig, l_orig) or a % 10 != a_orig % 10:
            continue
        if abs(a - a_orig) > 40 or not (l_orig - 1 <= l <= l_orig + 2):
            continue
        dif = (calcular_diametro(a, p, l) - d_orig) / d_orig * 100.0
        if abs(dif) <= 3.0:
            filas.append((abs(dif), a, p, l, dif, precio, tiendas))
    filas.sort(key=lambda f: f[:4])
    return filas[:maximo]


def numero_es(valor, decimales, signo=False):
    """Número con coma decimal y punto de millares."""
    texto = f"{valor:{'+' if signo else ''},.{decimales}f}"
    return texto.replace(",", "·").replace(".", ",").replace("·", ".")


def precio_es(valor):
    return numero_es(valor, 2) + "\u00a0€"


def generar_tabla_equivalencias_html(a_orig, p_orig, l_orig):
    d_orig = calcular_diametro(a_orig, p_orig, l_orig)
    filas = []
    for _, a, p, l, dif, precio, tiendas in candidatas_equivalentes(a_orig, p_orig, l_orig, medidas_en_venta()):
        d_cand = calcular_diametro(a, p, l)
        altura = (d_cand - d_orig) / 2.0
        color = "bg-emerald-100 text-emerald-800" if abs(dif) <= 1.5 else "bg-amber-100 text-amber-800"
        garganta = GARGANTA_POR_ANCHO.get(a, '6.0" - 8.0"')
        texto_precio = f"desde {precio_es(precio)}" if precio else "Ver precios"
        enlaces = ""
        if not tiendas or "norauto" in tiendas:
            enlaces += f'<a href="{url_norauto_medida(a, p, l)}" target="_blank" rel="nofollow sponsored" class="text-[11px] bg-blue-900 hover:bg-blue-950 text-white font-semibold px-2 py-1 rounded transition">Norauto<span class="autocalc-affiliate-label sr-only"> · Enlace de afiliado</span></a>'
        if not tiendas or "neumaticos" in tiendas:
            enlaces += f'<a href="{url_neumaticoses_medida(a, p, l)}" target="_blank" rel="nofollow sponsored" class="text-[11px] bg-sky-700 hover:bg-sky-800 text-white font-semibold px-2 py-1 rounded transition">Neumaticos.es<span class="autocalc-affiliate-label sr-only"> · Enlace de afiliado</span></a>'
        filas.append(f"""
                    <tr class="border-b border-slate-100 hover:bg-slate-50 transition">
                        <td class="py-2.5 px-3 font-bold text-slate-900 whitespace-nowrap">{a}/{p} R{l}</td>
                        <td class="py-2.5 px-3"><button type="button" onclick="cargarMedidaCandidata({a},{p},{l})" class="ac-precio whitespace-nowrap" title="Comparar esta medida y ver sus precios">{texto_precio}</button></td>
                        <td class="py-2.5 px-3 text-center"><span class="px-2 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap {color}">{numero_es(dif, 2, True)} %</span></td>
                        <td class="py-2.5 px-3 text-center whitespace-nowrap">{numero_es(d_cand, 1)} mm</td>
                        <td class="py-2.5 px-3 text-center text-slate-600 whitespace-nowrap">{numero_es(altura, 1, True)} mm</td>
                        <td class="py-2.5 px-3 text-center text-xs text-slate-600 whitespace-nowrap">{garganta}</td>
                        <td class="py-2.5 px-3 text-right"><div class="flex justify-end gap-1">{enlaces}</div></td>
                    </tr>""")

    return f"""
    <div class="mt-8 bg-white p-6 rounded-2xl shadow-sm border border-slate-200 relative overflow-x-auto" tabindex="0" role="region" aria-label="Tabla de medidas, se desplaza en horizontal">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <div>
                <h2 class="text-lg font-bold text-slate-900">Medidas candidatas para <span id="candidatas-medida">{a_orig}/{p_orig} R{l_orig}</span>, con precio de hoy</h2>
                <p class="text-xs text-slate-500">Medidas a la venta con menos de un ±3 % de diferencia de diámetro (referencia: <strong id="candidatas-diametro">{numero_es(d_orig, 1)} mm</strong>). Este cálculo compara solo el diámetro exterior: no acredita homologación ni validez para ITV. Verifica ficha técnica, índice de carga, código de velocidad y compatibilidad.</p>
            </div>
            <span class="text-xs bg-amber-50 text-amber-800 border border-amber-200 px-3 py-1 rounded-full font-semibold w-fit">Verificar ficha técnica</span>
        </div>
        <table class="w-full text-left text-sm">
            <thead>
                <tr class="border-b-2 border-slate-200 text-xs text-slate-500">
                    <th class="py-2 px-3 font-semibold">Medida</th>
                    <th class="py-2 px-3 font-semibold">Precio por neumático</th>
                    <th class="py-2 px-3 text-center font-semibold">Variación</th>
                    <th class="py-2 px-3 text-center font-semibold">Diámetro</th>
                    <th class="py-2 px-3 text-center font-semibold">Altura del coche</th>
                    <th class="py-2 px-3 text-center font-semibold">Ancho de llanta orientativo</th>
                    <th class="py-2 px-3 text-right font-semibold">Ver en la tienda <span class="block font-normal">(enlaces de afiliado)</span></th>
                </tr>
            </thead>
            <tbody id="candidatas-filas">{"".join(filas)}</tbody>
        </table>
    </div>
    """


PLANTILLA_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
    <!-- Google Analytics se carga únicamente después de aceptar analítica. -->
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>__PAGE_TITLE__</title>
    <meta name="description" content="__META_DESC__">
    <meta property="og:title" content="__PAGE_TITLE__">
    <meta property="og:description" content="__META_DESC__">
    <meta property="og:url" content="__CANONICAL_URL__">
    <meta property="og:type" content="website">
    <link rel="canonical" href="__CANONICAL_URL__">
    __ICONOS_MARCA__
    <meta name="robots" content="__ROBOTS_META__">
    __GOOGLE_SITE_VERIFICATION_TAG__
    <style>
        .autocalc-ad-sidebar { display: none; }
        .autocalc-ad-sidebar .adsbygoogle { min-width: 1px; }
        @media (min-width: 1520px) {
            .autocalc-ad-sidebar { display: block; position: fixed; top: 170px; width: 150px; max-height: calc(100vh - 190px); overflow: auto; z-index: 20; }
            .autocalc-ad-sidebar-left { left: calc(50% - 512px - 160px); }
            .autocalc-ad-sidebar-right { right: calc(50% - 512px - 160px); }
        }
        @media print {
            .no-print, .autocalc-ad-slot { display: none !important; }
            body { background: #fff !important; }
        }

        /* AutoCalc industrial system: sober workshop palette, square geometry, clear controls. */
        :root {
            --ac-ink: #202a31;
            --ac-ink-soft: #34414a;
            --ac-steel: #e8ecef;
            --ac-steel-light: #f3f5f6;
            --ac-line: #c8d0d5;
            --ac-orange: #0ea5e9;
            --ac-orange-dark: #0369a1;
            --ac-paper: #efede5;
        }
        html { background: var(--ac-paper); }
        body {
            background: var(--ac-paper) !important;
            color: #27343b !important;
            font-family: Arial, Helvetica, sans-serif !important;
            letter-spacing: .005em;
        }
        main > div:first-child h1 {
            color: var(--ac-ink) !important;
            font-size: clamp(28px, 4.2vw, 48px) !important;
            line-height: .98 !important;
            letter-spacing: -.06em;
            font-weight: 900;
        }
        main h2, main h3 { letter-spacing: -.02em; }
        main > div:first-child p { color: #58656d !important; }
        main section > div.bg-white {
            border: 1px solid var(--ac-ink) !important;
            border-radius: 0 !important;
            box-shadow: 4px 4px 0 var(--ac-ink) !important;
        }
        main section .bg-slate-50.rounded-xl,
        main section .bg-slate-50.rounded-lg {
            background: var(--ac-steel-light) !important;
            border-color: #d2d9dd !important;
            border-radius: 0 !important;
        }
        main section h2, main section h3 { color: var(--ac-ink-soft); }
        main section input:not([type="checkbox"]):not([type="radio"]),
        main section select, main section textarea {
            border-color: #aeb9c0 !important;
            border-radius: 0 !important;
            background-color: #fff !important;
            color: #202a31 !important;
            box-shadow: inset 0 1px 2px rgb(32 42 49 / 4%);
        }
        main section input:focus,
        main section select:focus,
        main section textarea:focus {
            outline: 2px solid rgb(14 165 233 / 35%) !important;
            border-color: var(--ac-orange) !important;
        }
        main section button, main section a.inline-flex {
            border-radius: 0 !important;
            font-weight: 700;
        }
        main section table th {
            background: #e6eaed !important;
            color: var(--ac-ink) !important;
        }
        main section table td, main section table th { border-color: #cbd3d8 !important; }
        footer {
            background: var(--ac-ink) !important;
            border-top: 4px solid var(--ac-orange);
        }
        #cookie-banner { background: rgb(32 42 49 / 97%) !important; }
        a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {
            outline: 3px solid #0ea5e9 !important;
            outline-offset: 2px;
        }
        @media (max-width: 640px) {
            main section > div.bg-white { border-radius: 0 !important; }
        }

        /* Global component pass: target the actual Tailwind utility markup used across calculators. */
        main [class*="rounded"] { border-radius: 0 !important; }
        main [class~="shadow"], main [class~="shadow-sm"], main [class~="shadow-md"], main [class~="shadow-lg"] { box-shadow: none !important; }
        main [class~="bg-white"] {
            background-color: #fffef9 !important;
            border-color: #d5d2c7 !important;
        }
        main [class~="bg-slate-50"],
        main [class~="bg-gray-50"] { background-color: #edf0f2 !important; }
        main [class~="bg-slate-100"],
        main [class~="bg-gray-100"] { background-color: #e4e8eb !important; }
        main [class~="bg-slate-200"],
        main [class~="bg-gray-200"] { background-color: #d7dde1 !important; }
        main [class~="border-slate-100"],
        main [class~="border-slate-200"],
        main [class~="border-gray-200"] { border-color: #c5cdd2 !important; }
        main [class~="text-slate-900"],
        main [class~="text-gray-900"] { color: #202a31 !important; }
        main [class~="text-slate-700"],
        main [class~="text-slate-600"],
        main [class~="text-gray-700"],
        main [class~="text-gray-600"] { color: #4a5962 !important; }
        main input:not([type="checkbox"]):not([type="radio"]),
        main select, main textarea {
            border-radius: 0 !important;
            border-color: #aeb9c0 !important;
            box-shadow: inset 0 1px 2px rgb(32 42 49 / 5%) !important;
        }
        main button, main a[role="button"] { border-radius: 0 !important; }
        main [class~="bg-emerald-50"],
        main [class~="bg-green-50"] {
            background-color: #e5f1eb !important;
            border-color: #8eb6a0 !important;
        }
        main [class*="text-emerald-"],
        main [class*="text-green-"] { color: #235a3d !important; }
        main [class~="bg-amber-50"] { background-color: #f7eee3 !important; }
        main [class~="text-amber-800"] { color: #8a431d !important; }
        main [class~="bg-blue-50"] { background-color: #e8eef2 !important; }
        @media (max-width: 640px) {
            main [class*="rounded"] { border-radius: 0 !important; }
            /* Con menos de 16 px, el iPhone amplía la página al tocar un campo. */
            main input[class~="text-xs"], main select[class~="text-xs"],
            main input[class~="text-sm"], main select[class~="text-sm"] { font-size: 16px !important; }
        }
        main [class~="text-slate-500"], main [class~="text-slate-400"] { color: #505c66 !important; }
        main .bg-slate-800 [class~="text-slate-400"], main .bg-slate-900 [class~="text-slate-400"] { color: #cbd5e1 !important; }
        main [class~="text-xs"] { font-size: .8125rem; line-height: 1.2rem; }
        main [class~="text-[11px]"] { font-size: .75rem; }
    </style>
    __ADSENSE_HEAD__
    <script type="application/ld+json">
    __SCHEMA_JSON__
    </script>
<style id="ac-estilo-app">__ESTILO_APP__</style>
    <!-- Al final: las clases mandan sobre los estilos de arriba, como con la versión anterior. -->
    __HOJA_ESTILOS__
</head>
<body class="bg-slate-50 text-slate-800 font-sans min-h-screen flex flex-col">

    <a class="ac-saltar" href="#contenido">Saltar al contenido</a>
    <header class="ac-topbar no-print">
        __BOTON_MENU__
        <a href="/" class="ac-marca-enlace" aria-label="__SITE_NAME__, inicio">
            __LOGO_CABECERA__
            <span class="ac-marca">__SITE_NAME__</span>
            <span class="ac-lema">Portal técnico del motor</span>
        </a>
        <div class="ac-acciones">
            __BOTON_COMPARTIR__
            <button type="button" onclick="window.print()" class="ac-boton principal">Guardar PDF</button>
        </div>
    </header>

    __TIRA_CALCULADORAS__

    <div id="ac-shell" class="ac-shell">
    __MENU_LATERAL__
    <div class="ac-velo" aria-hidden="true"></div>
    <div class="ac-contenido">
    <div class="ac-cuerpo">

    <main id="contenido" class="max-w-5xl mx-auto py-6 flex-grow w-full">

        <div class="mb-6">
            <h1 class="text-2xl sm:text-3xl font-extrabold text-slate-900">__H1_TITLE__</h1>
            <p class="text-sm text-slate-600 mt-1">__HERO_SUBTITLE__</p>
        </div>

        <!-- «Mi coche»: datos guardados en el navegador (src/mi_coche.py) -->
__SECCION_MI_COCHE__
        <!-- ==================== SECCIÓN 1: NEUMÁTICOS, EQUIVALENCIAS ITV Y OFFSET ET ==================== -->
        <section id="sec-itv" class="space-y-6">
            <!--calc:itv-->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5 pb-4 border-b border-slate-100 no-print">
                    <label for="preset-coche" class="text-xs font-semibold text-slate-600">Autocompletar medida de serie por vehículo:</label>
                    <select id="preset-coche" onchange="aplicarPresetCoche()" class="p-2 border rounded-lg text-xs bg-slate-50 font-medium text-slate-800 w-full sm:w-80">
                        <option value="">— Seleccionar modelo rápido —</option>
                        <option value="205,55,16,225,45,17">Seat León / VW Golf / Toyota Corolla (205/55 R16)</option>
                        <option value="225,45,17,225,40,18">Seat León FR / Golf GTI / Audi A3 (225/45 R17)</option>
                        <option value="195,65,15,205,55,16">Seat León I-II / Skoda Octavia / Golf IV (195/65 R15)</option>
                        <option value="185,65,15,195,60,15">Dacia Sandero / Renault Clio / Nissan Primera (185/65 R15)</option>
                        <option value="175,65,14,185,60,14">Opel Corsa C / Ford Fiesta / Peugeot 206 (175/65 R14)</option>
                        <option value="215,60,17,225,55,17">Nissan Qashqai / Dacia Duster (215/60 R17)</option>
                        <option value="235,55,18,245,50,18">VW Tiguan / Kia Sportage / Toyota RAV4 (235/55 R18)</option>
                        <option value="205,65,16,215,60,16">VW Transporter / Mercedes Vito / Trafic (205/65 R16)</option>
                    </select>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div class="bg-slate-50 p-4 rounded-xl border border-slate-200">
                        <h2 class="font-bold text-xs text-slate-700 mb-3">1A. Neumático original (en ficha técnica ITV)</h2>
                        <div class="grid grid-cols-3 gap-3 mb-3">
                            <div>
                                <label for="ancho1" class="block text-xs text-slate-500 mb-1">Ancho (mm)</label>
                                <input type="number" inputmode="decimal" id="ancho1" value="__VAL_A1__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                            <div>
                                <label for="perfil1" class="block text-xs text-slate-500 mb-1">Perfil (%)</label>
                                <input type="number" inputmode="decimal" id="perfil1" value="__VAL_P1__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                            <div>
                                <label for="llanta1" class="block text-xs text-slate-500 mb-1">Llanta (pulg.)</label>
                                <input type="number" inputmode="decimal" id="llanta1" value="__VAL_L1__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                        </div>
                        <div class="grid grid-cols-2 gap-3 pt-2 border-t border-slate-200/80">
                            <div>
                                <label for="carga1" class="block text-xs text-slate-500 mb-1">Índice de carga</label>
                                <input type="number" inputmode="decimal" id="carga1" value="91" min="60" max="125" oninput="calcularITV()" class="w-full p-1.5 border rounded-lg text-center text-xs font-semibold">
                            </div>
                            <div>
                                <label for="vel1" class="block text-xs text-slate-500 mb-1">Cód. velocidad</label>
                                <select id="vel1" onchange="calcularITV()" class="w-full p-1.5 border rounded-lg text-center text-xs font-semibold bg-white">
                                    <option value="100">J (100 km/h)</option>
                                    <option value="110">K (110 km/h)</option>
                                    <option value="120">L (120 km/h)</option>
                                    <option value="130">M (130 km/h)</option>
                                    <option value="140">N (140 km/h)</option>
                                    <option value="150">P (150 km/h)</option>
                                    <option value="160">Q (160 km/h)</option>
                                    <option value="170">R (170 km/h)</option>
                                    <option value="180">S (180 km/h)</option>
                                    <option value="190">T (190 km/h)</option>
                                    <option value="200">U (200 km/h)</option>
                                    <option value="210">H (210 km/h)</option>
                                    <option value="240" selected>V (240 km/h)</option>
                                    <option value="270">W (270 km/h)</option>
                                    <option value="300">Y (300 km/h)</option>
                                </select>
                            </div>
                        </div>
                    </div>

                    <div class="bg-slate-50 p-4 rounded-xl border border-slate-200">
                        <h2 class="font-bold text-xs text-slate-700 mb-3">Neumático nuevo a comprobar</h2>
                        <div class="grid grid-cols-3 gap-3 mb-3">
                            <div>
                                <label for="ancho2" class="block text-xs text-slate-500 mb-1">Ancho (mm)</label>
                                <input type="number" inputmode="decimal" id="ancho2" value="__VAL_A2__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                            <div>
                                <label for="perfil2" class="block text-xs text-slate-500 mb-1">Perfil (%)</label>
                                <input type="number" inputmode="decimal" id="perfil2" value="__VAL_P2__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                            <div>
                                <label for="llanta2" class="block text-xs text-slate-500 mb-1">Llanta (pulg.)</label>
                                <input type="number" inputmode="decimal" id="llanta2" value="__VAL_L2__" oninput="calcularITV()" class="w-full p-2 border rounded-lg text-center font-bold text-slate-900">
                            </div>
                        </div>
                        <div class="grid grid-cols-2 gap-3 pt-2 border-t border-slate-200/80">
                            <div>
                                <label for="carga2" class="block text-xs text-slate-500 mb-1">Índice de carga</label>
                                <input type="number" inputmode="decimal" id="carga2" value="91" min="60" max="125" oninput="calcularITV()" class="w-full p-1.5 border rounded-lg text-center text-xs font-semibold">
                            </div>
                            <div>
                                <label for="vel2" class="block text-xs text-slate-500 mb-1">Cód. velocidad</label>
                                <select id="vel2" onchange="calcularITV()" class="w-full p-1.5 border rounded-lg text-center text-xs font-semibold bg-white">
                                    <option value="100">J (100 km/h)</option>
                                    <option value="110">K (110 km/h)</option>
                                    <option value="120">L (120 km/h)</option>
                                    <option value="130">M (130 km/h)</option>
                                    <option value="140">N (140 km/h)</option>
                                    <option value="150">P (150 km/h)</option>
                                    <option value="160">Q (160 km/h)</option>
                                    <option value="170">R (170 km/h)</option>
                                    <option value="180">S (180 km/h)</option>
                                    <option value="190">T (190 km/h)</option>
                                    <option value="200">U (200 km/h)</option>
                                    <option value="210">H (210 km/h)</option>
                                    <option value="240">V (240 km/h)</option>
                                    <option value="270" selected>W (270 km/h)</option>
                                    <option value="300">Y (300 km/h)</option>
                                </select>
                            </div>
                        </div>
                    </div>
                </div>

                <div id="res-itv" class="mt-6 p-5 rounded-xl border"></div>
                <div id="precios-neumaticos" class="mt-4 no-print"></div>

                <div class="mt-6 bg-slate-50 p-4 rounded-xl border border-slate-200">
                    <div class="flex items-center justify-between mb-2">
                        <h3 class="text-xs font-bold text-slate-700">Comparación visual a escala (diámetro lateral y huella de pisada)</h3>
                        <div class="flex gap-4 text-xs">
                            <span class="flex items-center gap-1"><span class="w-3 h-3 inline-block rounded-full bg-slate-700"></span> Original</span>
                            <span class="flex items-center gap-1"><span class="w-3 h-3 inline-block rounded-full bg-amber-500"></span> Nueva medida</span>
                        </div>
                    </div>
                    <div id="svg-comparador" class="w-full flex justify-center py-2"></div>
                </div>
            </div>
            <!--/calc:itv-->

            <!--calc:et-->
            <!-- 1B. Calculadora de ET (Offset) de llanta, ancho de vías y separadores -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold text-slate-900 mb-1">1B. Calculadora de desplazamiento de llanta (ET / Offset) y ancho de vías ITV</h2>
                <p class="text-xs text-slate-500 mb-4">Estima cómo cambia la holgura interior, la salida hacia la aleta y el ancho de vías al cambiar de llanta u offset (ET). Los ±30 mm son solo una referencia inicial: el cálculo no determina por sí solo si la modificación constituye una reforma legalizable.</p>
                <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div>
                        <label for="et-j1" class="block text-xs text-slate-600 mb-1">Ancho llanta orig. (pulg.)</label>
                        <input type="number" inputmode="decimal" step="0.5" id="et-j1" value="6.5" oninput="calcularET()" class="w-full p-2 border rounded-lg font-bold text-center">
                    </div>
                    <div>
                        <label for="et-off1" class="block text-xs text-slate-600 mb-1">ET original (mm)</label>
                        <input type="number" inputmode="decimal" id="et-off1" value="45" oninput="calcularET()" class="w-full p-2 border rounded-lg font-bold text-center">
                    </div>
                    <div>
                        <label for="et-j2" class="block text-xs text-slate-600 mb-1">Ancho llanta nueva (pulg.)</label>
                        <input type="number" inputmode="decimal" step="0.5" id="et-j2" value="7.5" oninput="calcularET()" class="w-full p-2 border rounded-lg font-bold text-center">
                    </div>
                    <div>
                        <label for="et-off2" class="block text-xs text-slate-600 mb-1">ET nuevo (mm)</label>
                        <input type="number" inputmode="decimal" id="et-off2" value="35" oninput="calcularET()" class="w-full p-2 border rounded-lg font-bold text-center">
                    </div>
                </div>
                <div id="res-et" class="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200"></div>
            </div>
            <!--/calc:et-->

            <!--calc:indices-->
            <!-- 1C. Tablas de referencia de índice de carga y velocidad -->
            <details class="bg-white p-5 rounded-2xl shadow-sm border border-slate-200 text-xs">
                <summary class="font-bold text-sm text-slate-900 cursor-pointer">Ver tablas oficiales de índices de carga (kg) y códigos de velocidad ITV</summary>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4 pt-4 border-t border-slate-100">
                    <div>
                        <h4 class="font-bold text-slate-800 mb-2">Equivalencia de índices de carga más comunes</h4>
                        <div class="grid grid-cols-3 gap-1.5 text-slate-600">
                            <div class="p-1.5 bg-slate-50 rounded"><strong>75:</strong> 387 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>82:</strong> 475 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>84:</strong> 500 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>86:</strong> 530 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>88:</strong> 560 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>91:</strong> 615 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>92:</strong> 630 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>94:</strong> 670 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>95:</strong> 690 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>97:</strong> 730 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>99:</strong> 775 kg</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>103:</strong> 875 kg</div>
                        </div>
                    </div>
                    <div>
                        <h4 class="font-bold text-slate-800 mb-2">Códigos de velocidad máxima</h4>
                        <div class="grid grid-cols-3 gap-1.5 text-slate-600">
                            <div class="p-1.5 bg-slate-50 rounded"><strong>Q:</strong> 160 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>R:</strong> 170 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>S:</strong> 180 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>T:</strong> 190 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>H:</strong> 210 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>V:</strong> 240 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>W:</strong> 270 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>Y:</strong> 300 km/h</div>
                            <div class="p-1.5 bg-slate-50 rounded"><strong>ZR:</strong> >240 km/h</div>
                        </div>
                    </div>
                </div>
            </details>
            <!--/calc:indices-->
            __TIENDAS_ITV__
        </section>

        <!-- ==================== SECCIÓN 2: VIAJES, CONSUMO REAL L/100KM Y GASOLINERAS EN VIVO ==================== -->
        <section id="sec-consumo" class="space-y-6 hidden">
            <!--calc:viaje-->
            <!-- 2A. Coste de viaje completo (con peajes, desgaste y tiempo) -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">2A. Calculadora de coste de viaje, peajes, desgaste y tiempo</h2>
                <p class="text-xs text-slate-500 mb-4">Estima combustible, peajes, tiempo teórico y un coste adicional editable por kilómetro para desgaste y mantenimiento. La cifra por kilómetro es una hipótesis que puedes ajustar, no una tarifa universal ni una factura.</p>
                <p class="text-sm text-slate-700 mb-4"><a class="ac-enlace" href="/mapa-trafico.html#ruta">Calcula la ruta en el mapa</a>: pon origen y destino y te damos los kilómetros, dónde repostar y qué hay en el camino.</p>
                <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
                    <div>
                        <label for="km-viaje" class="block text-xs font-medium text-slate-600 mb-1">Distancia (km)</label>
                        <input type="number" inputmode="decimal" id="km-viaje" value="__VAL_KM__" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div class="col-span-2 sm:col-span-1 md:col-span-2">
                        <label for="comb-viaje" class="block text-xs font-medium text-slate-600 mb-1">Combustible</label>
                        <select id="comb-viaje" onchange="elegirCombustibleViaje()" class="w-full p-2 border rounded-lg font-bold bg-white text-sm">__OPCIONES_COMBUSTIBLE_VIAJE__</select>
                    </div>
                    <div>
                        <label for="litros-100" class="block text-xs font-medium text-slate-600 mb-1">Consumo (<span data-unidad="viaje">L</span>/100)</label>
                        <input type="number" inputmode="decimal" step="0.1" id="litros-100" value="__VAL_L100__" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="precio-litro" class="block text-xs font-medium text-slate-600 mb-1">Precio (€/<span data-unidad="viaje">L</span>)</label>
                        <input type="number" inputmode="decimal" step="0.001" id="precio-litro" value="__PRECIO_GASOLINA__" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="peajes-viaje" class="block text-xs font-medium text-slate-600 mb-1">Peajes (€)</label>
                        <input type="number" inputmode="decimal" step="0.5" id="peajes-viaje" value="0" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="vel-viaje" class="block text-xs font-medium text-slate-600 mb-1">Vel. media (km/h)</label>
                        <input type="number" inputmode="decimal" id="vel-viaje" value="105" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="ocupantes" class="block text-xs font-medium text-slate-600 mb-1">Ocupantes</label>
                        <input type="number" inputmode="decimal" id="ocupantes" value="2" min="1" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                        <div>
                            <label for="coste-desgaste-km" class="block text-xs font-medium text-slate-600 mb-1">Desgaste y mantenimiento estimado (€/km)</label>
                            <input type="number" inputmode="decimal" id="coste-desgaste-km" value="0.06" min="0" max="10" step="0.01" oninput="calcularConsumo()" class="w-full p-2 border rounded-lg font-bold">
                        </div>
                </div>
                __NOTA_PRECIO_VIAJE__
                <div id="res-consumo" class="mt-5 p-4 rounded-xl bg-slate-50 border border-slate-200"></div>
                <div class="ac-nota no-print"><p><strong>Antes de un viaje largo</strong>, mira la presión en frío, también la de la rueda de repuesto.</p><div><a href="https://www.amazon.es/s?k=compresor+aire+portatil+coche&tag=__AMAZON_TAG__" id="nota-compresor" target="_blank" rel="nofollow sponsored">Compresores portátiles en Amazon →</a><a href="https://www.norauto.es/e/cita-taller.html" id="nota-revision" target="_blank" rel="nofollow sponsored">Revisión en Norauto →</a></div></div>
            </div>
            <!--/calc:viaje-->

            <!--calc:consumo-->
            <!-- 2B. Calculadora inversa: averigua el consumo real de tu coche (L/100 km) -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">2B. Calculadora de consumo real de tu coche (depósito lleno)</h2>
                <p class="text-xs text-slate-500 mb-4">Para medir el consumo real, llena el depósito en condiciones similares, reinicia el cuentakilómetros parcial y vuelve a llenar en el siguiente repostaje. Introduce los litros repuestos y la distancia recorrida. La diferencia frente al ordenador depende del vehículo y del uso; no hay un porcentaje de error universal.</p>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                        <label for="real-litros" class="block text-xs font-medium text-slate-600 mb-1"><span data-unidad-larga="viaje">Litros</span> repostados</label>
                        <input type="number" inputmode="decimal" step="0.1" id="real-litros" value="42.5" oninput="calcularConsumoReal()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="real-km" class="block text-xs font-medium text-slate-600 mb-1">Kilómetros recorridos (km)</label>
                        <input type="number" inputmode="decimal" id="real-km" value="740" oninput="calcularConsumoReal()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="real-precio" class="block text-xs font-medium text-slate-600 mb-1">Precio pagado (€/<span data-unidad="viaje">L</span>)</label>
                        <input type="number" inputmode="decimal" step="0.001" id="real-precio" value="__PRECIO_GASOLINA__" oninput="calcularConsumoReal()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                </div>
                <div id="res-consumo-real" class="mt-4 p-4 rounded-xl bg-emerald-50 border border-emerald-200"></div>
            </div>
            <!--/calc:consumo-->

            <!-- 2C. Gasolineras en directo, con descuentos (src/carburantes.py) -->
            <!--calc:gasolineras-->
__SECCION_GASOLINERAS__            <!--/calc:gasolineras-->
            __TIENDAS_CONSUMO__
        </section>

        <!-- ==================== SECCIÓN 3: COMPARADOR TOTAL (GASOLINA VS DIÉSEL VS HÍBRIDO VS GLP) ==================== -->
        <section id="sec-amortizacion" class="space-y-6 hidden">
            <!--calc:motor-->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">3. Comparador de coste de uso: ¿gasolina, diésel, híbrido, eléctrico, gas o hidrógeno?</h2>
                <p class="text-xs text-slate-500 mb-4">Compara gasto anual en combustible y mantenimiento junto al sobreprecio de compra. Los consumos son ejemplos: pon los de cada coche. Un híbrido se calcula con su combustible y su consumo. Es una simulación: no incluye depreciación, valor de reventa, seguros, financiación, impuestos, averías ni otros costes salvo que los incorpores al mantenimiento.</p>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
                    <div>
                        <label for="km-anual" class="block text-xs font-medium text-slate-600 mb-1">Kilómetros recorridos al año</label>
                        <input type="number" inputmode="decimal" id="km-anual" value="15000" oninput="calcularAmortizacion()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dif-precio" class="block text-xs font-medium text-slate-600 mb-1">Sobreprecio de compra Opción B (€)</label>
                        <input type="number" inputmode="decimal" id="dif-precio" value="2500" oninput="calcularAmortizacion()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="anios-uso" class="block text-xs font-medium text-slate-600 mb-1">Años que mantendrás el coche</label>
                        <input type="number" inputmode="decimal" id="anios-uso" value="8" min="1" max="25" oninput="calcularAmortizacion()" class="w-full p-2.5 border rounded-lg font-bold">
                    </div>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div class="bg-slate-50 p-4 rounded-xl border">
                        <h3 class="font-bold text-sm mb-2 text-slate-800">Vehículo A</h3>
                        <label for="comb-a" class="block text-xs text-slate-600">Combustible</label>
                        <select id="comb-a" onchange="elegirCombustibleComparador('a')" class="w-full p-2 mb-2 border rounded-lg font-semibold bg-white text-sm">__OPCIONES_COMBUSTIBLE_A__</select>
                        <div class="grid grid-cols-3 gap-2">
                            <div>
                                <label for="cons-a" class="block text-xs text-slate-600"><span data-unidad="a">L</span>/100 km</label>
                                <input type="number" inputmode="decimal" step="0.1" id="cons-a" value="6.8" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                            <div>
                                <label for="prec-a" class="block text-xs text-slate-600">Precio (€/<span data-unidad="a">L</span>)</label>
                                <input type="number" inputmode="decimal" step="0.001" id="prec-a" value="__PRECIO_GASOLINA__" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                            <div>
                                <label for="mant-a" class="block text-xs text-slate-600">Mantenim./año (€)</label>
                                <input type="number" inputmode="decimal" id="mant-a" value="220" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                        </div>
                    </div>
                    <div class="bg-slate-50 p-4 rounded-xl border">
                        <h3 class="font-bold text-sm mb-2 text-slate-800">Vehículo B</h3>
                        <label for="comb-b" class="block text-xs text-slate-600">Combustible</label>
                        <select id="comb-b" onchange="elegirCombustibleComparador('b')" class="w-full p-2 mb-2 border rounded-lg font-semibold bg-white text-sm">__OPCIONES_COMBUSTIBLE_B__</select>
                        <div class="grid grid-cols-3 gap-2">
                            <div>
                                <label for="cons-b" class="block text-xs text-slate-600"><span data-unidad="b">L</span>/100 km</label>
                                <input type="number" inputmode="decimal" step="0.1" id="cons-b" value="4.7" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                            <div>
                                <label for="prec-b" class="block text-xs text-slate-600">Precio (€/<span data-unidad="b">L</span>)</label>
                                <input type="number" inputmode="decimal" step="0.001" id="prec-b" value="__PRECIO_GASOLEO__" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                            <div>
                                <label for="mant-b" class="block text-xs text-slate-600">Mantenim./año (€)</label>
                                <input type="number" inputmode="decimal" id="mant-b" value="260" oninput="calcularAmortizacion()" class="w-full p-2 border rounded-lg font-semibold">
                            </div>
                        </div>
                    </div>
                </div>
                __NOTA_PRECIO_COMPARADOR__
                <div id="res-amortizacion" class="mt-6 p-5 rounded-xl bg-slate-50 border border-slate-200"></div>
                <div class="ac-nota no-print"><p><strong>¿Miras uno de segunda mano?</strong> Conéctale un lector OBD2 antes de pagar: enseña averías guardadas que no siempre encienden un testigo. <a class="ac-enlace" href="/guias/leer-codigo-averia-obd2.html">Cómo se usa</a>.</p><div><a href="https://www.amazon.es/s?k=lector+obd2+coche&tag=__AMAZON_TAG__" id="nota-obd" target="_blank" rel="nofollow sponsored">Lectores OBD2 en Amazon →</a></div></div>
            </div>
            <!--/calc:motor-->
            __TIENDAS_AMORTIZACION__
        </section>

        <!-- ==================== SECCIÓN 4: MATRÍCULAS ESPAÑOLAS, CABALLOS FISCALES (CVF) Y DGT ==================== -->
        <section id="sec-dgt" class="space-y-6 hidden">
            <!--calc:matricula-->
            <!-- 4A. Datador de matrículas españolas (mes/año, antigüedad y periodicidad ITV) -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">4A. Calculadora de fecha de matriculación por matrícula, edad y próxima ITV</h2>
                <p class="text-xs text-slate-500 mb-4">La matrícula ordinaria española permite estimar cuándo se asignó esa combinación desde el año 2000, pero no confirma la primera matriculación del vehículo. Si fue rematriculado o importado, la placa actual no sirve para calcular su antigüedad original ni su distintivo ambiental.</p>
                <div class="flex flex-col sm:flex-row items-center gap-4">
                    <div class="flex items-center border-2 border-slate-900 rounded-xl overflow-hidden bg-white shadow-sm w-64 h-14 shrink-0">
                        <div class="bg-blue-700 text-white h-full px-2.5 flex flex-col justify-center items-center text-[11px] font-bold">
                            <span>★★★</span>
                            <span>E</span>
                        </div>
                        <input type="text" id="mat-num" value="" maxlength="4" inputmode="numeric" class="w-24 text-center text-2xl font-mono font-extrabold tracking-wider outline-none" placeholder="0000" aria-label="Números de matrícula">
                        <input type="text" id="mat-letras" value="" maxlength="3" oninput="calcularMatricula()" class="w-24 text-center text-2xl font-mono font-extrabold tracking-widest uppercase outline-none text-amber-800" placeholder="BBB" aria-label="Letras de matrícula">
                    </div>
                    <button onclick="calcularMatricula()" class="bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs px-5 py-3.5 rounded-xl transition">Consultar matrícula</button>
                </div>
                    <label class="flex items-start gap-2 text-sm text-slate-700 mt-3"><input id="mat-rematriculado" type="checkbox" class="mt-1" onchange="calcularMatricula()"> <span>Mi vehículo fue rematriculado o importado; la placa actual no corresponde a su primera matriculación.</span></label>
                    <p class="text-xs text-slate-500 mt-2">Para conocer la fecha original y la etiqueta ambiental, consulta la documentación o la DGT. <a class="underline font-semibold" href="https://sede.dgt.gob.es/es/vehiculos/informe-de-vehiculo/" target="_blank" rel="noopener noreferrer">Solicitar informe oficial del vehículo</a> · <a class="underline font-semibold" href="https://www.dgt.es/nuestros-servicios/tu-vehiculo/tus-vehiculos/distintivo-ambiental/" target="_blank" rel="noopener noreferrer">Consultar distintivo DGT</a></p>
                <div id="res-matricula" class="mt-5 p-4 rounded-xl bg-slate-50 border border-slate-200"></div>
                <div class="ac-nota no-print"><p><strong>¿Llevas la baliza V16 conectada?</strong> Es obligatoria desde el 1 de enero de 2026. Comprueba que el modelo está en la lista de la DGT.</p><div><a href="https://www.amazon.es/s?k=baliza+v16+conectada+dgt+3.0&tag=__AMAZON_TAG__" id="nota-v16" target="_blank" rel="nofollow sponsored">Balizas V16 en Amazon →</a></div></div>
            </div>
            <!--/calc:matricula-->

            <!--calc:cvf-->
            <!-- 4B. Calculadora oficial BOE de caballos fiscales (CVF), IVTM, etiqueta DGT y CO2 -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">4B. Calculadora de caballos fiscales (CVF), etiqueta DGT e impuestos (IVTM y CO₂)</h2>
                <p class="text-xs text-slate-500 mb-4">Calcula la potencia fiscal con la fórmula del Anexo V del Reglamento General de Vehículos y obtiene una orientación inicial sobre el distintivo ambiental y el impuesto de matriculación. El IVTM depende del ayuntamiento: mostramos el tramo de potencia fiscal, no una cuota municipal.</p>
                <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
                    <div>
                        <label for="dgt-motor" class="block text-xs font-medium text-slate-600 mb-1">Motorización</label>
                        <select id="dgt-motor" onchange="calcularDGT()" class="w-full p-2 border rounded-lg font-bold bg-white text-xs">
                            <option value="gasolina">Gasolina</option>
                            <option value="diesel" selected>Diésel</option>
                            <option value="hibrido">Híbrido no enchufable / GLP (posible ECO)</option>
                            <option value="electrico">Eléctrico puro</option>
                            <option value="phev">Híbrido enchufable (PHEV)</option>
                        </select>
                    </div>
                    <div>
                        <label for="dgt-territorio" class="block text-xs font-medium text-slate-600 mb-1">Territorio fiscal</label>
                        <select id="dgt-territorio" onchange="calcularDGT()" class="w-full p-2 border rounded-lg font-bold bg-white text-xs">
                            <option value="peninsula" selected>Península (tipo estatal)</option>
__OPCIONES_IEDMT__
                            <option value="canarias">Canarias</option>
                            <option value="ceuta">Ceuta / Melilla</option>
                            <option value="foral">País Vasco / Navarra (régimen foral)</option>
                        </select>
                    </div>
                    <div>
                        <label for="dgt-anio" class="block text-xs font-medium text-slate-600 mb-1">Año 1.ª matr.</label>
                        <input type="number" inputmode="decimal" id="dgt-anio" value="2015" min="1980" max="2100" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dgt-cc" class="block text-xs font-medium text-slate-600 mb-1">Cilindrada térmica (cm³)</label>
                        <input type="number" inputmode="decimal" id="dgt-cc" value="1968" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dgt-cil" class="block text-xs font-medium text-slate-600 mb-1">Cilindros térmicos</label>
                        <input type="number" inputmode="decimal" id="dgt-cil" value="4" min="1" max="16" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dgt-kw" class="block text-xs font-medium text-slate-600 mb-1">Potencia efectiva eléctrica (kW, BEV)</label>
                        <input type="number" inputmode="decimal" id="dgt-kw" value="100" min="0.1" max="3000" step="0.1" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dgt-co2" class="block text-xs font-medium text-slate-600 mb-1">CO₂ (g/km)</label>
                        <input type="number" inputmode="decimal" id="dgt-co2" value="119" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                    <div>
                        <label for="dgt-base" class="block text-xs font-medium text-slate-600 mb-1">Base imponible estimada (€)</label>
                        <input type="number" inputmode="decimal" id="dgt-base" value="22000" oninput="calcularDGT()" class="w-full p-2 border rounded-lg font-bold">
                    </div>
                </div>
                <div id="res-dgt" class="mt-5 p-4 rounded-xl bg-slate-50 border border-slate-200"></div>
                <p class="mt-3 text-xs leading-relaxed text-slate-500">Orientativo, no una liquidación oficial. La etiqueta DGT no se confirma solo con año y combustible. Consulta el distintivo por matrícula en <a href="https://www.dgt.es/nuestros-servicios/tu-vehiculo/tus-vehiculos/distintivo-ambiental/" target="_blank" rel="noopener noreferrer" class="underline font-semibold">la web oficial de la DGT</a>. El CVF térmico usa la fórmula convencional de cuatro tiempos; para BEV debe introducirse la potencia efectiva oficial homologada (no necesariamente la potencia comercial). Para PHEV no inferimos el CVF con datos parciales. El IEDMT usa tipos generales del territorio elegido y no contempla incrementos autonómicos, epígrafes especiales ni exenciones: confirma el supuesto en la <a href="https://sede.agenciatributaria.gob.es/Sede/vehiculos-embarcaciones/primera-matriculacion-medios-transporte/son-tipos-impuesto-aplicar-caso/tipos-impositivos.html" target="_blank" rel="noopener noreferrer" class="underline font-semibold">Agencia Tributaria</a>. El IVTM final depende de la ordenanza y bonificaciones municipales.</p>
            </div>
            <!--/calc:cvf-->
            __BLOQUE_ITP__
            __TIENDAS_DGT__
        </section>

        <!-- ==================== SECCIÓN 5: CHECKLIST PRE-ITV Y BUSCADOR DE CÓDIGOS OBD2 ==================== -->
        <section id="sec-preitv" class="space-y-6 hidden">
            <!--calc:obd-->
            <!-- 5A. Buscador de códigos de avería OBD2 frecuentes en rechazo ITV -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">5A. Consulta rápida de códigos de fallo OBD2 frecuentes</h2>
                <p class="text-xs text-slate-500 mb-4">La lectura OBD se aplica según la categoría del vehículo y el procedimiento de inspección vigente. Algunos defectos relacionados con emisiones, el testigo MIL o los resultados de la lectura pueden afectar la ITV; el resultado depende del vehículo, del defecto detectado y del manual aplicable. Selecciona un código frecuente para consultar una posible causa:</p>
                <select id="obd-select" aria-label="Código de avería" onchange="mostrarFalloOBD()" class="w-full p-3 border rounded-xl font-bold text-sm bg-slate-50">
                    <option value="P0401">P0401 — Caudal insuficiente en el sistema EGR</option>
                    <option value="P2002">P2002 — Eficiencia del filtro de partículas (DPF / FAP) por debajo del umbral</option>
                    <option value="P0420">P0420 — Eficiencia del sistema catalizador por debajo del umbral (Banco 1)</option>
                    <option value="P0101">P0101 — Rango/rendimiento del caudalímetro (sensor MAF)</option>
                    <option value="P0380">P0380 — Circuito de precalentamiento diésel</option>
                    <option value="P0135">P0135 — Circuito del calentador de la sonda lambda</option>
                    <option value="P0299">P0299 — Presión de sobrealimentación del turbocompresor baja (geometría o manguito)</option>
                </select>
                <div id="res-obd" class="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200"></div>
            </div>
            <!--/calc:obd-->

            <!--calc:checklist-->
            <!-- 5B. Checklist pre-ITV -->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">5B. Checklist interactivo de revisión pre-ITV en casa</h2>
                <p class="text-xs text-slate-500 mb-4">Repasa estos puntos antes de acudir a la estación ITV. Son comprobaciones preventivas y no garantizan el resultado de la inspección:</p>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">1. Dibujo de neumáticos (más de 1,6 mm) y medida admitida</span>
                            <span class="text-xs text-slate-500">Comprueba la medida en la ficha técnica y la compatibilidad; el ±3 % por sí solo no confirma una equivalencia ITV. Revisa también cortes, bultos y daños en los flancos.</span>
                        </div>
                    </label>
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">2. Alumbrado completo, altura de faros y luz de matrícula</span>
                            <span class="text-xs text-slate-500">Las ópticas opacas o las bombillas de matrícula fundidas son motivo constante de falta.</span>
                        </div>
                    </label>
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">3. Escobillas limpiaparabrisas y eyectores con líquido</span>
                            <span class="text-xs text-slate-500">Comprueba que barren sin dejar cortina de agua y que el depósito está lleno.</span>
                        </div>
                    </label>
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">4. Sin testigos de avería y mantenimiento preventivo</span>
                            <span class="text-xs text-slate-500">Si se enciende un testigo o hay códigos OBD, diagnostica la causa antes de la ITV. No fuerces regeneraciones ni mantengas un régimen elevado como receta universal: sigue el manual del fabricante y realiza únicamente el procedimiento adecuado para ese vehículo.</span>
                        </div>
                    </label>
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">5. Baliza V16 conectada homologada DGT 3.0 y chaleco</span>
                            <span class="text-xs text-slate-500">Equipamiento obligatorio de señalización de averías en carretera.</span>
                        </div>
                    </label>
                    <label class="flex items-start gap-3 p-3 bg-slate-50 rounded-xl border cursor-pointer hover:bg-slate-100 transition">
                        <input type="checkbox" class="chk-itv mt-1 w-4 h-4" onchange="evaluarChecklist()">
                        <div>
                            <span class="font-bold block text-slate-900">6. Cinturones de seguridad, claxon y cierre de puertas</span>
                            <span class="text-xs text-slate-500">Tira de todos los cinturones para comprobar el bloqueo automático.</span>
                        </div>
                    </label>
                </div>
                <div id="res-preitv" class="mt-4 p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm font-semibold text-amber-900"></div>
                <div class="ac-nota no-print"><p><strong>Escobillas y bombillas</strong> se cambian en casa en unos minutos. Hazlo antes de pasar la ITV.</p><div><a href="https://www.autodoc.es/search?keyword=escobillas" id="nota-escobillas" target="_blank" rel="nofollow sponsored">Escobillas en AUTODOC →</a><a href="https://www.amazon.es/s?k=juego+bombillas+coche&tag=__AMAZON_TAG__" id="nota-bombillas" target="_blank" rel="nofollow sponsored">Bombillas en Amazon →</a></div></div>
            </div>
            <!--/calc:checklist-->
            __TIENDAS_PREITV__
        </section>

        <!-- ==================== SECCIÓN 6: PIEZA DE DESGUACE O NUEVA (piezas y criterio en src/recambios.py) ==================== -->
        <section id="sec-desguace" class="space-y-6 hidden">
            <!--calc:desguace-->
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-lg font-bold mb-1 text-slate-900">6. ¿Pieza de desguace o nueva?</h2>
                <p class="text-xs text-slate-500 mb-4">Elige la pieza y quién la monta. Verás lo que pagas en total con cada una y lo que pierdes si la usada sale mala.</p>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                        <label for="rep-pieza" class="block text-xs font-medium text-slate-600 mb-1">Pieza</label>
                        <select id="rep-pieza" onchange="cargarPieza()" class="w-full p-2.5 border rounded-lg font-bold bg-white">
__OPCIONES_PIEZAS__
                        </select>
                    </div>
                    <div>
                        <label for="rep-montaje" class="block text-xs font-medium text-slate-600 mb-1">¿Quién la monta?</label>
                        <select id="rep-montaje" onchange="cambiarMontaje()" class="w-full p-2.5 border rounded-lg font-bold bg-white">
                            <option value="__TARIFA_INDEPENDIENTE__" selected>Taller independiente (__TARIFA_INDEPENDIENTE__ €/h)</option>
                            <option value="__TARIFA_OFICIAL__">Servicio oficial (__TARIFA_OFICIAL__ €/h)</option>
                            <option value="0">La monto yo</option>
                        </select>
                    </div>
                    <div id="rep-caja-usada">
                        <label for="rep-usada" class="block text-xs font-medium text-slate-600 mb-1">Precio de la usada, con envío (€)</label>
                        <input type="number" id="rep-usada" min="0" max="100000" step="1" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        <p class="text-xs text-slate-500 mt-1">Es un ejemplo: pon el precio que te den en el desguace.</p>
                    </div>
                    <div>
                        <label for="rep-nueva" class="block text-xs font-medium text-slate-600 mb-1">Precio de la nueva, con envío (€)</label>
                        <input type="number" id="rep-nueva" min="0" max="100000" step="1" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        <p id="rep-nueva-nota" class="text-xs text-slate-500 mt-1"></p>
                    </div>
                </div>

                <details class="mt-4 text-sm">
                    <summary class="cursor-pointer font-semibold text-slate-700">Ajustar horas, tarifa y otros gastos</summary>
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-3">
                        <div>
                            <label for="rep-horas" class="block text-xs font-medium text-slate-600 mb-1">Horas de taller</label>
                            <input type="number" id="rep-horas" min="0" max="100" step="0.1" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        </div>
                        <div>
                            <label for="rep-tarifa" class="block text-xs font-medium text-slate-600 mb-1">Tarifa (€/h)</label>
                            <input type="number" id="rep-tarifa" value="__TARIFA_INDEPENDIENTE__" min="0" max="1000" step="0.5" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        </div>
                        <div id="rep-caja-pintura">
                            <label for="rep-pintura" class="block text-xs font-medium text-slate-600 mb-1">Pintar la nueva (€)</label>
                            <input type="number" id="rep-pintura" min="0" max="100000" step="1" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        </div>
                        <div>
                            <label for="rep-comun" class="block text-xs font-medium text-slate-600 mb-1">Otros gastos<span id="rep-comun-texto"></span> (€)</label>
                            <input type="number" id="rep-comun" min="0" max="100000" step="1" inputmode="decimal" oninput="calcularDesguace()" class="w-full p-2.5 border rounded-lg font-bold">
                        </div>
                    </div>
                    <p class="mt-3 text-xs text-slate-500">Horas, pintura y otros gastos son ejemplos: cambian con el coche. La tarifa es la media que se cobró en España según el estudio de GiPA para Ganvam (junio de 2026); no aclara si incluye el IVA, así que pregúntalo en tu taller.</p>
                </details>

                <div id="res-desguace" class="mt-6 p-5 rounded-xl bg-slate-50 border border-slate-200"></div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs mt-4">
                    <a id="link-pieza-autodoc" href="https://www.autodoc.es/search?keyword=alternador" target="_blank" rel="nofollow sponsored" class="p-2.5 bg-orange-500 hover:bg-orange-600 text-slate-950 font-bold rounded-lg text-center transition">Ver la pieza nueva en AUTODOC →</a>
                    <a href="/pieza-desguace-o-nueva.html#zonas-desguaces" class="p-2.5 bg-slate-800 hover:bg-slate-700 text-white font-bold rounded-lg text-center transition">Desguaces del sur de Madrid y Toledo ↓</a>
                </div>
                <p class="mt-3 text-xs text-slate-600"><a class="underline" href="/guias/cuanto-cuestan-recambios-coche.html">Cuánto cuesta cada recambio y cómo leer el presupuesto del taller</a></p>

                <div class="mt-6 pt-5 border-t border-slate-200 text-sm text-slate-700">
                    <h3 class="font-bold text-slate-900 mb-2">Lo que dice la ley</h3>
                    <ul class="list-disc list-inside space-y-1">
                        <li><strong>Garantía de la usada:</strong> si la compras a un desguace o a otra empresa, tres años, o el plazo que pactéis, nunca menos de uno. Entre particulares no hay esa garantía.</li>
                        <li><strong>Garantía de la nueva:</strong> tres años.</li>
                        <li><strong>Garantía del taller:</strong> tres meses o 2.000 km, con piezas y mano de obra. Si la pieza la llevas tú, el taller no responde de ella.</li>
                        <li><strong>Usadas en el taller:</strong> necesitan tu conformidad por escrito y no pueden ir en frenos, suspensión ni dirección.</li>
                    </ul>
                    <p class="mt-2 text-xs text-slate-500">Fuentes: <a class="underline" href="https://www.boe.es/buscar/act.php?id=BOE-A-1986-18896" target="_blank" rel="noopener">Real Decreto 1457/1986, artículos 9 y 16</a>, y <a class="underline" href="https://www.boe.es/buscar/act.php?id=BOE-A-2007-20555" target="_blank" rel="noopener">Ley de Consumidores, artículo 120</a>.</p>
                </div>
            </div>
            <!--/calc:desguace-->
            __TIENDAS_DESGUACE__
        </section>

        __INLINE_AD_HTML__

        __TEXTO_CALCULADORA__
        __INDICE_CALCULADORAS__
        __BOLETIN__
        __NOVEDADES__

        <aside class="my-6 bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-xs leading-relaxed text-slate-800" aria-label="Transparencia sobre publicidad y afiliación">
            <p><strong>Publicidad y enlaces de afiliación.</strong> AutoCalc puede recibir una comisión cuando una compra se realiza mediante un enlace afiliado, sin coste adicional para el usuario. Comprueba el precio final, el envío, el montaje y las condiciones directamente en la tienda.</p>
            <p class="mt-1"><strong>Amazon:</strong> __AMAZON_DISCLOSURE__ Los enlaces con seguimiento se identifican como «Enlace de afiliado».</p>
            <p class="mt-1">__OTHER_AFFILIATE_DISCLOSURE__</p>
        </aside>

        <!-- TIENDAS ASOCIADAS: cada tarjeta indica en qué calculadoras aparece (data-solo).
             Norauto no sale en «Desguace o nuevo»: solo vende pieza nueva. -->
        <section class="mt-8 bg-gradient-to-br from-slate-900 to-slate-800 text-white p-6 rounded-2xl shadow-md no-print">
            <div class="mb-4">
                <h2 class="text-lg font-bold text-amber-400">Dónde comprarlo</h2>
                <p class="text-xs text-slate-300">Tiendas con las que tenemos acuerdo de afiliación: si compras desde aquí podemos cobrar una comisión, y a ti te cuesta lo mismo. Las mostramos según la calculadora que estés usando, no según lo que pagan.</p>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <a id="cta-norauto" data-solo="itv" href="__URL_NORAUTO_MEDIDA__" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-teal-300 font-semibold">Compra y montaje</span>
                        <h3 id="txt-cta-norauto" class="font-bold text-sm mt-1 text-white">Norauto · __VAL_A2__/__VAL_P2__ R__VAL_L2__ con montaje</h3>
                        <p class="text-xs text-slate-300 mt-1">Elige el neumático y pide cita en el centro que te venga mejor.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs py-2 rounded-lg">Ver neumáticos →</span>
                </a>
                <a id="cta-neumaticoses" data-solo="itv" href="__URL_NEUMATICOSES_MEDIDA__" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-sky-300 font-semibold">Solo el neumático</span>
                        <h3 id="txt-cta-neumaticoses" class="font-bold text-sm mt-1 text-white">Neumaticos.es · __VAL_A2__/__VAL_P2__ R__VAL_L2__</h3>
                        <p class="text-xs text-slate-300 mt-1">Marcas y precios de varios vendedores en tu medida.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-sky-700 hover:bg-sky-600 text-white font-bold text-xs py-2 rounded-lg">Ver neumáticos →</span>
                </a>
                <a id="cta-neumatico-orig" data-solo="itv" href="https://www.amazon.es/s?k=neumaticos+__VAL_A2__+__VAL_P2__+R__VAL_L2__&tag=__AMAZON_TAG__" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-amber-400 font-semibold">Envío a casa</span>
                        <h3 id="txt-cta-orig" class="font-bold text-sm mt-1 text-white">Amazon · neumáticos __VAL_A2__/__VAL_P2__ R__VAL_L2__</h3>
                        <p class="text-xs text-slate-300 mt-1">El montaje va aparte: pregunta antes el precio en tu taller.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs py-2 rounded-lg">Ver en Amazon →</span>
                </a>
                <a id="cta-norauto-taller" data-solo="consumo amortizacion dgt preitv" href="https://www.norauto.es/e/cita-taller.html" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-teal-300 font-semibold">Taller</span>
                        <h3 class="font-bold text-sm mt-1 text-white">Norauto · cita en el taller</h3>
                        <p class="text-xs text-slate-300 mt-1">Revisión, aceite, frenos o batería, con cita en el centro que elijas.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs py-2 rounded-lg">Pedir cita →</span>
                </a>
                <a id="cta-autodoc" data-solo="consumo amortizacion dgt preitv desguace" href="https://www.autodoc.es/" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-orange-400 font-semibold">Recambio nuevo</span>
                        <h3 class="font-bold text-sm mt-1 text-white">AUTODOC · recambios para tu coche</h3>
                        <p class="text-xs text-slate-300 mt-1">Elige marca, modelo y motor, y compara filtros, frenos, suspensión y aceite.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-orange-500 hover:bg-orange-600 text-slate-950 font-bold text-xs py-2 rounded-lg">Buscar recambio →</span>
                </a>
                <a id="cta-v16" data-solo="itv consumo amortizacion dgt preitv desguace" href="https://www.amazon.es/s?k=baliza+v16+conectada+dgt+3.0&tag=__AMAZON_TAG__" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-amber-400 font-semibold">Obligatoria desde enero de 2026</span>
                        <h3 class="font-bold text-sm mt-1 text-white">Baliza V16 conectada</h3>
                        <p class="text-xs text-slate-300 mt-1">Sustituye a los triángulos. Antes de comprar, comprueba que el modelo está en la lista de la DGT.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs py-2 rounded-lg">Ver en Amazon →</span>
                </a>
                <a id="cta-obd" data-solo="preitv" href="https://www.amazon.es/s?k=lector+obd2+coche&tag=__AMAZON_TAG__" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-amber-400 font-semibold">Para leer códigos en casa</span>
                        <h3 class="font-bold text-sm mt-1 text-white">Lector OBD2</h3>
                        <p class="text-xs text-slate-300 mt-1">Lee el código de avería y los datos congelados antes de cambiar piezas.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs py-2 rounded-lg">Ver en Amazon →</span>
                </a>
                <a id="cta-motoblouz" data-solo="itv preitv desguace" href="https://www.motoblouz.es/neumaticos-46658-pz.html" target="_blank" rel="nofollow sponsored" class="bg-slate-800 hover:bg-slate-700 p-4 rounded-xl border border-slate-700 transition flex flex-col justify-between">
                    <div>
                        <span class="text-xs text-rose-300 font-semibold">Si vas en moto</span>
                        <h3 class="font-bold text-sm mt-1 text-white">Motoblouz · neumáticos y equipo de moto</h3>
                        <p class="text-xs text-slate-300 mt-1">Neumáticos, cascos, ropa y recambios para moto y scooter.</p>
                    </div>
                    <span class="mt-4 inline-block text-center bg-rose-600 hover:bg-rose-500 text-white font-bold text-xs py-2 rounded-lg">Ver en Motoblouz →</span>
                </a>
            </div>
        </section>

        <div id="tabla-equivalencias-precalculada" data-solo="itv">__PRECALC_TABLE_HTML__</div>

        <article class="mt-8 bg-white p-6 rounded-2xl border border-slate-200 text-sm text-slate-600 space-y-3">
            __SEO_TEXT_BLOCK__
        </article>

        <nav class="mt-8 bg-slate-100 p-6 rounded-2xl border border-slate-200 no-print">
            <h3 class="text-xs font-bold text-slate-500 mb-3">Medidas habituales y otras calculadoras</h3>
            <div class="flex flex-wrap gap-2">
                __INTERNAL_LINKS_HTML__
            </div>
        </nav>

    </main>

    <aside class="ac-recomendado no-print" aria-label="Recomendación comercial">
    __SIDEBAR_LEFT_AD_HTML__
    __SIDEBAR_RIGHT_AD_HTML__
    </aside>
    </div>

    <footer class="bg-slate-900 text-slate-400 text-xs py-8 mt-12 no-print">
        <div class="max-w-5xl mx-auto px-4 flex flex-col sm:flex-row justify-between items-center gap-4">
            <div>
                <p class="font-bold text-slate-200">__SITE_NAME__ © __ANIO_ACTUAL__</p>
                <p class="mt-1">Calculadoras gratuitas. El sitio se financia con enlaces de afiliado, que están señalados. Consulta las condiciones de cada tienda antes de comprar.</p>
            </div>
            <div class="flex flex-wrap gap-4">
                <a href="/" class="hover:text-white transition">Inicio</a>
                <a href="/pieza-desguace-o-nueva.html" class="hover:text-white transition">Desguace o nuevo</a>
                <a href="/carga-vehiculo-electrico.html" class="hover:text-white transition">Carga eléctrica</a>
                <a href="/quienes-somos.html" class="hover:text-white transition">Quiénes somos</a>
                <a href="/aviso-legal.html" class="hover:text-white transition">Aviso legal</a>
                <a href="/privacidad-cookies.html" class="hover:text-white transition">Privacidad y cookies</a>
                <button type="button" onclick="mostrarPreferenciasCookies()" class="hover:text-white transition underline">Configurar cookies</button>
            </div>
        </div>
    </footer>
    </div>
    </div>
    <script>__SCRIPT_MENU__</script>
<script>__SCRIPT_CLICS__</script>
__SCRIPT_OFERTAS__

    <p id="ac-anuncio" class="sr-only" role="status"></p>

    <div id="cookie-banner" role="dialog" aria-label="Preferencias de privacidad" aria-live="polite" class="fixed bottom-0 inset-x-0 bg-slate-950/95 text-white p-4 border-t border-slate-800 z-50 hidden no-print">
        <div class="max-w-5xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs">
            <p class="text-slate-300">Google Analytics solo se cargará si aceptas la medición estadística. Si eliges rechazarla, la etiqueta no se carga. La decisión puede cambiarse desde «Configurar cookies». Consulta la <a href="/privacidad-cookies.html" class="underline text-amber-400">Política de privacidad y cookies</a>.</p>
            <div class="flex gap-2 shrink-0">
                <button type="button" onclick="gestionarCookies('essential')" class="px-3 py-2 rounded border border-slate-500 hover:bg-slate-800 transition font-semibold">Rechazar analítica</button>
                <button type="button" onclick="gestionarCookies('analytics')" class="px-3 py-2 rounded border border-slate-500 hover:bg-slate-800 transition font-semibold">Aceptar analítica</button>
            </div>
        </div>
    </div>

    <script>
        const AMAZON_TAG = "__AMAZON_TAG__";
        const AFFILIATE_LINK_TEMPLATES = __AFFILIATE_LINK_TEMPLATES_JSON__;
        const AFFILIATE_FIXED_DEEPLINKS = __AFFILIATE_FIXED_DEEPLINKS_JSON__;
        const GOOGLE_ANALYTICS_ID = "__GOOGLE_ANALYTICS_ID__";

        function buildPartnerUrl(partner, destination) {
            const template = AFFILIATE_LINK_TEMPLATES[partner];
            if (template && template.startsWith('https://') && template.includes('{destination}')) {
                return template.replaceAll('{destination}', encodeURIComponent(destination));
            }
            return AFFILIATE_FIXED_DEEPLINKS[partner]?.[destination] || destination;
        }

        function setPartnerLink(elementOrId, partner, destination) {
            const el = typeof elementOrId === 'string' ? document.getElementById(elementOrId) : elementOrId;
            if (!el || typeof destination !== 'string') return;
            const template = AFFILIATE_LINK_TEMPLATES[partner] || '';
            const tracked = Boolean(
                (template && template.startsWith('https://') && template.includes('{destination}'))
                || AFFILIATE_FIXED_DEEPLINKS[partner]?.[destination]
            );
            el.href = tracked ? buildPartnerUrl(partner, destination) : destination;

            const relTokens = (el.getAttribute('rel') || '').split(/\s+/).filter(Boolean)
                .filter(token => !['nofollow', 'sponsored', 'noopener', 'noreferrer'].includes(token.toLowerCase()));
            relTokens.push('nofollow');
            if (tracked) relTokens.push('sponsored');
            if (el.target === '_blank') relTokens.push('noopener');
            el.setAttribute('rel', [...new Set(relTokens)].join(' '));

            let label = el.querySelector('.autocalc-affiliate-label');
            if (tracked && !label) {
                label = document.createElement('span');
                label.className = 'autocalc-affiliate-label block mt-1 text-[11px] font-semibold';
                label.textContent = 'Enlace de afiliado · puede generar comisión';
                el.appendChild(label);
            } else if (!tracked && label) {
                label.remove();
            }
        }
        const AUTOCALC_CONSENT_KEY = "autocalc_privacidad_v2";
        const TAB_INICIAL = "__INITIAL_TAB__";
        // En la página de una sola calculadora faltan los campos de las demás.
        const PAGINA_UNICA = __PAGINA_UNICA__;
        const hay = id => document.getElementById(id) !== null;
        const GARGANTAS = {155:'4.5"-5.5"',165:'4.5"-6.0"',175:'5.0"-6.0"',185:'5.0"-6.5"',195:'5.5"-7.0"',205:'5.5"-7.5"',215:'6.0"-7.5"',225:'6.0"-8.0"',235:'6.5"-8.5"',245:'7.0"-9.0"',255:'7.5"-9.5"',265:'8.0"-10.0"',275:'8.5"-10.5"'};

        function leerNumeroCampo(id) {
            const campo = document.getElementById(id);
            if (!campo || String(campo.value).trim() === '') return null;
            const valor = Number(campo.value);
            return Number.isFinite(valor) ? valor : null;
        }

        // La caja del resultado con su aspecto de siempre: tras un error, el rojo no debe quedarse.
        function cajaResultado(id) {
            const caja = document.getElementById(id);
            caja.dataset.clase ??= caja.className;
            caja.className = caja.dataset.clase;
            return caja;
        }

        function mostrarErrorCalculo(id, mensaje) {
            if (!document.getElementById(id)) return;
            const caja = cajaResultado(id);
            caja.className = 'mt-4 p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm font-semibold text-rose-800';
            caja.textContent = mensaje;
        }

        // Número con coma decimal y punto de millares, como se escribe en España.
        function num(valor, decimales) {
            return Number(valor).toLocaleString('es-ES', { minimumFractionDigits: decimales, maximumFractionDigits: decimales, useGrouping: 'always' });
        }

        function escaparHTML(valor) {
            return String(valor ?? '').replace(/[&<>"']/g, caracter => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#39;'
            })[caracter]);
        }

        const DICCIONARIO_OBD = {
            "P0401": {
                titulo: "P0401 — Caudal insuficiente en el sistema EGR",
                causa: "Puede deberse a conductos obstruidos, válvula EGR, sensores, vacío o cableado; el código por sí solo no identifica la pieza averiada.",
                itv: "Un código relacionado con emisiones o el testigo MIL puede influir en la ITV según la categoría del vehículo y el procedimiento aplicable.",
                solucion: "Lee datos congelados y comprueba conductos, sensores, actuador y cableado con el procedimiento del fabricante antes de limpiar o sustituir piezas.",
                query: "diagnostico+valvula+egr"
            },
            "P2002": {
                titulo: "P2002 — Eficiencia del filtro de partículas (DPF/FAP) por debajo del umbral",
                causa: "Puede relacionarse con el filtro, fugas de escape, sensores de presión diferencial/temperatura o condiciones de regeneración; no equivale automáticamente a saturación.",
                itv: "El estado del sistema de emisiones y el testigo MIL pueden influir en la inspección; el código aislado no permite anticipar el resultado.",
                solucion: "Comprueba presión diferencial, sensores, fugas y carga de hollín con el procedimiento del fabricante. No fuerces una regeneración ni uses aditivos sin confirmar que es adecuado para ese vehículo.",
                query: "diagnostico+filtro+particulas+dpf"
            },
            "P0420": {
                titulo: "P0420 — Eficiencia del catalizador por debajo del umbral (Banco 1)",
                causa: "Puede deberse al catalizador, sondas lambda, fugas de escape, mezcla incorrecta o fallos de encendido; el código no identifica por sí solo la pieza.",
                itv: "El sistema de emisiones y el testigo MIL pueden afectar a la inspección; el código aislado no determina el resultado.",
                solucion: "Comprueba fugas, otros códigos, fallos de encendido y señales de ambas sondas lambda según el procedimiento del fabricante antes de sustituir el catalizador.",
                query: "sonda+lambda+catalizador"
            },
            "P0101": {
                titulo: "P0101 — Rango incorrecto en sensor de masa de aire (caudalímetro MAF)",
                causa: "Puede relacionarse con fugas en la admisión, filtro, sensor MAF, conectores, cableado o una lectura fuera del rango esperado.",
                itv: "Puede afectar al funcionamiento y a emisiones; el código por sí solo no anticipa el resultado de ITV.",
                solucion: "Revisa filtro y manguitos, busca tomas de aire y comprueba alimentación, cableado y datos en vivo antes de limpiar o sustituir el sensor. Usa solo productos compatibles con MAF si el fabricante lo permite.",
                query: "caudalimetro+sensor+maf"
            },
            "P0380": {
                titulo: "P0380 — Fallo en el circuito de precalentamiento diésel",
                causa: "Puede estar en uno o varios calentadores, módulo/relé, fusibles, conectores o cableado; P0380 no equivale a P0670.",
                itv: "El efecto sobre la ITV depende del vehículo, de la avería real y del procedimiento aplicable.",
                solucion: "Comprueba fusibles, alimentación, conectores y resistencia de los calentadores según el manual; no sustituyas el juego completo sin diagnóstico.",
                query: "bujias+precalentamiento+calentadores+diesel"
            },
            "P0135": {
                titulo: "P0135 — Fallo en calentador de sonda lambda (sensor O2)",
                causa: "Puede deberse al calentador de la sonda, alimentación, fusible, masa, conector o cableado; el código no determina cuál.",
                itv: "Un defecto del sistema de emisiones puede afectar a la inspección, pero el código aislado no fija el resultado.",
                solucion: "Verifica alimentación, masa, continuidad y conectores con el esquema del fabricante antes de sustituir la sonda.",
                query: "sonda+lambda+universal"
            },
            "P0299": {
                titulo: "P0299 — Presión de sobrealimentación del turbo inferior a la demandada",
                causa: "Manguito del intercooler rajado, electroválvula N75 defectuosa o geometría variable del turbo atascada por carbonilla.",
                itv: "Puede afectar al rendimiento y a emisiones; las consecuencias en ITV dependen del estado real del vehículo y del procedimiento aplicable.",
                solucion: "Revisar fugas en tubos de vacío/intercooler y comprobar la electroválvula de control del turbo.",
                query: "electrovalvula+control+presion+turbo"
            }
        };

        // Permite enlazar una pestaña: https://autocalc.es/?tab=desguace o /#sec-desguace
        const TABS_VALIDAS = ['itv', 'consumo', 'amortizacion', 'dgt', 'preitv', 'desguace'];
        function tabDesdeHash() {
            if (PAGINA_UNICA) return null;
            const m = /^#sec-(itv|consumo|amortizacion|dgt|preitv|desguace)$/.exec(window.location.hash || '');
            if (m) return m[1];
            const t = new URLSearchParams(window.location.search).get('tab');
            return TABS_VALIDAS.includes(t) ? t : null;
        }
        window.addEventListener('hashchange', () => {
            const tab = tabDesdeHash();
            if (tab) cambiarTab(tab);
        });

        let tabActual = 'itv';

        function cambiarTab(tab) {
            tabActual = tab;
            document.querySelectorAll('.ac-tira [data-tab]').forEach(a => {
                if (a.dataset.tab !== tab) { a.removeAttribute('aria-current'); return; }
                a.setAttribute('aria-current', 'page');
                a.parentElement.scrollLeft = a.offsetLeft - 12;
            });
            ['itv', 'consumo', 'amortizacion', 'dgt', 'preitv', 'desguace'].forEach(t => {
                const sec = document.getElementById('sec-' + t);
                const btn = document.getElementById('tab-' + t);
                if (sec && btn) {
                    sec.classList.add('hidden');
                    btn.classList.remove('activo');
                    btn.removeAttribute('aria-current');
                }
            });
            const activeSec = document.getElementById('sec-' + tab);
            const activeBtn = document.getElementById('tab-' + tab);
            if (activeSec && activeBtn) {
                activeSec.classList.remove('hidden');
                activeBtn.classList.add('activo');
                activeBtn.setAttribute('aria-current', 'page');
            }
            // Tiendas y tablas que solo tienen sentido en algunas calculadoras.
            document.querySelectorAll('[data-solo]').forEach(el => {
                el.classList.toggle('hidden', !el.dataset.solo.split(' ').includes(tab));
            });
            if (tab === 'consumo' || tab === 'amortizacion') iniciarGasolineras();
        }

        // 1B. Calculadora de ET y ancho de vías
        function calcularET() {
            const j1 = leerNumeroCampo('et-j1');
            const et1 = leerNumeroCampo('et-off1');
            const j2 = leerNumeroCampo('et-j2');
            const et2 = leerNumeroCampo('et-off2');
            if (j1 === null || j2 === null || et1 === null || et2 === null ||
                j1 < 4 || j1 > 15 || j2 < 4 || j2 > 15 ||
                et1 < -100 || et1 > 150 || et2 < -100 || et2 > 150) {
                mostrarErrorCalculo('res-et', 'Introduce anchuras de llanta de 4 a 15 pulgadas y ET entre −100 y 150 mm. El ET puede ser cero o negativo.');
                return;
            }

            const w1 = j1 * 25.4;
            const w2 = j2 * 25.4;
            const deltaInterior = ((w2 - w1) / 2) - (et1 - et2);
            const deltaExterior = ((w2 - w1) / 2) + (et1 - et2);
            const cambioAnchoVias = (et1 - et2) * 2;
            const dentroUmbralOrientativo = Math.abs(cambioAnchoVias) <= 30;

            const txtInt = Math.abs(deltaInterior) < 0.05 ? 'Sin cambio' : deltaInterior > 0
                ? `Se acerca ${num(deltaInterior, 1)} mm al amortiguador`
                : `Gana ${num(Math.abs(deltaInterior), 1)} mm de holgura interior`;
            const txtExt = Math.abs(deltaExterior) < 0.05 ? 'Sin cambio' : deltaExterior > 0
                ? `Sobresale ${num(deltaExterior, 1)} mm más hacia la aleta`
                : `Se mete ${num(Math.abs(deltaExterior), 1)} mm hacia dentro`;

            cajaResultado('res-et').innerHTML = `
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-center text-xs sm:text-sm">
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Borde interior (suspensión)</div>
                        <div class="font-bold text-slate-900 mt-1">${txtInt}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Borde exterior (aleta)</div>
                        <div class="font-bold text-amber-800 mt-1">${txtExt}</div>
                    </div>
                    <div class="p-3 rounded-lg border ${dentroUmbralOrientativo ? 'bg-emerald-50 border-emerald-200 text-emerald-900' : 'bg-rose-50 border-rose-200 text-rose-900'}">
                        <div class="text-xs">Variación estimada del ancho de vías</div>
                        <div class="font-extrabold mt-1">${cambioAnchoVias > 0 ? '+' : ''}${num(cambioAnchoVias, 0)} mm (${dentroUmbralOrientativo ? 'dentro del umbral orientativo de 30 mm' : 'supera el umbral orientativo de 30 mm'})</div>
                    </div>
                </div>
                <p class="mt-3 text-xs text-slate-500">El umbral de 30 mm es una referencia inicial, no una declaración de legalidad. La admisión depende de la modificación completa, las medidas del vehículo, la ausencia de interferencias y los requisitos de homologación e ITV.</p>
            `;
        }

        // 2B. Consumo real del depósito
        function calcularConsumoReal() {
            const litros = leerNumeroCampo('real-litros');
            const km = leerNumeroCampo('real-km');
            const precio = leerNumeroCampo('real-precio');
            if (litros === null || km === null || precio === null ||
                litros <= 0 || litros > 5000 || km <= 0 || km > 1000000 || precio < 0 || precio > 100) {
                mostrarErrorCalculo('res-consumo-real', 'Introduce litros repostados mayores que cero (máximo 5.000 L), una distancia entre 1 y 1.000.000 km y un precio entre 0 y 100 €/L.');
                return;
            }

            const l100 = (litros / km) * 100;
            const coste100 = l100 * precio;
            const kmPorLitro = litros > 0 ? km / litros : 0;

            cajaResultado('res-consumo-real').innerHTML = `
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-center">
                    <div class="bg-white p-3 rounded-lg border border-emerald-200">
                        <div class="text-xs text-slate-500">Consumo real medido</div>
                        <div class="text-xl font-extrabold text-emerald-700">${num(l100, 2)} ${gasUnidad(gas.viaje)}/100 km</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border border-emerald-200">
                        <div class="text-xs text-slate-500">Coste real cada 100 km</div>
                        <div class="text-xl font-bold text-slate-900">${num(coste100, 2)} €/100 km</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border border-emerald-200">
                        <div class="text-xs text-slate-500">Kilómetros por ${gasUnidad(gas.viaje)}</div>
                        <div class="text-xl font-bold text-amber-800">${num(kmPorLitro, 1)} km/${gasUnidad(gas.viaje)}</div>
                    </div>
                </div>
            `;
        }

__SCRIPT_GASOLINERAS__
__SCRIPT_MI_COCHE__
        // 4A. Datador de matrículas españolas (BBB = Sep 2000 hasta hoy)
        function calcularMatricula() {
            const inputLetras = document.getElementById('mat-letras');
            if (!inputLetras) return;
            const letras = inputLetras.value.toUpperCase().replace(/[^BCDFGHJKLMNPRSTVWXYZ]/g, '');
            inputLetras.value = letras;
            const box = document.getElementById('res-matricula');
            const rematriculado = document.getElementById('mat-rematriculado')?.checked === true;

            if (rematriculado) {
                box.innerHTML = '<p class="text-sm font-semibold text-amber-900">No estimamos la antigüedad a partir de la placa actual.</p><p class="text-sm text-slate-700 mt-2">En un vehículo rematriculado o importado, la combinación actual no demuestra la fecha de primera matriculación. Tampoco permite deducir con fiabilidad el distintivo ambiental ni la próxima ITV. Utiliza la fecha de primera matriculación de la documentación o un informe oficial de la DGT.</p><p class="mt-3"><a class="underline font-semibold" href="https://sede.dgt.gob.es/es/vehiculos/informe-de-vehiculo/" target="_blank" rel="noopener noreferrer">Consultar informe de vehículo en la DGT</a></p>';
                return;
            }

            if (letras.length === 0) {
                box.innerHTML = '<p class="text-sm text-slate-600">Introduce la matrícula para estimar la fecha de asignación de la placa actual. Esta estimación no equivale a la primera matriculación del vehículo.</p>';
                return;
            }
            if (letras.length !== 3) {
                box.innerHTML = '<p class="text-sm text-rose-700 font-semibold">Introduce las tres letras válidas de la placa (sin vocales, Ñ ni Q).</p>';
                return;
            }

            const alfabeto = "BCDFGHJKLMNPRSTVWXYZ";
            const v1 = alfabeto.indexOf(letras[0]);
            const v2 = alfabeto.indexOf(letras[1]);
            const v3 = alfabeto.indexOf(letras[2]);
            const indice = (v1 * 400) + (v2 * 20) + v3; // 0 (BBB) a 7999

            // Referencias aproximadas (catalogo.py). Entre dos puntos se interpola; más allá del último
            // no se inventa una fecha: solo se dice que la placa es posterior.
            const hitos = __HITOS_MATRICULA_JSON__;
            const [ultimoIndiceDocumentado, ultimaFechaDocumentada] = hitos[hitos.length - 1];
            if (indice > ultimoIndiceDocumentado) {
                const hoy = new Date();
                const inicioAnio = new Date(hoy.getFullYear(), 0, 1);
                const hoyDecimal = hoy.getFullYear() + (hoy - inicioAnio) / (365.25 * 86400000);
                // En 2026 se han asignado unas 190 series al año; con margen, una serie más alta aún no existe.
                const maximoRazonable = ultimoIndiceDocumentado + 15 + Math.max(0, hoyDecimal - ultimaFechaDocumentada) * 240;
                box.innerHTML = indice > maximoRazonable
                    ? '<p class="text-sm font-semibold text-rose-700">Esa combinación todavía no se ha asignado. Revisa las letras.</p><p class="text-xs text-slate-600 mt-1">La última serie que tenemos anotada es __ULTIMA_SERIE__ (__FECHA_ULTIMA_SERIE__).</p>'
                    : '<p class="text-sm font-semibold text-slate-900">Matrícula posterior al __FECHA_ULTIMA_SERIE__.</p><p class="text-xs text-slate-600 mt-1">Es una serie más alta que __ULTIMA_SERIE__, la última que tenemos anotada. Si es un turismo nuevo, está exento de ITV hasta que cumpla cuatro años desde su primera matriculación.</p>';
                return;
            }

            let fechaEst = hitos[0][1];
            for (let i = 0; i < hitos.length - 1; i++) {
                if (indice >= hitos[i][0] && indice <= hitos[i + 1][0]) {
                    const ratio = (indice - hitos[i][0]) / (hitos[i + 1][0] - hitos[i][0]);
                    fechaEst = hitos[i][1] + ratio * (hitos[i + 1][1] - hitos[i][1]);
                    break;
                }
            }

            const anioMat = Math.floor(fechaEst);
            const mesIndex = Math.min(11, Math.max(0, Math.floor((fechaEst - anioMat) * 12)));
            const meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
            const ahora = new Date();
            const diasMes = new Date(ahora.getFullYear(), ahora.getMonth() + 1, 0).getDate();
            const fraccionActual = (ahora.getMonth() + ((ahora.getDate() - 1) / diasMes)) / 12;
            const edad = Math.max(0, (ahora.getFullYear() + fraccionActual - fechaEst));

            let frecuenciaITV = "Anual (cada año por tener más de 10 años)";
            if (edad < 4) frecuenciaITV = `Exento hasta los 4 años (1.ª ITV en ${anioMat + 4})`;
            else if (edad < 10) frecuenciaITV = "Bienal (cada 2 años hasta cumplir los 10 años)";

            // No inferir etiqueta ambiental ni primera matriculación a partir de una estimación de serie.
            // El año de la placa actual no debe sobrescribir los datos del vehículo.

            box.innerHTML = `
                <p class="mb-3 text-xs text-slate-500">Estimación de la fecha de asignación de la combinación de matrícula, no un registro oficial de primera matriculación. Puede diferir de la fecha real. Si el vehículo fue rematriculado o importado, marca la casilla anterior y consulta la documentación o la DGT. La ITV y el distintivo ambiental no se determinan con esta estimación.</p>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Fecha estimada de matriculación (aproximación)</div>
                        <div class="text-lg font-extrabold text-slate-900">${meses[mesIndex].charAt(0).toUpperCase() + meses[mesIndex].slice(1)} de ${anioMat}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Antigüedad aproximada</div>
                        <div class="text-lg font-bold text-amber-800">${num(edad, 1)} años</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Periodicidad de ITV (turismo)</div>
                        <div class="text-xs font-bold text-emerald-800 mt-1">${frecuenciaITV}</div>
                    </div>
                </div>
            `;
        }

        // 5A. Mostrar código de fallo OBD2
        function mostrarFalloOBD() {
            const sel = document.getElementById('obd-select');
            if (!sel) return;
            const info = DICCIONARIO_OBD[sel.value];
            document.getElementById('res-obd').innerHTML = `
                <h3 class="font-bold text-sm text-slate-900">${info.titulo}</h3>
                <p class="text-xs text-slate-600 mt-1"><strong>Causa mecánica habitual:</strong> ${info.causa}</p>
                <p class="text-xs text-rose-700 font-semibold mt-1"><strong>Impacto en la estación ITV:</strong> ${info.itv}</p>
                <p class="text-xs text-emerald-800 font-medium mt-1"><strong>Solución recomendada:</strong> ${info.solucion}</p>
                <div class="flex flex-wrap gap-2 mt-3">
                    <a id="link-obd-autodoc" href="https://www.autodoc.es/" target="_blank" rel="nofollow" class="text-xs bg-orange-500 hover:bg-orange-600 text-slate-950 font-bold px-3 py-1.5 rounded-lg transition">Buscar recambio en Autodoc →</a>
                    <a href="https://www.amazon.es/s?k=${info.query}&tag=${AMAZON_TAG}" target="_blank" rel="nofollow sponsored" class="text-xs bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold px-3 py-1.5 rounded-lg transition">Buscar en Amazon →</a>
                </div>
            `;
            const obdAutodocLink = document.getElementById('link-obd-autodoc');
            setPartnerLink(obdAutodocLink, 'autodoc', 'https://www.autodoc.es/search?keyword=' + encodeURIComponent(info.query.replace(/\+/g, ' ')));
        }

        function evaluarChecklist() {
            const total = document.querySelectorAll('.chk-itv').length;
            const marcados = document.querySelectorAll('.chk-itv:checked').length;
            const box = document.getElementById('res-preitv');
            if (!box) return;
            if (marcados === total) {
                box.className = 'mt-4 p-4 rounded-xl bg-emerald-50 border border-emerald-300 text-sm font-bold text-emerald-900';
                box.innerText = `Checklist completado: ${total} comprobaciones revisadas. Esto no garantiza el resultado de la ITV.`;
            } else {
                box.className = 'mt-4 p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm font-semibold text-amber-900';
                box.innerText = `Progreso del checklist: ${marcados} de ${total} comprobaciones revisadas. Revisa las pendientes; el resultado depende de la inspección.`;
            }
        }

        // 6. Pieza de desguace o nueva. Piezas, valores de partida y criterio: src/recambios.py.
        const PIEZAS = __PIEZAS_JSON__;
        const AHORRO_MINIMO = __AHORRO_MINIMO_JSON__;
        const RIESGO_TEXTO = { bajo: 'poco riesgo', medio: 'riesgo medio', alto: 'mucho riesgo' };

        function piezaElegida() {
            return PIEZAS[document.getElementById('rep-pieza')?.value];
        }

        function cargarPieza() {
            const p = piezaElegida();
            if (!p) return;
            const poner = (id, valor) => { document.getElementById(id).value = valor; };
            poner('rep-nueva', p.nueva);
            poner('rep-usada', p.usada ?? 0);
            poner('rep-horas', p.horas);
            poner('rep-pintura', p.pintura);
            poner('rep-comun', p.comun);
            document.getElementById('rep-comun-texto').textContent = p.comunTexto ? `: ${p.comunTexto}` : '';
            document.getElementById('rep-caja-usada').classList.toggle('hidden', p.caso !== 'comparar');
            document.getElementById('rep-caja-pintura').classList.toggle('hidden', !p.pintura);
            document.getElementById('rep-nueva-nota').textContent = p.catalogo
                ? `Hoy, en AUTODOC, la mitad de sus ${num(p.catalogo.n, 0)} referencias cuesta entre ${num(p.catalogo.p25, 0)} y ${num(p.catalogo.p75, 0)} €. Busca la de tu coche.`
                : 'Es un ejemplo: busca el precio de la de tu coche.';
            const enlace = document.getElementById('link-pieza-autodoc');
            enlace.classList.toggle('hidden', !p.busqueda);
            if (p.busqueda) {
                enlace.textContent = `Ver ${p.nombre.toLowerCase()} en AUTODOC →`;
                setPartnerLink(enlace, 'autodoc', 'https://www.autodoc.es/search?keyword=' + encodeURIComponent(p.busqueda));
            }
            calcularDesguace();
        }

        function cambiarMontaje() {
            document.getElementById('rep-tarifa').value = document.getElementById('rep-montaje').value;
            calcularDesguace();
        }

        // Veredicto a partir del ahorro (en % sobre el total de la nueva) y del riesgo de la pieza.
        function veredictoPieza(ahorroPct, riesgo) {
            const minimo = AHORRO_MINIMO[riesgo];
            if (ahorroPct >= minimo) return 'usada';
            return ahorroPct >= minimo / 2 ? 'justo' : 'nueva';
        }

        function calcularDesguace() {
            const p = piezaElegida();
            const caja = document.getElementById('res-desguace');
            if (!p || !caja) return;
            const comparar = p.caso === 'comparar';
            const usada = comparar ? leerNumeroCampo('rep-usada') : 0;
            const nueva = leerNumeroCampo('rep-nueva');
            const horas = leerNumeroCampo('rep-horas');
            const tarifa = leerNumeroCampo('rep-tarifa');
            const pintura = p.pintura ? leerNumeroCampo('rep-pintura') : 0;
            const comun = leerNumeroCampo('rep-comun');
            const importes = [usada, nueva, pintura, comun];
            if ([...importes, horas, tarifa].some(v => v === null || v < 0) || importes.some(v => v > 100000) ||
                horas > 100 || tarifa > 1000) {
                mostrarErrorCalculo('res-desguace', 'Revisa los datos: importes entre 0 y 100.000 €, horas entre 0 y 100 y tarifa entre 0 y 1.000 €/h.');
                return;
            }
            caja.className = 'mt-6 p-5 rounded-xl bg-slate-50 border border-slate-200';

            const manoObra = horas * tarifa;
            const totalUsada = usada + manoObra + comun;
            const totalNueva = nueva + pintura + manoObra + comun;
            const eur = v => num(v, 0) + '\u00a0€';
            const desglose = [
                manoObra > 0 ? `montaje ${eur(manoObra)}` : 'la montas tú',
                comun > 0 ? `${p.comunTexto || 'otros gastos'} ${eur(comun)}` : ''
            ].filter(Boolean).join(' + ');
            const tarjeta = (titulo, total, detalle, elegida) => `
                <div class="bg-white p-4 rounded-xl border ${elegida ? 'border-emerald-400 ring-1 ring-emerald-200' : 'border-slate-200'}">
                    <div class="text-xs font-semibold text-slate-600">${titulo}</div>
                    <div class="text-2xl font-extrabold text-slate-900 mt-1">${eur(total)}</div>
                    <div class="mt-1 text-xs text-slate-500">${detalle}</div>
                </div>`;
            const consejo = `<p class="mt-4 text-sm text-slate-700"><strong>${comparar ? 'Antes de comprar la usada:' : 'Ten en cuenta:'}</strong> ${escaparHTML(p.consejo)}</p>`;
            const aviso = (clase, titulo, texto) => `
                <div class="p-4 rounded-xl border mb-4 ${clase}">
                    <div class="font-extrabold">${titulo}</div>
                    <p class="text-sm mt-1">${texto}</p>
                </div>`;

            if (!comparar) {
                caja.innerHTML = (p.caso === 'ley'
                    ? aviso('bg-amber-50 text-amber-900 border-amber-200', 'Cómprala nueva', 'Es una pieza de frenos, suspensión o dirección. Un taller no puede montarla usada, y no es sitio para ahorrar si la montas tú.')
                    : aviso('bg-amber-50 text-amber-900 border-amber-200', 'Cómprala nueva', manoObra > 0
                        ? `Es una pieza de desgaste y lo caro es el trabajo: ${eur(manoObra)} de montaje. Si una usada falla, los pagas otra vez.`
                        : 'Es una pieza de desgaste y cambiarla lleva horas. Si una usada falla, repites todo el trabajo.')) +
                    tarjeta('Nueva', totalNueva, `Pieza ${eur(nueva)} + ${desglose}`, true) + consejo;
                return;
            }

            const ahorro = totalNueva - totalUsada;
            const pct = totalNueva > 0 ? ahorro / totalNueva * 100 : 0;
            const veredicto = veredictoPieza(pct, p.riesgo);
            const textoAhorro = ahorro > 0
                ? `Ahorras ${eur(ahorro)}, un ${num(pct, 0)} % del total.`
                : 'No ahorras nada.';
            const criterio = `Es una pieza de ${RIESGO_TEXTO[p.riesgo]}: pedimos un ahorro de al menos el ${AHORRO_MINIMO[p.riesgo]} %.`;
            const cabecera = {
                usada: aviso('bg-emerald-50 text-emerald-900 border-emerald-200', 'Compensa la de desguace', `${textoAhorro} ${criterio}`),
                justo: aviso('bg-amber-50 text-amber-900 border-amber-200', 'Está justo', `${textoAhorro} ${criterio} Ve a por la usada solo si te la dejan probar y te dan la garantía por escrito.`),
                nueva: aviso('bg-amber-50 text-amber-900 border-amber-200', 'Compensa la nueva', `${textoAhorro} ${criterio}`)
            }[veredicto];
            caja.innerHTML = cabecera +
                '<div class="grid grid-cols-1 sm:grid-cols-2 gap-4">' +
                    tarjeta('De desguace', totalUsada, `Pieza ${eur(usada)} + ${desglose}`, veredicto === 'usada') +
                    tarjeta('Nueva', totalNueva, `Pieza ${eur(nueva)}${pintura > 0 ? ` + pintarla ${eur(pintura)}` : ''} + ${desglose}`, veredicto === 'nueva') +
                '</div>' +
                `<p class="mt-4 text-sm text-slate-700"><strong>Si la usada falla</strong> y acabas montando una nueva, habrás pagado ${eur(totalUsada)} de más. ${manoObra > 0 ? 'La garantía te devuelve la pieza, pero no siempre el montaje.' : 'La garantía te devuelve la pieza, no tu tiempo.'}</p>` +
                consejo;
        }

        function diametroNeumatico(ancho, perfil, llanta) {
            return (2 * ancho * (perfil / 100)) + (llanta * 25.4);
        }

        function aplicarPresetCoche() {
            const val = document.getElementById('preset-coche').value;
            if (!val) return;
            const p = val.split(',');
            document.getElementById('ancho1').value = p[0];
            document.getElementById('perfil1').value = p[1];
            document.getElementById('llanta1').value = p[2];
            document.getElementById('ancho2').value = p[3];
            document.getElementById('perfil2').value = p[4];
            document.getElementById('llanta2').value = p[5];
            calcularITV();
        }

        function cargarMedidaCandidata(ancho, perfil, llanta) {
            document.getElementById('ancho2').value = ancho;
            document.getElementById('perfil2').value = perfil;
            document.getElementById('llanta2').value = llanta;
            cambiarTab('itv');
            calcularITV();
            document.getElementById('sec-itv').scrollIntoView({ behavior: 'smooth' });
        }

        function dibujarComparadorSVG(a1, p1, l1, d1, a2, p2, l2, d2) {
            const cont = document.getElementById('svg-comparador');
            if (!cont) return;
            const escala = 110 / Math.max(d1, d2, 500);
            const rExt1 = (d1 / 2) * escala;
            const rLlanta1 = ((l1 * 25.4) / 2) * escala;
            const rExt2 = (d2 / 2) * escala;
            const rLlanta2 = ((l2 * 25.4) / 2) * escala;

            const w1 = a1 * escala * 0.65;
            const w2 = a2 * escala * 0.65;

            cont.innerHTML = `
                <svg viewBox="0 0 420 150" class="w-full max-w-lg h-36">
                    <text x="95" y="15" text-anchor="middle" class="text-[11px] fill-slate-500 font-semibold">Diámetro lateral</text>
                    <circle cx="95" cy="82" r="${rExt1.toFixed(1)}" fill="none" stroke="#334155" stroke-width="8" opacity="0.85"/>
                    <circle cx="95" cy="82" r="${rLlanta1.toFixed(1)}" fill="none" stroke="#94a3b8" stroke-width="2" stroke-dasharray="3,2"/>
                    <circle cx="95" cy="82" r="${rExt2.toFixed(1)}" fill="none" stroke="#f59e0b" stroke-width="4"/>
                    <circle cx="95" cy="82" r="${rLlanta2.toFixed(1)}" fill="none" stroke="#d97706" stroke-width="1.5"/>

                    <text x="295" y="15" text-anchor="middle" class="text-[11px] fill-slate-500 font-semibold">Ancho de pisada (${a1} vs. ${a2} mm)</text>
                    <rect x="${(260 - w1/2).toFixed(1)}" y="${(82 - rExt1).toFixed(1)}" width="${w1.toFixed(1)}" height="${(rExt1*2).toFixed(1)}" rx="6" fill="#334155" opacity="0.85"/>
                    <rect x="${(330 - w2/2).toFixed(1)}" y="${(82 - rExt2).toFixed(1)}" width="${w2.toFixed(1)}" height="${(rExt2*2).toFixed(1)}" rx="6" fill="#f59e0b" opacity="0.9"/>
                </svg>
            `;
        }

        function calcularITV() {
            const elA1 = document.getElementById('ancho1');
            if (!elA1) return;
            const a1 = leerNumeroCampo('ancho1');
            const p1 = leerNumeroCampo('perfil1');
            const l1 = leerNumeroCampo('llanta1');
            const a2 = leerNumeroCampo('ancho2');
            const p2 = leerNumeroCampo('perfil2');
            const l2 = leerNumeroCampo('llanta2');
            const c1 = leerNumeroCampo('carga1');
            const c2 = leerNumeroCampo('carga2');
            const v1 = leerNumeroCampo('vel1');
            const v2 = leerNumeroCampo('vel2');
            const medidas = [a1, p1, l1, a2, p2, l2, c1, c2, v1, v2];
            if (medidas.some(valor => valor === null) ||
                !Number.isInteger(a1) || !Number.isInteger(a2) ||
                !Number.isInteger(p1) || !Number.isInteger(p2) ||
                !Number.isInteger(l1) || !Number.isInteger(l2) ||
                !Number.isInteger(c1) || !Number.isInteger(c2) ||
                !Number.isInteger(v1) || !Number.isInteger(v2) ||
                a1 < 100 || a1 > 355 || a2 < 100 || a2 > 355 ||
                p1 < 20 || p1 > 100 || p2 < 20 || p2 > 100 ||
                l1 < 10 || l1 > 25 || l2 < 10 || l2 > 25 ||
                c1 < 60 || c1 > 125 || c2 < 60 || c2 > 125 ||
                v1 < 80 || v1 > 350 || v2 < 80 || v2 > 350) {
                mostrarErrorCalculo('res-itv', 'Revisa las medidas y los índices: ancho 100–355 mm, perfil 20–100 %, llanta 10–25 pulgadas, carga 60–125 y velocidad 80–350 km/h. Usa enteros en estos campos.');
                return;
            }

            const d1 = diametroNeumatico(a1, p1, l1);
            const d2 = diametroNeumatico(a2, p2, l2);
            const diffPorcentaje = ((d2 - d1) / d1) * 100;
            const deltaAltura = (d2 - d1) / 2;
            const velReal120 = 120 * (d2 / d1);

            const okDiametro = Math.abs(diffPorcentaje) <= 3.0;
            const okCarga = c2 >= c1;
            const okVelocidad = v2 >= v1;
            const esEquivalente = okDiametro && okCarga && okVelocidad;
            const gargantaRec = GARGANTAS[a2] || '6.0" - 8.5"';

            let motivoAviso = '';
            if (!okDiametro) motivoAviso += '<li>La variación del diámetro supera el límite de referencia del ±3 %.</li>';
            if (!okCarga) motivoAviso += `<li>El índice de carga introducido (${c2}) es inferior al de referencia (${c1}).</li>`;
            if (!okVelocidad) motivoAviso += '<li>El índice de velocidad introducido es inferior al de referencia; comprueba las excepciones y condiciones aplicables con un especialista o la ITV.</li>';

            const box = document.getElementById('res-itv');
            box.className = 'mt-6 p-5 rounded-xl border ' + (esEquivalente ? 'bg-emerald-50 border-emerald-300 text-emerald-950' : 'bg-rose-50 border-rose-300 text-rose-950');

            box.innerHTML = `
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b ${esEquivalente ? 'border-emerald-200' : 'border-rose-200'}">
                    <span class="text-lg font-extrabold">${esEquivalente ? 'CUMPLE LOS CRITERIOS BÁSICOS CALCULADOS' : 'NO CUMPLE UNO O MÁS CRITERIOS BÁSICOS'}</span>
                    <span class="text-sm font-bold px-3 py-1 rounded-full ${okDiametro ? 'bg-emerald-200 text-emerald-900' : 'bg-rose-200 text-rose-900'}">
                        Variación: ${diffPorcentaje > 0 ? '+' : ''}${num(diffPorcentaje, 2)} %
                    </span>
                </div>
                <p class="mt-3 text-xs leading-relaxed">Este resultado es un prechequeo dimensional y de índices con los valores introducidos; no es una aprobación oficial ni verifica por sí solo homologación, medidas admitidas en la ficha técnica, perfil de llanta, ausencia de interferencias u otros requisitos. Confirma la compatibilidad antes de comprar o montar.</p>
                ${motivoAviso ? `<ul class="mt-3 text-xs list-disc list-inside text-rose-800 font-medium">${motivoAviso}</ul>` : ''}
                <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-4 text-sm">
                    <div class="bg-white/80 p-2.5 rounded-lg">
                        <div class="text-xs">Diámetro orig.</div>
                        <div class="font-bold">${num(d1, 1)} mm</div>
                    </div>
                    <div class="bg-white/80 p-2.5 rounded-lg">
                        <div class="text-xs">Diámetro nuevo</div>
                        <div class="font-bold">${num(d2, 1)} mm</div>
                    </div>
                    <div class="bg-white/80 p-2.5 rounded-lg">
                        <div class="text-xs">Altura coche</div>
                        <div class="font-bold">${deltaAltura > 0 ? '+' : ''}${num(deltaAltura, 1)} mm</div>
                    </div>
                    <div class="bg-white/80 p-2.5 rounded-lg">
                        <div class="text-xs">Ancho de llanta</div>
                        <div class="font-bold">${gargantaRec}</div>
                    </div>
                    <div class="bg-white/80 p-2.5 rounded-lg col-span-2 sm:col-span-1">
                        <div class="text-xs">Vel. real (a 120)</div>
                        <div class="font-bold">${num(velReal120, 1)} km/h</div>
                    </div>
                </div>
            `;

            dibujarComparadorSVG(a1, p1, l1, d1, a2, p2, l2, d2);
            cargarPreciosNeumaticos([[a1, p1, l1], [a2, p2, l2]]);

            const medidaNueva = `${a2}/${p2} R${l2}`;
            document.getElementById('txt-cta-norauto').innerText = `Norauto · ${medidaNueva} con montaje`;
            document.getElementById('txt-cta-neumaticoses').innerText = `Neumaticos.es · ${medidaNueva}`;
            document.getElementById('txt-cta-orig').innerText = `Amazon · neumáticos ${medidaNueva}`;
            document.getElementById('cta-neumatico-orig').href = `https://www.amazon.es/s?k=neumaticos+${a2}+${p2}+R${l2}&tag=${AMAZON_TAG}`;
            enlazarTiendasMedida(a2, p2, l2);
            pintarCandidatas(a1, p1, l1);
        }

        // Índice diario de medidas a la venta: medida → [precio mínimo, tiendas (n = Norauto, e = Neumaticos.es)].
        let indiceMedidas = null;
        function leerIndiceMedidas() {
            if (!indiceMedidas) {
                indiceMedidas = fetch('/datos/medidas.json').then(r => (r.ok ? r.json() : {})).catch(() => ({}));
            }
            return indiceMedidas;
        }
        const urlNorautoMedida = (a, p, l) => `https://www.norauto.es/t/neumatico/w-${a}-h-${p}-r-${l}.html`;
        const urlNeumaticosesMedida = (a, p, l) => `https://www.neumaticos.es/neumaticos/${a}-${p}-${l}/200+201+202`;

        // Si la tienda no tiene hoy esa medida, el enlace va a su portada de neumáticos y no a una página vacía.
        async function enlazarTiendasMedida(a, p, l) {
            setPartnerLink('cta-norauto', 'norauto', urlNorautoMedida(a, p, l));
            setPartnerLink('cta-neumaticoses', 'neumaticoses', urlNeumaticosesMedida(a, p, l));
            const indice = await leerIndiceMedidas();
            if (!Object.keys(indice).length) return;
            const tiendas = (indice[`${a}-${p}-${l}`] || [0, ''])[1];
            if (!tiendas.includes('n')) setPartnerLink('cta-norauto', 'norauto', 'https://www.norauto.es/e/neumaticos.html');
            if (!tiendas.includes('e')) setPartnerLink('cta-neumaticoses', 'neumaticoses', 'https://www.neumaticos.es/neumaticos');
        }

        // Tabla de medidas candidatas para la medida que escribe el visitante (mismo criterio que build.py).
        let candidatasDe = '205-55-16';
        async function pintarCandidatas(a0, p0, l0) {
            const clave = `${a0}-${p0}-${l0}`;
            const cuerpo = document.getElementById('candidatas-filas');
            if (!cuerpo || clave === candidatasDe) return;
            candidatasDe = clave;
            const indice = await leerIndiceMedidas();
            if (candidatasDe !== clave) return;
            const caja = document.getElementById('tabla-equivalencias-precalculada');
            const d0 = diametroNeumatico(a0, p0, l0);
            const filas = Object.entries(indice).map(([medida, [precio, tiendas]]) => {
                const [a, p, l] = medida.split('-').map(Number);
                const d = diametroNeumatico(a, p, l);
                return { a, p, l, d, precio, tiendas, dif: (d - d0) / d0 * 100 };
            }).filter(f => Math.abs(f.dif) <= 3 && f.a % 10 === a0 % 10 && Math.abs(f.a - a0) <= 40 &&
                f.l >= l0 - 1 && f.l <= l0 + 2 && !(f.a === a0 && f.p === p0 && f.l === l0))
              .sort((x, y) => Math.abs(x.dif) - Math.abs(y.dif)).slice(0, 12);
            // Sin catálogo o sin medidas parecidas no se enseña una tabla de otra medida.
            if (caja) caja.classList.toggle('hidden', !filas.length);
            document.getElementById('candidatas-medida').textContent = `${a0}/${p0} R${l0}`;
            document.getElementById('candidatas-diametro').textContent = `${num(d0, 1)} mm`;
            const signo = v => (v >= 0 ? '+' : '');
            cuerpo.innerHTML = filas.map(f => `
                <tr class="border-b border-slate-100 hover:bg-slate-50 transition">
                    <td class="py-2.5 px-3 font-bold text-slate-900 whitespace-nowrap">${f.a}/${f.p} R${f.l}</td>
                    <td class="py-2.5 px-3"><button type="button" onclick="cargarMedidaCandidata(${f.a},${f.p},${f.l})" class="ac-precio whitespace-nowrap" title="Comparar esta medida y ver sus precios">desde ${enEuros(f.precio)}</button></td>
                    <td class="py-2.5 px-3 text-center"><span class="px-2 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap ${Math.abs(f.dif) <= 1.5 ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}">${signo(f.dif)}${num(f.dif, 2)} %</span></td>
                    <td class="py-2.5 px-3 text-center whitespace-nowrap">${num(f.d, 1)} mm</td>
                    <td class="py-2.5 px-3 text-center text-slate-600 whitespace-nowrap">${signo(f.d - d0)}${num(((f.d - d0) / 2), 1)} mm</td>
                    <td class="py-2.5 px-3 text-center text-xs text-slate-600 whitespace-nowrap">${GARGANTAS[f.a] || '—'}</td>
                    <td class="py-2.5 px-3 text-right"><div class="flex justify-end gap-1">${f.tiendas.includes('n') ? '<a data-tienda="norauto" data-destino="' + urlNorautoMedida(f.a, f.p, f.l) + '" target="_blank" class="text-[11px] bg-blue-900 hover:bg-blue-950 text-white font-semibold px-2 py-1 rounded transition">Norauto<span class="autocalc-affiliate-label sr-only"> · Enlace de afiliado</span></a>' : ''}${f.tiendas.includes('e') ? '<a data-tienda="neumaticoses" data-destino="' + urlNeumaticosesMedida(f.a, f.p, f.l) + '" target="_blank" class="text-[11px] bg-sky-700 hover:bg-sky-800 text-white font-semibold px-2 py-1 rounded transition">Neumaticos.es<span class="autocalc-affiliate-label sr-only"> · Enlace de afiliado</span></a>' : ''}</div></td>
                </tr>`).join('');
            cuerpo.querySelectorAll('a[data-tienda]').forEach(a => setPartnerLink(a, a.dataset.tienda, a.dataset.destino));
        }


        // Precios reales de neumáticos: catálogos de afiliados procesados a diario (data/feeds),
        // publicados como /datos/neumaticos/<ancho>-<perfil>-<llanta>.json. Solo enlaces de Awin y Effinity.
        const PRECIOS_HOSTS = ['www.awin1.com', 'awin1.com', 'track.effiliation.com'];
        const TIENDAS_NOMBRE = { norauto: 'Norauto', neumaticos: 'Neumaticos.es', autodoc: 'AUTODOC' };
        let preciosPeticion = 0;
        const enEuros = v => Number(v).toLocaleString('es-ES', { style: 'currency', currency: 'EUR' });
        const TEMPORADAS = { verano: 'verano', invierno: 'invierno', todo_el_ano: 'todo el año' };
        const VELOCIDAD_KMH = { J: 100, K: 110, L: 120, M: 130, N: 140, P: 150, Q: 160, R: 170, S: 180, T: 190, U: 200, H: 210, V: 240, W: 270, Y: 300 };
        // ¿La oferta llega al índice de carga y al código de velocidad de la medida original?
        // true = sí · false = no · null = la tienda no lo indica.
        function cumpleIndices(o) {
            const carga = leerNumeroCampo('carga1');
            const vel = leerNumeroCampo('vel1');
            const kmh = VELOCIDAD_KMH[o.speed_rating];
            if (!o.load_index || !kmh || carga === null || vel === null) return null;
            return Number(o.load_index) >= carga && kmh >= vel;
        }
        function escTexto(v) {
            return String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
        }
        function enlaceAfiliadoValido(url) {
            try { const u = new URL(url); return u.protocol === 'https:' && PRECIOS_HOSTS.includes(u.hostname); } catch (e) { return false; }
        }
        async function leerPreciosMedida(a, p, l) {
            const clave = `${parseInt(a, 10)}-${parseInt(p, 10)}-${parseInt(l, 10)}`;
            if (!/^\d{3}-\d{2}-\d{2}$/.test(clave)) return null;
            try {
                const r = await fetch(`/datos/neumaticos/${clave}.json`, { cache: 'force-cache' });
                if (!r.ok) return null;
                return await r.json();
            } catch (e) { return null; }
        }
        // Primero las que llegan a los índices; dentro de ellas, una oferta de cada tienda antes de
        // repetir tienda. Lo elegido se enseña por precio. La comisión no interviene.
        function ofertasVariadas(lista, max) {
            const nivel = o => ({ true: 0, null: 1, false: 2 }[cumpleIndices(o)]);
            const orden = [...lista].sort((x, y) => nivel(x) - nivel(y) || x.price_eur - y.price_eur);
            const tiendas = new Set();
            const elegidas = [];
            orden.forEach(o => { if (elegidas.length < max && !tiendas.has(o.merchant)) { tiendas.add(o.merchant); elegidas.push(o); } });
            orden.forEach(o => { if (elegidas.length < max && !elegidas.includes(o)) elegidas.push(o); });
            return elegidas.sort((x, y) => x.price_eur - y.price_eur);
        }

        async function cargarPreciosNeumaticos(medidas) {
            const caja = document.getElementById('precios-neumaticos');
            if (!caja) return;
            const yo = ++preciosPeticion;
            caja.innerHTML = '<p class="text-xs text-slate-500">Buscando precios de hoy…</p>';
            const vistas = new Set();
            const unicas = medidas.filter(([a, p, l]) => { const k = `${a}/${p}/${l}`; if (vistas.has(k)) return false; vistas.add(k); return true; });
            const resultados = await Promise.all(unicas.map(([a, p, l]) => leerPreciosMedida(a, p, l)));
            if (yo !== preciosPeticion) return;
            let fecha = '';
            const bloques = unicas.map(([a, p, l], i) => {
                const r = resultados[i];
                const etiqueta = `${a}/${p} R${l}`;
                const ofertasMedida = (r && r.data && Array.isArray(r.data.offers) ? r.data.offers : [])
                    .filter(o => enlaceAfiliadoValido(o.url) && Number.isFinite(Number(o.price_eur)));
                const ofertas = ofertasVariadas(ofertasMedida, 3);
                if (r && r.generated_at_unix) fecha = new Date(r.generated_at_unix * 1000).toLocaleDateString('es-ES');
                if (!ofertas.length) {
                    return `<div class="bg-white border border-slate-200 rounded-xl p-4 min-w-0"><h3 class="font-bold text-sm text-slate-900">${escTexto(etiqueta)}</h3><p class="text-xs text-slate-500 mt-1">Sin precios en las tiendas asociadas para esta medida hoy. Usa los buscadores de tiendas de abajo.</p></div>`;
                }
                const filas = ofertas.map(o => {
                    const detalles = [o.load_index && o.speed_rating ? `${o.load_index}${o.speed_rating}` : '', TEMPORADAS[o.season] || '', o.fuel_class && o.wet_class ? `Etiqueta ${o.fuel_class}/${o.wet_class}` : ''].filter(Boolean).join(' · ');
                    const cumple = cumpleIndices(o);
                    const aviso = cumple === false ? 'Índice inferior al de tu medida original' : cumple === null ? 'Comprueba el índice en la tienda' : '';
                    return `<li class="flex items-center justify-between gap-3 py-2 border-t border-slate-100 first:border-t-0">
                        <div class="min-w-0"><div class="text-sm font-semibold text-slate-900 truncate" title="${escTexto(o.title)}">${escTexto(o.title)}</div>
                        <div class="text-xs text-slate-500">${escTexto(TIENDAS_NOMBRE[o.merchant] || o.merchant)}${detalles ? ' · ' + escTexto(detalles) : ''}</div>${aviso ? `<div class="text-xs font-semibold ${cumple === false ? 'text-rose-700' : 'text-amber-800'}">${aviso}</div>` : ''}</div>
                        <a href="${escTexto(o.url)}" target="_blank" rel="nofollow sponsored noopener" class="ac-precio shrink-0">${enEuros(o.price_eur)}<span class="sr-only"> en ${escTexto(TIENDAS_NOMBRE[o.merchant] || o.merchant)} (enlace de afiliado)</span></a>
                    </li>`;
                }).join('');
                const total = r.data.offer_count || ofertas.length;
                return `<div class="bg-white border border-slate-200 rounded-xl p-4 min-w-0"><div class="flex items-baseline justify-between gap-2"><h3 class="font-bold text-sm text-slate-900">${escTexto(etiqueta)}</h3><span class="text-xs text-slate-500">desde ${enEuros(r.data.min_price_eur)} · ${total} ofertas</span></div><ul class="mt-2">${filas}</ul></div>`;
            });
            caja.innerHTML = `<h3 class="text-sm font-bold text-slate-900 mb-2">Precios de hoy por unidad</h3><div class="grid gap-3 sm:grid-cols-2">${bloques.join('')}</div>
                <p class="text-xs text-slate-500 mt-2">Precio por neumático en las tiendas asociadas${fecha ? ', actualizado el ' + escTexto(fecha) : ''}. No incluye montaje ni envío, y Norauto suma aparte la ecotasa (unos 2 € por rueda). Comprueba el precio final en la tienda.</p>
                <p class="text-xs text-slate-500 mt-1"><strong>Cómo ordenamos:</strong> primero los que llegan al índice de carga y velocidad de tu medida original, con al menos uno de cada tienda, y de menor a mayor precio. Solo aparecen tiendas con las que tenemos acuerdo de afiliación; la comisión no cambia el orden. <a class="underline" href="/aviso-legal.html#como-ordenamos">Más detalles</a>.</p>`;
        }

        // Enlace a la calculadora abierta, con sus datos. Lo usa el botón «Compartir» (src/marca.py).
        function enlaceCalculo() {
            const v = id => document.getElementById(id).value;
            const datos = {
                itv: () => ({ a1: v('ancho1'), p1: v('perfil1'), l1: v('llanta1'), a2: v('ancho2'), p2: v('perfil2'), l2: v('llanta2') }),
                consumo: () => ({ km: v('km-viaje'), l100: v('litros-100'), comb: v('comb-viaje') }),
                desguace: () => ({ pieza: v('rep-pieza') })
            }[tabActual];
            if (!PAGINA_UNICA) return `${location.origin}/?${new URLSearchParams({ tab: tabActual, ...(datos ? datos() : {}) })}`;
            const propios = datos && hay({ itv: 'ancho1', consumo: 'km-viaje', desguace: 'rep-pieza' }[tabActual]) ? new URLSearchParams(datos()).toString() : '';
            return location.origin + location.pathname + (propios && '?' + propios);
        }

        function leerParametrosURL() {
            const params = new URLSearchParams(window.location.search);
            if (params.has('a1') && hay('ancho1')) document.getElementById('ancho1').value = params.get('a1');
            if (params.has('p1') && hay('perfil1')) document.getElementById('perfil1').value = params.get('p1');
            if (params.has('l1') && hay('llanta1')) document.getElementById('llanta1').value = params.get('l1');
            if (params.has('a2') && hay('ancho2')) document.getElementById('ancho2').value = params.get('a2');
            if (params.has('p2') && hay('perfil2')) document.getElementById('perfil2').value = params.get('p2');
            if (params.has('l2') && hay('llanta2')) document.getElementById('llanta2').value = params.get('l2');
            // La tabla de candidatas se vuelve a calcular para la medida del enlace (pintarCandidatas).
            const pieza = params.get('pieza');
            if (pieza && PIEZAS[pieza] && hay('rep-pieza')) document.getElementById('rep-pieza').value = pieza;
            const camposNumericos = { km: 'km-viaje', l100: 'litros-100' };
            for (const [clave, id] of Object.entries(camposNumericos)) {
                const valor = params.get(clave);
                const campo = document.getElementById(id);
                if (campo && valor !== null && /^[0-9]+([.,][0-9]+)?$/.test(valor)) {
                    campo.value = valor.replace(',', '.');
                    campo.dataset.tocado = '1';
                }
            }
            const comb = params.get('comb');
            if (hay('comb-viaje') && [...document.getElementById('comb-viaje').options].some(o => o.value === comb)) gas.viaje = comb;
        }

        function calcularConsumo() {
            const elKm = document.getElementById('km-viaje');
            if (!elKm) return;
            const km = leerNumeroCampo('km-viaje');
            const l100 = leerNumeroCampo('litros-100');
            const precio = leerNumeroCampo('precio-litro');
            const peajes = leerNumeroCampo('peajes-viaje');
            const vel = leerNumeroCampo('vel-viaje');
            const personas = leerNumeroCampo('ocupantes');
            const desgastePorKm = leerNumeroCampo('coste-desgaste-km');
            if (precio === null) {
                mostrarErrorCalculo('res-consumo', 'Falta el precio del combustible. Escríbelo, o elige tu provincia en «Gasolineras» y lo ponemos nosotros.');
                return;
            }
            if (km === null || l100 === null || precio === null || peajes === null || vel === null || personas === null || desgastePorKm === null ||
                km < 0 || km > 1000000 || l100 < 0 || l100 > 100 || precio < 0 || precio > 100 ||
                peajes < 0 || peajes > 1000000 || vel <= 0 || vel > 300 || desgastePorKm < 0 || desgastePorKm > 10 ||
                !Number.isInteger(personas) || personas < 1 || personas > 100) {
                mostrarErrorCalculo('res-consumo', 'Revisa los datos: km (0–1.000.000), consumo (0–100 L/100 km), precio (0–100 €/L), peajes (0–1.000.000 €), velocidad (0–300 km/h), desgaste (0–10 €/km) y ocupantes (1–100, entero).');
                return;
            }

            const litrosTotales = (km / 100) * l100;
            const costeCombustible = litrosTotales * precio;
            const costeDirectoViaje = costeCombustible + peajes;
            const costeConDesgaste = costeDirectoViaje + (km * desgastePorKm);
            const costePorPersona = costeDirectoViaje / personas;

            // El redondeo al minuto total evita resultados como «5 h 60 min».
            const totalMinutos = Math.round((km / vel) * 60);
            const h = Math.floor(totalMinutos / 60);
            const m = totalMinutos % 60;

            cajaResultado('res-consumo').innerHTML = `
                <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 text-center">
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Combustible + peajes</div>
                        <div class="text-xl font-bold text-slate-900">${num(costeDirectoViaje, 2)} €</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Por ocupante (${personas}; combustible + peajes)</div>
                        <div class="text-xl font-bold text-amber-800">${num(costePorPersona, 2)} €</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">${GAS_UNIDADES[gasUnidad(gas.viaje)][0]} necesarios</div>
                        <div class="text-xl font-bold text-slate-900">${num(litrosTotales, 1)} ${gasUnidad(gas.viaje)}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Conducción teórica (sin paradas)</div>
                        <div class="text-lg font-bold text-slate-900">${h} h ${m} min</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border col-span-2 sm:col-span-1">
                        <div class="text-xs text-slate-500">Total con desgaste</div>
                        <div class="text-lg font-bold text-slate-700">${num(costeConDesgaste, 2)} €</div>
                    </div>
                </div>
            `;
        }

        function calcularAmortizacion() {
            const elKmAnual = document.getElementById('km-anual');
            if (!elKmAnual) return;
            const kmAnual = leerNumeroCampo('km-anual');
            const difPrecio = leerNumeroCampo('dif-precio');
            const aniosUso = leerNumeroCampo('anios-uso');
            const consA = leerNumeroCampo('cons-a');
            const precA = leerNumeroCampo('prec-a');
            const mantA = leerNumeroCampo('mant-a');
            const consB = leerNumeroCampo('cons-b');
            const precB = leerNumeroCampo('prec-b');
            const mantB = leerNumeroCampo('mant-b');
            const sinPrecio = precA === null ? 'A' : precB === null ? 'B' : '';
            if (sinPrecio) {
                mostrarErrorCalculo('res-amortizacion', `Falta el precio del combustible del vehículo ${sinPrecio}. Escríbelo, o elige tu provincia en «Gasolineras» y lo ponemos nosotros.`);
                return;
            }
            const valores = [kmAnual, difPrecio, aniosUso, consA, precA, mantA, consB, precB, mantB];
            if (valores.some(valor => valor === null) ||
                kmAnual <= 0 || kmAnual > 200000 ||
                difPrecio < 0 || difPrecio > 1000000 ||
                !Number.isInteger(aniosUso) || aniosUso < 1 || aniosUso > 25 ||
                consA < 0 || consA > 100 || consB < 0 || consB > 100 ||
                precA < 0 || precA > 100 || precB < 0 || precB > 100 ||
                mantA < 0 || mantA > 100000 || mantB < 0 || mantB > 100000) {
                mostrarErrorCalculo('res-amortizacion', 'Revisa los límites: km/año (1–200.000), sobreprecio (0–1.000.000 €), años enteros (1–25), consumos (0–100 L/100 km), combustible (0–100 €/L) y mantenimiento (0–100.000 €/año).');
                return;
            }

            const gastoAnualA = ((kmAnual / 100) * consA * precA) + mantA;
            const gastoAnualB = ((kmAnual / 100) * consB * precB) + mantB;
            const ahorroAnualNeto = gastoAnualA - gastoAnualB;
            const ahorroPorKm = ahorroAnualNeto / kmAnual;
            const balanceFinUso = (ahorroAnualNeto * aniosUso) - difPrecio;

            const box = cajaResultado('res-amortizacion');
            const cada100 = `Solo en energía, cada 100 km: ${num(consA * precA, 2)} € el A y ${num(consB * precB, 2)} € el B.`;

            if (ahorroAnualNeto <= 0) {
                box.className = 'mt-4 p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm font-semibold text-amber-900';
                box.textContent = difPrecio === 0
                    ? 'No hay sobreprecio que amortizar. Con estos datos, el vehículo B no reduce el gasto anual respecto al A.'
                    : 'Con estos datos (incluido el mantenimiento), el vehículo B no genera ahorro anual frente al A. No hay un plazo de amortización positivo.';
                box.append(document.createElement('br'), cada100);
                return;
            }

            const kmParaAmortizar = difPrecio === 0 ? 0 : difPrecio / ahorroPorKm;
            const aniosParaAmortizar = difPrecio === 0 ? 0 : difPrecio / ahorroAnualNeto;

            box.innerHTML = `
                <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Ahorro neto anual</div>
                        <div class="text-xl font-bold text-emerald-600">${num(ahorroAnualNeto, 0)} €/año</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Km para amortizar</div>
                        <div class="text-xl font-bold text-slate-900">${Math.round(kmParaAmortizar).toLocaleString('es-ES')} km</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Punto de equilibrio</div>
                        <div class="text-xl font-bold text-amber-800">${num(aniosParaAmortizar, 1)} años</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Balance a los ${aniosUso} años</div>
                        <div class="text-xl font-extrabold ${balanceFinUso >= 0 ? 'text-emerald-700' : 'text-rose-700'}">${balanceFinUso >= 0 ? '+' : ''}${num(balanceFinUso, 0)} €</div>
                    </div>
                </div>
                <p class="mt-3 text-sm text-slate-700">${cada100}</p>
            `;
        }

        // 4B. Caballos fiscales (fórmula del Anexo V del RGV) + orientación DGT + impuestos.
__SCRIPT_ITP__
        function calcularDGT() {
            const elMotor = document.getElementById('dgt-motor');
            if (!elMotor) return;
            const motor = elMotor.value;
            const anio = leerNumeroCampo('dgt-anio');
            const cc = leerNumeroCampo('dgt-cc');
            const cil = leerNumeroCampo('dgt-cil');
            const co2 = leerNumeroCampo('dgt-co2');
            const base = leerNumeroCampo('dgt-base');
            const anioActual = new Date().getFullYear();
            const kwElectrico = leerNumeroCampo('dgt-kw');
            const cvfNoEstimableConEstosDatos = motor === 'phev';
            const datosCombustionInvalidos = motor !== 'electrico' && motor !== 'phev' &&
                (cc === null || cc <= 0 || cc > 20000 || cil === null || !Number.isInteger(cil) || cil < 1 || cil > 16);
            const datosElectricosInvalidos = motor === 'electrico' &&
                (kwElectrico === null || kwElectrico <= 0 || kwElectrico > 3000);

            if (anio === null || !Number.isInteger(anio) || anio < 1980 || anio > anioActual + 1 ||
                co2 === null || co2 < 0 || co2 > 1000 || base === null || base < 0 || base > 10000000 ||
                datosCombustionInvalidos || datosElectricosInvalidos) {
                mostrarErrorCalculo('res-dgt', 'Revisa el año, cilindrada/cilindros si hay motor térmico, potencia efectiva eléctrica si es BEV, CO₂ y base imponible. Utiliza valores dentro de rangos plausibles.');
                return;
            }

            // RGV, Anexo V: fórmula térmica convencional de cuatro tiempos; en BEV se utiliza Pe/5,152,
            // con Pe como potencia efectiva homologada oficial, no la potencia comercial.
            // En PHEV no inferimos CVF con datos parciales.
            const cvf = cvfNoEstimableConEstosDatos
                ? null
                : motor === 'electrico'
                    ? Math.floor((kwElectrico / 5.152) * 100) / 100
                    : Math.floor((0.08 * Math.pow(cc / cil, 0.6) * cil) * 100) / 100;

            // El tramo IVTM se muestra sin cuota; cada ayuntamiento puede aplicar coeficientes y bonificaciones.
            let tramoIVTM = "Consulta la ficha técnica";
            if (cvf !== null) {
                if (cvf < 8) tramoIVTM = "Menos de 8 CVF";
                else if (cvf < 12) tramoIVTM = "8–11,99 CVF";
                else if (cvf < 16) tramoIVTM = "12–15,99 CVF";
                else if (cvf < 20) tramoIVTM = "16–19,99 CVF";
                else tramoIVTM = "20 CVF o más";
            }

            // Una clasificación por año/motor solo puede ser orientativa; confirma el distintivo por matrícula.
            let etiqueta = "Sin distintivo estimado; confirmar en DGT";
            let colorEtiqueta = "bg-slate-200 text-slate-800";

            if (motor === "electrico") {
                etiqueta = "CERO para BEV en condiciones ordinarias; confirma por matrícula";
                colorEtiqueta = "bg-sky-200 text-sky-950";
            } else if (motor === "phev") {
                etiqueta = "CERO si autonomía eléctrica homologada ≥40 km; si no, ECO sujeto a Euro";
                colorEtiqueta = "bg-teal-200 text-teal-950";
            } else if (motor === "hibrido") {
                etiqueta = "ECO posible si cumple la norma Euro aplicable";
                colorEtiqueta = "bg-teal-200 text-teal-950";
            } else if (motor === "gasolina") {
                if (anio >= 2006) {
                    etiqueta = "C probable por año; confirma norma Euro";
                    colorEtiqueta = "bg-emerald-200 text-emerald-950";
                } else if (anio >= 2001) {
                    etiqueta = "B probable por año; confirma norma Euro";
                    colorEtiqueta = "bg-amber-200 text-amber-950";
                }
            } else if (motor === "diesel") {
                if (anio >= 2016) {
                    etiqueta = "C probable por año; confirma norma Euro";
                    colorEtiqueta = "bg-emerald-200 text-emerald-950";
                } else if (anio === 2015) {
                    etiqueta = "B o C según fecha y homologación; confirma en DGT";
                    colorEtiqueta = "bg-amber-200 text-amber-950";
                } else if (anio >= 2006) {
                    etiqueta = "B probable por año; confirma norma Euro";
                    colorEtiqueta = "bg-amber-200 text-amber-950";
                }
            }

            // IEDMT, art. 70 de la Ley 38/1992: tramos por CO₂ (120, 160 y 200 g/km). Hay exenciones que no se calculan.
            const territorio = document.getElementById('dgt-territorio')?.value || 'peninsula';
            const elTerritorio = document.getElementById('dgt-territorio');
            const territorioLabel = elTerritorio ? elTerritorio.options[elTerritorio.selectedIndex].text.replace(/ \(.*\)$/, '') : 'Península';
            // Comunidades que han subido el tramo alto (Agencia Tributaria).
            const TIPO_ALTO_AUTONOMICO = __IEDMT_TIPO_ALTO_JSON__;
            let tipoImpositivo = 0;
            // Un BEV no debe heredar un tipo de CO₂ residual si el usuario cambia de motorización.
            if (motor !== 'electrico' && territorio !== 'ceuta') {
                if (co2 > 120 && co2 < 160) tipoImpositivo = territorio === 'canarias' ? 3.75 : 4.75;
                else if (co2 >= 160 && co2 < 200) tipoImpositivo = territorio === 'canarias' ? 8.75 : 9.75;
                else if (co2 >= 200) tipoImpositivo = territorio === 'canarias' ? 13.75 : (TIPO_ALTO_AUTONOMICO[territorio] || 14.75);
            }
            const cuotaImpuesto = base * (tipoImpositivo / 100);

            cajaResultado('res-dgt').innerHTML = `
                <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center items-center">
                    <div class="p-3 rounded-lg font-bold ${colorEtiqueta}">
                        <div class="text-xs">Distintivo DGT (orientativo)</div>
                        <div class="text-xs sm:text-sm mt-1">${etiqueta}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Potencia fiscal (BOE)</div>
                        <div class="text-xl font-extrabold text-slate-900">${cvf === null ? 'No estimable con estos datos' : num(cvf, 2) + ' CVF'}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Tramo fiscal IVTM (sin cuota local)</div>
                        <div class="text-xs font-bold text-slate-800 mt-1">${tramoIVTM}</div>
                    </div>
                    <div class="bg-white p-3 rounded-lg border">
                        <div class="text-xs text-slate-500">Impuesto de matriculación (IEDMT) · ${territorioLabel}${territorio === 'foral' ? '' : ` (${String(tipoImpositivo).replace('.', ',')} %)`}</div>
                        <div class="${territorio === 'foral' ? 'text-xs font-bold text-slate-800 mt-1' : 'text-xl font-bold text-amber-800'}">${territorio === 'foral' ? 'Lo fija tu Hacienda Foral: consúltala' : num(cuotaImpuesto, 0) + ' €'}</div>
                    </div>
                </div>
            `;
        }

        function leerPreferenciaPrivacidad() {
            try {
                const guardada = localStorage.getItem(AUTOCALC_CONSENT_KEY);
                if (!guardada) return null;
                const datos = JSON.parse(guardada);
                const maxEdadMs = 180 * 24 * 60 * 60 * 1000;
                if (!datos || !['analytics', 'essential'].includes(datos.choice) ||
                    !Number.isFinite(datos.timestamp) || Date.now() - datos.timestamp > maxEdadMs ||
                    datos.timestamp > Date.now()) {
                    localStorage.removeItem(AUTOCALC_CONSENT_KEY);
                    return null;
                }
                return datos.choice;
            } catch (error) {
                return null;
            }
        }

        function guardarPreferenciaPrivacidad(valor) {
            try {
                localStorage.setItem(AUTOCALC_CONSENT_KEY, JSON.stringify({
                    choice: valor,
                    timestamp: Date.now()
                }));
            } catch (error) {
                // Si el navegador bloquea el almacenamiento local, la elección solo se aplica en esta página.
            }
        }

        function eliminarCookiesAnalitica() {
            const cookies = document.cookie ? document.cookie.split(';') : [];
            const secure = window.location.protocol === 'https:' ? '; Secure' : '';
            cookies.forEach((cookie) => {
                const nombre = cookie.split('=')[0].trim();
                if (!/^_ga(?:_|$)/.test(nombre)) return;
                const expirada = nombre + '=; Max-Age=0; path=/; SameSite=Lax' + secure;
                document.cookie = expirada;
                if (window.location.hostname) {
                    document.cookie = expirada + '; domain=' + window.location.hostname;
                }
            });
        }

        function actualizarAnalitica(permitir) {
            if (!GOOGLE_ANALYTICS_ID) return;

            const claveDesactivacion = 'ga-disable-' + GOOGLE_ANALYTICS_ID;
            window[claveDesactivacion] = !permitir;

            if (!permitir) {
                if (typeof window.gtag === 'function') {
                    window.gtag('consent', 'update', {
                        analytics_storage: 'denied',
                        ad_storage: 'denied',
                        ad_user_data: 'denied',
                        ad_personalization: 'denied'
                    });
                }
                eliminarCookiesAnalitica();
                return;
            }

            if (document.querySelector('script[data-autocalc-analytics]')) {
                if (typeof window.gtag === 'function') {
                    window.gtag('consent', 'update', { analytics_storage: 'granted' });
                }
                return;
            }

            window.dataLayer = window.dataLayer || [];
            window.gtag = window.gtag || function() { window.dataLayer.push(arguments); };
            window.gtag('consent', 'default', {
                analytics_storage: 'denied',
                ad_storage: 'denied',
                ad_user_data: 'denied',
                ad_personalization: 'denied',
                wait_for_update: 500
            });
            window.gtag('js', new Date());
            window.gtag('consent', 'update', {
                analytics_storage: 'granted',
                ad_storage: 'denied',
                ad_user_data: 'denied',
                ad_personalization: 'denied'
            });
            window.gtag('config', GOOGLE_ANALYTICS_ID, {
                allow_google_signals: false,
                allow_ad_personalization_signals: false
            });

            const script = document.createElement('script');
            script.async = true;
            script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GOOGLE_ANALYTICS_ID);
            script.dataset.autocalcAnalytics = 'true';
            document.head.appendChild(script);
        }

        function gestionarCookies(modo) {
            const aceptarAnalitica = modo === 'analytics';
            guardarPreferenciaPrivacidad(aceptarAnalitica ? 'analytics' : 'essential');
            actualizarAnalitica(aceptarAnalitica);
            document.getElementById('cookie-banner').classList.add('hidden');
        }

        function mostrarPreferenciasCookies() {
            document.getElementById('cookie-banner').classList.remove('hidden');
        }

        function filtrarMapaWeb() {
            const input = document.getElementById('buscador-mapa');
            if (!input) return;
            const filtro = input.value.toLowerCase();
            document.querySelectorAll('.item-mapa').forEach(el => {
                el.style.display = el.innerText.toLowerCase().includes(filtro) ? '' : 'none';
            });
        }

        // Lectores de pantalla: cuando un resultado cambia y dejas de escribir, se lee su comienzo.
        function anunciarResultados() {
            const voz = document.getElementById('ac-anuncio');
            let espera;
            const observador = new MutationObserver(cambios => {
                const caja = cambios.map(c => c.target.nodeType === 1 ? c.target.closest('[id^="res-"]') : null).find(c => c && c.offsetParent);
                if (!caja) return;
                clearTimeout(espera);
                espera = setTimeout(() => { voz.textContent = caja.innerText.replace(/\s+/g, ' ').trim().slice(0, 220); }, 900);
            });
            document.querySelectorAll('[id^="res-"]').forEach(caja => observador.observe(caja, { childList: true, subtree: true }));
        }

        window.addEventListener('DOMContentLoaded', () => {
            leerParametrosURL();
            mcPintar();
            mcAplicar();
            // Antes que la analítica: así los datos del enlace nunca están en la dirección que se mide.
            mcLeerEnlace();
            window.addEventListener('hashchange', mcLeerEnlace);
            cambiarTab(tabDesdeHash() || TAB_INICIAL);
            calcularITV();
            calcularET();
            calcularConsumo();
            calcularConsumoReal();
            calcularAmortizacion();
            calcularMatricula();
            calcularDGT();
            calcularITP();
            mostrarFalloOBD();
            evaluarChecklist();
            cargarPieza();
            anunciarResultados();
            const preferenciaPrivacidad = leerPreferenciaPrivacidad();
            if (preferenciaPrivacidad === 'analytics') {
                actualizarAnalitica(true);
            } else if (preferenciaPrivacidad === 'essential') {
                // Analytics no se ha cargado; borrar posibles cookies heredadas de la versión anterior.
                eliminarCookiesAnalitica();
            } else {
                // Los consentimientos antiguos no se consideran válidos y sus cookies se limpian antes de volver a preguntar.
                eliminarCookiesAnalitica();
                document.getElementById('cookie-banner').classList.remove('hidden');
            }
        });
    </script>
</body>
</html>
"""


LEGACY_REDIRECTS = []


def bloque_zonas_desguaces():
    """Guía de desguaces e ITV por zona, integrada en la portada (antes, una página casi idéntica por zona)."""
    filas = "".join(
        f'<tr class="border-t border-slate-200"><th scope="row" class="py-2 pr-3 text-left align-top font-semibold">{escape(nombre)}</th>'
        f'<td class="py-2 pr-3 align-top">{escape(dist)}</td><td class="py-2 pr-3 align-top">{escape(desg)}</td><td class="py-2 align-top">{escape(itv)}</td></tr>'
        for _, nombre, dist, desg, itv in ZONAS_DESGUACES_ITV
    )
    return f"""
        <h2 id="zonas-desguaces" class="text-base font-bold text-slate-900 mt-6">Desguaces, recambios e ITV en el sur de Madrid y Toledo</h2>
        <p>Un desguace compensa sobre todo en carrocería, faros, retrovisores y llantas. Frenos, suspensión, dirección, correas y embrague, siempre nuevos. Compara antes el coste total en la calculadora de arriba.</p>
        <div class="overflow-x-auto" tabindex="0" role="region" aria-label="Desguaces e ITV por zona, se desplaza en horizontal"><table class="w-full text-xs text-slate-700" style="min-width:640px">
            <caption class="sr-only">Desguaces y estaciones ITV por zona</caption>
            <thead><tr class="text-left text-slate-500"><th scope="col" class="py-2 pr-3">Zona</th><th scope="col" class="py-2 pr-3">Distancia y accesos</th><th scope="col" class="py-2 pr-3">Desguaces cercanos</th><th scope="col" class="py-2">ITV y montaje</th></tr></thead>
            <tbody>{filas}</tbody>
        </table></div>
    """


def bloque_preguntas(preguntas):
    """Preguntas frecuentes a la vista: Google exige que el FAQPage del esquema esté también en la página."""
    filas = "".join(
        f'<details class="border-t border-slate-200 py-2"><summary class="cursor-pointer font-semibold text-slate-900">{escape(q)}</summary>'
        f'<p class="mt-1">{escape(a)}</p></details>'
        for q, a in preguntas
    )
    return f'<h2 class="text-base font-bold text-slate-900 mt-6">Preguntas frecuentes</h2>{filas}'


def write_legacy_redirect(filename, destination):
    """Sustituye una página antigua por una redirección a su calculadora con los datos rellenos.

    Las variantes (medidas, modelos, rutas, zonas) repetían el 90-99 % de la portada y Search
    Console las trataba como duplicadas. En el alojamiento la redirección es un 301 (vercel.json y public/_redirects); este
    fichero cubre cualquier otro alojamiento y nunca se indexa.
    """
    if not destination.startswith("/"):
        raise ValueError(f"Destino de redirección no relativo: {destination}")
    LEGACY_REDIRECTS.append({"source": "/" + filename, "destination": destination})
    url = escape(destination, quote=True)
    stub = (
        "<!DOCTYPE html>\n<html lang=\"es\"><head><meta charset=\"utf-8\">"
        f"<title>{escape(SITE_NAME)}</title>"
        "<link rel=\"icon\" type=\"image/svg+xml\" href=\"/favicon.svg\">"
        "<meta name=\"robots\" content=\"noindex, follow\">"
        f"<link rel=\"canonical\" href=\"{DOMINIO}{destination.split('?')[0]}\">"
        f"<meta http-equiv=\"refresh\" content=\"0; url={url}\">"
        f"<script>location.replace({json.dumps(destination)});</script>"
        f"</head><body><p>Esta página se ha integrado en <a href=\"{url}\">esta calculadora</a>.</p></body></html>\n"
    )
    with open(os.path.join(OUTPUT_DIR, filename), "w", encoding="utf-8") as out:
        out.write(stub)


def aviso_afiliacion_texto():
    return (
        '<aside class="fuentes" aria-label="Transparencia sobre publicidad y afiliación">'
        '<p><strong>Publicidad y enlaces de afiliación.</strong> AutoCalc puede recibir una comisión cuando una compra '
        'se realiza mediante un enlace afiliado, sin coste adicional para el usuario.</p>'
        f'<p><strong>Amazon:</strong> {AMAZON_DISCLOSURE}</p>'
        f'<p>{affiliate_disclosure_for_other_merchants()}</p></aside>'
    )


BOTON_REVOCAR_COOKIES = """
        <p><button type="button" class="cta" id="ac-revocar-cookies">Cambiar mi decisión sobre cookies</button>
        <span id="ac-revocar-ok" hidden> Hecho: volverás a ver el aviso de cookies en la próxima página.</span></p>
        <script>
        document.getElementById('ac-revocar-cookies').addEventListener('click', function () {
            try { localStorage.removeItem('autocalc_privacidad_v2'); } catch (e) {}
            // Igual que «Rechazar analítica»: borra las cookies de Google Analytics de este dominio.
            var secure = location.protocol === 'https:' ? '; Secure' : '';
            (document.cookie ? document.cookie.split(';') : []).forEach(function (c) {
                var nombre = c.split('=')[0].trim();
                if (!/^_ga(?:_|$)/.test(nombre)) return;
                var expirada = nombre + '=; Max-Age=0; path=/; SameSite=Lax' + secure;
                document.cookie = expirada;
                if (location.hostname) {
                    document.cookie = expirada + '; domain=' + location.hostname;
                    document.cookie = expirada + '; domain=.' + location.hostname.replace(/^www[.]/, '');
                }
            });
            document.getElementById('ac-revocar-ok').hidden = false;
        });
        </script>
"""


# AdSense solo se carga con anuncios activados y una CMP certificada: nunca antes de elegir.
ADSENSE_CLIENTE_ACTIVO = ADSENSE_CLIENT if ADSENSE_ADS_ENABLED and GOOGLE_CERTIFIED_CMP_CONFIGURED else ""
SCRIPT_ADSENSE = (
    '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client='
    f'{ADSENSE_CLIENTE_ACTIVO}" crossorigin="anonymous"></script>' if ADSENSE_CLIENTE_ACTIVO else ""
)


def compartir_javascript(html, pestana):
    """Saca el JavaScript de las calculadoras a un fichero común: se descarga una vez para todas las páginas.

    Lo único que cambia de una a otra, la calculadora abierta, se queda en la propia página.
    """
    inicio = html.rindex("<script>\n        const AMAZON_TAG")
    fin = html.index("</script>", inicio)
    codigo = html[inicio + len("<script>"):fin]
    propio = f'const TAB_INICIAL = "{pestana}";'
    if codigo.count(propio) != 1:
        raise ValueError("No se encuentra TAB_INICIAL en el JavaScript de las calculadoras")
    codigo = codigo.replace(propio, "const TAB_INICIAL = window.AC_PESTANA;")
    nombre = f"calculadoras.{hashlib.sha256(codigo.encode()).hexdigest()[:10]}.js"
    destino = os.path.join(OUTPUT_DIR, "app", nombre)
    if not os.path.exists(destino):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8") as out:
            out.write(codigo)
    return (html[:inicio] + f'<script>window.AC_PESTANA="{pestana}";</script>\n    <script src="/app/{nombre}" defer>' + html[fin:])


def render_page(
    filename, title, meta_desc, h1, subtitle,
    a1, p1, l1, a2, p2, l2, km, l100, initial_tab,
    table_html, seo_text, internal_links, faqs,
    robots="index, follow", pagina=None
):
    """La portada, o la página de una sola calculadora si llega `pagina` (src/calculadoras.py)."""
    canonical = f"{DOMINIO}/" + filename.removesuffix("index.html")
    adsense_script = ""
    if ADSENSE_CLIENTE_ACTIVO:
        adsense_script = SCRIPT_ADSENSE

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SoftwareApplication",
                "name": title,
                "applicationCategory": "UtilitiesApplication",
                "operatingSystem": "Web",
                "url": canonical,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in faqs
                ]
            }
        ]
    }

    if pagina:
        schema["@graph"][0]["name"] = h1
        schema["@graph"].append({
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Calculadoras", "item": f"{DOMINIO}/"},
                {"@type": "ListItem", "position": 2, "name": h1, "item": canonical},
            ],
        })

    html = calculadoras.recortar(PLANTILLA_HTML, pagina)
    if pagina:
        # El texto va justo debajo de la calculadora; al pie no se repite nada de la portada.
        html = re.sub(r'\n        <article class="mt-8.*?</article>\n', "\n", html, flags=re.S)
        if not pagina.candidatas:
            html = re.sub(r'\n        <div id="tabla-equivalencias-precalculada".*?</div>\n', "\n", html)
            html = re.sub(r'\n        <nav class="mt-8 bg-slate-100.*?</nav>\n', "\n", html, flags=re.S)
    replacements = {
        "__TEXTO_CALCULADORA__": (
            f'<article class="mt-8 bg-white p-6 rounded-2xl border border-slate-200 text-sm text-slate-600 space-y-3">{seo_text}</article>'
            if pagina else ""
        ),
        "__INDICE_CALCULADORAS__": "" if pagina else calculadoras.lista_portada(),
        # Solo en su página: la portada enlaza a ella, pero no carga con otra calculadora más.
        "__BLOQUE_ITP__": itp.bloque() if pagina and pagina.clave == "itp" else "",
        "__PAGINA_UNICA__": "true" if pagina else "false",
        "__SITE_NAME__": SITE_NAME,
        "__HOJA_ESTILOS__": enlace_estilos(),
        "__ICONOS_MARCA__": ICONOS_HEAD,
        "__LOGO_CABECERA__": logo_cabecera(),
        "__BOTON_MENU__": BOTON_MENU,
        "__BOTON_COMPARTIR__": BOTON_COMPARTIR,
        "__TIRA_CALCULADORAS__": tira_calculadoras(filename),
        "__MENU_LATERAL__": menu_lateral(filename),
        "__ESTILO_APP__": ESTILO_APP + ESTILO_TIENDAS + ESTILO_OFERTAS + calculadoras.ESTILO_INDICE,
        **{
            f"__TIENDAS_{sec.upper()}__": bloque_ofertas(sec, AWIN_PUBLISHER_ID)
            + bloque_seccion(sec, PATROCINADORES_ACTIVOS, AWIN_PUBLISHER_ID)
            for sec in SECCIONES_TIENDAS
        },
        "__SCRIPT_MENU__": SCRIPT_MENU,
        "__SCRIPT_CLICS__": script_clics(),
        "__SCRIPT_OFERTAS__": SCRIPT_OFERTAS,
        "__PAGE_TITLE__": title,
        "__META_DESC__": meta_desc,
        "__CANONICAL_URL__": canonical,
        "__ROBOTS_META__": robots,
        "__ADSENSE_HEAD__": adsense_script,
        "__SCHEMA_JSON__": json.dumps(schema, ensure_ascii=False),
        "__H1_TITLE__": h1,
        "__HERO_SUBTITLE__": subtitle,
        "__ANIO_ACTUAL__": str(date.today().year),
        "__OPCIONES_PIEZAS__": opciones_piezas(),
        "__PIEZAS_JSON__": json.dumps(datos_piezas(), ensure_ascii=False, separators=(",", ":")),
        "__AHORRO_MINIMO_JSON__": json.dumps(AHORRO_MINIMO),
        "__TARIFA_INDEPENDIENTE__": str(TARIFA_INDEPENDIENTE),
        "__TARIFA_OFICIAL__": str(TARIFA_OFICIAL),
        "__HITOS_MATRICULA_JSON__": json.dumps(HITOS_MATRICULA),
        "__ULTIMA_SERIE__": ULTIMA_SERIE_MATRICULA[0],
        "__FECHA_ULTIMA_SERIE__": ULTIMA_SERIE_MATRICULA[1],
        "__OPCIONES_IEDMT__": "\n".join(
            f'                            <option value="{clave}">{escape(nombre)}</option>'
            for clave, nombre, _ in IEDMT_TIPO_ALTO_AUTONOMICO
        ),
        "__IEDMT_TIPO_ALTO_JSON__": json.dumps({clave: tipo for clave, _, tipo in IEDMT_TIPO_ALTO_AUTONOMICO}),
        "__SECCION_GASOLINERAS__": carburantes.seccion(),
        "__SCRIPT_ITP__": itp.script(),
        "__SCRIPT_GASOLINERAS__": carburantes.script(),
        "__SECCION_MI_COCHE__": mi_coche.seccion(),
        "__SCRIPT_MI_COCHE__": mi_coche.script() + boletin.script(),
        "__NOTA_PRECIO_VIAJE__": carburantes.nota_precio("precio-litro") + carburantes.enlace_gasolineras(),
        "__NOTA_PRECIO_COMPARADOR__": carburantes.nota_precio("prec-a", "Vehículo A") + carburantes.nota_precio("prec-b", "Vehículo B")
        + carburantes.enlace_gasolineras(),
        "__OPCIONES_COMBUSTIBLE_VIAJE__": carburantes.opciones_combustible("gasolina95", calculo=True),
        "__OPCIONES_COMBUSTIBLE_A__": carburantes.opciones_combustible("gasolina95", calculo=True),
        "__OPCIONES_COMBUSTIBLE_B__": carburantes.opciones_combustible("diesel", calculo=True),
        "__PRECIO_GASOLINA__": f"{carburantes.precios_partida()[0]:.2f}",
        "__PRECIO_GASOLEO__": f"{carburantes.precios_partida()[1]:.2f}",
        "__URL_NORAUTO_MEDIDA__": url_norauto_medida(a2, p2, l2),
        "__URL_NEUMATICOSES_MEDIDA__": url_neumaticoses_medida(a2, p2, l2),
        "__VAL_A1__": str(a1),
        "__VAL_P1__": str(p1),
        "__VAL_L1__": str(l1),
        "__VAL_A2__": str(a2),
        "__VAL_P2__": str(p2),
        "__VAL_L2__": str(l2),
        "__VAL_KM__": str(km),
        "__VAL_L100__": str(l100),
        "__INITIAL_TAB__": initial_tab,
        "__PRECALC_TABLE_HTML__": table_html,
        "__SEO_TEXT_BLOCK__": seo_text,
        "__INTERNAL_LINKS_HTML__": internal_links,
        "__AMAZON_TAG__": AMAZON_TAG,
        "__AFFILIATE_LINK_TEMPLATES_JSON__": json.dumps(AFFILIATE_LINK_TEMPLATES, ensure_ascii=False),
        "__AFFILIATE_FIXED_DEEPLINKS_JSON__": json.dumps(AFFILIATE_FIXED_DEEPLINKS, ensure_ascii=False),
        "__AMAZON_DISCLOSURE__": AMAZON_DISCLOSURE,
        "__OTHER_AFFILIATE_DISCLOSURE__": affiliate_disclosure_for_other_merchants(),
        "__SIDEBAR_LEFT_AD_HTML__": render_sidebar_ad("sidebar_left", "autodoc", "AUTODOC · recambios para tu vehículo", "Consulta piezas nuevas por modelo o referencia y comprueba compatibilidad antes de comprar.", "https://www.autodoc.es/"),
        "__SIDEBAR_RIGHT_AD_HTML__": render_sidebar_ad("sidebar_right", "norauto", "Norauto · neumáticos y montaje", "Consulta disponibilidad y precio de montaje; confirma las condiciones en el centro.", "https://www.norauto.es/e/neumaticos.html", solo="itv consumo amortizacion dgt preitv"),
        "__INLINE_AD_HTML__": render_ad_slot("inline"),
        "__NOVEDADES__": bloque_novedades(),
        "__BOLETIN__": boletin.seccion(),
        "__GOOGLE_ANALYTICS_ID__": GOOGLE_ANALYTICS_ID,
        "__GOOGLE_SITE_VERIFICATION_TAG__": GOOGLE_SITE_VERIFICATION_TAG + ADSENSE_ACCOUNT_TAG,
    }

    for k, v in replacements.items():
        html = html.replace(k, v)

    if pagina:
        html = re.sub(r"(<h2 [^>]*>)\d[A-C]?\. ", r"\1", html)
        html = compartir_javascript(html, initial_tab)

    html = apply_affiliate_links(html)

    with open(os.path.join(OUTPUT_DIR, filename), "w", encoding="utf-8") as out:
        out.write(html)


PRECIOS_HOSTS_AFILIADOS = {"www.awin1.com", "awin1.com", "track.effiliation.com"}


def publicar_precios_neumaticos():
    """Copia los precios por medida (data/feeds/neumaticos) a public/datos/neumaticos.

    Solo pasan ofertas con enlace HTTPS de Awin o Effinity y campos conocidos; si no hay
    catálogos (p. ej. en local), la calculadora muestra los buscadores de tiendas.
    """
    import glob
    from urllib.parse import urlparse

    origen = os.path.join(BASE_DIR, "data", "feeds", "neumaticos")
    destino = os.path.join(OUTPUT_DIR, "datos", "neumaticos")
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    ficheros = sorted(glob.glob(os.path.join(origen, "*.json")))
    if not ficheros:
        return 0
    os.makedirs(destino, exist_ok=True)
    campos = ("merchant", "title", "brand", "price_eur", "url", "load_index", "speed_rating",
              "season", "fuel_class", "wet_class", "noise_db")
    publicados = 0
    for ruta in ficheros:
        nombre = os.path.basename(ruta)
        if not re.fullmatch(r"\d{3}-\d{2}-\d{2}\.json", nombre):
            continue
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        bloque = datos.get("data") or {}
        ofertas = []
        for o in bloque.get("offers") or []:
            url = str(o.get("url") or "")
            u = urlparse(url)
            if u.scheme != "https" or u.hostname not in PRECIOS_HOSTS_AFILIADOS:
                continue
            ofertas.append({k: o.get(k) for k in campos if o.get(k) is not None})
        if not ofertas:
            continue
        salida = {
            "generated_at_unix": datos.get("generated_at_unix"),
            "data": {
                "label": bloque.get("label"),
                "offer_count": bloque.get("offer_count"),
                "min_price_eur": min(o["price_eur"] for o in ofertas),
                "offers": ofertas,
            },
        }
        with open(os.path.join(destino, nombre), "w", encoding="utf-8") as f:
            json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
        publicados += 1
    return publicados


def publicar_indice_medidas():
    """Índice ligero para el navegador: medida → [precio mínimo, tiendas (n = Norauto, e = Neumaticos.es)]."""
    letras = {"norauto": "n", "neumaticos": "e"}
    indice = {
        "-".join(str(x) for x in medida): [precio, "".join(letras.get(t, "") for t in tiendas)]
        for medida, (precio, tiendas) in medidas_en_venta().items()
    }
    if not indice:
        return 0
    destino = os.path.join(OUTPUT_DIR, "datos")
    os.makedirs(destino, exist_ok=True)
    with open(os.path.join(destino, "medidas.json"), "w", encoding="utf-8") as f:
        json.dump(indice, f, separators=(",", ":"))
    return len(indice)


def publicar_precios_taller():
    """Un solo archivo con los precios que lee Contaller (contaller.es) junto a cada línea del presupuesto.

    Va todo junto para que AutoCalc no sepa qué pieza ni qué medida mira cada taller. Precios con IVA.
    Neumáticos: el más barato de la medida; en «rangos», [cuarto más barato, cuarto más caro] de las que
    tienen ofertas suficientes. Piezas: [cuarto más barato, mediana, cuarto más caro], las del comparador
    y las de RECAMBIOS_TALLER.
    """
    dia, _ = recambios.datos_catalogo()
    datos = {
        "fecha": dia,
        "neumaticos": {"-".join(str(x) for x in medida): precio for medida, (precio, _) in medidas_en_venta().items()},
        "rangos": rangos_neumaticos(),
        "piezas": {
            **{clave: [p["p25"], p["p50"], p["p75"]] for clave, p in recambios.precios_catalogo().items()},
            **recambios.precios_taller(),
        },
    }
    destino = os.path.join(OUTPUT_DIR, "datos")
    os.makedirs(destino, exist_ok=True)
    with open(os.path.join(destino, "taller.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, separators=(",", ":"))


def publicar_calculadoras(enlaces_medidas, sitemap_urls):
    """Una página por calculadora, con su texto y sus ejemplos (src/calculadoras.py)."""
    gasolina, gasoleo, fecha, fuente = carburantes.precios_partida()
    datos = calculadoras.Datos(
        gasolina=gasolina, gasoleo=gasoleo, fecha_precios=fecha, fuente_precios=fuente,
        rutas=RUTAS_ESPANA, medidas=MEDIDAS_ESPANA, en_venta=medidas_en_venta(), diametro=calcular_diametro,
        averias=calculadoras.averias_de_plantilla(PLANTILLA_HTML), zonas=bloque_zonas_desguaces(),
    )
    titulos = {g.slug: g.titulo for g in GUIAS}
    for p in calculadoras.PAGINAS:
        os.makedirs(os.path.dirname(os.path.join(OUTPUT_DIR, p.archivo)), exist_ok=True)
        render_page(
            p.archivo, f"{p.titulo} | {SITE_NAME}", p.descripcion, p.h1, p.entradilla,
            205, 55, 16, 225, 45, 17, 450, 5.8, p.seccion,
            generar_tabla_equivalencias_html(205, 55, 16) if p.candidatas else "",
            p.texto(datos) + bloque_preguntas(p.preguntas) + calculadoras.relacionadas(p, titulos),
            enlaces_medidas if p.candidatas else "", p.preguntas, pagina=p,
        )
        sitemap_urls.append((p.archivo, DOMINIO + p.ruta, p.h1))


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    sitemap_urls = []

    shutil.rmtree(os.path.join(OUTPUT_DIR, "app"), ignore_errors=True)
    publicar_marca(OUTPUT_DIR)
    publicar_estilos(OUTPUT_DIR)

    chips = []
    vistas = set()
    for a1, p1, l1, a2, p2, l2, _ in MEDIDAS_ESPANA:
        if (a1, p1, l1) not in vistas and len(chips) < 16:
            vistas.add((a1, p1, l1))
            chips.append(f'<a href="/calculadora-equivalencia-neumaticos.html?a1={a1}&amp;p1={p1}&amp;l1={l1}&amp;a2={a2}&amp;p2={p2}&amp;l2={l2}" rel="nofollow" class="text-xs bg-white hover:bg-amber-100 text-slate-700 px-2.5 py-1 rounded border border-slate-300 transition">{a1}/{p1} R{l1}</a>')
    chips.append('<a href="/pieza-desguace-o-nueva.html#zonas-desguaces" class="text-xs bg-amber-50 hover:bg-amber-200 text-slate-900 font-semibold px-2.5 py-1 rounded border border-amber-300 transition">Desguaces e ITV por zona</a>')
    chips.append('<a href="carga-vehiculo-electrico.html" class="text-xs bg-amber-50 hover:bg-amber-200 text-slate-900 font-semibold px-2.5 py-1 rounded border border-amber-300 transition">Calculadora de carga eléctrica</a>')
    chips.append('<a href="guia-cargadores-electricos.html" class="text-xs bg-amber-50 hover:bg-amber-200 text-slate-900 font-semibold px-2.5 py-1 rounded border border-amber-300 transition">Guía de cargadores eléctricos</a>')
    internal_links_html = "\n".join(chips)

    faqs_home = [
        ("¿Cómo saber la fecha de matriculación de un coche por su matrícula?",
         "Las tres letras de una matrícula española posterior a septiembre de 2000 se asignan en orden, así que permiten estimar el mes y el año. En «Matrículas, CVF y DGT» escribes las letras y ves la fecha aproximada. No sirve para coches importados o rematriculados: en esos casos vale la fecha de primera matriculación del permiso de circulación."),
        ("¿Cómo se calculan los caballos fiscales (CVF) de un coche en España?",
         "Se aplica la fórmula oficial del Anexo V del Reglamento General de Vehículos: CVF = 0,08 × (cilindrada / número de cilindros)^0,6 × número de cilindros. Es la de los motores de cuatro tiempos; en un eléctrico se divide la potencia efectiva en kW entre 5,152."),
        ("¿Qué neumáticos equivalentes acepta la ITV?",
         "Los que tienen un índice de carga y un código de velocidad iguales o superiores a los de la ficha técnica, un diámetro exterior que no varía más de un 3 % y una llanta compatible. Si no cumplen alguno de esos puntos, hace falta homologar la reforma."),
    ]
    seo_home = """
        <h2 class="text-base font-bold text-slate-900">Portal técnico del motor: equivalencias ITV, matrículas, gasolineras en tiempo real y recambios</h2>
        <p>En <strong>AutoCalc España</strong> dispones de todas las calculadoras esenciales para el conductor y el mecánico: equivalencia de neumáticos ITV (±3 %) y desplazamiento ET de llantas, precio de gasolineras hoy en tiempo real conectado al Ministerio, cálculo de consumo real de depósito, datador de matrículas españolas, calculadora de potencia fiscal (caballos fiscales CVF), diccionario de averías OBD2 y comparador de recambios y neumáticos en <strong>Autodoc, Norauto, Neumaticos.es y Amazon</strong>.</p>
    """ + bloque_preguntas(faqs_home)
    render_page(
        "index.html",
        f"Calculadora de neumáticos ITV, matrículas, consumo y gasolineras | {SITE_NAME}",
        "Calculadoras de motor: equivalencia de neumáticos ITV y ET, fecha por matrícula, caballos fiscales CVF, gasolineras baratas hoy, consumo real y recambios.",
        "Calculadoras técnicas de ITV, matrículas, gasolineras y recambios",
        "Equivalencias ITV y ET, datador de matrículas, caballos fiscales, gasolineras en vivo y comparador de Autodoc, Norauto, Neumaticos.es y desguaces.",
        205, 55, 16, 225, 45, 17, 450, 5.8, "itv",
        generar_tabla_equivalencias_html(205, 55, 16), seo_home, internal_links_html, faqs_home
    )
    sitemap_urls.append(("index.html", f"{DOMINIO}/", "Portada principal - Suite completa de calculadoras de motor"))

    publicar_calculadoras(internal_links_html, sitemap_urls)

    # Variantes antiguas: redirigen a la página de su calculadora, con los datos rellenos.
    procesadas = set()
    for a1, p1, l1, a2, p2, l2, _ in MEDIDAS_ESPANA:
        if (a1, p1, l1) in procesadas:
            continue
        procesadas.add((a1, p1, l1))
        write_legacy_redirect(
            f"equivalencia-neumaticos-{a1}-{p1}-r{l1}.html",
            f"/calculadora-equivalencia-neumaticos.html?a1={a1}&p1={p1}&l1={l1}&a2={a2}&p2={p2}&l2={l2}",
        )

    for slug_c, _, a1, p1, l1, a2, p2, l2, l100 in MODELOS_COCHES:
        write_legacy_redirect(
            f"neumaticos-itv-{slug_c}.html",
            f"/calculadora-equivalencia-neumaticos.html?a1={a1}&p1={p1}&l1={l1}&a2={a2}&p2={p2}&l2={l2}",
        )

    for slug_z, *_ in ZONAS_DESGUACES_ITV:
        write_legacy_redirect(f"desguaces-itv-{slug_z}.html", "/pieza-desguace-o-nueva.html")

    for orig, dest, km, l100 in RUTAS_ESPANA:
        slug_r = f"calcular-consumo-{orig.lower().replace(' ', '-')}-{dest.lower().replace(' ', '-')}.html"
        write_legacy_redirect(slug_r, f"/calculadora-coste-viaje.html?km={km}&l100={l100}")

    ev_filename = "carga-vehiculo-electrico.html"
    render_charge_page(
        os.path.join(OUTPUT_DIR, ev_filename), DOMINIO, SITE_NAME,
        ADSENSE_CLIENTE_ACTIVO, GOOGLE_ANALYTICS_ID, GOOGLE_SITE_VERIFICATION_TAG + ADSENSE_ACCOUNT_TAG,
        str(CFG.get("evdance_tracking_url", "") or ""), ev_filename
    )
    sitemap_urls.append((ev_filename, f"{DOMINIO}/{ev_filename}", "Calculadora de carga para coche eléctrico: tiempo, energía y potencia"))

    guide_filename = "guia-cargadores-electricos.html"
    render_charge_page(
        os.path.join(OUTPUT_DIR, guide_filename), DOMINIO, SITE_NAME,
        ADSENSE_CLIENTE_ACTIVO, GOOGLE_ANALYTICS_ID, GOOGLE_SITE_VERIFICATION_TAG + ADSENSE_ACCOUNT_TAG,
        str(AFFILIATE_LINK_TEMPLATES.get("evdance", "") or ""), guide_filename
    )
    sitemap_urls.append((guide_filename, f"{DOMINIO}/{guide_filename}", "Guía para elegir cargadores de coche eléctrico con opciones para comparar"))

    write_legacy_redirect("mapa-web.html", "/")

    contacto_publico = (
        f'<a href="mailto:{escape(EMAIL_CONTACTO, quote=True)}" class="underline">{escape(EMAIL_CONTACTO)}</a>'
        if EMAIL_CONTACTO and "tudominio" not in EMAIL_CONTACTO.lower()
        else '<strong>Correo de contacto pendiente de completar</strong>'
    )
    telefono_publico = (
        f'<a href="tel:{escape(TELEFONO_CONTACTO, quote=True)}" class="underline">{escape(TELEFONO_CONTACTO)}</a>'
        if TELEFONO_CONTACTO
        else '<strong>Teléfono no publicado</strong>'
    )
    titular_html = escape(TITULAR_NOMBRE) if TITULAR_NOMBRE else "<strong>Titular pendiente de completar</strong>"
    nif_html = escape(TITULAR_NIF) if TITULAR_NIF else "<strong>NIF pendiente de completar</strong>"
    localidad_html = escape(TITULAR_LOCALIDAD) if TITULAR_LOCALIDAD else "<strong>Localidad pendiente de completar</strong>"
    domicilio_html = escape(TITULAR_DOMICILIO) if TITULAR_DOMICILIO else "<strong>Domicilio pendiente de completar</strong>"
    texto_legal = f"""
        <h2>1. Titular del sitio</h2>
        <p>En cumplimiento del artículo 10 de la Ley 34/2002, de servicios de la sociedad de la información y de comercio electrónico (LSSI-CE), se informa de que {SITE_NAME} ({DOMINIO}) es un sitio web de <strong>{titular_html}</strong>, con NIF <strong>{nif_html}</strong> y domicilio en {domicilio_html}.</p>
        <p><strong>Correo de contacto:</strong> {contacto_publico}. <strong>Teléfono:</strong> {telefono_publico}. Más información sobre el titular en <a href="quienes-somos.html" class="underline">Quiénes somos</a>.</p>
        <h2>2. Objeto y condiciones de uso</h2>
        <p>El sitio ofrece calculadoras y guías gratuitas para conductores y talleres. Su uso es libre y no requiere registro. Los resultados son orientativos: no son asesoramiento técnico, jurídico ni fiscal, ni una certificación administrativa.</p>
        <p>Los cálculos de equivalencia de neumáticos e impuestos son orientativos. Una diferencia de diámetro de ±3 % no demuestra por sí sola que una medida sea equivalente o admisible en ITV. Verifique ficha técnica, homologación, índice de carga, código de velocidad, compatibilidad mecánica y normativa aplicable antes de realizar modificaciones.</p>
        <h2 id="como-ordenamos">3. Enlaces de afiliado, precios y orden de los resultados</h2>
        <p>{SITE_NAME} no vende productos. Algunos enlaces llevan a tiendas asociadas y pueden generar una comisión para el titular, sin coste adicional para el usuario; están señalados como enlaces de afiliado.</p>
        <p><strong>Qué ofertas aparecen.</strong> En los precios de neumáticos solo salen tiendas con las que tenemos acuerdo y que nos facilitan su catálogo (ahora, Norauto y Neumaticos.es). Puede haber precios mejores en otras tiendas.</p>
        <p><strong>En qué orden.</strong> Por este orden de importancia: 1) que el neumático alcance el índice de carga y el código de velocidad de la medida original indicada; 2) que haya al menos una oferta de cada tienda; 3) el precio, de menor a mayor. Ninguna tienda paga por salir antes y la comisión no cambia el orden.</p>
        <p><strong>Los precios.</strong> Se actualizan una vez al día desde los catálogos de las tiendas, por unidad y con IVA. No incluyen montaje ni envío, y Norauto añade aparte la ecotasa. Vale el precio que muestre la tienda al comprar. La disponibilidad, la entrega, la garantía y las condiciones de compra son responsabilidad de cada tienda, y el titular no responde del contenido de los sitios de terceros enlazados.</p>
        <h2>4. Propiedad intelectual</h2>
        <p>Los textos, el diseño, el logotipo y el código de {SITE_NAME} pertenecen a su titular, salvo las marcas y contenidos de terceros, que son de sus respectivos propietarios. Se permite enlazar libremente a cualquier página del sitio.</p>
        <h2>5. Legislación aplicable</h2>
        <p>Estas condiciones se rigen por la legislación española. Para cualquier controversia, las partes se someten a los juzgados y tribunales que correspondan conforme a la normativa de consumidores y usuarios.</p>
    """
    publicar_pagina_texto(
        OUTPUT_DIR, "aviso-legal.html", "Aviso legal y condiciones de uso",
        "Aviso legal y condiciones de uso del portal.", "Información legal conforme a la normativa LSSI-CE.",
        texto_legal + aviso_afiliacion_texto(), DOMINIO, GOOGLE_SITE_VERIFICATION
    )

    texto_privacidad = f"""
        <h2>1. Quién es el responsable</h2>
        <p>{titular_html}, NIF {nif_html}, con domicilio en {domicilio_html}. Contacto: {contacto_publico}.</p>
        <h2>2. Qué datos tratamos, para qué y con qué base</h2>
        <p>El sitio no tiene registro de usuarios ni formularios, y lo que escribes en las calculadoras se queda en tu navegador.</p>
        <div class="table-wrap"><table>
            <tr><th>Datos</th><th>Para qué</th><th>Base jurídica</th><th>Cuánto tiempo</th></tr>
            <tr><td>Dirección IP y datos técnicos de la petición</td><td>Servir la web y protegerla de abusos</td><td>Interés legítimo en que el sitio funcione y sea seguro</td><td>El que aplique el alojamiento en sus registros</td></tr>
            <tr><td>Uso del sitio: páginas vistas, dispositivo, zona aproximada y tienda en la que pulsas</td><td>Saber qué contenido resulta útil</td><td>Tu consentimiento, que puedes retirar cuando quieras</td><td>Como máximo, 14 meses en Google Analytics</td></tr>
            <tr><td>Tu correo y lo que nos escribas</td><td>Responderte</td><td>Interés legítimo en atender tu consulta</td><td>Hasta resolverla y mientras pueda haber responsabilidades</td></tr>
        </table></div>
        <h2>3. Quién más recibe datos</h2>
        <ul class="check">
            <li><strong>Cloudflare, Inc.</strong> (Estados Unidos) aloja la web como encargado del tratamiento.</li>
            <li><strong>Google Ireland Limited</strong> presta Google Analytics, solo si aceptas la analítica. Puede tratar datos en Estados Unidos.</li>
            <li><strong>Ministerio (Geoportal de Gasolineras):</strong> al elegir tu zona o un combustible que se vende en pocas gasolineras, o si ya lo elegiste, al abrir una calculadora que usa el precio del combustible, tu navegador le pide directamente los precios de la provincia o de ese combustible, así que recibe tu dirección IP. Si pulsas «Cerca de mí», tu posición se usa en tu navegador para medir distancias: ni la guardamos ni la enviamos, aunque las provincias que se piden dan una idea de la zona.</li>
            <li><strong>Mapa de tráfico:</strong> al abrirlo, tu navegador pide el dibujo del mapa al Instituto Geográfico Nacional (IGN), los precios al Ministerio y, si abres una cámara, su imagen a la DGT, así que reciben tu dirección IP. Lo que escribes en el buscador y en «Mi ruta» se envía al buscador CartoCiudad del IGN para encontrar el sitio. Para calcular la ruta, el origen y el destino, redondeados a unos diez metros, pasan por nuestro alojamiento en Cloudflare camino del IGN, sin tu dirección IP; no guardamos quién la pide. Si pulsas «Cerca de mí», tu posición solo coloca el mapa; si pulsas «Salgo de aquí», es el origen de la ruta.</li>
            <li><strong>Red Eléctrica (REE):</strong> solo si pulsas «Precio de la luz ahora» en la calculadora de carga; recibe tu dirección IP.</li>
            <li><strong>Tiendas y redes de afiliación:</strong> solo si pulsas uno de sus enlaces. Lo explicamos en el punto 5.</li>
        </ul>
        <p>Las transferencias a Estados Unidos se apoyan en el Marco de Privacidad de Datos UE-EE. UU. o en las cláusulas contractuales tipo de la Comisión Europea. No vendemos datos ni tomamos decisiones automatizadas con ellos.</p>
{boletin.privacidad(contacto_publico)}        <h2>4. Cookies y almacenamiento en tu navegador</h2>
        <div class="table-wrap"><table>
            <tr><th>Nombre</th><th>De quién</th><th>Para qué</th><th>Duración</th></tr>
            <tr><td><code>autocalc_privacidad_v2</code></td><td>Propia, necesaria</td><td>Recordar si aceptas o rechazas la analítica</td><td>180 días</td></tr>
            <tr><td><code>ac-menu-recogido</code></td><td>Propia, necesaria</td><td>Recordar si has plegado el menú</td><td>Hasta que borres los datos del navegador</td></tr>
            <tr><td><code>autocalc_mi_coche_v1</code></td><td>Propia, necesaria</td><td>Recordar los datos que guardas en «Mi coche»: combustible, consumo, kilómetros, neumático y fecha de la ITV; no se envían a ningún sitio</td><td>Hasta que lo borres ahí mismo o en los datos del navegador</td></tr>
            <tr><td><code>autocalc_mapa_v1</code></td><td>Propia, necesaria</td><td>Recordar qué has elegido ver en el mapa de tráfico; no se envía a ningún sitio</td><td>Hasta que borres los datos del navegador</td></tr>
            <tr><td><code>autocalc_carburante_v1</code></td><td>Propia, necesaria</td><td>Recordar tu zona, tu combustible, tu gasolinera y tus descuentos; no se envían a ningún sitio</td><td>Hasta que borres los datos del navegador</td></tr>
            <tr><td><code>autocalc-…</code> (copia de páginas)</td><td>Propia, necesaria</td><td>Abrir sin conexión lo último que has visto</td><td>Hasta la siguiente versión de la web</td></tr>
            <tr><td><code>_ga</code> y <code>_ga_*</code></td><td>Google Analytics, solo si aceptas</td><td>Distinguir visitas para medir el uso del sitio</td><td>Hasta 2 años</td></tr>
        </table></div>
        <p>Las cinco primeras no son cookies: se guardan en el almacenamiento de tu navegador. Safari, en iPhone, iPad y Mac, lo borra si pasas siete días usándolo sin entrar en {SITE_NAME}; con «Mi coche» puedes guardar un enlace para recuperar tus datos. Google Analytics no se carga hasta que pulsas «Aceptar analítica»; si la rechazas, no se carga. Puedes cambiar de opinión con el botón de abajo o con «Configurar cookies», al pie de las calculadoras y las guías. Ahora mismo no mostramos anuncios de Google; si algún día los activamos, te pediremos permiso antes.</p>
        <h2>5. Enlaces de afiliado</h2>
        <p>{AMAZON_DISCLOSURE} {affiliate_disclosure_for_other_merchants()}</p>
        <p>El enlace lleva el nombre de la página y del botón que has pulsado (por ejemplo, <code>portada.itv.cta-norauto</code>), para saber qué sitio de la web genera ventas. No lleva ningún dato tuyo.</p>
        <p>Cuando pulsas uno de estos enlaces sales de {SITE_NAME}. La tienda o su red de afiliación (Awin, Effinity o Amazon) pueden usar entonces sus propias cookies para saber que la compra viene de aquí, con el aviso y las opciones de su web. A nosotros solo nos llega el importe de la comisión y datos de la venta que no te identifican.</p>
        <h2>6. Tus derechos</h2>
        <p>Puedes pedir el acceso, la rectificación, la supresión, la oposición, la limitación o la portabilidad de tus datos, y retirar tu consentimiento, escribiendo a {contacto_publico}. Si crees que no te hemos atendido bien, puedes reclamar ante la <a href="https://www.aepd.es" class="underline" rel="noopener">Agencia Española de Protección de Datos</a>.</p>
        <p>Última revisión: 27 de diciembre de 2026.</p>
    """
    publicar_pagina_texto(
        OUTPUT_DIR, "privacidad-cookies.html", "Política de privacidad y cookies",
        "Política de privacidad, cookies y divulgación de afiliados.",
        "Transparencia sobre cookies, analítica y programas de afiliación.",
        texto_privacidad + BOTON_REVOCAR_COOKIES + aviso_afiliacion_texto(), DOMINIO, GOOGLE_SITE_VERIFICATION
    )

    web_titular = (
        f'<a href="{escape(TITULAR_WEB, quote=True)}" class="underline" rel="author">{escape(TITULAR_WEB.removeprefix("https://"))}</a>'
        if TITULAR_WEB else ""
    )
    texto_quienes = f"""
        <p>{SITE_NAME} es un proyecto de <strong>{titular_html}</strong>, técnico de sistemas en la zona de {localidad_html}. Trabaja en transformación digital, automatización, bases de datos e implantación de programas de gestión (ERP) para empresas, y también desarrolla Contaller, un programa de gestión para talleres mecánicos.</p>
        <h2>Por qué existe AutoCalc</h2>
        <p>Muchas dudas del día a día con el coche se resuelven con una cuenta: si una medida de neumático pasa la ITV, cuánto cuesta un viaje, cuándo compensa un diésel, un híbrido o un GLP, o cuántos caballos fiscales tiene un vehículo. AutoCalc reúne esas cuentas en un solo sitio, gratis, sin registro y pensado para usarse desde el móvil, tanto por conductores como por talleres.</p>
        <h2>Cómo trabajamos</h2>
        <ul class="check">
            <li>Los cálculos usan fórmulas conocidas y datos públicos, y se prueban antes de publicarse.</li>
            <li>Indicamos siempre cuándo un resultado es orientativo y qué hay que comprobar después (ficha técnica, homologación, taller).</li>
            <li>No publicamos opiniones ni valoraciones inventadas.</li>
        </ul>
        <h2>Cómo se mantiene</h2>
        <p>El sitio se financia con enlaces de afiliado a tiendas del motor, siempre señalados como tales. Si compras a través de ellos, la tienda puede pagar una comisión sin que a ti te cueste más. Las tiendas no influyen en los resultados de las calculadoras, y los precios que mostramos se actualizan cada día desde sus catálogos.</p>
        <h2>Contacto</h2>
        <p>Escríbenos a {contacto_publico} para avisar de un error, proponer una calculadora o hablar de una colaboración.{" Más sobre el autor en " + web_titular + "." if web_titular else ""}</p>
    """
    publicar_pagina_texto(
        OUTPUT_DIR, "quienes-somos.html", "Quiénes somos",
        f"Quién hace {SITE_NAME}, cómo trabajamos y cómo se mantiene el sitio.",
        "Quién hace AutoCalc España y cómo trabajamos.",
        texto_quienes + aviso_afiliacion_texto(), DOMINIO, GOOGLE_SITE_VERIFICATION
    )
    # Dirección que no existe: el alojamiento la sirve con el código 404. No va en el sitemap.
    publicar_pagina_texto(
        OUTPUT_DIR, "404.html", "Página no encontrada",
        "La dirección que buscas no existe o ha cambiado.",
        "La dirección no existe o ha cambiado. Prueba con una de estas calculadoras.",
        '<ul class="check">' + "".join(
            f'<li><a href="{p.ruta}">{escape(p.h1)}</a></li>' for p in calculadoras.PAGINAS
        ) + '<li><a href="/guias/">Todas las guías</a></li></ul>'
        + aviso_afiliacion_texto(),
        DOMINIO, robots="noindex,follow"
    )
    # Adonde vuelve quien se apunta al boletín: fuera de los buscadores y del sitemap.
    for archivo, titulo_b, entradilla_b, texto_b in boletin.PAGINAS if boletin.direccion(CFG) else ():
        publicar_pagina_texto(
            OUTPUT_DIR, archivo, titulo_b, entradilla_b, entradilla_b,
            texto_b + '<p><a href="/">Volver a las calculadoras</a></p>' + aviso_afiliacion_texto(),
            DOMINIO, robots="noindex,follow"
        )
    for archivo, url_guia, titulo_guia in publicar_guias(
        OUTPUT_DIR, DOMINIO, GOOGLE_SITE_VERIFICATION, script_anuncios=SCRIPT_ADSENSE, anuncio=render_ad_slot("guia")
    ):
        sitemap_urls.append((archivo, url_guia, titulo_guia))
    sitemap_urls.extend(precio_neumaticos.publicar(
        OUTPUT_DIR, DOMINIO, GOOGLE_SITE_VERIFICATION, script_anuncios=SCRIPT_ADSENSE, anuncio=render_ad_slot("guia"),
        aviso=aviso_afiliacion_texto(),
    ))
    sitemap_urls.extend(gasolineras.publicar(
        OUTPUT_DIR, DOMINIO, GOOGLE_SITE_VERIFICATION, script_anuncios=SCRIPT_ADSENSE, anuncio=render_ad_slot("guia")
    ))
    sitemap_urls.extend(mapa.publicar(
        OUTPUT_DIR, DOMINIO, GOOGLE_SITE_VERIFICATION, script_anuncios=SCRIPT_ADSENSE, anuncio=render_ad_slot("guia"),
        norauto=build_affiliate_url("norauto", "https://www.norauto.es/e/cita-taller.html"),
        tiendas=bloque_seccion("consumo", PATROCINADORES_ACTIVOS, AWIN_PUBLISHER_ID), aviso=aviso_afiliacion_texto(),
    ))
    sitemap_urls.append(("quienes-somos.html", f"{DOMINIO}/quienes-somos.html", "Quiénes somos: el equipo y la forma de trabajar de AutoCalc España"))

    # Las páginas legales aportan transparencia y deben poder descubrirse en buscadores.
    # No contienen datos de clientes ni requieren noindex; se incluyen explícitamente en sitemap.
    sitemap_urls.append(("aviso-legal.html", f"{DOMINIO}/aviso-legal.html", "Aviso legal y condiciones de uso de AutoCalc España"))
    sitemap_urls.append(("privacidad-cookies.html", f"{DOMINIO}/privacidad-cookies.html", "Política de privacidad, cookies y afiliación de AutoCalc España"))

    # Solo se publica el buscador cuando hay fragmentos generados y validados.
    eea_shards_dir = os.path.join(BASE_DIR, "build", "eea-shards")
    eea_manifest_path = os.path.join(eea_shards_dir, "manifest.json")
    if os.path.isfile(eea_manifest_path):
        with open(eea_manifest_path, "r", encoding="utf-8") as manifest_file:
            eea_manifest = json.load(manifest_file)
        if (
            eea_manifest.get("schema_version") == 1
            and isinstance(eea_manifest.get("manufacturers"), list)
            and eea_manifest.get("manufacturer_count") == len(eea_manifest["manufacturers"])
        ):
            eea_public_dir = os.path.join(OUTPUT_DIR, "eea-data")
            if os.path.exists(eea_public_dir):
                shutil.rmtree(eea_public_dir)
            shutil.copytree(eea_shards_dir, eea_public_dir)
            eea_page = r'''<!doctype html>
<html lang="es"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Buscador técnico de vehículos EEA | AutoCalc España</title>
<meta name="description" content="Busca variantes técnicas de turismos por fabricante y nombre comercial en el catálogo EEA. Carga datos bajo demanda.">
<link rel="canonical" href="__EEA_CANONICAL__">
<link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<style>
:root{color-scheme:light;--ink:#0f172a;--muted:#64748b;--line:#e2e8f0}
*{box-sizing:border-box}body{margin:0;background:#f8fafc;color:var(--ink);font:16px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1000px;margin:0 auto;padding:28px 18px 64px}.top{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
a{color:#92400e}h1{font-size:clamp(1.7rem,4vw,2.4rem);line-height:1.15;margin:24px 0 10px}p{color:#475569}
.panel{background:white;border:1px solid var(--line);border-radius:16px;padding:20px;margin:20px 0}
label{display:block;font-size:.9rem;font-weight:700;margin:12px 0 5px}input,select{width:100%;padding:12px;border:1px solid #cbd5e1;border-radius:10px;font:inherit;background:white}
.controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}.status{font-size:.9rem;color:var(--muted);margin:14px 0}
.item{padding:14px 0;border-top:1px solid var(--line)}.item h3{margin:0 0 5px;font-size:1.05rem}.meta{font-size:.9rem;color:#475569;overflow-wrap:anywhere}
.pill{display:inline-block;background:#fef3c7;border-radius:999px;padding:3px 9px;font-size:.8rem;margin:3px 5px 3px 0}
.notice{font-size:.9rem;background:#fffbeb;border:1px solid #fde68a;border-radius:12px;padding:12px}
</style></head><body><main>
<div class="top"><a href="./">← Volver a AutoCalc España</a><span id="dataset-meta" class="meta">Preparando catálogo…</span></div>
<h1>Buscador técnico de vehículos</h1>
<p>Consulta variantes publicadas en el conjunto de datos de la Agencia Europea de Medio Ambiente (EEA). Los resultados describen registros de la fuente; no certifican compatibilidad de piezas, neumáticos ni homologación ITV.</p>
<div class="panel"><div class="controls">
<div><label for="manufacturer">Fabricante</label><select id="manufacturer" disabled><option>Preparando catálogo…</option></select></div>
<div><label for="query">Modelo, tipo o versión</label><input id="query" type="search" placeholder="Ej. Golf, tipo, variante…" disabled></div>
</div><div id="status" class="status" role="status" aria-live="polite">Cargando manifiesto…</div>
<div class="notice" id="notice">Se descarga un pequeño manifiesto inicial. El archivo de variantes se solicita solo cuando eliges un fabricante.</div>
<div id="results" aria-live="polite"></div></div>
<p><small>Fuente y límites: catálogo EEA seleccionado para España y el año indicado en los metadatos. Puede no cubrir todos los vehículos en circulación. Los campos ausentes en la fuente no se deducen.</small></p>
</main><script>
(function(){
"use strict";
const select=document.getElementById("manufacturer"),query=document.getElementById("query"),status=document.getElementById("status"),results=document.getElementById("results"),meta=document.getElementById("dataset-meta"),notice=document.getElementById("notice");
const cache=new Map();let currentRecords=[];let manifestRef=null;
const fmt=n=>new Intl.NumberFormat("es-ES").format(Number(n)||0);
function el(tag,cls,text){const node=document.createElement(tag);if(cls)node.className=cls;if(text!==undefined)node.textContent=String(text);return node;}
function render(){
 const term=query.value.trim().toLocaleLowerCase("es");
 const found=currentRecords.filter(r=>[r.commercial_name,r.type,r.variant,r.version,r.type_approval,r.fuel].some(v=>String(v||"").toLocaleLowerCase("es").includes(term))).slice(0,100);
 results.replaceChildren();
 if(!found.length){results.append(el("p","status",term?"No hay coincidencias en este fabricante.":"Selecciona un fabricante para consultar sus variantes."));return;}
 results.append(el("p","status","Mostrando "+fmt(found.length)+" resultado(s)"+(currentRecords.length>found.length?" (máximo 100; concreta la búsqueda)":"")+"." ));
 for(const r of found){
  const item=el("article","item");item.append(el("h3","",r.commercial_name||"Nombre comercial no indicado"));
  const pills=[];if(r.fuel)pills.push("Combustible: "+r.fuel);if(r.engine_cc)pills.push("Cilindrada: "+fmt(r.engine_cc)+" cm³");
  if(r.power_kw)pills.push("Potencia: "+r.power_kw+" kW");if(r.co2_wltp_g_km)pills.push("CO₂ WLTP: "+r.co2_wltp_g_km+" g/km");
  if(r.electric_range_km)pills.push("Autonomía eléctrica: "+r.electric_range_km+" km");
  for(const p of pills)item.append(el("span","pill",p));
  const detail=[["Tipo",r.type],["Variante",r.variant],["Versión",r.version],["Homologación",r.type_approval],["Categoría",r.vehicle_category],["Masa (kg)",r.mass_kg],["Masa de ensayo WLTP (kg)",r.wltp_test_mass_kg],["Electricidad (Wh/km)",r.electricity_wh_km],["Registros",r.registration_count]].filter(pair=>pair[1]!==null&&pair[1]!==undefined&&pair[1]!=="");
  if(detail.length)item.append(el("p","meta",detail.map(pair=>pair[0]+": "+pair[1]).join(" · ")));results.append(item);
 }
}
async function loadManufacturer(name){
 results.replaceChildren();currentRecords=[];query.disabled=true;
 if(!name){status.textContent="Selecciona un fabricante para cargar sus variantes.";return;}
 const entry=manifestRef.manufacturers.find(m=>m.name===name);if(!entry)return;
 status.textContent="Cargando "+name+" ("+fmt(entry.variant_count)+" variantes)…";
 try{
  if(!cache.has(name)){const response=await fetch("./eea-data/"+encodeURIComponent(entry.file));if(!response.ok)throw new Error("HTTP "+response.status);
   const payload=await response.json();if(payload.manufacturer!==name||!Array.isArray(payload.records))throw new Error("El fragmento no coincide con el manifiesto.");cache.set(name,payload.records);}
  currentRecords=cache.get(name);query.disabled=false;status.textContent=fmt(currentRecords.length)+" variantes cargadas para "+name+".";render();
 }catch(error){status.textContent="No se pudo cargar el fragmento: "+error.message+". Comprueba que el conjunto de datos está completo.";results.replaceChildren();}
}
fetch("./eea-data/manifest.json").then(response=>{if(!response.ok)throw new Error("HTTP "+response.status);return response.json();}).then(manifest=>{
 if(manifest.schema_version!==1||!Array.isArray(manifest.manufacturers))throw new Error("Versión de manifiesto no compatible.");
 manifestRef=manifest;meta.textContent=fmt(manifest.variant_count)+" variantes · "+fmt(manifest.manufacturer_count)+" fabricantes";
 notice.textContent=(manifest.notice||"Catálogo EEA.")+" Se consulta por fabricante; no se descarga el índice completo.";
 select.replaceChildren(new Option("Selecciona fabricante…",""));for(const m of manifest.manufacturers)select.add(new Option(m.name+" ("+fmt(m.variant_count)+")",m.name));
 select.disabled=false;query.disabled=false;status.textContent="Elige fabricante para cargar solo su fragmento.";
}).catch(error=>{meta.textContent="Catálogo no disponible";status.textContent="No se pudo cargar el manifiesto: "+error.message+". La página solo se genera cuando el conjunto EEA fragmentado está disponible.";select.disabled=true;query.disabled=true;});
select.addEventListener("change",()=>loadManufacturer(select.value));query.addEventListener("input",render);
})();
</script></body></html>'''
            eea_page = eea_page.replace("__EEA_CANONICAL__", DOMINIO + "/buscador-vehiculos-eea.html")
            with open(os.path.join(OUTPUT_DIR, "buscador-vehiculos-eea.html"), "w", encoding="utf-8") as page_file:
                page_file.write(eea_page)
            sitemap_urls.append((
                "buscador-vehiculos-eea.html",
                f"{DOMINIO}/buscador-vehiculos-eea.html",
                "Buscador técnico de vehículos EEA por fabricante y variante",
            ))

    # Solo las guías llevan lastmod: son las únicas con una fecha de contenido apuntada a mano.
    # Poner la del despliegue en las demás diría que cambian cuando no lo hacen.
    fechas = fechas_guias() | gasolineras.fechas() | mapa.fechas()
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for archivo, full_url, _ in sitemap_urls:
        lastmod = f"\n    <lastmod>{fechas[archivo]}</lastmod>" if archivo in fechas else ""
        xml += f"  <url>\n    <loc>{full_url}</loc>{lastmod}\n  </url>\n"
    xml += "</urlset>\n"

    publicar_precios_neumaticos()
    publicar_indice_medidas()
    publicar_precios_taller()

    with open(os.path.join(OUTPUT_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)

    with open(os.path.join(OUTPUT_DIR, "legacy-redirects.json"), "w", encoding="utf-8") as f:
        json.dump(LEGACY_REDIRECTS, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUTPUT_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {DOMINIO}/sitemap.xml\n")

    # CNAME no configura GitHub Pages cuando se publica mediante Actions, pero
    # queda en el artefacto como registro coherente del modo de dominio elegido.
    cname_path = os.path.join(OUTPUT_DIR, "CNAME")
    if USE_CUSTOM_DOMAIN:
        with open(cname_path, "w", encoding="utf-8") as f:
            f.write(f"{CUSTOM_DOMAIN}\n")
    elif os.path.exists(cname_path):
        os.remove(cname_path)

    # IndexNow verification: a public root file whose filename and contents
    # both contain the same API key proves control of the submitted host.
    # The file is emitted only for the active custom-domain deployment.
    indexnow_key_filename = f"{INDEXNOW_KEY}.txt" if INDEXNOW_KEY else ""
    for existing_name in os.listdir(OUTPUT_DIR):
        if (
            re.fullmatch(r"[A-Fa-f0-9-]{8,128}\.txt", existing_name)
            and existing_name != indexnow_key_filename
        ):
            os.remove(os.path.join(OUTPUT_DIR, existing_name))
    if USE_CUSTOM_DOMAIN and INDEXNOW_KEY:
        with open(os.path.join(OUTPUT_DIR, indexnow_key_filename), "w", encoding="utf-8") as f:
            f.write(f"{INDEXNOW_KEY}\n")

    ads_txt_path = os.path.join(OUTPUT_DIR, "ads.txt")
    if ADSENSE_CLIENT:
        if not (ADSENSE_CLIENT.startswith("ca-pub-") and ADSENSE_CLIENT[7:].isdigit()):
            raise ValueError(
                "El valor adsense_client debe tener el formato ca-pub- seguido del identificador numérico de editor."
            )
        ads_pub = ADSENSE_CLIENT[3:]
        with open(ads_txt_path, "w", encoding="utf-8") as f:
            f.write(f"google.com, {ads_pub}, DIRECT, f08c47fec0942fa0\n")
    elif os.path.exists(ads_txt_path):
        # No publicar un registro ads.txt ficticio si AdSense aún no está configurado.
        os.remove(ads_txt_path)

    print(f"[OK] Portal v5.0 generado en ./public con {len(sitemap_urls)} paginas SEO.")


if __name__ == "__main__":
    main()