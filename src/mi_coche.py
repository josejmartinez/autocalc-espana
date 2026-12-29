"""«Mi coche»: combustible, consumo, kilómetros, neumático e ITV guardados en el navegador.

Se rellena una vez y las calculadoras de la portada salen ya con esos datos. Nada se envía: ni la
matrícula ni el bastidor se piden, porque no hacen falta para ningún cálculo.
"""

from __future__ import annotations

import carburantes


def seccion() -> str:
    campo = "w-full p-2.5 border rounded-lg font-bold bg-white text-sm"
    etiqueta = "block text-xs font-medium text-slate-600 mb-1"
    boton = "font-bold text-xs px-3 py-2 rounded-lg transition"
    return f"""        <div class="mb-6 no-print">
            <details id="mi-coche" class="bg-white border border-slate-200 rounded-2xl p-4">
                <summary class="font-bold text-sm text-slate-900">Mi coche <span id="mc-resumen" class="font-normal text-slate-600">· guárdalo una vez y rellena todas las calculadoras</span></summary>
                <form id="mc-form" class="mt-3" novalidate onsubmit="event.preventDefault(); guardarMiCoche()">
                    <div class="grid grid-cols-2 md:grid-cols-3 gap-3 items-end">
                        <div class="col-span-2 md:col-span-1"><label for="mc-combustible" class="{etiqueta}">Combustible</label>
                            <select id="mc-combustible" onchange="mcUnidad()" class="{campo}"><option value="">Elige…</option>{carburantes.opciones_combustible(calculo=True)}</select></div>
                        <div><label for="mc-consumo" class="{etiqueta}">Consumo (<span id="mc-unidad">L</span>/100 km)</label>
                            <input type="number" inputmode="decimal" step="0.1" min="0.1" max="100" id="mc-consumo" class="{campo}"></div>
                        <div><label for="mc-km" class="{etiqueta}">Kilómetros al año</label>
                            <input type="number" inputmode="numeric" min="1" max="200000" id="mc-km" class="{campo}"></div>
                        <div><label for="mc-neumatico" class="{etiqueta}">Neumático</label>
                            <input type="text" id="mc-neumatico" maxlength="24" autocomplete="off" placeholder="205/55 R16 91V" class="{campo}"></div>
                        <div><label for="mc-itv" class="{etiqueta}">Próxima ITV</label>
                            <input type="date" id="mc-itv" class="{campo}"></div>
                    </div>
                    <p class="text-xs text-slate-500 mt-2">Rellena lo que sepas. La medida está en el flanco del neumático y la fecha de la ITV, en la ficha técnica. Se guarda solo en este navegador; no pedimos matrícula ni bastidor.</p>
                    <div class="flex flex-wrap gap-2 mt-3">
                        <button type="submit" class="bg-slate-800 hover:bg-slate-700 text-white {boton}">Guardar mi coche</button>
                        <button type="button" id="mc-calendario" onclick="mcCalendario()" class="hidden bg-amber-500 hover:bg-amber-600 text-slate-950 {boton}">Avisarme de la ITV en el calendario</button>
                        <button type="button" id="mc-llevar" onclick="mcCopiarEnlace()" class="hidden bg-white border border-slate-300 text-slate-800 {boton}">Llevar a otro dispositivo</button>
                        <button type="button" id="mc-borrar" onclick="borrarMiCoche()" class="hidden underline text-slate-700 {boton}">Borrar</button>
                    </div>
                    <p id="mc-aviso" role="status" class="text-xs font-semibold text-slate-700 mt-2"></p>
                </form>
            </details>
            <p id="mc-aviso-itv" class="hidden mt-2 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-900"></p>
        </div>
"""


def script() -> str:
    return _SCRIPT


