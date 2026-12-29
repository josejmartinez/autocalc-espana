# Puesta en marcha de AutoCalc España

Última revisión: 23 de diciembre de 2026.

Esta lista recoge lo que queda pendiente para monetizar autocalc.es. Cada paso indica quién lo hace: **tú** (en un panel externo) o **el repositorio** (se hace solo al hacer push).

## 1. Afiliados

### Estado (23 de diciembre de 2026)

| Comercio | Red | Configuración | Estado |
| --- | --- | --- | --- |
| AUTODOC ES | Awin (awinmid 120163) | `awin_advertiser_ids.autodoc` | Activo en todos los enlaces a autodoc.es |
| Norauto ES | Effinity (id_compteur 23335562) | `affiliate_link_templates.norauto` | Activo en todos los enlaces a norauto.es |
| EVDANCE | Awin (awinmid 67740) | `affiliate_link_templates.evdance` | Ya estaba activo |
| Neumaticos ES | Awin (awinmid 11552) | `awin_advertiser_ids.neumaticoses` | Activo: precios diarios y enlace a la medida |
| Motoblouz ES | Effinity (id_compteur 23335564) | `affiliate_link_templates.motoblouz` | Activo |
| Tirendo, neumaticos-online.es, neumaticosdemoto.es, Ottocast | Awin | `awin_programas_aprobados` o la API de Awin | Activos en su sección |
| Amazon | Afiliados de Amazon | `amazon_tag` | Activo; necesita 3 ventas para no cerrar la cuenta |

**Antes de cambiar la dirección de una tienda, ábrela.** Del 7 al 23 de diciembre los enlaces de Norauto por medida llevaron a un error 404. `scripts/test_enlaces_tiendas.py` tiene la lista de direcciones comprobadas y falla si aparece otra.

Notas de las condiciones de cada programa:

- **AUTODOC (Awin):** no paga comisión por neumáticos. Prohíbe pujar por la marca y los anuncios CSS/Bing. Cookie de 45 días según el programa.
- **Norauto (Effinity):** Effinity marca el programa como «inactivo» hasta que entren clics o ventas. Se activa solo.
- El deeplink fijo `tidd.ly` de AUTODOC que hay en `affiliate_fixed_deeplinks` ya no se usa, porque la plantilla de Awin tiene prioridad.

### Añadir otro comercio

- **Awin:** añade `"comercio": "awinmid"` en `awin_advertiser_ids`. El awinmid es el «Identificador» que aparece en la ficha del anunciante.
- **Effinity u otra red:** genera un deeplink en el panel, sustituye la URL de destino por `{destination}` y pega el resultado en `affiliate_link_templates`.
- El comercio tiene que estar en `AFFILIATE_PARTNER_DOMAINS` (`src/build.py`).

### Saber qué sitio de la web vende

Desde el 23 de diciembre, al pulsar un enlace de Awin o Effinity se le añade de dónde sale: página, calculadora y botón (por ejemplo, `portada.itv.precios-neumaticos` o `leer-codigo-averia-obd2`). No identifica a nadie y funciona aunque el visitante rechace la analítica.

- **Awin:** *Informes → Referencias de clic* (Click References).
- **Effinity:** columna `effi_id` en las estadísticas.
- **Amazon** no lo admite así: haría falta crear un identificador de seguimiento por sección en su panel.

### Amazon

El tag `autocalces-21` ya está en todos los enlaces de Amazon. **Tú:** confirma en afiliados.amazon.es que la cuenta está aceptada y que `autocalc.es` figura entre los sitios. Recuerda que Amazon cierra la cuenta si no hay 3 ventas cualificadas en 180 días.

## 1 bis. AdSense (revisado el 19 de diciembre de 2026)

- Estado en AdSense: **«Requiere su atención · Contenido de poco valor»** (última revisión del 26/10/2026). El aviso de `ads.txt` es antiguo: hoy `autocalc.es/ads.txt` responde bien.
- **Tú:** añade la información de pago en AdSense (lo pide el aviso del panel).
- **Repositorio:** todas las páginas llevan `google-adsense-account`; se han añadido dos guías con datos propios (tabla de equivalencias de neumáticos y año de una matrícula).
- **Tú, cuando se publique:** en AdSense › Sitios › autocalc.es, pide una nueva revisión.
- **Después de la aprobación:** crea el mensaje RGPD en AdSense › Privacidad y mensajes (es la CMP certificada de Google), pon `google_certified_cmp_configured` y `adsense_ads_enabled` a `true` en `config.json` y quita el banner propio de analítica para no mostrar dos avisos.
- **Huecos ya preparados** (ensayado el 23 de diciembre con los anuncios encendidos en una copia): bajo la calculadora abierta (`adsense_slots.inline`), a mitad y al final de cada guía (`adsense_slots.guia`) y en la columna derecha en pantallas grandes (`sidebar_left`, `sidebar_right`). Reservan 280 px para que la página no salte. Si no creas bloques, los anuncios automáticos funcionan solo con los dos interruptores. Las páginas legales nunca llevan anuncios.

