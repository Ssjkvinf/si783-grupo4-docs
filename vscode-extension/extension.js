// Extensión mínima: lanza la CLI del Framework de pruebas SQL (python -m app.cli) y muestra el resultado.
// Seguridad: la contraseña de Oracle se pide oculta y se pasa por variable de entorno (FW_ORACLE_PASSWORD); nunca por argumento ni se guarda.
const vscode = require('vscode');
const cp = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const salida = vscode.window.createOutputChannel('Framework SQL QA');
const SIGNIFICADO = {
  0: ['info', 'Todo PASS.'],
  1: ['warn', 'Hay comprobaciones en FAIL: se ejecutaron pero no coinciden con lo esperado.'],
  2: ['error', 'Hay ERROR: no se pudo ejecutar o evaluar (tabla inexistente, contraseña mala, sentencia prohibida…).'],
  3: ['error', 'Uso inválido: proyecto o suite inexistente, o falta la contraseña.'],
  4: ['warn', 'No había casos que ejecutar.'],
};

function carpetaApp() {
  const configurada = vscode.workspace.getConfiguration('frameworkSql').get('appPath');
  if (configurada) return configurada;
  const raiz = vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders[0].uri.fsPath;
  if (!raiz) return null;
  const hija = path.join(raiz, 'framework-pruebas-sql');
  if (fs.existsSync(path.join(hija, 'app', 'cli.py'))) return hija;
  return fs.existsSync(path.join(raiz, 'app', 'cli.py')) ? raiz : null;
}

async function pedir(ctx, clave, mensaje, valorPorDefecto, oculto = false) {
  const previo = clave ? ctx.workspaceState.get(clave, valorPorDefecto) : '';
  const valor = await vscode.window.showInputBox({ prompt: mensaje, value: oculto ? '' : previo, password: oculto, ignoreFocusOut: true });
  if (valor === undefined || valor === '') return undefined;
  if (!oculto) await ctx.workspaceState.update(clave, valor);
  return valor;
}

function ejecutarCli(args, env, opciones = {}) {
  const app = carpetaApp();
  if (!app) {
    vscode.window.showErrorMessage('No encuentro la carpeta framework-pruebas-sql. Abra el repositorio o configure frameworkSql.appPath.');
    return Promise.resolve(null);
  }
  const python = vscode.workspace.getConfiguration('frameworkSql').get('python') || 'python';
  salida.clear();
  if (!opciones.silencioso) salida.show(true);
  salida.appendLine(`$ ${python} -m app.cli ${args.join(' ')}`);
  return new Promise((resolver) => {
    const hijo = cp.spawn(python, ['-m', 'app.cli', ...args], { cwd: app, env: { ...process.env, ...env, PYTHONIOENCODING: 'utf-8' }, shell: false });
    let capturado = '';
    hijo.stdout.on('data', (d) => { const s = d.toString(); capturado += s; if (!opciones.silencioso) salida.append(s); });
    hijo.stderr.on('data', (d) => salida.append(d.toString()));
    hijo.on('error', (e) => { salida.appendLine(`No se pudo iniciar Python: ${e.message}`); resolver({ codigo: 3, app, stdout: capturado }); });
    hijo.on('close', (codigo) => resolver({ codigo, app, stdout: capturado }));
  });
}

// La CLI necesita la base interna (SQLite) con sus tablas; `init-db` la crea o la actualiza y es seguro repetirlo.
async function prepararBase() {
  const r = await ejecutarCli(['init-db']);
  if (!r) return false;
  if (r.codigo !== 0) { vscode.window.showErrorMessage('No se pudo preparar la base interna. Revise el panel «Framework SQL QA» (¿faltan las dependencias de Python?).'); return false; }
  return true;
}

