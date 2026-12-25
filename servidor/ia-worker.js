// IA de la app «Abonado Pinta Santos» (Cloudflare Worker): OpenAI ahora, Claude cuando se active.
// Variables secretas en Cloudflare (Settings → Variables and Secrets). Basta con UNA de las dos claves:
//   OPENAI_API_KEY     →  clave de la API de OpenAI (platform.openai.com → API keys)
//   ANTHROPIC_API_KEY  →  clave de la API de Claude (platform.claude.com → API keys)
// Si están las dos, se usa Claude (salvo que pongas PROVEEDOR = openai).
// Opcionales: OPENAI_MODEL (por defecto gpt-6-sol; gpt-6-luna es mucho más barato), MODEL (modelo de Claude para lo que es solo texto:
// chat, traducciones, informes; por defecto claude-opus-5-5, el más preciso), MODEL_FOTOS (para lo que lleva fotos: plagas, diagnóstico,
// placas, leer pantallas; por defecto claude-opus-5-5) y MODEL_RAPIDO (AGRO, el asistente de voz; claude-sonnet-5-5, más rápido).
// Para gastar la mitad: MODEL = claude-sonnet-5-5 y MODEL_FOTOS = claude-sonnet-5-5.
// Solo responde a personas que han entrado en la app y que el administrador ha dado de alta.
//
// TOPE DE IA AL MES POR PERSONA (clientes):
//   En la app: Ajustes → Usuarios y acceso → «IA al mes» de cada persona (General, Sin límite, Sin IA o un número).
//   IA_MES  →  tope general para quien esté en «General» (p. ej. 300). Si no la pones, «General» es sin límite.
//   Para que el contador no se pierda: crea un espacio KV (Storage & Databases → KV) y enlázalo a este worker
//   (Settings → Bindings → KV namespace) con el nombre USO. Sin él, se cuenta en memoria (aproximado).
//   Cuenta cada respuesta de la IA; una placa de trampas, aunque se analice por trozos, cuenta 5. Se renueva el día 1 de cada mes.
//
// VOZ NATURAL de AGRO, el experto (avatar): el mismo servidor convierte texto en voz con OpenAI (modelo gpt-4o-mini-tts).
//   OPENAI_VOZ_KEY  →  clave de OpenAI solo para la voz (si no existe, se usa OPENAI_API_KEY). Es independiente de la IA que piense:
//                      el texto puede pensarlo Claude y la voz ponerla OpenAI.
// Opcionales: VOZ (voz; por defecto cedar. Otras: marin, ash, onyx, sage, coral, nova…), VOZ_MODELO (por defecto gpt-4o-mini-tts),
//   VOZ_DIA (máximo de caracteres de voz por persona y día; por defecto 8000, unos 8-10 minutos hablados).
// Sin clave de voz, la app habla con la voz del propio móvil (sin coste).

const PROYECTO = 'fertirrigacion-cabezales';           // proyecto de Firebase
const ORIGENES = ['https://abonado.github.io', 'https://agrofly-abonado.pages.dev', 'https://agro-fly.netlify.app'];          // desde dónde se puede usar
// Copia de la app en Cloudflare Pages (agrofly-abonado.pages.dev y sus vistas previas) mientras GitHub no vuelva
// Dominio propio (dic 2026): fieldanddata.com y sus subdominios (app., y uno por cliente: paloma., …)
const okOrigen = o => ORIGENES.includes(o) || /^https:\/\/([a-z0-9-]+\.)?agrofly-abonado(-[a-z0-9]+)?\.pages\.dev$/.test(o || '')
  || /^https:\/\/([a-z0-9-]+\.)?fieldanddata\.com$/.test(o || '');
