// Puente: incidencias desde la app de cada cliente → panel de control de FIELD & DATA (POST /soporte). Firestore y avisos simulados.
import fs from 'node:fs'; import vm from 'node:vm'; import { createHash } from 'node:crypto';
const src = fs.readFileSync(process.argv[2], 'utf8').replace('export default {', 'globalThis.__w = {').replace("import { EmailMessage } from 'cloudflare:email';", 'class EmailMessage { constructor(f, t, r) { this.from = f; this.to = t; this.raw = r; } }');
const avisos = [];
const ctx = vm.createContext({ console, Date, JSON, Math, URL, Response, TextEncoder, TextDecoder, crypto: globalThis.crypto, atob, btoa, Promise, Object, Array, Set, Map, Number, String, isFinite,
  fetch: async (url, o) => { avisos.push({ url, body: JSON.parse(o.body) }); return { ok: true, status: 200, json: async () => ({ ok: true }), text: async () => 'x' }; } });
vm.runInContext(src, ctx);
const aFS = vm.runInContext('aFS', ctx), deFS = vm.runInContext('deFS', ctx);
const cod = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, aFS(v)]));
const dec = f => Object.fromEntries(Object.entries(f || {}).map(([k, v]) => [k, deFS(v)]));
/* Firestore en memoria: colección → id → objeto */
let DB, n = 0;
const col = c => DB[c] || (DB[c] = {});
ctx.fs = async (env, m, ruta, cuerpo) => {
  const [p, q] = ruta.split('?'), seg = p.split('/').filter(Boolean);
  if (m === 'POST' && p === ':runQuery') {
    const sq = cuerpo.structuredQuery, c = sq.from[0].collectionId, fil = sq.where.compositeFilter ? sq.where.compositeFilter.filters : [sq.where];
    return Object.entries(col(c)).filter(([, d]) => fil.every(f => d[f.fieldFilter.field.fieldPath] === deFS(f.fieldFilter.value))).map(([id, d]) => ({ document: { name: `x/${c}/${id}`, fields: cod(d) } }));
  }
  if (m === 'GET' && seg.length === 1) return { documents: Object.entries(col(seg[0])).map(([id, d]) => ({ name: `x/${seg[0]}/${id}`, fields: cod(d) })) };
  if (m === 'GET' && seg.length === 2) { const d = col(seg[0])[seg[1]]; if (!d) throw new Error('firestore 404 no existe'); return { fields: cod(d) }; }
  if (m === 'POST' && seg.length === 1) { const id = 'Caso' + String(++n).padStart(6, '0'); const f = { ...cuerpo.fields }; if (f.cuando && f.cuando.timestampValue) f.cuando = { stringValue: f.cuando.timestampValue }; col(seg[0])[id] = dec(f); return { name: `x/${seg[0]}/${id}` }; }
  if (m === 'PATCH' && seg.length === 2) { const d = col(seg[0])[seg[1]] || (col(seg[0])[seg[1]] = {}); const mask = new URLSearchParams(q || '').getAll('updateMask.fieldPaths'); for (const k of mask) d[k] = deFS(cuerpo.fields[k]); return {}; }
  throw new Error('fs inesperado ' + m + ' ' + ruta);
};
const ok = (c, m) => { if (!c) { console.log('FALLA:', m, new Error().stack.split('\n')[2]); process.exit(1); } };
const env = { PUENTE_TOKEN: 'T', AVISOS_URL: 'https://avisos.x', INTERNO_TOKEN: 'I', ADMIN_EMAIL: 'admin@x.es' };
const W = vm.runInContext('globalThis.__w', ctx), soporte = vm.runInContext('soporte', ctx);
const CL = 'fd_abcdefghijkmnpqrstuvwxyz', CL2 = 'fd_zzzzzzzzzzzzzzzzzzzzzzzz', H = t => createHash('sha256').update(t).digest('hex');
const reinicia = () => { avisos.length = 0; n = 0; DB = {
  panel_claves: { [H(CL)]: { empresaId: 'emp1', revocada: false }, [H(CL2)]: { empresaId: 'emp1', revocada: true } },
  panel_empresas: { emp1: { nombre: 'Agrícola Paloma' }, emp2: { nombre: 'Otra' } },
  panel_equipo: { 'sop@x.es': { rol: 'soporte', activo: true }, 'fac@x.es': { rol: 'facturacion' }, 'baja@x.es': { rol: 'soporte', activo: false } },
  panel_soporte: { Ajeno0001: { empresaId: 'emp2', origen: 'app', asunto: 'De otro cliente', estado: 'abierto', mensajes: [] }, Interno01: { empresaId: 'emp1', tipo: 'agricola', asunto: 'Nota interna', estado: 'abierto' } } }; };