async function ejecutarSuite(ctx) {
  const proyecto = await pedir(ctx, 'proyecto', 'Nombre del proyecto', 'Demo'); if (!proyecto) return;
  const suite = await pedir(ctx, 'suite', 'Nombre de la suite', 'Reglas de calidad (demo)'); if (!suite) return;
  const host = await pedir(ctx, 'host', 'Host de Oracle', '127.0.0.1'); if (!host) return;
  const puerto = await pedir(ctx, 'puerto', 'Puerto', '1521'); if (!puerto) return;
  const servicio = await pedir(ctx, 'servicio', 'Service name', 'FREEPDB1'); if (!servicio) return;
  const usuario = await pedir(ctx, 'usuario', 'Usuario de Oracle', 'FRAMEWORK_TEST'); if (!usuario) return;
  const clave = await pedir(ctx, '', 'Contraseña de Oracle (no se guarda)', '', true); if (!clave) return;
  if (!(await prepararBase())) return;
  const md = path.join(os.tmpdir(), `sql-qa-${Date.now()}.md`);
  const r = await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification, title: 'Ejecutando la suite…' }, () =>
    ejecutarCli(['run', '--project', proyecto, '--suite', suite, '--host', host, '--port', puerto, '--service', servicio,
      '--user', usuario, '--env', 'TEST', '--markdown', md], { FW_ORACLE_PASSWORD: clave }));
  if (!r) return;
  const [nivel, texto] = SIGNIFICADO[r.codigo] || ['error', `La CLI terminó con el código ${r.codigo}.`];
  const mostrar = { info: vscode.window.showInformationMessage, warn: vscode.window.showWarningMessage, error: vscode.window.showErrorMessage }[nivel];
  if (fs.existsSync(md)) {
    const eleccion = await mostrar(`Código ${r.codigo}: ${texto}`, 'Ver reporte');
    if (eleccion === 'Ver reporte') await vscode.commands.executeCommand('markdown.showPreview', vscode.Uri.file(md));
  } else {
    mostrar(`Código ${r.codigo}: ${texto}`);
  }
}

async function importarExcel(ctx) {
  const elegido = await vscode.window.showOpenDialog({ canSelectMany: false, filters: { Excel: ['xlsx'] }, openLabel: 'Usar este Excel' });
  if (!elegido) return;
  const archivo = elegido[0].fsPath;
  const proyecto = await pedir(ctx, 'proyecto', 'Proyecto donde se importan los casos', 'Demo'); if (!proyecto) return;
  if (!(await prepararBase())) return;
  const comun = [archivo, '--project', proyecto, '--create-project', '--mode', 'update'];
  const prueba = await ejecutarCli(['import-excel', ...comun, '--dry-run']);
  if (!prueba) return;
  if (prueba.codigo !== 0) { vscode.window.showErrorMessage('El Excel tiene errores de validación. Revise el panel «Framework SQL QA»; no se guardó nada.'); return; }
  const si = await vscode.window.showInformationMessage('El Excel es válido. ¿Importar los casos?', 'Importar', 'Cancelar');
  if (si !== 'Importar') return;
  const real = await ejecutarCli(['import-excel', ...comun]);
  if (real && real.codigo === 0) vscode.window.showInformationMessage('Casos importados.');
}

async function exportarResultados(ctx) {
  const proyecto = await pedir(ctx, 'proyecto', 'Proyecto a exportar', 'Demo'); if (!proyecto) return;
  const destino = await vscode.window.showSaveDialog({ filters: { Excel: ['xlsx'] }, saveLabel: 'Guardar resultados' });
  if (!destino) return;
  if (!(await prepararBase())) return;
  const r = await ejecutarCli(['export-excel', 'results', '--project', proyecto, '--out', destino.fsPath, '--force']);
  if (r && r.codigo === 0) vscode.window.showInformationMessage('Resultados exportados.', 'Abrir').then((x) => { if (x) vscode.env.openExternal(destino); });
}