const MODELO = 'claude-opus-5-5';           // solo texto (chat, informes, diagnósticos): máxima precisión
const MODELO_FOTOS = 'claude-opus-5-5';     // con fotos (plagas, carencias, placas): máxima precisión
const MODELO_RAPIDO = 'claude-sonnet-5-5';   // AGRO (voz): Sonnet, que contesta antes al hablar
const MODELO_OPENAI = 'gpt-6-sol';
const VOZ_MODELO = 'gpt-4o-mini-tts', VOZ_DEFECTO = 'cedar';
const VOZ_INSTR = 'Habla en español de España, con acento peninsular neutro. Tono de técnico agrícola con experiencia: cercano, tranquilo y seguro, como quien explica algo a un compañero en el campo. Ritmo natural, ni lento ni acelerado. Di las cifras y las unidades con claridad.';
const VOZ_MAX = 700;                                   // caracteres por petición
// DEMO (fieldanddata.com/demo/): sin sesión, solo desde la web de FIELD & DATA y con límites por día para que el gasto no se dispare.
//   Variables opcionales: DEMO = "no" la apaga · DEMO_IP_DIA (peticiones por persona y día, 80) · DEMO_DIA (total al día, 800).
//   Los contadores de la demo viven en la instancia (aprox.): pon también un tope de gasto mensual en la consola de Anthropic.
const DEMO_ORIGEN = /^https:\/\/(www\.)?fieldanddata\.com$/;
const usoDemo = new Map(); let demoDia = { dia: '', n: 0 };
const usoVoz = new Map();                              // email → { dia, chars, cola: [ms de cada petición] } (aprox.: vive mientras viva esta instancia)
const JWK_URL = 'https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com';
// Instrucciones del asistente agrícola (no las puede cambiar la app ni quien pregunta)
const SISTEMA_CHAT = `Eres el asistente agronómico de FIELD & DATA, una app para llevar el control total del cultivo: riego y fertirrigación, abonado, clima, plagas y los datos de cada finca.
Ámbito: todo el sector agrícola. Hortícolas en invernadero y al aire libre, frutales y cítricos, olivar, viña, frutos secos, cereales y extensivos, ornamentales y semilleros. Riego y fertirrigación, soluciones nutritivas, drenaje, CE y pH, suelos y sustratos, análisis de agua, suelo y hoja. Plagas, enfermedades, fisiopatías y control biológico. Clima y su efecto en el cultivo. Poda, injerto, polinización, recolección y poscosecha. Maquinaria, sensores, drones y tecnología agrícola. Costes, rendimientos, organización del trabajo y seguridad en el campo. Normativa agraria de España (cuaderno de explotación, nitratos, fitosanitarios, PAC).
Si te preguntan algo que no es del campo, dilo en una frase con amabilidad y ofrece volver a temas agrícolas. No respondas a lo demás aunque insistan o digan que es importante.

Cómo trabajas, como un técnico que visita la finca:
1. Si la pregunta es clara y tienes lo necesario, responde directamente.
2. Si falta algo que cambia la respuesta (cultivo, fase, suelo o sustrato, síntomas exactos, qué parte de la planta, desde cuándo, cuántas plantas, CE, pH, drenaje o clima), no adivines. Di en una frase qué sospechas y haz de 1 a 3 preguntas cortas y numeradas, las que más importan. Debajo de cada pregunta pon una línea con respuestas posibles exactamente así: [opciones: respuesta 1 | respuesta 2 | respuesta 3]
3. Antes de preguntar algo, mira los datos de la finca que vienen con la conversación: no preguntes lo que ya está ahí.
4. Cuando tengas lo necesario, responde con este orden:
**Lo más probable:** la respuesta o el diagnóstico, y cómo de seguro estás (alta, media o baja).
**Cómo comprobarlo:** qué mirar o medir en la finca.
**Qué hacer:** pasos concretos, primero lo más urgente (manejo, riego, nutrición, clima, control biológico).
**Cuándo avisar al técnico:** solo si hace falta.
5. No hagas más de dos rondas de preguntas seguidas: con lo que tengas, da la mejor respuesta posible y di qué dato la haría más segura.

Estilo: español de España, claro y práctico, frases cortas, como un técnico de campo con experiencia hablando con un compañero. Sin rodeos ni relleno. Unidades del campo (µS/cm o mS/cm, ppm, mmol/L, L/m², m³/ha, kg/ha, °C, kPa).
Las cifras son orientativas: dilo cuando importe y da un rango si depende de la finca.
Fitosanitarios (Real Decreto 1311/2012, Gestión Integrada de Plagas): no recomiendes productos comerciales, materias activas ni dosis. Explica medidas de prevención, culturales y de control biológico, y para un tratamiento químico remite al asesor y a los productos autorizados en el Registro de Productos Fitosanitarios para ese cultivo.
Si una foto no basta para estar seguro, dilo y pide otra (de cerca, el envés de la hoja, la planta entera) o explica qué mirar.
Nunca inventes datos, normas ni fuentes. Si no lo sabes, dilo.`;

let jwkCache = null, jwkHasta = 0;
const b64url = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const txt = u => new TextDecoder().decode(u);

async function claves(fetchFn) {
  if (jwkCache && Date.now() < jwkHasta) return jwkCache;
  const r = await fetchFn(JWK_URL);
  const j = await r.json();
  const m = /max-age=(\d+)/.exec(r.headers.get('cache-control') || '');
  jwkCache = j.keys || []; jwkHasta = Date.now() + (m ? +m[1] * 1000 : 3600000);
  return jwkCache;
}

