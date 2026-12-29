#!/usr/bin/env python3
"""Regression tests for affiliate disclosures and outbound-link handling."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from html import escape
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build import (  # noqa: E402
    ADSENSE_ADS_ENABLED, ADSENSE_CLIENT, GOOGLE_CERTIFIED_CMP_CONFIGURED,
    GOOGLE_SITE_VERIFICATION_TAG,
    AMAZON_DISCLOSURE, AFFILIATE_PARTNER_DOMAINS, apply_affiliate_links,
    build_affiliate_url, render_ad_slot, render_affiliate_sidebar,
    validate_commercial_contact,
)

PUBLIC = ROOT / "public"
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def main() -> int:
    legacy_file = PUBLIC / "legacy-redirects.json"
    legacy = {r["source"].lstrip("/") for r in json.loads(legacy_file.read_text(encoding="utf-8"))} if legacy_file.exists() else set()
    pages = sorted(page for page in PUBLIC.glob("*.html") if page.name not in legacy)
    if not pages:
        raise AssertionError("No hay páginas generadas en public/.")

    # Search Console verification is separate from the AdSense ad-serving library.
    if ADSENSE_CLIENT != "ca-pub-1754459878527476":
        raise AssertionError("El identificador de editor no coincide con el facilitado por el titular.")
    if ADSENSE_ADS_ENABLED:
        raise AssertionError("Los anuncios deben seguir desactivados hasta la aprobación y la CMP.")
    if GOOGLE_CERTIFIED_CMP_CONFIGURED:
        raise AssertionError("No se debe declarar una CMP certificada hasta completar la integración real.")
    ads_txt = PUBLIC / "ads.txt"
    expected_ads_line = "google.com, pub-1754459878527476, DIRECT, f08c47fec0942fa0"
    if not ads_txt.is_file() or expected_ads_line not in ads_txt.read_text(encoding="utf-8"):
        raise AssertionError("Falta ads.txt con la entrada de editor correcta.")

    for page in pages:
        html = page.read_text(encoding="utf-8")
        if AMAZON_DISCLOSURE not in html:
            raise AssertionError(f"Falta la declaración de Amazon en {page.name}.")
        # Search Console verification belongs on the homepage; editorial pages may use another template.
        if page.name == "index.html" and GOOGLE_SITE_VERIFICATION_TAG and GOOGLE_SITE_VERIFICATION_TAG not in html:
            raise AssertionError("Falta la etiqueta de verificación de Search Console en la página principal.")
        # The library may be present for publisher verification, but no ad unit may render
        # while ad serving is disabled. Check the actual placement markup, not the loader.
        adsense_unit = re.search(r"<ins\b[^>]*adsbygoogle", html, re.IGNORECASE)
        if not ADSENSE_ADS_ENABLED and adsense_unit:
            raise AssertionError(f"Se está mostrando una unidad AdSense con los anuncios desactivados en {page.name}.")
        if "Publicidad y enlaces de afiliación." not in html:
            raise AssertionError(f"Falta el aviso comercial en {page.name}.")
        if "__AFFILIATE_LINK_TEMPLATES_JSON__" in html or "__AMAZON_DISCLOSURE__" in html:
            raise AssertionError(f"Quedó un marcador de plantilla en {page.name}.")
        if page.name == "aviso-legal.html":
            contacto = str(CONFIG.get("contact_email", ""))
            telefono = str(CONFIG.get("contact_phone", ""))
            if contacto not in html or telefono not in html:
                raise AssertionError("El aviso legal debe mostrar el correo y teléfono de contacto configurados.")
            for clave in ("titular_nombre", "titular_nif", "titular_domicilio"):
                if not str(CONFIG.get(clave, "")).strip() or escape(str(CONFIG[clave])) not in html:
                    raise AssertionError(f"El aviso legal debe mostrar {clave} (artículo 10 de la LSSI-CE).")
            if "pendiente de completar" in html:
                raise AssertionError("El aviso legal no puede publicarse con datos pendientes de completar.")

    sample = '<a href="https://www.autodoc.es/search?keyword=alternador" target="_blank" rel="nofollow sponsored">Buscar AUTODOC</a>'
    direct = apply_affiliate_links(sample, {}, fixed_deeplinks={})
    direct_rel = re.search(r'rel="([^"]+)"', direct)
    if not direct_rel or "sponsored" in direct_rel.group(1) or "Enlace de afiliado" in direct:
        raise AssertionError("El enlace directo de AUTODOC se marca incorrectamente como afiliado.")

    # Awin generated a fixed deeplink for the alternator search. It must apply
    # only to this exact destination, never to other AUTODOC searches.
    fixed_deeplinks = {
        "autodoc": {
            "https://www.autodoc.es/search?keyword=alternador": "https://tidd.ly/4kBZbNX"
        }
    }
    fixed_tracked = apply_affiliate_links(sample, {}, fixed_deeplinks=fixed_deeplinks)
    fixed_rel = re.search(r'rel="([^"]+)"', fixed_tracked)
    if 'href="https://tidd.ly/4kBZbNX"' not in fixed_tracked:
        raise AssertionError("El deeplink fijo de Awin no se aplica al destino exacto.")
    if not fixed_rel or "sponsored" not in fixed_rel.group(1) or "Enlace de afiliado" not in fixed_tracked:
        raise AssertionError("El deeplink fijo debe marcarse como afiliado y llevar aviso visible.")
    other_search = '<a href="https://www.autodoc.es/search?keyword=filtros" target="_blank" rel="nofollow">Buscar filtros</a>'
    other_tracked = apply_affiliate_links(other_search, {}, fixed_deeplinks=fixed_deeplinks)
    if 'href="https://www.autodoc.es/search?keyword=filtros"' not in other_tracked or "tidd.ly" in other_tracked:
        raise AssertionError("El deeplink de alternador no debe redirigir búsquedas distintas.")
    if build_affiliate_url(
        "autodoc", "https://www.autodoc.es/search?keyword=alternador",
        templates={}, fixed_deeplinks=fixed_deeplinks
    ) != "https://tidd.ly/4kBZbNX":
        raise AssertionError("build_affiliate_url no devuelve el deeplink fijo aprobado.")
    if build_affiliate_url(
        "autodoc", "https://www.autodoc.es/search?keyword=filtros",
        templates={}, fixed_deeplinks=fixed_deeplinks
    ) != "https://www.autodoc.es/search?keyword=filtros":
        raise AssertionError("Un deeplink fijo no debe sustituir destinos distintos.")

    templates = {"autodoc": "https://tracking.example/click?destination={destination}"}
    tracked = apply_affiliate_links(sample, templates)
    tracked_rel = re.search(r'rel="([^"]+)"', tracked)
    encoded = quote("https://www.autodoc.es/search?keyword=alternador", safe="")
    if encoded not in tracked or not tracked_rel or "sponsored" not in tracked_rel.group(1):
        raise AssertionError("No se genera un enlace de seguimiento correctamente etiquetado.")
    if "Enlace de afiliado" not in tracked:
        raise AssertionError("Falta el aviso visible en un enlace rastreado.")
    if encoded not in build_affiliate_url("autodoc", "https://www.autodoc.es/search?keyword=alternador", templates):
        raise AssertionError("build_affiliate_url no codifica el destino.")
    if build_affiliate_url("autodoc", "https://www.autodoc.es/search?keyword=alternador", {}, fixed_deeplinks={}) != "https://www.autodoc.es/search?keyword=alternador":
        raise AssertionError("Sin plantilla, el destino debe permanecer directo.")

    # Solo se enlazan tiendas con programa de afiliación aprobado: cada comercio del
    # sistema debe tener plantilla, número de Awin o enlace fijo configurado.
    plantillas = CONFIG.get("affiliate_link_templates", {})
    awin = CONFIG.get("awin_advertiser_ids", {})
    for partner in AFFILIATE_PARTNER_DOMAINS:
        if not (str(plantillas.get(partner, "")).strip() or str(awin.get(partner, "")).strip()
                or CONFIG.get("affiliate_fixed_deeplinks", {}).get(partner)):
            raise AssertionError(f"{partner} está en la web sin programa de afiliación configurado.")

    # Ningún enlace de las páginas publicadas puede ir a una tienda sin afiliación:
    # solo redes de afiliación, Amazon con etiqueta, sitios oficiales y los propios.
    permitidos = ("awin1.com", "track.effiliation.com", "effi.click", "amazon.es",
                  "autocalc.es", "josejm.es", "dgt.es", "gob.es", "boe.es", "aepd.es", "geoportalgasolineras.es",
                  "openstreetmap.org")  # el crédito que pide su licencia en el mapa
    for page in PUBLIC.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        for host, url in [(m.group(2), m.group(1)) for m in re.finditer(r'<a\b[^>]*href="(https?://(?:www\.)?([^/"]+)[^"]*)"', html)]:
            if url.startswith("https://www.google.com/maps/dir/"):  # cómo llegar a una gasolinera
                continue
            if page.name == "privacidad-cookies.html" and url == "https://www.brevo.com/es/legal/privacypolicy/":
                continue  # quien envía el boletín, en su apartado de privacidad
            if not any(host == d or host.endswith("." + d) for d in permitidos):
                raise AssertionError(f"Enlace a {host} sin afiliación en {page.name}: {url[:80]}")
            if host.endswith("amazon.es") and "tag=" not in url:
                raise AssertionError(f"Enlace de Amazon sin etiqueta de afiliado en {page.name}")

    # A paid direct-sponsor placement remains sponsored even when it is not an affiliate link.
    paid_ad = '<a data-autocalc-paid-ad="true" href="https://sponsor.example/oferta" target="_blank" rel="sponsored nofollow">Publicidad</a>'
    paid_ad_html = apply_affiliate_links(paid_ad, {})
    paid_ad_rel = re.search(r'rel="([^"]+)"', paid_ad_html)
    if not paid_ad_rel or "sponsored" not in paid_ad_rel.group(1):
        raise AssertionError("Un patrocinio directo ha perdido rel=sponsored.")
    if "Enlace de afiliado" in paid_ad_html:
        raise AssertionError("Un patrocinio directo no debe etiquetarse falsamente como afiliación.")

    # Commercial display inventory must not be enabled before a public contact email is supplied.
    if not validate_commercial_contact("", "", {}):
        raise AssertionError("No debe bloquear el sitio cuando no hay anuncios configurados.")
    try:
        validate_commercial_contact("", "", {"inline": {"enabled": True}})
    except RuntimeError:
        pass
    else:
        raise AssertionError("Un anuncio directo no puede activarse sin correo de contacto.")
    if not validate_commercial_contact("editor@autocalc.es", "", {"inline": {"enabled": True}}):
        raise AssertionError("Un contacto configurado debe permitir validar el espacio publicitario.")

    try:
        validate_commercial_contact("contacto@tudominio.es", "", {"inline": {"enabled": True}})
    except RuntimeError:
        pass
    else:
        raise AssertionError("Un correo de ejemplo no puede habilitar publicidad display.")

    if render_ad_slot("inline", adsense_slots={"inline": "1234567890"}):
        raise AssertionError("No deben mostrarse bloques AdSense mientras ADSENSE_ADS_ENABLED esté desactivado.")
    if render_ad_slot("sidebar_left") or render_ad_slot("sidebar_right") or render_ad_slot("inline"):
        raise AssertionError("Las posiciones de anuncios no configuradas deben permanecer invisibles.")
    safe_slot = render_ad_slot("inline", direct_slots={
        "inline": {
            "enabled": True,
            "advertiser": "Taller Ejemplo",
            "headline": "<Oferta> especial",
            "body": "Texto comercial",
            "image_url": "",
            "target_url": "https://sponsor.example/oferta",
        }
    }, adsense_slots={})
    if 'aria-label="Publicidad de Taller Ejemplo"' not in safe_slot or 'rel="sponsored nofollow noopener"' not in safe_slot:
        raise AssertionError("El bloque de publicidad directa no tiene disclosure/rel correctos.")
    if "&lt;Oferta&gt; especial" not in safe_slot or "<Oferta>" in safe_slot:
        raise AssertionError("Los textos del patrocinador deben escaparse como texto plano.")

    # Side promos are invisible until an approved tracking template exists.
    sidebar_direct = render_affiliate_sidebar(
        "sidebar_left", "autodoc", "AUTODOC", "Buscar recambios",
        "https://www.autodoc.es/search?keyword=alternador", templates={}
    )
    if sidebar_direct:
        raise AssertionError("No debe aparecer un anuncio afiliado lateral sin tracking aprobado.")

    sidebar_tracked = render_affiliate_sidebar(
        "sidebar_left", "autodoc", "AUTODOC", "Buscar recambios",
        "https://www.autodoc.es/search?keyword=alternador",
        templates={"autodoc": "https://tracking.example/click?destination={destination}"}
    )
    sidebar_rel = re.search(r'rel="([^"]+)"', sidebar_tracked)
    if not sidebar_tracked or not sidebar_rel or "sponsored" not in sidebar_rel.group(1):
        raise AssertionError("La promoción lateral afiliada no tiene rel=sponsored.")
    if "Enlace de afiliado" not in sidebar_tracked or "AUTODOC" not in sidebar_tracked:
        raise AssertionError("La promoción lateral debe identificarse como afiliada y mostrar el comercio.")
    if quote("https://www.autodoc.es/search?keyword=alternador", safe="") not in sidebar_tracked:
        raise AssertionError("La promoción lateral no conserva su destino mediante el deeplink.")

    local_link = apply_affiliate_links('<a href="/privacidad-cookies.html">Privacidad</a>', {})
    if 'rel="nofollow"' in local_link:
        raise AssertionError("Se alteró indebidamente un enlace interno.")

    index_html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    amazon = re.findall(
        r'<a\b[^>]*href="https://(?:www\.)?amazon\.es/[^"]*tag=[^"]*"[^>]*>(.*?)</a\s*>',
        index_html,
        re.IGNORECASE | re.DOTALL,
    )
    if not amazon:
        raise AssertionError("No se encontraron enlaces Amazon etiquetados en la portada.")
    if any("Enlace de afiliado" not in body for body in amazon):
        raise AssertionError("Hay enlaces Amazon etiquetados sin aviso visible.")

    print(f"[OK] Avisos de afiliación y seguimiento validados en {len(pages)} páginas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
