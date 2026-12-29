# Artículos de AutoCalc

Un artículo nuevo cada semana, los martes, en `src/guias.py`. Lo prepara una tarea programada y se publica
cuando José fusiona el PR. Uno bueno por semana, no más: AdSense ya rechazó la web una vez por «contenido de
poco valor» y Google dejó sin indexar decenas de páginas parecidas entre sí.

## Qué tiene que cumplir

1. **Responde a una pregunta que alguien teclea en el buscador.** La respuesta va al principio.
2. **Aporta algo que no esté en las demás webs:** nuestros precios de `data/feeds/`, una cuenta hecha con una
   calculadora, una tabla propia o la norma bien explicada. Si no hay nada propio que aportar, cambia de tema.
3. **Fuentes primarias** para leyes, plazos, multas y cifras: BOE, DGT, MITECO, IDAE, EUR-Lex, OCU, fabricantes.
   Ábrelas ese día. Lo que no se pueda comprobar, no se escribe. No se copian frases de otras webs.
4. **No repite** una guía publicada. Si el tema se parece, se amplía la que hay y se le pone `revisada`.
5. Nada de opiniones, pruebas ni experiencias inventadas: ni «hemos probado» ni «el mejor de 2027».
6. Seguridad primero: frenos, airbag, alta tensión o gas, al taller.
7. Entre 700 y 1.500 palabras, frases cortas, tablas para comparar, preguntas frecuentes al final. Mismo tono que
   las guías publicadas: de tú, sin relleno ni frases de vendedor.

## Enlaces que pagan

- Dos a cuatro por artículo, donde de verdad ayudan a comprar lo que se acaba de explicar. Una tabla de precios
  puede llevar un enlace por fila.
- `_amazon("busqueda+con+mas", "Texto")` para accesorios; `_tienda("autodoc" | "norauto" | "neumaticoses" |
  "motoblouz", url, "Texto")` para el resto. Ponen el seguimiento, el `rel` y el aviso.
- AUTODOC: solo recambios, nunca neumáticos (no paga comisión). Neumáticos: Neumaticos.es y Norauto. Moto: Motoblouz.
- Los destinos admitidos están en `scripts/test_enlaces_tiendas.py`. Para añadir uno, ábrelo antes en un navegador.
- Sin precios de Amazon (sus normas no lo permiten sin su API) y sin precios escritos a mano de las demás: los de
  AUTODOC salen de `_tabla_recambios` y los de neumáticos, de `data/feeds/neumaticos.json`, y se renuevan solos.
- Solo tiendas con programa aprobado. Ninguna sale mejor parada por pagar más.

## Cómo se añade

1. Una entrada `Guia(...)` al final de `GUIAS` en `src/guias.py`, con `publicada` en la fecha del día.
2. Su línea en `GUIAS_POR_TEMA` de `src/marca.py`. El menú enseña las seis primeras de cada tema.
3. Un enlace desde una guía o calculadora relacionada, y uno o dos desde el artículo hacia ellas.
4. La portada y el índice enseñan solos las tres últimas; el sitemap y los datos estructurados cogen la fecha.
5. Pasar en local todas las pruebas de `.github/workflows/deploy.yml` y `scripts/test_cloudflare.py`, y mirar la
   página en ancho de móvil y de escritorio.
6. Mover el tema a «Publicados» en este archivo, en el mismo PR.

Cada cuarto artículo, en vez de uno nuevo, se revisa la guía más floja o con datos más viejos y se le pone
`revisada`.

## Temas pendientes

El orden es orientativo: manda la época del año.

| Tema | Cuándo | Lo que aportamos | Tiendas |
| --- | --- | --- | --- |
| La batería no arranca con frío: cómo saber si es la batería, el alternador o el consumo en reposo | Enero | Tabla de tensiones y precio del alternador | Amazon (cargador, arrancador), AUTODOC |
| Baliza V16 conectada: qué comprobar antes de comprarla y qué hacer si ya tienes una | Enero | Comprobación con la lista de la DGT | Amazon |
| Cuánto cuesta cambiar los cuatro neumáticos según la medida | Febrero | Precios diarios de las medidas más vendidas | Neumaticos.es, Norauto |
| Pastillas y discos: cuándo se cambian y cuánto cuesta por eje | Febrero | Precios de AUTODOC y cuenta de taller | AUTODOC, Norauto |
| Qué lleva la revisión según los kilómetros y qué puedes hacer tú | Marzo | Precio de cada filtro y de las bujías | AUTODOC, Amazon, Norauto |
| Cómo leer la etiqueta europea del neumático y cuánto ahorra cada letra | Marzo | Cálculo de consumo con nuestra calculadora | Neumaticos.es |
| ITV: las causas de rechazo más comunes y cuánto cuesta arreglar cada una | Abril | Datos de AECA-ITV y precios propios | AUTODOC, Amazon |
| Aire acondicionado que no enfría: gas, compresor o filtro | Mayo | Precio de cada pieza | AUTODOC, Norauto |
| Preparar el coche para un viaje largo, con lista para llevar | Junio | Coste del viaje con la calculadora | Amazon, Norauto |
| Cargar el eléctrico en casa: cuánto cuesta el punto de carga y cuánto ahorra | Cualquiera | Calculadora de carga | EVDANCE (solo desde la guía de cargadores) |
| Comprar un coche de segunda mano: qué mirar, qué pedir y qué cuesta lo que está gastado | Cualquiera | Precios propios y año por matrícula | Amazon (lector OBD2), AUTODOC |
| Correa o cadena de distribución: cuándo toca y qué pasa si se rompe | Cualquiera | Precio del kit y cuenta de taller | AUTODOC |
| Luces antiniebla, de cruce y de carretera: cuándo van y qué bombilla lleva cada una | Otoño | Precio de bombillas y faros antiniebla | AUTODOC, Amazon |
| Neumáticos de furgoneta y camper: la letra C, la carga y las normas nuevas de la nieve | Otoño | Precio por medida C y tabla de índices de carga | Neumaticos.es, Norauto |
| Neumáticos de moto: medidas, equivalencias e ITV | Primavera | Diferencias con el coche | Motoblouz |

## Publicados

| Fecha | Artículo |
| --- | --- |
| 25-12-2026 | Cuánto cuestan los recambios del coche (`cuanto-cuestan-recambios-coche`) |
| 29-12-2026 | Neumáticos de invierno, all season o cadenas (`neumaticos-invierno-all-season-cadenas`) |