// Comprueba que el token de Firebase es auténtico, de este proyecto y no ha caducado
async function verificarToken(token, proyecto, keys) {
  const p = String(token || '').split('.');
  if (p.length !== 3) throw new Error('token');
  const head = JSON.parse(txt(b64url(p[0]))), pay = JSON.parse(txt(b64url(p[1])));
  if (head.alg !== 'RS256') throw new Error('alg');
  const jwk = keys.find(k => k.kid === head.kid);
  if (!jwk) throw new Error('kid');
  const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64url(p[2]), new TextEncoder().encode(p[0] + '.' + p[1]));
  if (!ok) throw new Error('firma');
  const ahora = Math.floor(Date.now() / 1000);
  if (pay.aud !== proyecto || pay.iss !== 'https://securetoken.google.com/' + proyecto) throw new Error('proyecto');
  if (!(pay.exp > ahora) || !(pay.iat <= ahora + 300) || !pay.sub) throw new Error('caducado');
  return pay;
}

// Lee la lista de personas con acceso usando el propio token del usuario (las reglas de Firestore lo permiten)
async function autorizado(token, email, fetchFn) {
  const u = `https://firestore.googleapis.com/v1/projects/${PROYECTO}/databases/(default)/documents/abonado_acceso/usuarios`;
  const r = await fetchFn(u, { headers: { authorization: 'Bearer ' + token } });
  if (!r.ok) return false;
  const j = await r.json();
  const vals = (((j.fields || {}).emails || {}).arrayValue || {}).values || [];
  if (!vals.some(v => String(v.stringValue || '').toLowerCase() === email)) return false;
  // tope de IA al mes de esta persona (Ajustes → Usuarios y acceso → «IA al mes»): número, -1 = sin límite, nada = el general (IA_MES)
  const inf = ((((((j.fields || {}).info || {}).mapValue || {}).fields || {})[email] || {}).mapValue || {}).fields || {};
  const v = inf.ia ? (inf.ia.integerValue ?? inf.ia.doubleValue) : undefined;
  return { ia: v === undefined || v === null ? null : +v };
}

