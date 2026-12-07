# Catálogos de afiliados procesados

Los genera a diario `.github/workflows/feeds.yml` con `rust/autocalc-feeds`. No se editan a mano.

| Fichero | Contenido |
| --- | --- |
| `neumaticos.json` | Resumen por medida (`205-55-16`): etiqueta, número de ofertas, precio mínimo y tiendas |
| `neumaticos/<medida>.json` | Las 8 ofertas más baratas de cada medida, con enlace de afiliado, carga, velocidad, temporada y etiqueta europea |
| `recambios-ean.json` | Recambios con el mismo EAN en varias tiendas, ordenados por diferencia de precio |

Las ofertas de neumáticos de AUTODOC se excluyen porque ese programa no paga comisión por neumáticos.