## 2. Alojamiento: Cloudflare

autocalc.es se sirve desde Cloudflare desde el 23 de diciembre de 2026 a las 22:45. **Por qué:** el plan gratuito de Vercel (Hobby) solo admite uso personal y no comercial; el de Cloudflare no pone esa condición y no limita las visitas a una web estática.

- **Publicar:** cada cambio en `main` se publica solo. En Cloudflare es el proyecto `autocalc-espana` (*Workers & Pages*), con la orden `bash scripts/generar_web.sh`.
- **Copia de pruebas:** `autocalc-espana.javierprimero.workers.dev`, siempre con `noindex`.
- **Direcciones y cabeceras:** las genera `scripts/preparar_cloudflare.py`; `scripts/test_cloudflare.py` comprueba que no falte ninguna.
- **Dominio:** sigue registrado en Piensa Solutions (caduca el 17 de octubre de 2027). Los DNS se gestionan en Cloudflare: servidores `aaron.ns.cloudflare.com` y `jacqueline.ns.cloudflare.com`. `www.autocalc.es` redirige a `autocalc.es` con un 301. Los dos TXT hay que conservarlos: uno verifica Search Console.

**Comprobado en producción tras el cambio:** certificado, https obligatorio, 20 páginas del sitemap, 132 redirecciones, `www`, `ads.txt`, `robots.txt`, página 404, cabeceras y que Cloudflare no añade código a las páginas.

**Pendiente, a partir del 30 de diciembre:** desconectar Vercel y borrar `vercel.json` y `scripts/sync_vercel_redirects.py`. Hasta entonces, Vercel sigue publicando lo mismo como reserva.

**Para volver a Vercel mientras exista:** en Cloudflare, quita `autocalc.es` de los dominios del proyecto y crea dos registros A sin proxy, 216.198.79.1 y 64.29.17.1.

Si añades una dirección antigua que deba redirigir, ejecuta `scripts/sync_vercel_redirects.py` mientras exista `vercel.json`; en Cloudflare se hace solo.

## 3. Search Console, AdSense y legal

- [x] Propiedad en Search Console y sitemap enviado (22 de diciembre).
- [x] Aviso legal con la identidad completa del titular.
- [x] Política de privacidad con base jurídica, plazos, destinatarios y tabla de cookies (23 de diciembre).
- [ ] AdSense: datos de pago y resultado de la revisión (punto 1 bis).

## 3 bis. Datos que hay que revisar a mano

Están en `src/catalogo.py`, cada uno con su fecha:

- **Última serie de matrícula** (`HITOS_MATRICULA` y `ULTIMA_SERIE_MATRICULA`): una vez al mes. Si se retrasa, la calculadora dice «posterior al…» en vez de inventar una fecha.
- **Impuesto de matriculación** (`IEDMT_TIPO_ALTO_AUTONOMICO`): cada enero, con la tabla de la Agencia Tributaria.

El precio de partida de los carburantes ya no se toca a mano: `carburantes.yml` lo saca cada viernes del boletín de la
Comisión Europea y lo deja en `data/feeds/carburantes.json`. El de cada gasolinera lo pide el navegador al Ministerio
en el momento (`src/carburantes.py`); los servidores de GitHub no pueden pedirlo, porque el Ministerio no les responde.

Las páginas de cada provincia (`/gasolineras/madrid.html`…) se renuevan dos veces al día con `gasolineras.yml`. El Ministerio
no contesta a GitHub, así que la lista pasa por un puente en Cloudflare, el Worker `autocalc-carburantes`
(`workers/carburantes/`). Si deja de funcionar, las páginas siguen en pie con la fecha de los últimos precios.

## 3 ter. Velocidad y accesibilidad

Medido el 23 de diciembre en local, móvil simulado y mediana de cinco pasadas de Lighthouse: 97/100 en rendimiento y 65 KB en total. axe no encuentra fallos en ninguna de las 26 vistas. `scripts/test_app_accesible.py` vigila lo básico.

La web se puede instalar en el móvil (`manifest.webmanifest`) y abre sin conexión lo último visto (`sw.js`, que siempre pide antes la página a la red).

Si añades una clase de estilo nueva, ejecuta `scripts/compilar_estilos.sh`; `scripts/test_estilos.py` avisa si falta.

## 4. Tráfico desde Contaller

La app `app.contaller.es` incluye un acceso «Comparador de recambios (AutoCalc)» que abre autocalc.es con `utm_source=contaller`. En GA4 → *Adquisición*, filtra por esa fuente para medir clics y comisiones que llegan desde talleres.