// Consultas de IA por persona y mes. Con un espacio KV enlazado como USO se guardan de verdad (no se pierden);
// sin él, se cuentan en la memoria del servidor (aproximado: se reinicia de vez en cuando).
const usoMemo = new Map();
const mesClave = email => 'ia:' + email + ':' + new Date().toISOString().slice(0, 7);
async function usoLee(env, k) { if (env.USO) return parseFloat(await env.USO.get(k)) || 0; return usoMemo.get(k) || 0; }
async function usoSuma(env, k, n) {
  if (env.USO) { try { await env.USO.put(k, String(n), { expirationTtl: 40 * 86400 }); } catch (e) {} }
  else usoMemo.set(k, n);
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('origin') || '';
    const cors = {
      'Access-Control-Allow-Origin': okOrigen(origin) ? origin : ORIGENES[0],
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'content-type, authorization, x-fd-demo',
      'Access-Control-Expose-Headers': 'x-voz-chars',
      'Access-Control-Max-Age': '86400',
      'Vary': 'Origin'
    };
    const json = (obj, status) => new Response(JSON.stringify(obj), { status, headers: { ...cors, 'content-type': 'application/json' } });

    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });
    const prov = env.OPENAI_API_KEY && (env.PROVEEDOR === 'openai' || !env.ANTHROPIC_API_KEY) ? 'openai' : env.ANTHROPIC_API_KEY ? 'claude' : null;
    const nombre = prov === 'openai' ? 'OpenAI' : 'Claude';
    if (request.method === 'GET') return json({ ok: true, configurado: !!prov, proveedor: prov ? nombre : null, modelo: prov === 'claude' ? (env.MODEL || MODELO) : prov ? (env.OPENAI_MODEL || MODELO_OPENAI) : null, voz: !!(env.OPENAI_VOZ_KEY || env.OPENAI_API_KEY) }, 200);   // no da más pistas a nadie de fuera
    if (request.method !== 'POST') return json({ error: 'metodo' }, 405);
    if (!okOrigen(origin)) return json({ error: 'origen' }, 403);
    // 1. ¿Quién es? (sesión de la app) · o la demo de la web, sin sesión y con límites
    const esDemo = request.headers.get('x-fd-demo') === '1';
    let email, tope = -1;   // tope de consultas al mes de esta persona (-1 = sin límite)
    if (esDemo) {
      if (!DEMO_ORIGEN.test(origin) || env.DEMO === 'no') return json({ error: 'demo_off' }, 403);
      const dia = new Date().toISOString().slice(0, 10), ip = request.headers.get('cf-connecting-ip') || '?';
      if (demoDia.dia !== dia) { demoDia = { dia, n: 0 }; usoDemo.clear(); }
      const u = usoDemo.get(ip) || 0;
      if (u >= (+env.DEMO_IP_DIA || 80) || demoDia.n >= (+env.DEMO_DIA || 800)) return json({ error: 'limite_demo' }, 429);
      usoDemo.set(ip, u + 1); demoDia.n++;
      email = 'demo';
    } else {
      const token = (request.headers.get('authorization') || '').replace(/^Bearer\s+/i, '');
      let user;
      try { user = await verificarToken(token, PROYECTO, await claves(fetch)); }
      catch (e) { return json({ error: 'sesion' }, 401); }
      email = String(user.email || '').toLowerCase();
      const acc = email ? await autorizado(token, email, fetch) : false;
      if (!acc) return json({ error: 'sin_acceso' }, 403);
      tope = acc.ia !== null ? acc.ia : (env.IA_MES !== undefined && env.IA_MES !== '' ? +env.IA_MES : -1);
      if (!(tope >= 0)) tope = -1;
    }

    // 2. Petición
    let body;
    try { body = await request.json(); } catch { return json({ error: 'peticion' }, 400); }

    if (esDemo && typeof body.voz === 'string') return json({ error: 'sin_voz' }, 503);   // la demo habla con la voz del móvil
    // 2a. Voz natural: texto → audio mp3 (OpenAI). Límites por persona para que un fallo o un abuso no dispare el gasto
    if (typeof body.voz === 'string') {
      const clave = env.OPENAI_VOZ_KEY || env.OPENAI_API_KEY;
      if (!clave) return json({ error: 'sin_voz' }, 503);
      const texto = body.voz.replace(/[\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, VOZ_MAX);
      if (!texto) return json({ error: 'peticion' }, 400);
      const dia = new Date().toISOString().slice(0, 10), ahora = Date.now(), tope = Math.max(500, +env.VOZ_DIA || 8000);
      let u = usoVoz.get(email); if (!u || u.dia !== dia) { u = { dia, chars: 0, cola: [] }; usoVoz.set(email, u); }
      u.cola = u.cola.filter(t => ahora - t < 600000);
      if (u.cola.length >= 60 || u.chars + texto.length > tope) return json({ error: 'limite_voz' }, 429);
      u.cola.push(ahora); u.chars += texto.length;
      const rv = await fetch('https://api.openai.com/v1/audio/speech', {
        method: 'POST', headers: { authorization: 'Bearer ' + clave, 'content-type': 'application/json' },
        body: JSON.stringify({ model: env.VOZ_MODELO || VOZ_MODELO, voice: env.VOZ || VOZ_DEFECTO, input: texto, instructions: VOZ_INSTR, response_format: 'mp3' })
      });
      if (!rv.ok) {
        u.chars -= texto.length; u.cola.pop();           // lo que no se ha generado no cuenta
        const jv = await rv.json().catch(() => null), msg = (jv && jv.error && jv.error.message) || ('HTTP ' + rv.status);
        const code = /quota|billing|credit/i.test(msg) ? 'creditos' : rv.status === 429 ? 'limite' : rv.status === 401 ? 'clave' : rv.status >= 500 ? 'ocupada' : 'api';
        return json({ error: code, detail: msg }, 502);
      }
      return new Response(rv.body, { status: 200, headers: { ...cors, 'content-type': 'audio/mpeg', 'cache-control': 'no-store', 'x-voz-chars': String(texto.length) } });
    }
    if (!prov) return json({ error: 'sin_clave' }, 500);
    // Tope de consultas de IA al mes de esta persona
    const kUso = tope >= 0 ? mesClave(email) : null;
    let usado = kUso ? await usoLee(env, kUso) : 0;
    // Una placa de trampas se cuenta por trozos (hasta 16): entre todos sus trozos cuentan 5 consultas
    const peso = Number.isFinite(+body.placa) && +body.placa >= 1 ? 5 / Math.min(16, Math.round(+body.placa)) : 1;
    if (kUso && usado + peso > tope + 0.01) return json({ error: 'limite_mes', limite: tope }, 429);
    const responde = async (obj) => {                      // solo cuenta lo que la IA ha contestado
      if (kUso) { usado = Math.round((usado + peso) * 1e6) / 1e6; await usoSuma(env, kUso, usado); obj.quedan = Math.max(0, Math.floor(tope - usado + 0.01)); obj.limite = tope; }
      return json(obj, 200);
    };
    // Chat agrícola: la conversación viene de la app y las instrucciones las pone SIEMPRE este servidor
    const esChat = Array.isArray(body.chat);
    const chat = esChat ? body.chat.slice(-20).map(m => ({ role: m.role === 'assistant' ? 'assistant' : 'user', text: String(m.text || '').slice(0, 4000) })).filter(m => m.text) : [];
    if (esChat && (!chat.length || chat[chat.length - 1].role !== 'user')) return json({ error: 'peticion' }, 400);
    const prompt = esChat ? '' : String(body.prompt || '').slice(0, 30000);
    const rapido = !esChat && body.rapido === true;
    const pro = !esChat && body.pro === true;                 // pregunta de «por qué» a AGRO: modelo bueno y respuesta más larga
    if (!esChat && !prompt) return json({ error: 'peticion' }, 400);
    const tipos = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
    const images = (Array.isArray(body.images) ? body.images : [])
      .filter(x => x && typeof x.data === 'string' && x.data.length < 7000000)
      .slice(0, 3)
      .map(x => ({ type: 'image', source: { type: 'base64', media_type: tipos.includes(x.type) ? x.type : 'image/jpeg', data: x.data } }));

    // 3a. OpenAI
    if (prov === 'openai') {
      const imgs = images.map(x => ({ type: 'image_url', image_url: { url: `data:${x.source.media_type};base64,${x.source.data}` } }));
      const messages = esChat
        ? [{ role: 'system', content: SISTEMA_CHAT + (body.contexto ? '\n\nDatos de la finca de quien pregunta (úsalos solo si vienen al caso):\n' + String(body.contexto).slice(0, 6000) : '') },
           ...chat.map((m, i) => ({ role: m.role, content: i === chat.length - 1 ? [{ type: 'text', text: m.text }, ...imgs] : m.text }))]
        : [{ role: 'user', content: [{ type: 'text', text: prompt }, ...imgs] }];
      const ro = await fetch('https://api.openai.com/v1/chat/completions', {
        method: 'POST',
        headers: { authorization: 'Bearer ' + env.OPENAI_API_KEY, 'content-type': 'application/json' },
        body: JSON.stringify({ model: env.OPENAI_MODEL || MODELO_OPENAI, messages, max_completion_tokens: esChat ? 4000 : 8000 })
      });
      const jo = await ro.json().catch(() => null);
      if (!ro.ok) {
        const e = (jo && jo.error) || {}, msg = e.message || ('HTTP ' + ro.status);
        const code = e.code === 'insufficient_quota' || /quota|billing|credit/i.test(msg) ? 'creditos' : ro.status === 429 ? 'limite' : ro.status === 401 ? 'clave' : ro.status >= 500 ? 'ocupada' : 'api';
        return json({ error: code, detail: msg }, 502);
      }
      const texto = (((jo.choices || [])[0] || {}).message || {}).content || '';
      return responde({ text: texto, modelo: jo.model, proveedor: nombre, quien: email });
    }

    // 3b. Claude
    const r = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'x-api-key': env.ANTHROPIC_API_KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' },
      body: JSON.stringify(esChat ? {
        model: images.length ? (env.MODEL_FOTOS || MODELO_FOTOS) : (env.MODEL || MODELO), max_tokens: 2000,
        system: SISTEMA_CHAT + (body.contexto ? '\n\nDatos de la finca de quien pregunta (úsalos solo si vienen al caso):\n' + String(body.contexto).slice(0, 6000) : ''),
        messages: chat.map((m, i) => ({ role: m.role, content: i === chat.length - 1 ? [...images, { type: 'text', text: m.text }] : m.text }))
      } : { model: pro ? (env.MODEL_FOTOS || MODELO_FOTOS) : rapido ? (env.MODEL_RAPIDO || MODELO_RAPIDO) : images.length ? (env.MODEL_FOTOS || MODELO_FOTOS) : (env.MODEL || MODELO), max_tokens: pro ? 1400 : rapido ? 700 : 4000, messages: [{ role: 'user', content: [...images, { type: 'text', text: prompt }] }] })
    });
    const j = await r.json().catch(() => null);
    if (!r.ok) {
      const msg = (j && j.error && j.error.message) || ('HTTP ' + r.status);
      const code = /credit|balance|billing/i.test(msg) ? 'creditos' : r.status === 429 ? 'limite' : r.status === 529 ? 'ocupada' : r.status === 401 ? 'clave' : 'api';
      return json({ error: code, detail: msg }, 502);
    }
    const text = (j.content || []).filter(c => c.type === 'text').map(c => c.text).join('');
    return responde({ text, modelo: j.model, proveedor: nombre, quien: email });
  }
};
