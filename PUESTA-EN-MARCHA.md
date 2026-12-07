# Puesta en marcha de AutoCalc España

Última revisión: 7 de diciembre de 2026.

Esta lista recoge lo que queda pendiente para monetizar autocalc.es. Cada paso indica quién lo hace: **tú** (en un panel externo) o **el repositorio** (se hace solo al hacer push).

## 1. Afiliados

### Norauto (Awin)

El generador ya construye los deeplinks de Awin. Solo falta el ID del anunciante.

1. **Tú:** entra en Awin → *Anunciantes* → *Mis programas*. Busca Norauto ES. Copia el número de la columna *ID* (es el `awinmid`).
2. **Tú:** en GitHub, edita `config.json` y pega el número en `"awin_advertiser_ids": { "norauto": "AQUÍ" }`. Haz commit en `main`.
3. **El repositorio:** se regenera la web. Todos los enlaces a norauto.es pasan a `https://www.awin1.com/cread.php?awinmid=…&awinaffid=3126791&ued=…`. Llevan `rel="sponsored"` y la etiqueta visible «Enlace de afiliado».

Tu ID de publisher de Awin (`awinaffid=3126791`) ya figura en la configuración. Para cualquier otro comercio aprobado en Awin, añade su línea `"comercio": "awinmid"` en el mismo bloque. Los comercios válidos están en `AFFILIATE_PARTNER_DOMAINS`, dentro de `src/build.py`.

### AUTODOC ES (Effinity u otra red)

Ahora mismo solo hay un deeplink fijo (`tidd.ly`, búsqueda «alternador»). El resto de enlaces a autodoc.es salen directos y no generan comisión.

1. **Tú:** en el panel de la red donde aprobaron AUTODOC ES, abre el generador de enlaces profundos (*deeplink*). Genera uno hacia `https://www.autodoc.es/` y fíjate en qué parte del enlace va la URL de destino.
2. **Tú:** sustituye la URL de destino por `{destination}` y pega el resultado en `affiliate_link_templates.autodoc`. Si la red solo da enlaces cortos fijos (tipo `tidd.ly`), añádelos uno a uno en `affiliate_fixed_deeplinks.autodoc`.
3. Si no lo ves claro, pásale a Claude un enlace de ejemplo generado por la red y él rellena la plantilla.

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