const pide = async (b, metodo = 'POST') => { const r = await W.fetch(new Request('https://puente.x/soporte', metodo === 'POST' ? { method: 'POST', body: JSON.stringify(b), headers: { 'content-type': 'text/plain' } } : { method: metodo }), env); return { st: r.status, h: r.headers, j: r.status === 204 ? null : await r.json() }; };

reinicia();
// 1) CORS: OPTIONS responde 204 con las cabeceras; las respuestas también llevan CORS
let r = await pide(null, 'OPTIONS'); ok(r.st === 204 && r.h.get('access-control-allow-origin') === '*' && /POST/.test(r.h.get('access-control-allow-methods')), 'preflight ' + r.st);
// 2) clave mala, con formato raro o revocada → 401 (y no se toca nada)
r = await pide({ accion: 'nueva', clave: 'fd_noexiste000000000000000', asunto: 'x' }); ok(r.st === 401 && r.h.get('access-control-allow-origin') === '*', 'clave inexistente');
r = await pide({ accion: 'nueva', clave: 'cualquier cosa', asunto: 'x' }); ok(r.st === 401, 'formato');
r = await pide({ accion: 'nueva', clave: CL2, asunto: 'x' }); ok(r.st === 401, 'revocada'); ok(Object.keys(DB.panel_soporte).length === 2 && !avisos.length, 'nada creado');
// 3) sin asunto → 400
r = await pide({ accion: 'nueva', clave: CL, asunto: '   ' }); ok(r.st === 400 && r.j.error === 'falta_asunto', JSON.stringify(r.j));
// 4) nueva incidencia urgente: entra en panel_soporte con todo lo que espera el panel, registro y aviso al admin + soporte activo
r = await pide({ accion: 'nueva', clave: CL, asunto: 'No guarda el parte', detalle: 'Al pulsar Guardar se queda pensando', urgente: true, usuario: 'Juan (encargado)', pantalla: 'Parte de la colla', version: 'abonado-v239' });
ok(r.st === 200 && r.j.ok && r.j.id && r.j.aviso === true, JSON.stringify(r.j));
const c = DB.panel_soporte[r.j.id]; console.log(JSON.stringify(c));
ok(c.empresaId === 'emp1' && c.fincaId === null && c.tipo === 'plataforma' && c.origen === 'app' && c.urgente === true && c.estado === 'abierto' && c.asignado === null, 'campos');
ok(c.asunto === 'No guarda el parte' && c.descripcion === 'Al pulsar Guardar se queda pensando' && /^\d{4}-\d\d-\d\dT/.test(c.creado), 'texto y fecha');
ok(c.mensajes.length === 1 && c.mensajes[0].de === 'cliente' && c.mensajes[0].nombre === 'Juan (encargado)' && c.mensajes[0].texto === 'Al pulsar Guardar se queda pensando', 'primer mensaje');
ok(c.app.usuario === 'Juan (encargado)' && c.app.pantalla === 'Parte de la colla' && c.app.version === 'abonado-v239' && c.historial.length === 1, 'datos de la app');
const reg = Object.values(DB.panel_registro || {}); ok(reg.length === 1 && reg[0].accion === 'Incidencia desde su app' && reg[0].empresaId === 'emp1' && reg[0].quien === 'app · Juan (encargado)', 'registro ' + JSON.stringify(reg));
ok(avisos.length === 1 && avisos[0].url === 'https://avisos.x/interno', 'aviso');
const A = avisos[0].body; console.log(A.titulo, '|', A.cuerpo, '|', A.para);
ok(A.titulo === 'URGENTE · Incidencia de Agrícola Paloma' && A.cuerpo.startsWith('No guarda el parte — Al pulsar') && A.tag === 'soporte-' + r.j.id, 'texto del aviso');
ok(A.para.join() === 'admin@x.es,sop@x.es', 'destinatarios: ' + A.para);
const id1 = r.j.id;
// 5) no urgente sin detalle: el mensaje es el asunto; sin usuario sale «Usuario de la app»
r = await pide({ accion: 'nueva', clave: CL, asunto: 'Pregunta sobre m³' }); const c2 = DB.panel_soporte[r.j.id];
ok(r.st === 200 && c2.urgente === false && c2.mensajes[0].texto === 'Pregunta sobre m³' && c2.mensajes[0].nombre === 'Usuario de la app', JSON.stringify(c2));
ok(avisos[1].body.titulo === 'Incidencia de Agrícola Paloma', avisos[1].body.titulo);
// 6) «mias»: solo las suyas abiertas desde la app (ni de otro cliente ni internas), sin correos del equipo
DB.panel_soporte[id1].mensajes.push({ de: 'equipo', quien: 'sop@x.es', cuando: '2026-12-01T10:00:00.000Z', texto: 'Mirándolo' });
r = await pide({ accion: 'mias', clave: CL }); ok(r.st === 200 && r.j.casos.length === 2, JSON.stringify(r.j));
const m1 = r.j.casos.find(x => x.id === id1); ok(m1 && m1.mensajes.length === 2 && m1.mensajes[1].nombre === 'FIELD & DATA' && !JSON.stringify(r.j).includes('sop@x.es'), 'sin correos: ' + JSON.stringify(m1));
ok(!r.j.casos.some(x => x.id === 'Ajeno0001' || x.id === 'Interno01'), 'ajenas fuera');
// 7) responder: añade el mensaje; si estaba resuelta la reabre; no puede tocar las de otro cliente
DB.panel_soporte[id1].estado = 'resuelto'; DB.panel_soporte[id1].resueltoEn = '2026-12-01T11:00:00.000Z'; avisos.length = 0;
r = await pide({ accion: 'responder', clave: CL, id: id1, texto: 'Sigue pasando', usuario: 'Juan (encargado)' });
ok(r.st === 200 && r.j.caso.estado === 'abierto' && DB.panel_soporte[id1].estado === 'abierto' && DB.panel_soporte[id1].resueltoEn === null, JSON.stringify(r.j));
ok(DB.panel_soporte[id1].mensajes.length === 3 && DB.panel_soporte[id1].mensajes[2].texto === 'Sigue pasando' && /Reabierta/.test(DB.panel_soporte[id1].historial.at(-1).texto), 'mensaje guardado');
ok(avisos.length === 1 && /reabre/.test(avisos[0].body.titulo), 'aviso del mensaje: ' + (avisos[0] || {}).body?.titulo);
r = await pide({ accion: 'responder', clave: CL, id: 'Ajeno0001', texto: 'hola' }); ok(r.st === 404, 'ajena');
r = await pide({ accion: 'responder', clave: CL, id: 'Interno01', texto: 'hola' }); ok(r.st === 404, 'interna');
r = await pide({ accion: 'responder', clave: CL, id: id1, texto: '' }); ok(r.st === 400, 'vacío');
r = await pide({ accion: 'otra', clave: CL }); ok(r.st === 400 && r.j.error === 'accion', 'acción');
// 8) límite diario de incidencias nuevas por cliente (20) → 429
reinicia(); for (let i = 0; i < 20; i++) { r = await pide({ accion: 'nueva', clave: CL, asunto: 'n' + i }); ok(r.st === 200, 'nueva ' + i); }
r = await pide({ accion: 'nueva', clave: CL, asunto: 'una más' }); ok(r.st === 429 && r.j.error === 'limite', 'límite ' + r.st);
// 9) las demás rutas siguen igual (sin CORS y con su clave)
r = await W.fetch(new Request('https://puente.x/resumen', { method: 'GET' }), env); ok(r.status === 405, 'otras rutas');
console.log('errs []');