_SCRIPT = r"""
        const MC_CLAVE = 'autocalc_mi_coche_v1';
        const MC_VELOCIDADES = { J: 100, K: 110, L: 120, M: 130, N: 140, P: 150, Q: 160, R: 170, S: 180, T: 190, U: 200, H: 210, V: 240, W: 270, Y: 300 };

        // «205/55 R16 91V», con o sin espacios, índice de carga y velocidad.
        function mcNeumatico(texto) {
            const m = /^\s*(\d{3})\s*[\/ -]\s*(\d{2})\s*[\/ -]?\s*Z?R?F?\s*(\d{2})(?:\s*C)?(?:\s+(\d{2,3})(?:\/\d{2,3})?\s*([A-Z])?)?\s*(?:XL)?\s*$/i.exec(String(texto || ''));
            if (!m) return null;
            const [ancho, perfil, llanta, carga] = [1, 2, 3, 4].map(i => m[i] ? Number(m[i]) : null);
            if (ancho < 100 || ancho > 355 || ancho % 5 || perfil < 20 || perfil > 100 || llanta < 10 || llanta > 25) return null;
            const velocidad = (m[5] || '').toUpperCase();
            return {
                ancho, perfil, llanta,
                ...(carga >= 60 && carga <= 125 ? { carga } : {}),
                ...(MC_VELOCIDADES[velocidad] ? { velocidad } : {})
            };
        }
        const mcTextoNeumatico = n => `${n.ancho}/${n.perfil} R${n.llanta}` + (n.carga ? ` ${n.carga}${n.velocidad || ''}` : '');

        function mcFecha(texto) {
            const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto || '');
            if (!m) return null;
            const f = new Date(+m[1], +m[2] - 1, +m[3]);
            return f.getMonth() === +m[2] - 1 && +m[1] >= 2000 && +m[1] <= 2100 ? f : null;
        }

        // Solo pasa lo que tiene sentido: lo guardado puede venir de una versión antigua o estar tocado.
        function mcValido(d) {
            const c = {};
            if (!d || typeof d !== 'object') return c;
            if (GAS_CONSUMOS[d.combustible]) c.combustible = d.combustible;
            if (c.combustible && Number(d.consumo) > 0 && Number(d.consumo) <= 100) c.consumo = Number(d.consumo);
            if (Number(d.km) >= 1 && Number(d.km) <= 200000) c.km = Math.round(Number(d.km));
            const n = mcNeumatico(d.neumatico);
            if (n) c.neumatico = mcTextoNeumatico(n);
            if (mcFecha(d.itv)) c.itv = d.itv;
            return c;
        }

        function mcLeer() {
            try { return mcValido(JSON.parse(localStorage.getItem(MC_CLAVE))); } catch (e) { return {}; }
        }
        let miCoche = mcLeer();

        // Las gasolinas entre sí y los gasóleos entre sí gastan parecido: vale el consumo de tu coche.
        const mcFamilia = c => /^(gasolina|diesel)/.exec(c || '')?.[0] || c;
        const mcConsumo = c => miCoche.consumo && mcFamilia(miCoche.combustible) === mcFamilia(c) ? miCoche.consumo : GAS_CONSUMOS[c];

        function mcUnidad() {
            const c = document.getElementById('mc-combustible').value;
            document.getElementById('mc-unidad').textContent = c ? gasUnidad(c) : 'L';
        }

        const mcDias = (fecha, hoy = new Date()) => Math.round((Date.UTC(fecha.getFullYear(), fecha.getMonth(), fecha.getDate()) -
            Date.UTC(hoy.getFullYear(), hoy.getMonth(), hoy.getDate())) / 86400000);

        function mcTextoITV(dias) {
            if (dias < 0) return `Tu ITV caducó hace ${-dias === 1 ? 'un día' : -dias + ' días'}. Pide cita cuanto antes: circular así se multa.`;
            if (dias === 0) return 'Tu ITV caduca hoy.';
            return `Tu ITV caduca en ${dias === 1 ? 'un día' : dias + ' días'}. Puedes pasarla hasta 30 días antes sin perder la fecha.`;
        }

        function mcPintar() {
            const c = miCoche, hay = Object.keys(c).length > 0, itv = mcFecha(c.itv);
            const nombre = c.combustible && [...document.getElementById('mc-combustible').options].find(o => o.value === c.combustible).textContent;
            const partes = [nombre, c.consumo && `${num(c.consumo, 1)} ${gasUnidad(c.combustible)}/100`, c.neumatico, itv && 'ITV ' + itv.toLocaleDateString('es-ES')].filter(Boolean);
            document.getElementById('mc-resumen').textContent = '· ' + (hay ? partes.join(' · ') || `${num(c.km, 0)} km al año` : 'guárdalo una vez y rellena todas las calculadoras');
            for (const [id, v] of [['mc-combustible', c.combustible], ['mc-consumo', c.consumo], ['mc-km', c.km], ['mc-neumatico', c.neumatico], ['mc-itv', c.itv]]) document.getElementById(id).value = v ?? '';
            mcUnidad();
            for (const id of ['mc-borrar', 'mc-llevar']) document.getElementById(id).classList.toggle('hidden', !hay);
            if (typeof rellenarBoletin === 'function') rellenarBoletin();
            document.getElementById('mc-calendario').classList.toggle('hidden', !itv || mcDias(itv) <= 0);
            const aviso = document.getElementById('mc-aviso-itv');
            const dias = itv ? mcDias(itv) : null;
            aviso.classList.toggle('hidden', dias === null || dias > 45);
            aviso.innerHTML = dias === null || dias > 45 ? '' : `<strong>${mcTextoITV(dias)}</strong> <a class="underline" href="/revision-pre-itv.html">Repasa antes lo que miran</a>.`;
        }

        // Pone los datos del coche en las calculadoras. Lo que venga en el enlace manda.
        function mcAplicar() {
            const enlace = new URLSearchParams(location.search);
            const poner = (id, v) => { if (v && hay(id)) document.getElementById(id).value = v; };
            const n = mcNeumatico(miCoche.neumatico);
            if (n && !['a1', 'p1', 'l1', 'a2', 'p2', 'l2'].some(p => enlace.has(p))) {
                // El nuevo parte de la misma medida: salen sus precios y, debajo, las equivalentes.
                for (const lado of ['1', '2']) {
                    poner('ancho' + lado, n.ancho); poner('perfil' + lado, n.perfil); poner('llanta' + lado, n.llanta);
                    poner('carga' + lado, n.carga); poner('vel' + lado, MC_VELOCIDADES[n.velocidad]);
                }
            }
            poner('km-anual', miCoche.km);
            if (miCoche.combustible) {
                poner('comb-a', miCoche.combustible);
                poner('cons-a', mcConsumo(miCoche.combustible));
            }
        }

        function guardarMiCoche() {
            const v = id => document.getElementById(id).value.trim();
            const aviso = t => { document.getElementById('mc-aviso').textContent = t; };
            const escrito = { combustible: v('mc-combustible'), consumo: v('mc-consumo').replace(',', '.'), km: v('mc-km'), neumatico: v('mc-neumatico'), itv: v('mc-itv') };
            const nuevo = mcValido(escrito);
            if (escrito.consumo && !escrito.combustible) return aviso('Elige el combustible para guardar el consumo.');
            const mal = [['consumo', 'El consumo va de 0,1 a 100.'], ['km', 'Los kilómetros al año van de 1 a 200.000.'],
                ['neumatico', 'Escribe el neumático como 205/55 R16.'], ['itv', 'Revisa la fecha de la ITV.']].find(([c]) => escrito[c] && !nuevo[c]);
            if (mal) { document.getElementById('mc-' + mal[0]).focus(); return aviso(mal[1]); }
            if (!Object.keys(nuevo).length) return aviso('Rellena al menos un dato.');
            miCoche = nuevo;
            let guardado = true;
            try { localStorage.setItem(MC_CLAVE, JSON.stringify(nuevo)); } catch (e) { guardado = false; }
            mcPintar();
            mcAplicar();
            iniciarGasolineras();
            for (const id of ['litros-100', 'real-litros', 'cons-a', 'prec-a']) delete document.getElementById(id)?.dataset.tocado;
            if (nuevo.combustible) {
                gas.viaje = nuevo.combustible;
                if (hay('comb-viaje')) document.getElementById('comb-viaje').value = nuevo.combustible;
                elegirCombustibleViaje();
            }
            calcularITV();
            calcularConsumo();
            calcularConsumoReal();
            calcularAmortizacion();
            aviso(guardado ? 'Guardado. Las calculadoras ya usan tus datos.' : 'Tu navegador no deja guardar: los datos valen mientras no cierres la página.');
        }

        function borrarMiCoche() {
            miCoche = {};
            try { localStorage.removeItem(MC_CLAVE); } catch (e) {}
            mcPintar();
            document.getElementById('mc-aviso').textContent = 'Borrado de este navegador.';
            document.getElementById('mc-combustible').focus();
        }

        // Los datos van detrás de «#», que el navegador no envía al servidor.
        const mcEnlace = () => `${location.origin}/#${new URLSearchParams({ coche: '1', ...miCoche })}`;

        async function mcCopiarEnlace() {
            const aviso = document.getElementById('mc-aviso');
            try {
                await navigator.clipboard.writeText(mcEnlace());
                aviso.textContent = 'Enlace copiado. Ábrelo en el otro dispositivo, o guárdalo para recuperar los datos. Quien lo tenga puede verlos.';
            } catch (e) { aviso.textContent = 'Copia este enlace: ' + mcEnlace(); }
        }

        // El enlace solo rellena el formulario: se guarda cuando lo confirmas.
        function mcLeerEnlace() {
            const datos = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
            if (datos.coche !== '1') return;
            history.replaceState(null, '', location.pathname + location.search);
            const c = mcValido(datos);
            const hay = Object.keys(c).length > 0;
            document.getElementById('mi-coche').open = true;
            if (hay) {
                for (const [id, clave] of [['mc-combustible', 'combustible'], ['mc-consumo', 'consumo'], ['mc-km', 'km'], ['mc-neumatico', 'neumatico'], ['mc-itv', 'itv']]) document.getElementById(id).value = c[clave] ?? '';
                mcUnidad();
            }
            document.getElementById('mc-aviso').textContent = hay ? 'Estos son los datos del enlace. Pulsa «Guardar mi coche» para quedártelos en este dispositivo.' : 'El enlace no trae datos de ningún coche.';
        }

        // Un .ics con dos avisos: lo abren el calendario del móvil, Google, Apple y Outlook.
        function mcICS(fecha, ahora = new Date()) {
            const dia = f => `${f.getFullYear()}${String(f.getMonth() + 1).padStart(2, '0')}${String(f.getDate()).padStart(2, '0')}`;
            const alarma = antes => ['BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:Pide cita para la ITV', `TRIGGER:-P${antes}D`, 'END:VALARM'];
            return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//AutoCalc España//ITV//ES', 'BEGIN:VEVENT', `UID:itv-${dia(fecha)}@autocalc.es`,
                `DTSTAMP:${ahora.toISOString().replace(/[-:]|\.\d{3}/g, '')}`, `DTSTART;VALUE=DATE:${dia(fecha)}`, 'SUMMARY:Caduca la ITV del coche',
                'DESCRIPTION:Repasa antes lo que miran: https://autocalc.es/revision-pre-itv.html', 'TRANSP:TRANSPARENT', ...alarma(30), ...alarma(7), 'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n');
        }

        function mcCalendario() {
            const fecha = mcFecha(miCoche.itv);
            if (!fecha) return;
            const enlace = document.createElement('a');
            enlace.href = URL.createObjectURL(new Blob([mcICS(fecha)], { type: 'text/calendar;charset=utf-8' }));
            enlace.download = 'itv-coche.ics';
            enlace.click();
            setTimeout(() => URL.revokeObjectURL(enlace.href), 10000);
            document.getElementById('mc-aviso').textContent = 'Abre el archivo para añadirlo a tu calendario: avisa un mes y una semana antes.';
        }
"""
