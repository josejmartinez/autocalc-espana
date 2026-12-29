// Mapa de tráfico (src/mapa.py). Las gasolineras se piden al Ministerio desde aquí, como en el buscador;
// las incidencias y las rutas, por el puente workers/trafico; lo demás son ficheros propios de /datos/mapa/.
(() => {
    'use strict';
    const num = (v, d = 0) => Number(v).toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always' });
    const escaparHTML = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

/*NUCLEO_GASOLINERAS*/

    // ---- Cuentas del mapa: sin tocar la página, para poder probarlas (scripts/test_mapa.py) ----

    const CAUSAS = {
        roadworks: 'Obras', roadMaintenance: 'Obras', roadOrCarriagewayOrLaneManagement: 'Tráfico regulado', snowploughsInUse: 'Quitanieves trabajando', maintenanceWork: 'Trabajos en la carretera',
        accident: 'Accidente', multivehicleAccident: 'Accidente múltiple', vehicleStuck: 'Vehículo averiado', brokenDownVehicle: 'Vehículo averiado',
        vehicleWithOverwideLoad: 'Transporte especial', slowVehicle: 'Vehículo lento', abnormalLoad: 'Transporte especial', vehicleObstruction: 'Vehículo en la vía',
        rockfalls: 'Desprendimientos', landslips: 'Desprendimientos', flooding: 'Calzada inundada', fallenTrees: 'Árbol caído', environmentalObstruction: 'Obstáculo en la vía',
        damagedRoadSurface: 'Firme en mal estado', infrastructureDamageObstruction: 'Daños en la vía', roadSurfaceInPoorCondition: 'Firme en mal estado',
        obstructionOnTheRoad: 'Obstáculo en la vía', objectOnTheRoad: 'Objeto en la vía', animalsOnTheRoad: 'Animales en la vía', obstruction: 'Obstáculo en la vía', spillageOnTheRoad: 'Derrame en la vía',
        slowTraffic: 'Tráfico lento', stationaryTraffic: 'Atasco', queuingTraffic: 'Retenciones', heavyTraffic: 'Tráfico denso', abnormalTraffic: 'Tráfico lento',
        snowfall: 'Nieve', heavySnowfall: 'Nieve intensa', fog: 'Niebla', denseFog: 'Niebla densa', visibilityReduced: 'Poca visibilidad', frost: 'Hielo', ice: 'Hielo', blackIce: 'Hielo', rain: 'Lluvia', heavyRain: 'Lluvia intensa',
        strongWinds: 'Viento fuerte', gales: 'Viento fuerte', smokeHazard: 'Humo', poorEnvironment: 'Mal tiempo', publicEvent: 'Evento en la vía', sportsEvent: 'Prueba deportiva'
    };
    const MEDIDAS = {
        roadClosed: 'Carretera cortada', carriagewayClosures: 'Calzada cortada', laneClosures: 'Carril cortado', singleAlternateLineTraffic: 'Paso alternativo', narrowLanes: 'Carriles estrechos',
        newRoadworksLayout: 'Trazado provisional', lanesDeviated: 'Desvío de carriles', doNotUseSpecifiedLanesOrCarriageways: 'No uses los carriles señalados',
        useOfSpecifiedLanesOrCarriagewaysAllowed: 'Circula por los carriles señalados', intermittentShortTermClosures: 'Cortes intermitentes', weightRestrictionInOperation: 'Límite de peso',
        contraflow: 'Carril en sentido contrario', speedRestrictionInOperation: 'Velocidad limitada', useSnowChainsOrTyres: 'Cadenas o neumáticos de invierno obligatorios', snowChainsMandatory: 'Cadenas obligatorias',
        winterTyresMandatory: 'Neumáticos de invierno obligatorios', driveCarefully: 'Conduce con precaución', noOvertaking: 'Prohibido adelantar'
    };
    const CORTES = ['roadClosed', 'carriagewayClosures'];
    const DE_CAUSA = {
        roadMaintenance: 'obra', accident: 'accidente', poorEnvironment: 'tiempo', abnormalTraffic: 'retencion', vehicleObstruction: 'obstaculo',
        environmentalObstruction: 'obstaculo', infrastructureDamageObstruction: 'obra', obstruction: 'obstaculo'
    };

    // El XML ocupa 5 MB: buscar los campos es diez veces más rápido que montar el documento entero.
    const patrones = new Map();
    function campos(texto, nombre) {
        if (!patrones.has(nombre)) patrones.set(nombre, new RegExp(`<(?:\\w+:)?${nombre}(?:\\s[^>]*)?>([^<]+)<`, 'g'));
        return [...texto.matchAll(patrones.get(nombre))].map(m => m[1].trim()).filter(Boolean);
    }
    const campo = (texto, nombre) => campos(texto, nombre)[0] || '';

    // → { fecha, incidencias, parados }. Un coche parado llega de la plataforma conectada de la DGT (DGT 3.0).
    function leerIncidencias(xml, ahora = Date.now()) {
        const incidencias = [], parados = [];
        for (const situacion of xml.split(/<(?:\w+:)?situation\s/).slice(1)) {
            const partes = situacion.split(/<(?:\w+:)?situationRecord\s/).slice(1).map(r => {
                const lat = campos(r, 'latitude').map(Number), lon = campos(r, 'longitude').map(Number);
                const causa = campo(r, 'causeType');
                const detalle = /<(?:\w+:)?detailedCauseType>\s*<(?:\w+:)?\w+>([^<\s]+)</.exec(r)?.[1] || '';
                const medidas = ['roadOrCarriagewayOrLaneManagementType', 'speedManagementType', 'winterEquipmentManagementType', 'generalInstructionToRoadUsersType'].flatMap(n => campos(r, n));
                const gravedad = campo(r, 'severity'), limite = Number(campo(r, 'temporarySpeedLimit'));
                const corte = medidas.some(m => CORTES.includes(m)), tipo = corte ? 'corte' : medidas.some(m => /snow|winter/i.test(m)) ? 'tiempo' : DE_CAUSA[causa] || 'obstaculo';
                return {
                    lat: lat[0], lon: lon[0], hasta: lat.length > 1 ? [lat[1], lon[1]] : null, tipo,
                    nivel: corte || tipo === 'accidente' || /^high/.test(gravedad) ? 3 : ['tiempo', 'retencion'].includes(tipo) ? 2 : tipo === 'obstaculo' && detalle !== 'vehicleStuck' ? 2 : 1,
                    causa: CAUSAS[detalle] || CAUSAS[causa] || 'Aviso',
                    textos: [...medidas.map(m => m === 'speedRestrictionInOperation' && limite >= 20 ? `Velocidad limitada a ${limite} km/h` : MEDIDAS[m]).filter(Boolean)],
                    via: campo(r, 'roadName'), pk: campos(r, 'kilometerPoint').map(Number), municipio: campo(r, 'municipality'), provincia: campo(r, 'province'),
                    desde: campo(r, 'overallStartTime'), fin: campo(r, 'overallEndTime'),
                    parado: campo(r, 'sourceIdentification') === 'DGT3.0' && causa === 'vehicleObstruction'
                };
            }).filter(p => Number.isFinite(p.lat) && Number.isFinite(p.lon));
            if (!partes.length) continue;
            const principal = partes.reduce((a, b) => b.nivel > a.nivel ? b : a);
            if (principal.parado) {
                // Un aviso de hace medio día es uno que nadie cerró, no un coche que siga ahí.
                if (ahora - Date.parse(principal.desde) < 12 * 3600e3) parados.push(principal);
                continue;
            }
            principal.textos = [...new Set(partes.flatMap(p => p.textos))];
            principal.id = /^[^>]*id="([^"]*)"/.exec(situacion)?.[1] || '';
            incidencias.push(principal);
        }
        return { fecha: campo(xml, 'publicationTime'), incidencias, parados };
    }

    // Línea codificada de la ruta (formato «polyline» con cinco decimales).
    function descodificar(texto) {
        const puntos = [];
        let i = 0, lat = 0, lon = 0;
        const siguiente = () => {
            let b, desplaza = 0, r = 0;
            do { b = texto.charCodeAt(i++) - 63; r |= (b & 31) << desplaza; desplaza += 5; } while (b >= 32);
            return r & 1 ? ~(r >> 1) : r >> 1;
        };
        while (i < texto.length) { lat += siguiente(); lon += siguiente(); puntos.push([lat / 1e5, lon / 1e5]); }
        return puntos;
    }

    // Ruta lista para preguntar «¿esto me pilla de paso?»: tramos agrupados para no mirarlos todos.
    function prepararRuta(puntos, kilometros) {
        const acumulado = [0];
        for (let i = 1; i < puntos.length; i++) acumulado.push(acumulado[i - 1] + gasDistancia(...puntos[i - 1], ...puntos[i]));
        const ajuste = kilometros && acumulado.at(-1) ? kilometros / acumulado.at(-1) : 1, bloques = [];
        for (let i = 0; i < puntos.length - 1; i += 40) {
            const trozo = puntos.slice(i, i + 41), lats = trozo.map(p => p[0]), lons = trozo.map(p => p[1]);
            bloques.push({ i, fin: Math.min(i + 40, puntos.length - 1), sur: Math.min(...lats), norte: Math.max(...lats), oeste: Math.min(...lons), este: Math.max(...lons) });
        }
        return { puntos, acumulado, ajuste, bloques, km: acumulado.at(-1) * ajuste };
    }

    // → { distancia, km }: a cuántos km queda el camino y en qué km del viaje. null si pasa de `radio`.
    function cercaDeRuta(ruta, lat, lon, radio) {
        const margen = radio / 111, margenLon = margen / Math.cos(lat * Math.PI / 180), escala = Math.cos(lat * Math.PI / 180);
        let mejor = null;
        for (const b of ruta.bloques) {
            if (lat < b.sur - margen || lat > b.norte + margen || lon < b.oeste - margenLon || lon > b.este + margenLon) continue;
            for (let i = b.i; i < b.fin; i++) {
                const [a1, o1] = ruta.puntos[i], [a2, o2] = ruta.puntos[i + 1];
                const x = (o2 - o1) * escala, y = a2 - a1, px = (lon - o1) * escala, py = lat - a1, largo = x * x + y * y;
                const t = largo ? Math.max(0, Math.min(1, (px * x + py * y) / largo)) : 0;
                const d = Math.hypot(px - t * x, py - t * y) * 111.195;
                if (d <= radio && (!mejor || d < mejor.distancia)) mejor = { distancia: d, km: (ruta.acumulado[i] + t * (ruta.acumulado[i + 1] - ruta.acumulado[i])) * ruta.ajuste };
            }
        }
        return mejor;
    }

    // Desvío de ida y vuelta por carretera: en línea recta siempre se queda corto. Pegada al camino no cuenta.
    const desvioKm = distancia => distancia < 0.25 ? 0 : distancia * 2 * 1.3;

    // Gasolineras de la ruta, de la que menos cuesta a la que más, con lo que se gasta en el desvío.
    function ordenarParadas(estaciones, { cantidad, consumo }) {
        return estaciones.map(e => {
            const desvio = desvioKm(e.distancia);
            return { ...e, desvio, total: e.mio * (cantidad + desvio * consumo / 100) };
        }).sort((a, b) => a.total - b.total || a.km - b.km);
    }

    // Una parada cada dos horas, como pide la DGT: el área que mejor cae antes de cumplirlas.
    function descansos(areas, km, minutos) {
        const cada = km / minutos * 120, elegidas = [];
        for (let meta = cada; meta < km - cada * 0.25; meta = (elegidas.at(-1)?.km ?? meta) + cada) {
            const caben = areas.filter(a => a.km <= meta && a.km >= meta - cada * 0.4 && !elegidas.includes(a));
            if (!caben.length) { if (elegidas.length) break; continue; }
            elegidas.push(caben.reduce((a, b) => (b.km + (b.servicio ? 25 : 0) > a.km + (a.servicio ? 25 : 0) ? b : a)));
        }
        return elegidas;
    }

    // Junta lo que caería encima en la pantalla. Manda el primero de la lista: llega ya ordenada.
    function agrupar(cosas, ancho, alto = ancho) {
        const grupos = [], celdas = new Map();
        for (const c of cosas) {
            const cx = Math.floor(c.x / ancho), cy = Math.floor(c.y / alto);
            let suyo = null;
            for (let i = cx - 1; i <= cx + 1 && !suyo; i++) for (let j = cy - 1; j <= cy + 1 && !suyo; j++) {
                suyo = (celdas.get(`${i},${j}`) || []).find(g => Math.abs(g.x - c.x) < ancho && Math.abs(g.y - c.y) < alto) || null;
            }
            if (suyo) { suyo.todos.push(c); continue; }
            const g = { x: c.x, y: c.y, jefe: c, todos: [c] }, clave = `${cx},${cy}`;
            grupos.push(g);
            celdas.set(clave, [...(celdas.get(clave) || []), g]);
        }
        return grupos;
    }

    // «a6», «A 6» o «ap-7» → «A-6», «AP-7». Vacío si no es una carretera.
    function carretera(texto) {
        const m = /^\s*([a-z]{1,3})[\s-]*(\d{1,4}[a-z]?)\s*$/i.exec(texto || '');
        return m ? `${m[1]}-${m[2]}`.toUpperCase() : '';
    }

    const enCaja = ([sur, oeste, norte, este], lat, lon, margen = 0) => lat >= sur - margen && lat <= norte + margen && lon >= oeste - margen && lon <= este + margen;

    // Provincias por las que pasa la ruta: por dónde están sus puntos de recarga y qué capital cae más cerca.
    function provinciasDeRuta(ruta, provincias) {
        const salida = new Set();
        for (let i = 0, ultima = -99; i < ruta.puntos.length; i++) {
            if (ruta.acumulado[i] - ultima < 12 && i < ruta.puntos.length - 1) continue;
            ultima = ruta.acumulado[i];
            const [lat, lon] = ruta.puntos[i];
            const orden = provincias.map(p => [p.codigo, gasDistancia(lat, lon, p.lat, p.lon), enCaja(p.caja, lat, lon, 0.12)]).sort((a, b) => a[1] - b[1]);
            salida.add(orden[0][0]);
            orden.filter(p => p[2]).slice(0, 3).forEach(p => salida.add(p[0]));
        }
        return [...salida];
    }

    if (typeof document === 'undefined') {
        globalThis.mapaPruebas = { leerIncidencias, descodificar, prepararRuta, cercaDeRuta, desvioKm, ordenarParadas, descansos, agrupar, carretera, provinciasDeRuta, gasDistancia, num };
        return;
    }

    // ---- Página ----

    const DATOS = JSON.parse(document.getElementById('mapa-datos').textContent);
    const PROVINCIAS = DATOS.provincias.map(([codigo, nombre, lat, lon, medias, sitios, rapidos, caja]) => ({ codigo, nombre, lat, lon, medias, sitios, rapidos, caja }));
    const el = id => document.getElementById(id);
    const CLAVE = 'autocalc_mapa_v1';
    const CAPAS = ['gasolina', 'cargadores', 'camaras', 'incidencias', 'parados', 'radares', 'itv', 'norauto', 'areas'];
    const TIPOS = { corte: 'Corte', accidente: 'Accidente', tiempo: 'Tiempo', retencion: 'Retención', obra: 'Obras', obstaculo: 'Obstáculo' };
    const CONECTORES = [[2, 'CCS'], [1, 'Tipo 2'], [4, 'CHAdeMO'], [8, 'Enchufe normal'], [16, 'Otro']];
    const ZOOM_CERCA = 9;
    let coche = {};
    try { coche = JSON.parse(localStorage.getItem('autocalc_mi_coche_v1')) || {}; } catch (e) {}

    let guardado = {};
    try { guardado = JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) {}
    const activas = new Set(Array.isArray(guardado.capas) ? guardado.capas.filter(c => CAPAS.includes(c)) : ['gasolina', 'camaras', 'incidencias', 'parados']);
    let potencia = [0, 50, 150].includes(guardado.potencia) ? guardado.potencia : 0;
    const recordar = () => { try { localStorage.setItem(CLAVE, JSON.stringify({ capas: [...activas], potencia })); } catch (e) {} };

    const ICONO = {
        rayo: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M9.5 1 3 9h4l-1 6 7-8.500H9z"/></svg>',
        camara: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M1 4.500h9.500v7H1zM11.500 7 15 5v6l-3.500-2z"/></svg>',
        aviso: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.500 15.300 14H.7zM7.200 6v4h1.600V6zm0 5v1.500h1.600V11z" fill-rule="evenodd"/></svg>',
        corte: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1a7 7 0 1 1 0 14A7 7 0 0 1 8 1zM3.500 6.700v2.600h9V6.700z" fill-rule="evenodd"/></svg>',
        nieve: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M7.200 1h1.600v5.600l4.900-2.800.8 1.400L9.600 8l4.900 2.800-.8 1.400-4.900-2.800V15H7.200V9.400l-4.900 2.800-.8-1.400L6.400 8 1.500 5.200l.8-1.400 4.900 2.800z"/></svg>',
        ruta: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1a5 5 0 0 1 5 5c0 3.500-5 9-5 9S3 9.500 3 6a5 5 0 0 1 5-5zm0 3.300a1.700 1.700 0 1 0 0 3.400 1.700 1.700 0 0 0 0-3.400z" fill-rule="evenodd"/></svg>'
    };

    const mapa = L.map('mapa', { minZoom: 5, maxZoom: 18, zoomControl: false, scrollWheelZoom: false, maxBounds: [[24, -24], [47, 9]], maxBoundsViscosity: 0.7 });
    L.control.zoom({ zoomInTitle: 'Acercar', zoomOutTitle: 'Alejar' }).addTo(mapa);
    L.control.scale({ imperial: false }).addTo(mapa);
    mapa.attributionControl.setPrefix('<a href="https://leafletjs.com" rel="noopener">Leaflet</a>');
    const fondo = capa => L.tileLayer(`https://www.ign.es/wmts/ign-base?service=WMTS&request=GetTile&version=1.0.0&format=image/jpeg&layer=${capa}&style=default&tilematrixset=GoogleMapsCompatible&TileMatrix={z}&TileRow={y}&TileCol={x}`,
        { maxNativeZoom: 17, maxZoom: 18, attribution: '<a href="https://www.ign.es/" rel="noopener">CC BY 4.0 scne.es</a> · DGT · Ministerio · © colaboradores de <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a>' });
    const FONDOS = { claro: fondo('IGNBase-gris'), detalle: fondo('IGNBaseTodo'), satelite: fondo('IGNBaseOrto') };
    let fondoActual = FONDOS.claro.addTo(mapa);
    // La rueda solo acerca después de tocar el mapa: antes, sirve para bajar por la página.
    mapa.on('click focus', () => mapa.scrollWheelZoom.enable());
    mapa.on('mouseout', () => { if (!el('mapa-caja').classList.contains('mapa-llena')) mapa.scrollWheelZoom.disable(); });

    const lienzo = L.canvas({ padding: 0.3, tolerance: 6 });
    const capaMarcas = L.layerGroup().addTo(mapa), capaPuntos = L.layerGroup().addTo(mapa), capaRuta = L.layerGroup().addTo(mapa);
    const visibles = new Map();
    let trafico = null, falloTrafico = false, viaje = null, turno = 0;
    let viaVista = '';  // la carretera pedida: sus cámaras se ven también de lejos

    // Ficheros propios: se piden una vez y solo si hacen falta. Si uno falla, se puede volver a pedir.
    const ficheros = new Map();
    function fichero(nombre) {
        if (!ficheros.has(nombre)) {
            const f = { datos: null, espera: null };
            f.espera = fetch(`/datos/mapa/${nombre}.json`).then(r => r.ok ? r.json() : Promise.reject(new Error(nombre))).then(d => { f.datos = d; return d; })
                .catch(e => { ficheros.delete(nombre); throw e; });
            ficheros.set(nombre, f);
        }
        return ficheros.get(nombre);
    }
    const listo = nombre => ficheros.get(nombre)?.datos || null;

    const via = (v, pk, hacia) => `${v}${pk || pk === 0 ? `, km ${num(pk, pk % 1 ? 1 : 0)}` : ''}${hacia ? ` · hacia ${hacia}` : ''}`;
    const irAqui = (lat, lon, texto = 'Cómo llegar') => `<a class="mapa-ir" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${lat},${lon}">${texto}</a>`;
    function hace(texto) {
        const min = Math.round((Date.now() - Date.parse(texto)) / 60000);
        if (!Number.isFinite(min) || min < 0) return '';
        if (min < 60) return `desde hace ${Math.max(1, min)} min`;
        if (min < 24 * 60) return `desde hace ${Math.round(min / 60)} h`;
        return 'desde el ' + new Date(texto).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', ...(min > 300 * 1440 ? { year: 'numeric' } : {}) });
    }

    // ---- Qué se pinta en cada capa ----

    // El gas, el hidrógeno o los renovables se venden en pocas: se piden y se pintan los de toda España.
    const esRaro = () => Boolean(GAS_COMBUSTIBLES[gas.combustible]?.producto);
    function estacionesCargadas() {
        const vistas = new Map();
        const comb = gas.combustible;
        for (const [id, c] of gasCache) if (!id.startsWith('ES-') || id === 'ES-' + comb) for (const e of c.lista) if (!vistas.get(e.id)?.precios[comb]) vistas.set(e.id, e);
        const ahora = [gasAhora(false), gasAhora(true)];
        return [...vistas.values()].filter(e => e.precios[comb] && e.lat !== null && e.lon !== null).map(e => ({
            ...e, mio: gasMiPrecio(e.precios[comb], e.rotulo, gasUnidad(comb)), estado: gasEstado(e.horario, ahora[['35', '38'].includes(e.provincia) ? 1 : 0])
        }));
    }
    const cargadoresCargados = () => PROVINCIAS.flatMap(p => listo('cargadores-' + p.codigo) || []).filter(c => c[6] >= potencia);
    const camarasCargadas = () => listo('camaras')?.camaras || [];

    // Por capa: dónde están las cosas, cuánto ocupan al juntarlas, desde qué zoom se ven y cómo se pintan.
    const PINTAR = {
        gasolina: {
            zoom: ZOOM_CERCA, ancho: 58, alto: 30, icono: [54, 26],
            cosas: () => estacionesCargadas().sort((a, b) => a.mio - b.mio).map(e => ({ lat: e.lat, lon: e.lon, id: e.id, dato: e })),
            html: (g, corte) => `<span class="mp mp-gas${g.jefe.dato.mio <= corte ? ' mp-barata' : ''}${g.jefe.dato.estado.abierta === false ? ' mp-cerrada' : ''}">${num(g.jefe.dato.mio, 3)}</span>`,
            titulo: g => `${g.jefe.dato.rotulo}: ${gasEuros(g.jefe.dato.mio, gasUnidad(gas.combustible))}`, ficha: g => fichaGasolinera(g)
        },
        cargadores: {
            zoom: ZOOM_CERCA, ancho: 54, alto: 28, icono: [50, 24],
            cosas: () => cargadoresCargados().sort((a, b) => b[6] - a[6]).map(c => ({ lat: c[0], lon: c[1], id: `${c[0]},${c[1]},${c[2]}`, dato: c })),
            html: g => `<span class="mp mp-carga${g.jefe.dato[6] >= 50 ? ' mp-rapida' : ''}">${ICONO.rayo}${num(g.jefe.dato[6])}</span>`,
            titulo: g => `Recarga de ${num(g.jefe.dato[6])} kW, ${g.jefe.dato[3] || g.jefe.dato[2]}`, ficha: g => fichaCargador(g)
        },
        camaras: {
            zoom: 8, ancho: 34, alto: 30, icono: [30, 24],
            cosas: (z = 18) => camarasCargadas().filter(c => z >= 8 || c[3] === viaVista).map(c => ({ lat: c[1], lon: c[2], id: c[0], dato: c })),
            html: g => `<span class="mp mp-camara">${ICONO.camara}${g.todos.length > 1 ? `<b>${g.todos.length}</b>` : ''}</span>`,
            titulo: g => `Cámara ${via(g.jefe.dato[3], g.jefe.dato[4], g.jefe.dato[5])}`, ficha: g => fichaCamara(g.jefe.dato)
        },
        incidencias: {
            zoom: 0, ancho: 30, alto: 28, icono: [28, 26], encima: 400,
            cosas: z => (trafico?.incidencias || []).filter(i => z >= ZOOM_CERCA || i.nivel >= (z >= 7 ? 2 : 3)).sort((a, b) => b.nivel - a.nivel).map(i => ({ lat: i.lat, lon: i.lon, id: i.id, dato: i })),
            html: g => `<span class="mp mp-inc mp-${g.jefe.dato.tipo}">${g.jefe.dato.tipo === 'corte' ? ICONO.corte : g.jefe.dato.tipo === 'tiempo' ? ICONO.nieve : ICONO.aviso}</span>`,
            titulo: g => `${g.jefe.dato.causa}, ${via(g.jefe.dato.via, g.jefe.dato.pk[0])}`, ficha: g => g.todos.slice(0, 4).map(c => fichaIncidencia(c.dato)).join('<hr>') + (g.todos.length > 4 ? masAqui(g, 4) : '')
        },
        radares: {
            zoom: 8, ancho: 28, alto: 28, icono: [26, 26],
            cosas: () => { const r = listo('radares'); return r ? [...r.fijos.map(x => ({ lat: x[0], lon: x[1], id: 'f' + x.join(), dato: { via: x[2], pk: x[3], hacia: x[4] } })),
                ...r.tramos.map(x => ({ lat: x[2], lon: x[3], id: 't' + x.join(), dato: { via: x[4], pk: x[6], desde: x[5], hacia: x[7], tramo: [[x[0], x[1]], [x[2], x[3]]] } }))] : []; },
            html: g => `<span class="mp mp-radar">${g.jefe.dato.tramo ? 'T' : 'R'}</span>`, titulo: g => `Radar ${g.jefe.dato.tramo ? 'de tramo' : 'fijo'}, ${via(g.jefe.dato.via, g.jefe.dato.pk)}`,
            ficha: g => g.todos.slice(0, 3).map(({ dato: d }) => `<p class="mapa-titulo">Radar ${d.tramo ? 'de tramo' : 'fijo'}</p><p>${escaparHTML(d.tramo ? `${d.via}, del km ${num(d.desde, 1)} al ${num(d.pk, 1)}${d.hacia ? ` · hacia ${d.hacia}` : ''}` : via(d.via, d.pk, d.hacia))}</p>`).join('<hr>') +
                `<p class="mapa-nota">Inventario de la DGT del ${escaparHTML(fechaCorta(listo('radares').fecha))}. Puede haber radares más nuevos, móviles o de otros organismos.</p>`
        },
        itv: {
            zoom: 7, ancho: 40, alto: 26, icono: [36, 22],
            cosas: () => (listo('lugares')?.itv || []).map(l => ({ lat: l[0], lon: l[1], id: 'i' + l[0] + l[1], dato: l })),
            html: () => '<span class="mp mp-itv">ITV</span>', titulo: g => g.jefe.dato[2] || 'Estación de ITV',
            ficha: g => fichaLocal(g.jefe.dato, 'Estación de ITV', '<a href="/revision-pre-itv.html">Repasa antes lo que miran</a>') + masAqui(g, 1)
        },
        norauto: {
            zoom: 6, ancho: 66, alto: 28, icono: [62, 24], encima: 300,
            cosas: () => (listo('lugares')?.tiendas.norauto || []).map(l => ({ lat: l[0], lon: l[1], id: 'n' + l[0] + l[1], dato: l })),
            html: () => '<span class="mp mp-tienda">Norauto</span>', titulo: g => `Norauto${g.jefe.dato[2] && !/^norauto$/i.test(g.jefe.dato[2]) ? ': ' + g.jefe.dato[2] : ''}`,
            ficha: g => fichaLocal(g.jefe.dato, 'Norauto', DATOS.norauto ? `<a class="mapa-compra" target="_blank" rel="nofollow sponsored noopener" href="${escaparHTML(DATOS.norauto)}">Pedir cita en Norauto</a>` : '') +
                (DATOS.norauto ? '<p class="mapa-nota">Enlace de afiliado: si compras, nos dan una comisión y a ti te cuesta lo mismo.</p>' : '') + masAqui(g, 1)
        },
        areas: {
            zoom: 8, ancho: 28, alto: 26, icono: [24, 22],
            cosas: () => (listo('lugares')?.areas || []).slice().sort((a, b) => b[3] - a[3]).map(a => ({ lat: a[0], lon: a[1], id: 'a' + a[0] + a[1], dato: a })),
            html: g => `<span class="mp mp-area">${g.jefe.dato[3] ? 'S' : 'P'}</span>`, titulo: g => nombreArea(g.jefe.dato),
            ficha: g => `<p class="mapa-titulo">${escaparHTML(nombreArea(g.jefe.dato))}</p><p>${g.jefe.dato[3] ? 'Área de servicio' : 'Área de descanso, sin servicios asegurados'}</p><p>${irAqui(g.jefe.lat, g.jefe.lon)}</p>${masAqui(g, 1)}`
        }
    };
    const nombreArea = a => a[2] || (a[3] ? 'Área de servicio' : 'Área de descanso');
    const fechaCorta = f => new Date(f + 'T12:00').toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' });

    function masAqui(g, vistos) {
        const faltan = g.todos.length - vistos;
        return faltan > 0 && mapa.getZoom() < 17 ? `<p><button type="button" class="mapa-boton" data-acercar="${g.jefe.lat},${g.jefe.lon}">Hay ${faltan} más aquí: acercar</button></p>` : '';
    }

    function fichaGasolinera(g) {
        const e = g.jefe.dato, c = gas.combustible, unidad = gasUnidad(c), rebaja = Math.round((e.precios[c] - e.mio) * 1000) / 10;
        const otros = Object.entries(e.precios).filter(([k]) => k !== c).slice(0, 4).map(([k, p]) => `${escaparHTML(GAS_COMBUSTIBLES[k].nombre)}: ${num(p, 3)}`).join(' · ');
        return `<p class="mapa-titulo">${escaparHTML(e.rotulo)}</p><p class="mapa-precio">${gasEuros(e.mio, unidad)} <small>${escaparHTML(GAS_COMBUSTIBLES[c].nombre)}</small></p>
            ${rebaja > 0 ? `<p>Con tus descuentos: ${num(rebaja, 1)} céntimos menos que en el surtidor (${num(e.precios[c], 3)}).</p>` : ''}
            <p>${escaparHTML(e.direccion)}${e.municipio ? ', ' + escaparHTML(e.municipio) : ''}</p>
            <p>${e.estado.texto ? `<strong>${e.estado.texto}</strong> · ` : ''}${escaparHTML(e.horario)}</p>${otros ? `<p class="mapa-nota">${otros}</p>` : ''}
            <p>${irAqui(e.lat, e.lon)}</p>${masAqui(g, 1)}`;
    }
    function fichaCargador(g) {
        const c = g.jefe.dato, minutos = Math.round(35 / c[6] * 60);
        return `<p class="mapa-titulo">${escaparHTML(c[2] || 'Punto de recarga')}</p><p class="mapa-precio">${num(c[6], c[6] % 1 ? 1 : 0)} kW <small>${c[7]} ${c[7] === 1 ? 'toma' : 'tomas'}</small></p>
            <p>${CONECTORES.filter(([b]) => c[8] & b).map(x => x[1]).join(', ')}</p><p>${c[3] ? escaparHTML(c[3]) + ' · ' : ''}${escaparHTML(c[4])}${c[5] ? ', ' + escaparHTML(c[5]) : ''}</p>
            <p>${[c[9] & 1 ? 'Abierto siempre' : '', c[9] & 2 ? 'Admite tarjeta bancaria' : 'Se paga con aplicación o tarjeta del operador'].filter(Boolean).join(' · ')}</p>
            <p class="mapa-nota">35 kWh, unos 200 km: ${minutos < 90 ? `${Math.max(10, minutos)} minutos` : `${num(minutos / 60, 1)} horas`} o más, según lo que admita tu coche. <a href="/carga-vehiculo-electrico.html">Calcúlalo</a></p>
            <p>${irAqui(c[0], c[1])}</p>${masAqui(g, 1)}`;
    }
    function fichaIncidencia(i) {
        const [a, b] = i.pk, donde = `${i.via}${a !== undefined ? b !== undefined && b !== a ? `, km ${num(Math.min(a, b), 1)} a ${num(Math.max(a, b), 1)}` : `, km ${num(a, 1)}` : ''}`;
        return `<p class="mapa-titulo">${escaparHTML(i.causa)}</p>${i.textos.length ? `<p><strong>${escaparHTML(i.textos.join(' · '))}</strong></p>` : ''}
            <p>${escaparHTML(donde)}${i.municipio ? ` · ${escaparHTML(i.municipio)} (${escaparHTML(i.provincia)})` : ''}</p>
            <p class="mapa-nota">${[hace(i.desde), i.fin && Date.parse(i.fin) > Date.now() ? 'hasta el ' + new Date(i.fin).toLocaleString('es-ES', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' }) : ''].filter(Boolean).join(', ')}</p>
            ${i.textos.some(t => /cadenas|invierno/i.test(t)) && DATOS.guiaInvierno ? `<p><a href="${DATOS.guiaInvierno}">Qué neumático o cadenas valen</a></p>` : ''}`;
    }
    const fichaLocal = (l, tipo, extra) => `<p class="mapa-titulo">${escaparHTML(l[2] || tipo)}</p>${l[3] && !(l[2] || tipo).toLowerCase().includes(l[3].toLowerCase()) ? `<p>${escaparHTML(l[3])}</p>` : ''}
        ${l[4] ? `<p>${escaparHTML(l[4])}</p>` : ''}${l[5] ? `<p><a href="tel:${escaparHTML(l[5].split(/[;,/]/)[0].replace(/[^+\d]/g, ''))}">${escaparHTML(l[5].split(/[;,/]/)[0].trim())}</a></p>` : ''}
        <p>${irAqui(l[0], l[1])}</p>${extra ? `<p>${extra}</p>` : ''}${l[4] ? '<p class="mapa-nota">Confirma el horario antes de ir.</p>' : ''}`;

    // La DGT cambia cada imagen a los pocos minutos: el trozo de hora evita ver la de antes.
    const imagen = c => `https://etraffic.dgt.es/camarasEtraffic/${c[0]}.jpg?t=${Math.floor(Date.now() / 120000)}`;
    const deLaVia = v => camarasCargadas().filter(c => c[3] === v).sort((a, b) => (a[4] ?? 0) - (b[4] ?? 0) || a[0] - b[0]);
    const foto = (c, perezosa) => `<img src="${imagen(c)}"${perezosa ? ' loading="lazy"' : ''} width="320" height="180" alt="Imagen de la cámara de la ${escaparHTML(via(c[3], c[4]))}" data-camara>`;
    function fichaCamara(c) {
        const lista = deLaVia(c[3]), i = lista.indexOf(c);
        return `<p class="mapa-titulo">${escaparHTML(via(c[3], c[4], c[5]))}</p><a href="${imagen(c)}" target="_blank" rel="noopener">${foto(c)}<span class="ac-solo-lector">Ver la imagen en grande</span></a>
            <p class="mapa-pasos">${i > 0 ? `<button type="button" class="mapa-boton" data-ver-camara="${lista[i - 1][0]}">← km ${num(lista[i - 1][4] ?? 0)}</button>` : '<span></span>'}
            <span>${i + 1} de ${lista.length} en la ${escaparHTML(c[3])}</span>${i < lista.length - 1 ? `<button type="button" class="mapa-boton" data-ver-camara="${lista[i + 1][0]}">km ${num(lista[i + 1][4] ?? 0)} →</button>` : '<span></span>'}</p>`;
    }

    // ---- Pintar ----

    function quiere(z) {
        const pide = [], zona = mapa.getBounds().pad(0.05), centro = mapa.getCenter();
        const cerca = PROVINCIAS.filter(p => zona.intersects([[p.caja[0] - 0.08, p.caja[1] - 0.08], [p.caja[2] + 0.08, p.caja[3] + 0.08]]));
        // Tres a la vez como mucho, empezando por la del centro: cada lista son cientos de gasolineras.
        const orden = cerca.map(p => [p.codigo, (enCaja(p.caja, centro.lat, centro.lng) ? 0 : 1000) + gasDistancia(centro.lat, centro.lng, p.lat, p.lon)]).sort((a, b) => a[1] - b[1]).slice(0, 6).map(p => p[0]);
        if (activas.has('gasolina') && esRaro() && !viaje) pide.push(() => gasPedir('ES-' + gas.combustible));
        if (z >= ZOOM_CERCA && !viaje) {
            if (activas.has('gasolina') && !esRaro()) orden.forEach(p => pide.push(() => gasPedir(p)));
            if (activas.has('cargadores')) orden.forEach(p => pide.push(() => fichero('cargadores-' + p).espera));
        }
        if (activas.has('camaras')) pide.push(() => fichero('camaras').espera);
        if (activas.has('radares')) pide.push(() => fichero('radares').espera);
        if (['itv', 'norauto', 'areas'].some(c => activas.has(c))) pide.push(() => fichero('lugares').espera);
        return pide;
    }

    async function actualizar() {
        const mio = ++turno, pide = quiere(mapa.getZoom());
        pintar();
        el('mapa-caja').setAttribute('aria-busy', 'true');
        let fallos = 0;
        const cola = pide.slice();
        const uno = async () => { while (cola.length && mio === turno) { try { await cola.shift()(); } catch (e) { fallos++; } if (mio === turno) pintarPronto(); } };
        await Promise.all([uno(), uno(), uno()]);
        if (mio !== turno) return;
        el('mapa-caja').setAttribute('aria-busy', 'false');
        pintar(fallos);
    }

    let pendiente = 0;
    function pintarPronto() { if (!pendiente) pendiente = requestAnimationFrame(() => { pendiente = 0; pintar(); }); }

    function pintar(fallos = 0) {
        const z = mapa.getZoom(), zona = mapa.getBounds().pad(0.08), quedan = new Set();
        const poner = (clave, lat, lon, html, tamano, titulo, ficha, encima = 0) => {
            quedan.add(clave);
            const hay = visibles.get(clave);
            if (hay && hay.html === html) { hay.marca.fichaNueva = ficha; return; }
            if (hay) capaMarcas.removeLayer(hay.marca);
            const marca = L.marker([lat, lon], { icon: L.divIcon({ html, className: 'mapa-marca', iconSize: tamano }), title: titulo, alt: titulo, keyboard: true, riseOnHover: true, zIndexOffset: encima });
            marca.fichaNueva = ficha;
            marca.on('click', () => { if (typeof marca.fichaNueva === 'function') abrir([lat, lon], marca.fichaNueva()); });
            marca.on('add', () => { const n = marca.getElement(); n?.setAttribute('aria-label', titulo); });
            capaMarcas.addLayer(marca);
            visibles.set(clave, { marca, html });
        };
        const cuentas = {}, enVista = {};
        for (const capa of CAPAS) {
            const p = PINTAR[capa];
            if (!activas.has(capa) || !p || (z < ((capa === 'gasolina' && esRaro()) || (capa === 'camaras' && viaVista) ? 0 : p.zoom) && !viaje)) continue;
            const todas = (viaje ? viaje.capas[capa] || [] : p.cosas(z)).filter(c => zona.contains([c.lat, c.lon]));
            cuentas[capa] = todas.length;
            enVista[capa] = todas;
            for (const c of todas) { const pt = mapa.project([c.lat, c.lon], z); c.x = pt.x; c.y = pt.y; }
            const grupos = agrupar(todas, p.ancho, p.alto);
            const precios = capa === 'gasolina' ? grupos.map(g => g.jefe.dato.mio).sort((a, b) => a - b) : [];
            const corte = precios.length ? precios[Math.floor(precios.length / 4)] : 0;
            for (const g of grupos) {
                const elegida = viaje && capa === 'gasolina' && viaje.paradas[0]?.id === g.jefe.id;
                poner(`${capa}:${g.jefe.id}:${g.todos.length}`, g.jefe.lat, g.jefe.lon, p.html(g, corte).replace('class="mp ', elegida ? 'class="mp mp-elegida ' : 'class="mp '), p.icono, p.titulo(g), () => p.ficha(g), (p.encima || 0) + (elegida ? 900 : 0));
            }
        }
        // De lejos, un cartel por provincia con su precio medio y sus puntos de recarga.
        const conMedia = activas.has('gasolina') && !esRaro();
        if (z < ZOOM_CERCA && !viaje && (conMedia || activas.has('cargadores'))) {
            const carteles = PROVINCIAS.map(p => ({ ...p, precio: conMedia ? p.medias[gas.combustible] : undefined }))
                .filter(p => (p.precio || (activas.has('cargadores') && p.sitios)) && zona.contains([p.lat, p.lon]))
                .sort((a, b) => (a.precio ?? 0) - (b.precio ?? 0) || b.sitios - a.sitios);
            for (const c of carteles) { const pt = mapa.project([c.lat, c.lon], z); c.x = pt.x; c.y = pt.y; }
            const doble = activas.has('cargadores') && carteles.some(c => c.precio), corte = carteles[Math.floor(carteles.length / 4)]?.precio;
            for (const { jefe: p } of agrupar(carteles, 56, doble ? 42 : 28)) {
                const recarga = activas.has('cargadores') && p.sitios ? `<i>${ICONO.rayo}${num(p.sitios)}</i>` : '';
                poner(`provincia:${p.codigo}`, p.lat, p.lon, `<span class="mp mp-provincia${p.precio && p.precio <= corte ? ' mp-barata' : ''}">${p.precio ? num(p.precio, 3) : ''}${recarga}</span>`, [54, p.precio && recarga ? 40 : 26],
                    `${p.nombre}${p.precio ? `: ${num(p.precio, 3)} € de media` : ''}${recarga ? `, ${num(p.sitios)} sitios de recarga` : ''}. Ver de cerca`, () => { mapa.fitBounds([[p.caja[0], p.caja[1]], [p.caja[2], p.caja[3]]], { maxZoom: 11 }); if (mapa.getZoom() < ZOOM_CERCA) mapa.setView([p.lat, p.lon], ZOOM_CERCA + 1); return ''; }, 500);
            }
        }
        for (const [clave, v] of visibles) if (!quedan.has(clave)) { capaMarcas.removeLayer(v.marca); visibles.delete(clave); }

        capaPuntos.clearLayers();
        if (activas.has('parados') && trafico) {
            const lista = (viaje ? (viaje.capas.parados || []).map(c => c.dato) : trafico.parados).filter(p => zona.contains([p.lat, p.lon]));
            cuentas.parados = lista.length;
            for (const p of lista) L.circleMarker([p.lat, p.lon], { renderer: lienzo, radius: z < 8 ? 4 : 7, weight: z < 8 ? 1 : 2, color: '#fff', fillColor: '#dc2626', fillOpacity: 0.9 })
                .on('click', () => abrir([p.lat, p.lon], fichaParado(p))).addTo(capaPuntos);
        }
        if (activas.has('radares') && z >= 8) for (const c of enVista.radares || []) if (c.dato.tramo) L.polyline(c.dato.tramo, { renderer: lienzo, color: '#b91c1c', weight: 3, dashArray: '4 5', interactive: false }).addTo(capaPuntos);
        pintarEstado(z, cuentas, fallos);
        pintarLista(z, enVista);
    }

    const fichaParado = p => `<p class="mapa-titulo">Vehículo parado</p><p>${escaparHTML(via(p.via, p.pk[0]))}${p.municipio ? ` · ${escaparHTML(p.municipio)} (${escaparHTML(p.provincia)})` : ''}</p>
        <p class="mapa-nota">${hace(p.desde)}. Lo comunica la plataforma conectada de la DGT, que recibe, entre otros, los avisos de las balizas V16.</p>`;

    function abrir(donde, html) {
        if (!html) return;
        L.popup({ maxWidth: 320, minWidth: 220, autoPanPadding: [16, 16], className: 'mapa-ficha' }).setLatLng(donde).setContent(html).openOn(mapa);
    }

    function pintarEstado(z, cuentas, fallos) {
        const avisos = [];
        if (!viaje && z < ZOOM_CERCA && ((activas.has('gasolina') && !esRaro()) || activas.has('cargadores'))) avisos.push('Precio medio por provincia. Acércate o pulsa una para ver cada gasolinera y cada punto de recarga.');
        else if (activas.has('gasolina') && el('mapa-caja').getAttribute('aria-busy') === 'true' && !cuentas.gasolina) avisos.push('Pidiendo los precios al Ministerio…');
        if (activas.has('camaras') && z < 8 && !viaje && !viaVista) avisos.push('Las cámaras salen al acercarte.');
        if (falloTrafico && (activas.has('incidencias') || activas.has('parados'))) avisos.push('La DGT no contesta ahora mismo: volvemos a intentarlo en un par de minutos.');
        if (fallos) avisos.push('Alguna fuente no ha contestado. Mueve el mapa para volver a pedirla.');
        const hora = trafico && Date.parse(trafico.fecha) ? new Date(trafico.fecha).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' }) : '';
        if (hora && (activas.has('incidencias') || activas.has('parados'))) avisos.push(`Tráfico de las ${hora}: ${num(trafico.incidencias.filter(i => i.tipo === 'corte').length)} cortes, ${num(trafico.incidencias.length)} incidencias y ${num(trafico.parados.length)} vehículos parados en España.`);
        const texto = avisos.join(' ');
        if (el('mapa-estado').textContent !== texto) el('mapa-estado').textContent = texto;
    }

    // Lo mismo que el mapa, en una lista: para el teclado, los lectores de pantalla y quien va con prisa.
    let relojLista = 0;
    function pintarLista(z, enVista) {
        clearTimeout(relojLista);
        relojLista = setTimeout(() => {
            const bloque = (titulo, filas) => filas.length ? `<div><h3>${titulo}</h3><ul>${filas.join('')}</ul></div>` : '';
            const fila = (lat, lon, fuerte, texto) => `<li><button type="button" data-ir="${lat},${lon}"><strong>${escaparHTML(fuerte)}</strong> <span>${escaparHTML(texto)}</span></button></li>`;
            const dentro = c => mapa.getBounds().contains([c.lat, c.lon]);
            const gasolineras = (enVista.gasolina || []).filter(dentro).sort((a, b) => a.dato.mio - b.dato.mio).slice(0, 6).map(({ dato: e }) => fila(e.lat, e.lon, gasEuros(e.mio, gasUnidad(gas.combustible)), `${e.rotulo}, ${e.municipio}${e.estado.abierta === false ? ' (cerrada ahora)' : ''}`));
            const avisos = (enVista.incidencias || []).filter(dentro).filter(c => c.dato.nivel > 1).sort((a, b) => b.dato.nivel - a.dato.nivel).slice(0, 6).map(({ dato: i }) => fila(i.lat, i.lon, i.textos[0] || i.causa, `${i.textos.length ? i.causa + ', ' : ''}${via(i.via, i.pk[0])}${i.provincia ? ` (${i.provincia})` : ''}`));
            const recarga = (enVista.cargadores || []).filter(dentro).slice(0, 6).map(({ dato: c }) => fila(c[0], c[1], `${num(c[6])} kW`, `${c[3] || c[2]}, ${c[5]}`));
            el('mapa-lista').innerHTML = viaje ? '' : bloque('Las más baratas en pantalla', gasolineras) + bloque('Cortes y avisos en pantalla', avisos) + bloque('Recarga más rápida en pantalla', recarga);
        }, 250);
    }

    // ---- Incidencias en directo ----

    let traficoEnCamino = null;
    const pedirTrafico = () => traficoEnCamino ||= leerTrafico().finally(() => { traficoEnCamino = null; });
    async function leerTrafico() {
        const corte = new AbortController(), reloj = setTimeout(() => corte.abort(), 25000);
        try {
            const r = await fetch(DATOS.puente + '/incidencias.xml', { signal: corte.signal });
            if (!r.ok) throw new Error(String(r.status));
            const nuevo = leerIncidencias(await r.text());
            if (!nuevo.incidencias.length) throw new Error('vacío');
            trafico = nuevo; falloTrafico = false;
        } catch (e) { falloTrafico = true; } finally { clearTimeout(reloj); }
        if (viaje) { viaje.repasar(); pintarViaje(); }
        pintar();
    }
    let ultimoTrafico = 0;
    function refrescarTrafico() {
        if (document.hidden || (!activas.has('incidencias') && !activas.has('parados') && !viaje) || Date.now() - ultimoTrafico < 115000) return;
        ultimoTrafico = Date.now();
        pedirTrafico();
    }

    // ---- Buscador de sitios: CartoCiudad, del Instituto Geográfico Nacional ----

    const GEO = 'https://www.cartociudad.es/geocoder/api/geocoder/';
    async function candidatos(texto) {
        const r = await fetch(`${GEO}candidates?${new URLSearchParams({ q: texto, limit: '12', countrycodes: 'es' })}`);
        if (!r.ok) throw new Error(String(r.status));
        const vistos = new Set();
        // Primero el pueblo o la ciudad; el término municipal entero solo si no hay otra cosa.
        const peso = c => c.type === 'poblacion' ? (gasNormal(c.poblacion) === gasNormal(c.muni) ? 0 : 2) : c.type === 'Municipio' ? 3 : 1;
        return (await r.json()).filter(c => ['poblacion', 'Municipio', 'portal', 'callejero', 'Codpost', 'toponimo', 'punto_recarga_electrica', 'expendeduria'].includes(c.type)).map((c, i) => ({
            crudo: c, orden: peso(c) * 100 + i, nombre: c.type === 'Codpost' ? `Código postal ${c.address}` : c.type === 'Municipio' ? c.muni : c.type === 'poblacion' ? c.poblacion : c.address.replace(/, [^,]*$/, ''),
            zona: [c.type === 'poblacion' && gasNormal(c.poblacion) !== gasNormal(c.muni) ? c.muni : c.type === 'portal' || c.type === 'callejero' ? c.muni : '', c.province].filter(Boolean).join(', ')
        })).sort((a, b) => a.orden - b.orden).filter(c => { const k = gasNormal(c.nombre + c.zona); if (vistos.has(k)) return false; vistos.add(k); return true; }).slice(0, 6);
    }
    async function situar(c) {
        if (c.lat) return c;
        let { lat, lng } = c.crudo;
        if (!lat || !lng) {
            const r = await fetch(`${GEO}find?${new URLSearchParams({ q: c.crudo.address, type: c.crudo.type, id: c.crudo.id })}`);
            ({ lat, lng } = await r.json());
        }
        if (!Number.isFinite(lat) || !Number.isFinite(lng) || !lat) throw new Error('sin sitio');
        return { nombre: c.nombre, zona: c.zona, lat, lon: lng, tipo: c.crudo.type };
    }

    // Caja de texto con sugerencias, manejable con el teclado. `elegido` guarda el sitio con sus coordenadas.
    function conSugerencias(caja, alElegir) {
        const lista = el(caja.id + '-lista'), estado = { elegido: null };
        let reloj = 0, opciones = [], marcada = -1, pedido = 0;
        const cerrar = () => { lista.hidden = true; caja.setAttribute('aria-expanded', 'false'); caja.removeAttribute('aria-activedescendant'); marcada = -1; };
        const marcar = i => {
            marcada = i;
            lista.querySelectorAll('[role=option]').forEach((n, j) => n.setAttribute('aria-selected', String(j === i)));
            if (i >= 0) caja.setAttribute('aria-activedescendant', `${lista.id}-${i}`); else caja.removeAttribute('aria-activedescendant');
        };
        const elegir = async i => {
            const o = opciones[i];
            cerrar();
            if (!o) return;
            caja.value = o.nombre;
            estado.elegido = await situar(o);
            alElegir?.(estado.elegido);
        };
        caja.addEventListener('input', () => {
            estado.elegido = null;
            clearTimeout(reloj);
            const texto = caja.value.trim();
            if (texto.length < 3 || carretera(texto)) return cerrar();
            reloj = setTimeout(async () => {
                const mio = ++pedido;
                try { opciones = await candidatos(texto); } catch (e) { opciones = []; }
                if (mio !== pedido || document.activeElement !== caja) return;
                lista.innerHTML = opciones.map((o, i) => `<li role="option" id="${lista.id}-${i}" aria-selected="false" data-i="${i}"><strong>${escaparHTML(o.nombre)}</strong> <span>${escaparHTML(o.zona)}</span></li>`).join('');
                lista.hidden = !opciones.length;
                caja.setAttribute('aria-expanded', String(opciones.length > 0));
                marcada = -1;
            }, 300);
        });
        caja.addEventListener('keydown', e => {
            if (lista.hidden) return;
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); marcar((marcada + (e.key === 'ArrowDown' ? 1 : -1) + opciones.length) % opciones.length); }
            else if (e.key === 'Escape') cerrar();
            else if (e.key === 'Enter' && marcada >= 0) { e.preventDefault(); elegir(marcada).catch(() => {}); }
        });
        caja.addEventListener('blur', () => setTimeout(cerrar, 150));
        lista.addEventListener('mousedown', e => { e.preventDefault(); const li = e.target.closest('[data-i]'); if (li) elegir(+li.dataset.i).catch(() => {}); });
        // Sin elegir de la lista, vale la primera coincidencia.
        estado.resolver = async () => {
            pedido++; clearTimeout(reloj); cerrar();
            const texto = caja.value.trim();
            if (estado.elegido) return estado.elegido;
            if (!texto) return null;
            const lista = await candidatos(texto);
            if (!lista.length) return null;
            estado.elegido = await situar(lista[0]);
            caja.value = estado.elegido.nombre;
            return estado.elegido;
        };
        estado.poner = sitio => { pedido++; clearTimeout(reloj); cerrar(); estado.elegido = sitio; caja.value = sitio.nombre; };
        return estado;
    }

    const aviso = (id, texto) => { el(id).textContent = texto; };
    let aquiMarca = null;
    function miPosicion() {
        return new Promise((bien, mal) => navigator.geolocation ? navigator.geolocation.getCurrentPosition(p => bien({ nombre: 'Mi ubicación', zona: '', lat: p.coords.latitude, lon: p.coords.longitude }), mal, { timeout: 15000, maximumAge: 120000 }) : mal(new Error()));
    }
    function ponerAqui(s) {
        if (aquiMarca) mapa.removeLayer(aquiMarca);
        aquiMarca = L.marker([s.lat, s.lon], { icon: L.divIcon({ html: '<span class="mp-aqui"></span>', className: 'mapa-marca', iconSize: [20, 20] }), interactive: false, keyboard: false }).addTo(mapa);
    }

    // ---- Cámaras de una carretera o de la ruta, en tira ----

    let tira = [], tiraVistas = 12;
    function pintarTira(titulo, lista) {
        tira = lista;
        const caja = el('mapa-camaras');
        caja.hidden = !lista.length;
        if (!lista.length) { caja.innerHTML = ''; return; }
        caja.innerHTML = `<h2>${escaparHTML(titulo)}</h2><p class="mapa-nota">Imágenes de la DGT, que las cambia cada pocos minutos. Pulsa una para verla en el mapa.</p><ol class="mapa-tira" tabindex="0" aria-label="${escaparHTML(titulo)}">${lista.slice(0, tiraVistas).map(c =>
            `<li><button type="button" data-ver-camara="${c.camara[0]}">${foto(c.camara, true)}<span>${escaparHTML(c.texto)}</span></button></li>`).join('')}</ol>
            ${lista.length > tiraVistas ? `<button type="button" class="mapa-boton" data-mas-camaras>Ver ${Math.min(24, lista.length - tiraVistas)} más de ${num(lista.length)}</button>` : ''}`;
    }

    async function verCarretera(nombre) {
        aviso('mapa-aviso', `Buscando la ${nombre}…`);
        await Promise.allSettled([fichero('camaras').espera, fichero('radares').espera, trafico || pedirTrafico()]);
        const lista = deLaVia(nombre), radares = (listo('radares')?.fijos || []).filter(r => r[2] === nombre), avisos = (trafico?.incidencias || []).filter(i => i.via === nombre);
        const puntos = [...lista.map(c => [c[1], c[2]]), ...radares.map(r => [r[0], r[1]]), ...avisos.map(i => [i.lat, i.lon])];
        if (!puntos.length) return aviso('mapa-aviso', `No tenemos cámaras ni avisos de la ${nombre}. La DGT no publica los de Cataluña y el País Vasco.`);
        cerrarViaje();
        viaVista = nombre;
        activas.add('camaras').add('incidencias'); pintarBotones();
        mapa.fitBounds(puntos, { padding: [30, 30], maxZoom: 13 });
        aviso('mapa-aviso', `${nombre}: ${num(lista.length)} cámaras, ${num(radares.length)} radares fijos${trafico ? ` y ${num(avisos.length)} incidencias ahora` : ''}.`);
        tiraVistas = 12;
        pintarTira(`Cámaras de la ${nombre}`, lista.map(c => ({ camara: c, texto: `km ${num(c[4] ?? 0, 1)}${c[5] ? ` · hacia ${c[5]}` : ''}` })));
        actualizar();
    }

    function verCamara(id) {
        const c = camarasCargadas().find(x => x[0] === +id);
        if (!c) return;
        if (!activas.has('camaras')) { activas.add('camaras'); pintarBotones(); }
        mapa.setView([c[1], c[2]], Math.max(mapa.getZoom(), 12));
        abrir([c[1], c[2]], fichaCamara(c));
    }

    // ---- Mi ruta ----

    const esElectrico = () => el('ruta-combustible').value === 'electricidad';
    function ponerConsumo() {
        const c = el('ruta-combustible').value, familia = x => /^(gasolina|diesel)/.exec(x || '')?.[0] || x;
        el('ruta-consumo').value = coche.consumo && familia(coche.combustible) === familia(c) ? coche.consumo : GAS_CONSUMOS[c] || 7;
        el('ruta-consumo-texto').textContent = `Consumo (${esElectrico() ? 'kWh' : gasUnidad(c)}/100 km)`;
        el('ruta-luz').hidden = !esElectrico();
    }
    const numero = (id, min, max, otro) => { const v = Number(String(el(id).value).replace(',', '.')); return v >= min && v <= max ? v : otro; };

    function cerrarViaje() {
        if (!viaje) return;
        viaje = null;
        capaRuta.clearLayers();
        el('ruta-resultado').innerHTML = '';
        pintarTira('', []);
        if (location.hash.startsWith('#de=')) history.replaceState(null, '', location.pathname);
    }

    async function calcularRuta(de, a) {
        aviso('ruta-aviso', 'Calculando la ruta…');
        const redondeo = s => `${s.lat.toFixed(4)},${s.lon.toFixed(4)}`;
        const r = await fetch(`${DATOS.puente}/ruta?de=${redondeo(de)}&a=${redondeo(a)}`);
        const datos = r.ok ? await r.json() : {};
        if (datos.found !== 'true' || !datos.geom) throw new Error('sin ruta');
        const km = Number(datos.distance) / 1000, minutos = Number(datos.time) / 60000;
        const ruta = prepararRuta(descodificar(datos.geom), km);
        cerrarViaje();
        viaVista = '';
        const nuevo = viaje = { de, a, km, minutos, ruta, capas: {}, paradas: [], comb: el('ruta-combustible').value, cargando: true, repasar: () => repasar(nuevo) };
        if (GAS_COMBUSTIBLES[nuevo.comb]) { gas.combustible = nuevo.comb; el('mapa-combustible').value = nuevo.comb; gasGuardar(); activas.add('gasolina'); } else activas.add('cargadores');
        activas.add('camaras').add('incidencias');
        pintarBotones();
        L.polyline(ruta.puntos, { color: '#fff', weight: 9, opacity: 0.9, interactive: false }).addTo(capaRuta);
        L.polyline(ruta.puntos, { color: '#1d4ed8', weight: 5, interactive: false }).addTo(capaRuta);
        for (const [s, letra] of [[de, 'A'], [a, 'B']]) L.marker([s.lat, s.lon], { icon: L.divIcon({ html: `<span class="mp-extremo">${letra}</span>`, className: 'mapa-marca', iconSize: [30, 30] }), title: s.nombre, alt: s.nombre, interactive: false, keyboard: false, zIndexOffset: 1000 }).addTo(capaRuta);
        mapa.fitBounds(L.latLngBounds(ruta.puntos), { padding: [34, 34] });
        const corto = s => `${redondeo(s)},${encodeURIComponent(s.nombre)}`;
        // Detrás de la almohadilla: esa parte del enlace no se envía a ningún servidor.
        history.replaceState(null, '', `${location.pathname}#de=${corto(de)}&a=${corto(a)}`);
        aviso('ruta-aviso', '');
        repasar(nuevo);
        pintarViaje();
        const provincias = provinciasDeRuta(ruta, PROVINCIAS), conPrecio = Boolean(GAS_COMBUSTIBLES[nuevo.comb]);
        const medias = PROVINCIAS.filter(p => provincias.includes(p.codigo)).map(p => p.medias[nuevo.comb]).filter(Boolean);
        nuevo.mediaZona = gasMedia(medias);
        const traer = async cola => {
            const uno = async () => { while (cola.length && viaje === nuevo) { try { await cola.shift()(); } catch (e) { nuevo.fallo = true; } } };
            await Promise.all([uno(), uno(), uno(), uno()]);
        };
        // Los precios van aparte: si el Ministerio tarda, lo demás ya se está viendo.
        const precios = conPrecio ? traer((esRaro() ? ['ES-' + nuevo.comb] : provincias).map(p => () => gasPedir(p))) : null;
        await traer([() => fichero('camaras').espera, () => fichero('radares').espera, () => fichero('lugares').espera, ...provincias.map(p => () => fichero('cargadores-' + p).espera)]);
        if (viaje !== nuevo) return;
        repasar(nuevo);
        nuevo.camaras = true;
        pintarViaje();
        pintar();
        await precios;
        if (viaje !== nuevo) return;
        nuevo.cargando = false;
        repasar(nuevo);
        pintarViaje();
        pintar();
    }

    // Lo que pilla de paso en cada capa, con el km del viaje.
    function repasar(v) {
        const dePaso = (cosas, radio) => cosas.map(c => { const d = cercaDeRuta(v.ruta, c.lat, c.lon, radio); return d && { ...c, ...d }; }).filter(Boolean).sort((a, b) => a.km - b.km);
        const consumo = numero('ruta-consumo', 0.1, 100, 7), unidad = v.comb === 'electricidad' ? 'kWh' : gasUnidad(v.comb);
        v.consumo = consumo; v.unidad = unidad;
        v.veces = el('ruta-vuelta').checked ? 2 : 1;
        v.capas = {
            gasolina: GAS_COMBUSTIBLES[v.comb] ? dePaso(estacionesCargadas().map(e => ({ lat: e.lat, lon: e.lon, id: e.id, dato: e })), 3).sort((a, b) => a.dato.mio - b.dato.mio) : [],
            cargadores: dePaso(PINTAR.cargadores.cosas(), 2).sort((a, b) => b.dato[6] - a.dato[6]),
            camaras: dePaso(PINTAR.camaras.cosas(), 0.25), radares: dePaso(PINTAR.radares.cosas(), 0.2), areas: dePaso(PINTAR.areas.cosas(), 0.4),
            incidencias: dePaso(PINTAR.incidencias.cosas(18), 0.15), parados: dePaso((trafico?.parados || []).map(p => ({ lat: p.lat, lon: p.lon, dato: p })), 0.15),
            itv: dePaso(PINTAR.itv.cosas(), 2), norauto: dePaso(PINTAR.norauto.cosas(), 3)
        };
        const cantidad = v.km * v.veces * consumo / 100;
        v.cantidad = cantidad;
        // Echar menos de 20 litros no compensa la parada: la cuenta se hace al menos con eso.
        v.repostaje = unidad === 'L' ? Math.max(20, Math.min(cantidad, gas.litros)) : Math.max(2, cantidad);
        v.paradas = ordenarParadas(v.capas.gasolina.filter(g => g.dato.estado.abierta !== false).map(g => ({ ...g, mio: g.dato.mio })), { cantidad: v.repostaje, consumo });
        v.media = gasMedia(v.capas.gasolina.map(g => g.dato.mio));
        v.descansos = descansos(v.capas.areas.filter(a => a.distancia < 0.4).map(a => ({ ...a, servicio: a.dato[3] })), v.km, v.minutos);
    }

    const duracion = m => { const t = Math.round(m); return t < 60 ? `${t} min` : `${Math.floor(t / 60)} h${t % 60 ? ` ${t % 60} min` : ''}`; };
    function pintarViaje() {
        const v = viaje;
        if (!v) return;
        const precioLuz = numero('ruta-precio-luz', 0.01, 5, 0.2), precio = v.comb === 'electricidad' ? precioLuz : v.media || v.mediaZona;
        const coste = precio ? v.cantidad * precio : null, mejor = v.paradas[0];
        const dato = (titulo, valor, nota = '') => `<div><dt>${titulo}</dt><dd>${valor}${nota ? `<small>${nota}</small>` : ''}</dd></div>`;
        const fila = (km, fuerte, texto, extra, sitio) => `<li><button type="button" data-ir="${sitio.lat},${sitio.lon}"><span class="ruta-km">km ${num(km)}</span><span><strong>${fuerte}</strong> ${texto}</span></button>${extra}</li>`;
        const seccion = (titulo, filas, mas = '') => filas.length ? `<section><h3>${titulo}</h3><ol class="ruta-pasos">${filas.join('')}</ol>${mas}</section>` : '';
        const parada = mejor ? `&waypoints=${mejor.lat},${mejor.lon}` : '';
        const ahorro = mejor && v.media ? v.media * v.repostaje - mejor.total : 0;
        const graves = v.capas.incidencias.filter(i => i.dato.nivel >= 2 || i.dato.textos.length), rapidos = v.capas.cargadores.filter(c => c.dato[6] >= 50).sort((a, b) => a.km - b.km);
        // Para que no salgan diez seguidos: el más rápido de cada tramo.
        const tramo = Math.max(20, v.km / 8), porTramo = new Map();
        for (const c of rapidos) { const t = Math.floor(c.km / tramo); if (!porTramo.has(t) || porTramo.get(t).dato[6] < c.dato[6]) porTramo.set(t, c); }
        el('ruta-resultado').innerHTML = `
            <dl class="ruta-datos">${dato('Distancia', `${num(v.km * v.veces)} km`, v.veces === 2 ? 'ida y vuelta' : '')}${dato('Tiempo', duracion(v.minutos * v.veces), 'sin paradas ni tráfico')}
            ${dato(v.comb === 'electricidad' ? 'Energía' : 'Combustible', `${num(v.cantidad, 1)} ${v.unidad}`, `a ${num(v.consumo, 1)} cada 100 km`)}${dato('Coste', coste !== null ? `${num(coste, 2)} €` : v.cargando ? '…' : '—', coste !== null ? v.comb === 'electricidad' ? `a ${num(precioLuz, 2)} €/kWh` : `a ${num(precio, 3)} €, la media ${v.media ? 'del camino' : 'de las provincias por las que pasas'}` : '')}</dl>
            ${v.cargando ? `<p role="status">${v.camaras ? 'Pidiendo los precios al Ministerio…' : 'Mirando qué hay en el camino…'}</p>` : ''}
            ${v.fallo && !v.cargando ? `<p class="mapa-nota" role="alert">${GAS_COMBUSTIBLES[v.comb] && !v.paradas.length ? 'El Ministerio no contesta ahora, así que no podemos decirte dónde repostar. Vuelve a pulsar «Ver mi ruta» en un rato.' : 'Alguna fuente no ha contestado: puede faltar algo del camino.'}</p>` : ''}
            ${mejor && !v.cargando ? `<section class="ruta-mejor"><h3>Dónde repostar</h3><p><strong>${escaparHTML(mejor.dato.rotulo)}</strong>, ${escaparHTML(mejor.dato.municipio)}, en el km ${num(mejor.km)}: <strong>${gasEuros(mejor.mio, v.unidad)}</strong>.
                ${ahorro >= 0.3 ? `Echando ${num(v.repostaje, 0)} ${v.unidad} ahorras ${num(ahorro, 2)} € frente a la media del camino${mejor.desvio ? `, ya descontado el desvío de unos ${num(mejor.desvio, 1)} km` : ''}.` : ''}</p>
                <p><a class="mapa-boton mapa-boton-fuerte" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&travelmode=driving&origin=${v.de.lat},${v.de.lon}&destination=${v.a.lat},${v.a.lon}${parada}">Abrir la ruta en Google Maps, con esta parada</a></p></section>` :
                `<p><a class="mapa-boton mapa-boton-fuerte" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&travelmode=driving&origin=${v.de.lat},${v.de.lon}&destination=${v.a.lat},${v.a.lon}">Abrir la ruta en Google Maps</a></p>`}
            <div class="ruta-columnas">
            ${seccion('Otras gasolineras que compensan', v.paradas.slice(1, 6).map(p => fila(p.km, gasEuros(p.mio, v.unidad), `${escaparHTML(p.dato.rotulo)}, ${escaparHTML(p.dato.municipio)}${p.desvio ? ` · desvío de ${num(p.desvio, 1)} km` : ''}`, '', p)))}
            ${seccion(`Recarga rápida: ${num(rapidos.length)} sitios`, [...porTramo.values()].map(c => fila(c.km, `${num(c.dato[6])} kW`, `${escaparHTML(c.dato[3] || c.dato[2])}, ${escaparHTML(c.dato[5])}`, '', c)))}
            ${seccion(`Avisos de la DGT ahora: ${num(graves.length)}`, graves.sort((a, b) => a.km - b.km).slice(0, 12).map(i => fila(i.km, escaparHTML(i.dato.textos[0] || i.dato.causa), `${i.dato.textos.length ? escaparHTML(i.dato.causa) + ' · ' : ''}${escaparHTML(via(i.dato.via, i.dato.pk[0]))}`, '', i)), graves.length > 12 ? '<p class="mapa-nota">Los demás están en el mapa.</p>' : '')}
            ${seccion('Para descansar cada dos horas', v.descansos.map(a => fila(a.km, escaparHTML(nombreArea(a.dato)), a.servicio ? 'con servicios' : 'solo aparcamiento', '', a)))}
            </div>
            <p class="mapa-nota">${v.capas.radares.length ? `${num(v.capas.radares.length)} radares fijos o de tramo del inventario de la DGT junto al camino. ` : ''}${v.capas.parados.length ? `${num(v.capas.parados.length)} vehículos parados ahora mismo. ` : ''}Los avisos y las cámaras pueden ser del sentido contrario. Ruta de CartoCiudad (IGN), sin contar el tráfico ni los peajes.</p>
            <p class="ruta-acciones"><a class="mapa-boton" href="/calculadora-coste-viaje.html?km=${Math.round(v.km * v.veces)}">Añadir peajes, desgaste y ocupantes</a> <button type="button" class="mapa-boton" id="ruta-copiar">Copiar enlace</button> <button type="button" class="mapa-boton" id="ruta-cerrar">Quitar la ruta</button></p>`;
        // Una vez basta: repintarla la devolvería al principio mientras alguien la recorre.
        if (v.camaras && !v.tira) v.tira = true, tiraVistas = 12, pintarTira('Tu viaje, cámara a cámara', v.capas.camaras.map(c => ({ camara: c.dato, texto: `km ${num(c.km)} del viaje · ${via(c.dato[3], c.dato[4])}` })));
    }

    // ---- Botones ----

    function pintarBotones() {
        document.querySelectorAll('[data-capa]').forEach(b => b.setAttribute('aria-pressed', String(activas.has(b.dataset.capa))));
        el('mapa-elige-gas').hidden = !activas.has('gasolina');
        el('mapa-elige-carga').hidden = !activas.has('cargadores');
        recordar();
    }

    document.querySelectorAll('[data-capa]').forEach(b => b.addEventListener('click', () => {
        const c = b.dataset.capa;
        if (!activas.delete(c)) activas.add(c);
        // Si lo encendido no se ve desde tan lejos, se acerca un poco.
        if (activas.has(c) && PINTAR[c]?.zoom === 8 && mapa.getZoom() < 8 && !viaje) mapa.setZoom(8);
        pintarBotones();
        refrescarTrafico();
        actualizar();
    }));
    el('mapa-combustible').value = gas.combustible;
    el('mapa-combustible').addEventListener('change', e => { gas = gasLeer(); gas.combustible = e.target.value; gasGuardar();
        // Con una ruta en pantalla, el combustible es el del viaje: se vuelve a calcular.
        if (GAS_CONSUMOS[gas.combustible]) { el('ruta-combustible').value = gas.combustible; ponerConsumo(); if (viaje) return pedirRuta(); }
        actualizar();
    });
    el('mapa-potencia').value = String(potencia);
    el('mapa-potencia').addEventListener('change', e => { potencia = +e.target.value; recordar(); if (viaje) { viaje.repasar(); pintarViaje(); } actualizar(); });
    el('mapa-fondo').addEventListener('change', e => { mapa.removeLayer(fondoActual); fondoActual = FONDOS[e.target.value].addTo(mapa); });
    el('mapa-grande').addEventListener('click', () => {
        const llena = el('mapa-caja').classList.toggle('mapa-llena');
        document.documentElement.classList.toggle('mapa-sin-desplazar', llena);
        el('mapa-grande').textContent = llena ? 'Cerrar' : 'Pantalla completa';
        el('mapa-grande').setAttribute('aria-pressed', String(llena));
        if (llena) mapa.scrollWheelZoom.enable();
        mapa.invalidateSize();
    });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && el('mapa-caja').classList.contains('mapa-llena')) el('mapa-grande').click(); });

    const buscador = conSugerencias(el('mapa-buscar'), s => irASitio(s));
    function irASitio(s) {
        cerrarViaje();
        viaVista = '';
        ponerAqui(s);
        mapa.setView([s.lat, s.lon], s.tipo === 'portal' || s.tipo === 'callejero' ? 15 : 12);
        aviso('mapa-aviso', '');
    }
    el('mapa-busca').addEventListener('submit', async e => {
        e.preventDefault();
        const nombre = carretera(el('mapa-buscar').value);
        if (nombre) return verCarretera(nombre);
        try {
            const s = await buscador.resolver();
            if (s) irASitio(s); else aviso('mapa-aviso', 'No encontramos ese sitio. Prueba con el nombre del pueblo o una carretera, como A-6.');
        } catch (err) { aviso('mapa-aviso', 'El buscador del IGN no contesta ahora. Mueve el mapa a mano o pulsa una provincia.'); }
    });
    el('mapa-cerca').addEventListener('click', async () => {
        aviso('mapa-aviso', 'Buscando dónde estás…');
        try { const s = await miPosicion(); irASitio(s); mapa.setZoom(13); } catch (e) { aviso('mapa-aviso', 'No hemos podido saber dónde estás. Da permiso de ubicación o escribe tu ciudad.'); }
    });

    const origen = conSugerencias(el('ruta-de')), final = conSugerencias(el('ruta-a'));
    el('ruta-combustible').value = GAS_CONSUMOS[coche.combustible] ? coche.combustible : GAS_CONSUMOS[gas.viaje] ? gas.viaje : 'gasolina95';
    ponerConsumo();
    el('ruta-aqui').addEventListener('click', async () => {
        aviso('ruta-aviso', 'Buscando dónde estás…');
        try { origen.poner(await miPosicion()); aviso('ruta-aviso', ''); } catch (e) { aviso('ruta-aviso', 'No hemos podido saber dónde estás. Escribe el origen.'); }
    });
    el('ruta-girar').addEventListener('click', () => {
        const [de, a] = [origen.elegido, final.elegido], [t1, t2] = [el('ruta-de').value, el('ruta-a').value];
        el('ruta-de').value = t2; el('ruta-a').value = t1; origen.elegido = a; final.elegido = de;
    });
    async function pedirRuta() {
        try {
            const [de, a] = [await origen.resolver(), await final.resolver()];
            if (!de || !a) return aviso('ruta-aviso', `No encontramos ${!de ? 'el origen' : 'el destino'}. Escribe el nombre del pueblo o la ciudad.`);
            await calcularRuta(de, a);
        } catch (e) { aviso('ruta-aviso', 'No hay ruta por carretera entre esos dos sitios, o el servicio del IGN no contesta. Prueba con otro punto cercano.'); }
    }
    el('ruta').addEventListener('submit', e => { e.preventDefault(); pedirRuta(); });
    el('ruta-combustible').addEventListener('change', () => { ponerConsumo(); if (viaje) pedirRuta(); });
    for (const id of ['ruta-consumo', 'ruta-vuelta', 'ruta-precio-luz']) el(id).addEventListener('change', () => { if (viaje) { viaje.repasar(); pintarViaje(); pintar(); } });

    // Todo lo que se pulsa dentro de las fichas, las listas y la tira de cámaras.
    document.addEventListener('click', e => {
        const b = e.target.closest('button');
        if (!b) return;
        if (b.dataset.verCamara) verCamara(b.dataset.verCamara);
        else if (b.dataset.acercar) { mapa.closePopup(); mapa.setView(b.dataset.acercar.split(',').map(Number), Math.min(18, mapa.getZoom() + 3)); return; }
        else if (b.dataset.ir) mapa.setView(b.dataset.ir.split(',').map(Number), Math.max(14, mapa.getZoom()));
        else if (b.hasAttribute('data-mas-camaras')) { tiraVistas += 24; pintarTira(el('mapa-camaras').querySelector('h2').textContent, tira); return; }
        else if (b.id === 'ruta-cerrar') { cerrarViaje(); aviso('ruta-aviso', ''); return actualizar(); }
        else if (b.id === 'ruta-copiar') { navigator.clipboard?.writeText(location.href).then(() => aviso('ruta-aviso', 'Enlace copiado.'), () => aviso('ruta-aviso', 'Copia la dirección del navegador.')); return; }
        else if (b.dataset.carretera) { el('mapa-buscar').value = b.dataset.carretera; verCarretera(b.dataset.carretera); }
        else return;
        if (!el('mapa').contains(b)) el('mapa-caja').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    });
    // Una cámara apagada no debe dejar el icono de imagen rota.
    document.addEventListener('error', e => {
        if (!e.target.matches?.('img[data-camara]')) return;
        const n = document.createElement('span');
        n.className = 'mapa-sin-imagen'; n.textContent = 'Sin imagen ahora';
        e.target.replaceWith(n);
    }, true);

    // ---- Empezar ----

    function leerEnlace() {
        const h = new URLSearchParams(location.hash.slice(1));
        const sitio = t => { const m = /^(-?\d{1,2}\.\d+),(-?\d{1,2}\.\d+),(.{1,80})$/.exec(t || ''); return m && enCaja([27, -19, 44.5, 5], +m[1], +m[2]) ? { lat: +m[1], lon: +m[2], nombre: m[3], zona: '' } : null; };
        const de = sitio(h.get('de')), a = sitio(h.get('a')), nombre = carretera(h.get('via'));
        if (de && a) { origen.poner(de); final.poner(a); calcularRuta(de, a).catch(() => aviso('ruta-aviso', 'El servicio de rutas no contesta. Vuelve a intentarlo en un rato.')); return true; }
        if (nombre) { el('mapa-buscar').value = nombre; verCarretera(nombre); return true; }
        const p = PROVINCIAS.find(x => x.codigo === h.get('provincia'));
        if (p) { mapa.setView([p.lat, p.lon], 11); return true; }
        return false;
    }
    pintarBotones();
    const propia = PROVINCIAS.find(p => p.codigo === gas.provincia);
    if (propia) mapa.setView([propia.lat, propia.lon], 11); else mapa.setView([39.9, -3.4], el('mapa').clientWidth < 600 ? 5 : 6);
    mapa.on('moveend', actualizar);
    leerEnlace();
    window.addEventListener('hashchange', leerEnlace);
    actualizar();
    refrescarTrafico();
    setInterval(refrescarTrafico, 30000);
    document.addEventListener('visibilitychange', refrescarTrafico);
})();
