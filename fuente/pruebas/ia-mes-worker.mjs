// Tope de IA al mes por persona: «IA al mes» en Usuarios y acceso (info[email].ia), IA_MES general, KV USO o memoria.
import { webcrypto } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const w = (await import(pathToFileURL(path.resolve('../servidor/ia-worker.js')).href)).default;
const { subtle } = webcrypto;
const kp = await subtle.generateKey({ name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' }, true, ['sign', 'verify']);
const jwk = { ...(await subtle.exportKey('jwk', kp.publicKey)), kid: 'k1', alg: 'RS256' };
const b64 = o => Buffer.from(typeof o === 'string' ? o : JSON.stringify(o)).toString('base64url');
async function token(email) {
  const now = Math.floor(Date.now() / 1000), h = b64({ alg: 'RS256', kid: 'k1', typ: 'JWT' }), p = b64({ aud: 'fertirrigacion-cabezales', iss: 'https://securetoken.google.com/fertirrigacion-cabezales', sub: 'u1', email, iat: now - 5, exp: now + 3000 });
  const sig = Buffer.from(await subtle.sign('RSASSA-PKCS1-v1_5', kp.privateKey, new TextEncoder().encode(h + '.' + p))).toString('base64url');
  return h + '.' + p + '.' + sig;
}

let claudeN = 0, claudeFalla = false;
const INFO = { 'ana@x.es': { mapValue: { fields: { nombre: { stringValue: 'Ana' }, ia: { integerValue: '3' } } } }, 'bea@x.es': { mapValue: { fields: { ia: { integerValue: '-1' } } } }, 'cero@x.es': { mapValue: { fields: { ia: { integerValue: '0' } } } } };
globalThis.fetch = async (url, init) => {
  url = String(url);
  if (url.includes('securetoken@system')) return new Response(JSON.stringify({ keys: [jwk] }), { headers: { 'cache-control': 'max-age=3600' } });
  if (url.includes('abonado_acceso/usuarios')) return new Response(JSON.stringify({ fields: { emails: { arrayValue: { values: ['ana@x.es', 'bea@x.es', 'carlos@x.es', 'cero@x.es', 'dani@x.es'].map(e => ({ stringValue: e })) } }, info: { mapValue: { fields: INFO } } } }));
  if (url.includes('api.anthropic.com')) { claudeN++; if (claudeFalla) return new Response(JSON.stringify({ error: { message: 'Overloaded' } }), { status: 529 }); return new Response(JSON.stringify({ content: [{ type: 'text', text: 'hola' }], model: 'claude-sonnet-5-5' })); }
  throw new Error('fetch inesperado ' + url);
};
const O = 'https://agrofly-abonado.pages.dev';
const pide = async (cuerpo, env, email) => w.fetch(new Request('https://ia.workers.dev/', { method: 'POST', headers: { origin: O, 'content-type': 'application/json', authorization: 'Bearer ' + await token(email) }, body: JSON.stringify(cuerpo) }), env);
let fallos = 0; const ok = (c, m) => { if (!c) { fallos++; console.log('✗', m); } else console.log('✓', m); };
const kv = new Map(), USO = { get: async k => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v) } };
const env = { ANTHROPIC_API_KEY: 'x', USO };
// Ana: 3 al mes
let r, j;
for (let i = 1; i <= 3; i++) { r = await pide({ prompt: 'hola' }, env, 'ana@x.es'); j = await r.json(); ok(r.status === 200 && j.quedan === 3 - i && j.limite === 3, `Ana consulta ${i}: le quedan ${j.quedan}`); }
r = await pide({ chat: [{ role: 'user', text: 'hola' }] }, env, 'ana@x.es'); j = await r.json(); ok(r.status === 429 && j.error === 'limite_mes' && j.limite === 3, 'Ana: la 4ª se corta con limite_mes');
const mes = new Date().toISOString().slice(0, 7); ok(kv.get('ia:ana@x.es:' + mes) === '3', 'el contador se guarda en KV por persona y mes');
// lo que falla no cuenta
claudeFalla = true; r = await pide({ prompt: 'x' }, env, 'dani@x.es'); claudeFalla = false;
ok(r.status === 502 && !kv.has('ia:dani@x.es:' + mes), 'si la IA falla no se cuenta');
// sin límite propio (-1) aunque haya IA_MES; IA_MES para los «General»; 0 = sin IA
const env2 = { ...env, IA_MES: '1' };
for (let i = 0; i < 4; i++) r = await pide({ prompt: 'x' }, env2, 'bea@x.es'); j = await r.json(); ok(r.status === 200 && j.quedan === undefined, 'Bea (sin límite): sigue aunque IA_MES = 1');
r = await pide({ prompt: 'x' }, env2, 'carlos@x.es'); ok(r.status === 200 && (await r.json()).quedan === 0, 'Carlos (General, IA_MES = 1): primera bien, le quedan 0');
r = await pide({ prompt: 'x' }, env2, 'carlos@x.es'); ok(r.status === 429, 'Carlos: la segunda se corta');
const n0 = claudeN; r = await pide({ prompt: 'x' }, env2, 'cero@x.es'); ok(r.status === 429 && claudeN === n0, 'Sin IA (0): se corta sin gastar');
// sin IA_MES, «General» = sin límite (como hasta ahora)
for (let i = 0; i < 5; i++) r = await pide({ prompt: 'x' }, { ANTHROPIC_API_KEY: 'x' }, 'carlos@x.es'); ok(r.status === 200 && (await r.json()).quedan === undefined, 'sin IA_MES: General no tiene tope');
// sin KV: cuenta en memoria
const env3 = { ANTHROPIC_API_KEY: 'x' }; INFO['dani@x.es'] = { mapValue: { fields: { ia: { integerValue: '2' } } } };
await pide({ prompt: 'x' }, env3, 'dani@x.es'); await pide({ prompt: 'x' }, env3, 'dani@x.es'); r = await pide({ prompt: 'x' }, env3, 'dani@x.es'); ok(r.status === 429, 'sin KV: cuenta en memoria');
// una placa por trozos cuenta 5 en total, sea cual sea el número de trozos
INFO['eva@x.es'] = { mapValue: { fields: { ia: { integerValue: '12' } } } };
const kv2 = new Map(), env4 = { ANTHROPIC_API_KEY: 'x', USO: { get: async k => kv2.get(k) ?? null, put: async (k, v) => { kv2.set(k, v) } } };
const fetch0 = globalThis.fetch; globalThis.fetch = async (u, i) => String(u).includes('abonado_acceso') ? new Response(JSON.stringify({ fields: { emails: { arrayValue: { values: [{ stringValue: 'eva@x.es' }] } }, info: { mapValue: { fields: INFO } } } })) : fetch0(u, i);
for (let i = 0; i < 12; i++) { r = await pide({ prompt: 'trozo', placa: 12 }, env4, 'eva@x.es'); j = await r.json(); }
ok(r.status === 200 && j.quedan === 7 && Math.abs(parseFloat(kv2.get('ia:eva@x.es:' + mes)) - 5) < 0.01, `placa de 12 trozos: cuenta 5 (quedan ${j.quedan} de 12)`);
for (let i = 0; i < 4; i++) { r = await pide({ prompt: 'trozo', placa: 4 }, env4, 'eva@x.es'); j = await r.json(); }
ok(r.status === 200 && j.quedan === 2, 'placa de 4 trozos: otras 5');
r = await pide({ prompt: 'x', placa: 9999 }, env4, 'eva@x.es'); j = await r.json(); ok(r.status === 200 && j.quedan === 1, 'no se puede abaratar: como mucho 16 trozos por placa');
r = await pide({ prompt: 'x' }, env4, 'eva@x.es'); j = await r.json(); ok(r.status === 200 && j.quedan === 0, 'consulta normal: 1');
r = await pide({ prompt: 'x' }, env4, 'eva@x.es'); ok(r.status === 429, 'sin consultas: se corta');
// el GET dice qué modelo usa (para enseñarlo en la app)
r = await w.fetch(new Request('https://ia.workers.dev/', { headers: { origin: O } }), { ANTHROPIC_API_KEY: 'x' }); j = await r.json(); ok(j.modelo === 'claude-opus-5-5', 'GET: modelo ' + j.modelo);
console.log(fallos ? 'FALLOS ' + fallos : 'OK ia-mes-worker'); process.exit(fallos ? 1 : 0);
