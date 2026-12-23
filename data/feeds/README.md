# Catálogos de afiliados procesados

Los genera a diario `.github/workflows/feeds.yml` con `rust/autocalc-feeds`. No se editan a mano.

| Fichero | Contenido |
| --- | --- |
| `neumaticos.json` | Resumen por medida (`205-55-16`): etiqueta, número de ofertas, precio mínimo y tiendas |
| `neumaticos/<medida>.json` | Hasta 12 ofertas por medida: la más barata de cada tienda, la más barata que cumple cada índice y las siguientes por precio, con enlace de afiliado, carga, velocidad, temporada y etiqueta europea |
| `recambios-ean.json` | Recambios con el mismo EAN en varias tiendas, ordenados por diferencia de precio |
| `recambios-precios.json` | Precio de cada familia de recambio en AUTODOC: referencias, mediana y mitad central (percentiles 25 y 75) |

Las ofertas de neumáticos de AUTODOC se excluyen porque ese programa no paga comisión por neumáticos.