function esc(v) {
  return String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function htmlHistorial(datos, proyecto) {
  const color = { PASS: '#16a34a', FAIL: '#d97706', ERROR: '#dc2626' };
  const filas = datos.ejecuciones.map((e) => `<tr>
      <td>${esc(e.id)}</td><td>${esc(e.fecha)}</td><td>${esc(e.caso)}</td><td>${esc(e.suite)}</td>
      <td><span class="b" style="background:${color[e.estado] || '#64748b'}">${esc(e.estado)}</span></td>
      <td>${esc(e.duracion_ms)} ms</td><td>${esc(e.origen)}</td><td>${esc(e.usuario)}</td>
      <td title="${esc(e.error)}">${esc(e.esperado)}${e.error ? ' · ' + esc(e.error.split('\n')[0].slice(0, 70)) : ''}</td></tr>`).join('');
  const n = (s) => datos.ejecuciones.filter((e) => e.estado === s).length;
  return `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';">
<style>
 body{font-family:var(--vscode-font-family);color:var(--vscode-foreground);padding:16px}
 h2{margin:0 0 4px} .n{opacity:.8;margin:0 0 12px}
 .res span{margin-right:14px;font-weight:600}
 table{border-collapse:collapse;width:100%;font-size:12px;margin-top:10px}
 th,td{border-bottom:1px solid var(--vscode-panel-border);padding:6px 8px;text-align:left;vertical-align:top}
 th{position:sticky;top:0;background:var(--vscode-editor-background)}
 .b{color:#fff;border-radius:10px;padding:1px 9px;font-weight:600}
</style></head><body>
<h2>Historial de ejecuciones · ${esc(proyecto || 'todos los proyectos')}</h2>
<p class="n">Historial <b>local</b> de esta computadora (base interna de la CLI). La aplicación web tiene su propio historial en el servidor: no se mezclan.</p>
<p class="res"><span>Mostradas: ${datos.mostradas} de ${datos.total}</span>
 <span style="color:#16a34a">PASS ${n('PASS')}</span><span style="color:#d97706">FAIL ${n('FAIL')}</span><span style="color:#dc2626">ERROR ${n('ERROR')}</span></p>
<table><thead><tr><th>#</th><th>Fecha (UTC)</th><th>Caso</th><th>Suite</th><th>Estado</th><th>Duración</th><th>Origen</th><th>Usuario</th><th>Esperado / error</th></tr></thead>
<tbody>${filas || '<tr><td colspan="9">Todavía no hay ejecuciones en esta computadora.</td></tr>'}</tbody></table>
</body></html>`;
}

async function verHistorial(ctx) {
  const proyecto = await vscode.window.showInputBox({ prompt: 'Proyecto (déjelo vacío para ver todos)', value: ctx.workspaceState.get('proyecto', 'Demo'), ignoreFocusOut: true });
  if (proyecto === undefined) return;
  if (!(await prepararBase())) return;
  const args = ['history', '--limit', '50', '--json'];
  if (proyecto.trim()) args.push('--project', proyecto.trim());
  const r = await ejecutarCli(args, {}, { silencioso: true });
  if (!r || r.codigo !== 0) { vscode.window.showErrorMessage('No se pudo leer el historial. Revise el panel «Framework SQL QA».'); salida.show(true); return; }
  let datos;
  try { datos = JSON.parse(r.stdout.slice(r.stdout.indexOf('{'))); } catch (e) { vscode.window.showErrorMessage('La CLI devolvió una respuesta que no se pudo leer.'); return; }
  const panel = vscode.window.createWebviewPanel('frameworkSqlHistorial', 'SQL QA: Historial', vscode.ViewColumn.Active, { enableScripts: false });
  panel.webview.html = htmlHistorial(datos, proyecto.trim());
}

function activate(ctx) {
  ctx.subscriptions.push(
    vscode.commands.registerCommand('frameworkSql.runSuite', () => ejecutarSuite(ctx)),
    vscode.commands.registerCommand('frameworkSql.importExcel', () => importarExcel(ctx)),
    vscode.commands.registerCommand('frameworkSql.exportResults', () => exportarResultados(ctx)),
    vscode.commands.registerCommand('frameworkSql.viewHistory', () => verHistorial(ctx)),
    salida);
}
function deactivate() {}
module.exports = { activate, deactivate };
