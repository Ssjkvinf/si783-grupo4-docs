import { API_URL, fetchAPI, handleAPIError } from '../core/api.js';
import { escapeHTML } from '../core/utilidades.js';

// Sección «Actividad y registros» (solo ADMIN): quién ingresó, quién salió y qué hizo cada cuenta.

const PAGINA = 50;
const RESULTADO = { PASS: 'ok', FAIL: 'warn', ERROR: 'gris' };
let desplazamiento = 0;
let preparado = false;
let lineasLog = [];

// El servidor escribe la hora en UTC («2026-12-12T14:50:55+0000 …»): se muestra en la hora de esta computadora.
const horaLocal = (linea) => linea.replace(/^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)([+-]\d\d)(\d\d)/,
    (_, f, h, m) => new Date(`${f}${h}:${m}`).toLocaleString());

async function cargarLog() {
    const r = await fetchAPI('/activity/logs?limit=200');
    lineasLog = r.lineas.map(horaLocal);
    document.getElementById('act-log').textContent = lineasLog.join('\n') || 'Todavía no hay líneas.';
}

function descargarLog() {
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(new Blob([lineasLog.join('\r\n')], { type: 'text/plain;charset=utf-8' }));
    enlace.download = 'log-servidor.txt';
    enlace.click();
    URL.revokeObjectURL(enlace.href);
}

const valor = (id) => document.getElementById(id).value;
const fecha = (texto) => (texto ? new Date(texto).toLocaleString() : '—');

function filtros() {
    const p = new URLSearchParams({ days: valor('act-dias') });
    if (valor('act-usuario')) p.set('username', valor('act-usuario'));
    if (valor('act-tipo')) p.set('category', valor('act-tipo'));
    return p;
}

function tarjeta(titulo, numero, clase) {
    return `<div class="col-6 col-md-4 col-lg"><div class="card h-100 border-start border-4 border-${clase}"><div class="card-body py-3">
        <div class="small text-muted">${titulo}</div><div class="fs-3 fw-bold">${numero}</div></div></div></div>`;
}

async function cargarResumen() {
    const r = await fetchAPI(`/activity/summary?days=${valor('act-dias')}&tz=${new Date().getTimezoneOffset()}`);
    const corto = r.registro_desde ? ` <span class="text-nowrap">(desde ${new Date(r.registro_desde).toLocaleDateString()})</span>` : '';
    document.getElementById('act-tarjetas').innerHTML =
        tarjeta('Ingresos' + corto, r.ingresos, 'primary') + tarjeta('Salidas' + corto, r.salidas, 'secondary') +
        tarjeta('Acciones realizadas' + corto, r.acciones, 'success') + tarjeta('Pruebas ejecutadas', r.ejecuciones, 'info') + tarjeta('Ingresos rechazados', r.ingresos_rechazados, 'warning');
    document.getElementById('act-desde').textContent = r.registro_desde
        ? `Las pruebas ejecutadas salen del historial, con su fecha original. Ingresos, salidas y demás acciones se registran desde ${fecha(r.registro_desde)}.`
        : 'Todavía no hay movimientos registrados.';

    document.getElementById('act-personas').innerHTML = r.personas.map(p => `
        <tr><td><b>${escapeHTML(p.nombre || p.usuario)}</b><div class="small text-muted">@${escapeHTML(p.usuario)}</div></td>
            <td class="small">${fecha(p.ultimo_ingreso)}</td><td>${p.dias_uso}</td><td>${p.visitas}</td><td>${p.ejecuciones}</td>
            <td class="text-nowrap"><span class="badge badge-suave-ok">${p.pass} PASS</span> <span class="badge badge-suave-warn">${p.fail} FAIL</span>
                <span class="badge badge-suave-gris">${p.error} ERROR</span></td>
            <td>${p.ingresos}</td><td>${p.salidas}</td><td>${p.acciones}</td></tr>`).join('')
        || '<tr><td colspan="9" class="text-center text-muted py-3">Sin datos.</td></tr>';

    const lista = document.getElementById('act-usuario');
    const elegido = lista.value;
    lista.innerHTML = '<option value="">Todas las cuentas</option>' +
        r.personas.map(p => `<option value="${escapeHTML(p.usuario)}">${escapeHTML(p.usuario)}</option>`).join('');
    lista.value = elegido;
}

function respuesta(e) {
    if (e.resultado) return `<span class="badge badge-suave-${RESULTADO[e.resultado] || 'gris'}">${escapeHTML(e.resultado)}</span>`;
    return e.aceptado ? '<span class="badge badge-suave-ok">Aceptado</span>' : `<span class="badge badge-suave-warn">Rechazado (${e.codigo})</span>`;
}

function consulta(e) {
    if (!e.sql) return '';
    return `<details class="small mt-1"><summary class="text-primary">Ver consulta</summary><pre class="bg-light border rounded p-2 mt-1 mb-0" style="white-space:pre-wrap">${escapeHTML(e.sql)}</pre></details>`;
}

async function cargarEventos(anadir) {
    desplazamiento = anadir ? desplazamiento + PAGINA : 0;
    const p = filtros();
    p.set('skip', desplazamiento);
    p.set('limit', PAGINA);
    const r = await fetchAPI(`/activity/events?${p}`);
    const filas = r.eventos.map(e => `
        <tr><td class="small text-nowrap">${fecha(e.fecha)}</td><td>${e.usuario ? '@' + escapeHTML(e.usuario) : '<span class="text-muted">sin usuario</span>'}</td>
            <td>${escapeHTML(e.accion)}${consulta(e)}</td>
            <td>${respuesta(e)}</td>
            <td class="small text-muted">${e.duracion_ms === null ? '—' : e.duracion_ms + ' ms'}</td></tr>`).join('');
    const cuerpo = document.getElementById('act-eventos');
    if (anadir) cuerpo.insertAdjacentHTML('beforeend', filas);
    else cuerpo.innerHTML = filas || '<tr><td colspan="5" class="text-center text-muted py-3">No hay movimientos con estos filtros.</td></tr>';
    const vistos = Math.min(desplazamiento + PAGINA, r.total);
    document.getElementById('act-contador').textContent = `${vistos} de ${r.total}`;
    document.getElementById('act-mas').classList.toggle('hidden', vistos >= r.total);
    document.getElementById('act-csv').href = `${API_URL}/activity/export?${filtros()}`;
}

async function recargar() {
    try {
        await cargarResumen();
        await cargarEventos(false);
        await cargarLog();
    } catch (e) { handleAPIError(e); }
}

export function cargarActividad() {
    if (!preparado) {
        preparado = true;
        ['act-dias', 'act-usuario', 'act-tipo'].forEach(id => document.getElementById(id).addEventListener('change', recargar));
        document.getElementById('act-actualizar').addEventListener('click', recargar);
        document.getElementById('act-log-actualizar').addEventListener('click', () => cargarLog().catch(handleAPIError));
        document.getElementById('act-log-descargar').addEventListener('click', descargarLog);
        document.getElementById('act-mas').addEventListener('click', () => cargarEventos(true).catch(handleAPIError));
    }
    recargar();
}
