# Puesta en marcha de AutoCalc España

Última revisión: 7 de diciembre de 2026.

Esta lista recoge lo que queda pendiente para monetizar autocalc.es. Cada paso indica quién lo hace: **tú** (en un panel externo) o **el repositorio** (se hace solo al hacer push).

## 1. Afiliados

### Estado (7 de diciembre de 2026)

| Comercio | Red | Configuración | Estado |
| --- | --- | --- | --- |
| AUTODOC ES | Awin (awinmid 120163) | `awin_advertiser_ids.autodoc` | Activo en todos los enlaces a autodoc.es |
| Norauto ES | Effinity (id_compteur 23335562) | `affiliate_link_templates.norauto` | Activo en todos los enlaces a norauto.es |
| EVDANCE | Awin (awinmid 67740) | `affiliate_link_templates.evdance` | Ya estaba activo |

Notas de las condiciones de cada programa:

- **AUTODOC (Awin):** no paga comisión por neumáticos. Prohíbe pujar por la marca y los anuncios CSS/Bing. Cookie de 45 días según el programa.
- **Norauto (Effinity):** Effinity marca el programa como «inactivo» hasta que entren clics o ventas. Se activa solo.
- El deeplink fijo `tidd.ly` de AUTODOC que hay en `affiliate_fixed_deeplinks` ya no se usa, porque la plantilla de Awin tiene prioridad.

### Añadir otro comercio

- **Awin:** añade `"comercio": "awinmid"` en `awin_advertiser_ids`. El awinmid es el «Identificador» que aparece en la ficha del anunciante.
- **Effinity u otra red:** genera un deeplink en el panel, sustituye la URL de destino por `{destination}` y pega el resultado en `affiliate_link_templates`.
- El comercio tiene que estar en `AFFILIATE_PARTNER_DOMAINS` (`src/build.py`).
- Pendiente: **Neumaticos ES** (Awin 11552) y **Motoblouz ES** (Effinity) están aprobados, pero la web no los enlaza todavía.

### Amazon

El tag `autocalces-21` ya está en todos los enlaces de Amazon. **Tú:** confirma en afiliados.amazon.es que la cuenta está aceptada y que `autocalc.es` figura entre los sitios. Recuerda que Amazon cierra la cuenta si no hay 3 ventas cualificadas en 180 días.

## 2. Despliegue en Vercel

- **Hecho:** `vercel.json` define el build (`python3 src/build.py`, reseñas y guía de cargadores) y la salida en `public/`. El proyecto `autocalc-espana` de Vercel queda conectado al repositorio. Cada push a `main` despliega y cada PR genera una preview.
- **CI:** GitHub Actions sigue ejecutando todas las validaciones. Mientras el dominio apunte a GitHub Pages, también publica allí.
- **Tú, cuando la preview de Vercel esté verificada:**
  1. En Vercel → proyecto `autocalc-espana` → *Domains*, añade `autocalc.es` y `www.autocalc.es`.
  2. En Piensa Solutions, cambia los registros DNS que indique Vercel (normalmente `A @ → 76.76.21.21` y `CNAME www → cname.vercel-dns.com`). Elimina los registros A de GitHub Pages (185.199.108-111.153). **No toques** los TXT de verificación ni los MX.
  3. Espera a que Vercel marque el dominio como válido con HTTPS. Después, en GitHub → *Settings* → *Pages*, quita el dominio personalizado. Pide a Claude que retire el job `deploy` del workflow (las validaciones se mantienen).
  4. En Search Console, vuelve a enviar `https://autocalc.es/sitemap.xml`.

## 3. Search Console, AdSense y legal

Pendiente desde `MONETIZACION-Y-SEARCH-CONSOLE.md`:

- [ ] Propiedad de dominio `autocalc.es` en Search Console (TXT en Piensa Solutions) y envío del sitemap.
- [ ] URL del flujo de GA4 actualizada a `https://autocalc.es`.
- [ ] Aviso legal con la identidad completa del titular (nombre/NIF o razón social, contacto).
- [ ] Solicitud de AdSense. Cuando la aprueben: integrar una CMP certificada por Google (TCF v2.2). Después, poner `google_certified_cmp_configured` y `adsense_ads_enabled` a `true` y rellenar `adsense_slots`.

## 4. Tráfico desde Contaller

La app `app.contaller.es` incluye un acceso «Comparador de recambios (AutoCalc)» que abre autocalc.es con `utm_source=contaller`. En GA4 → *Adquisición*, filtra por esa fuente para medir clics y comisiones que llegan desde talleres.
