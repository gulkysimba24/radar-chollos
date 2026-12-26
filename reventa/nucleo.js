'use strict';
const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname);
const REPO = 'gulkysimba24/radar-chollos', DATOS = LOCAL ? 'datos/' : `https://raw.githubusercontent.com/${REPO}/reventa-datos/`, FICHERO = 'reventa/cuentas.txt';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const url = u => /^https:\/\/([a-z0-9-]+\.)*(wallapop|milanuncios|vinted)\.(com|es)\//.test(u || '') ? esc(u) : '#';
const img = u => /^https:\/\//.test(u || '') ? esc(u) : '';
const num = v => { const n = parseFloat(String(v ?? '').replace(',', '.')); return isFinite(n) ? n : 0; };
const eur = (x, d = 0) => (Math.round(x * 100) / 100).toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d }) + '\u00a0€';
const ed = x => (x || 0).toLocaleString('es-ES', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const dias = d => d < 1.5 ? '1 día' : Math.round(d) + ' días';
const DIA = 864e5, hoy = () => new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const hace = ms => { if (!ms) return 'sin revisar aún'; const m = Math.max(1, Math.round((Date.now() - ms) / 6e4)); return m < 60 ? `hace ${m} min` : m < 2880 ? `hace ${Math.round(m / 60)} h` : `hace ${Math.round(m / 1440)} días`; };
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, escribir = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
let tt; const toast = t => { const e = $('#toast'); e.textContent = t; clearTimeout(tt); try { e.hidePopover(); e.showPopover(); } catch {} tt = setTimeout(() => { try { e.hidePopover(); } catch {} }, 3200); };   // popover: se ve también por encima de las hojas
function copiaVieja(t) { const a = document.createElement('textarea'); a.value = t; a.readOnly = true; a.style.cssText = 'position:fixed;top:0;opacity:0'; ($('#hoja')?.open ? $('#hoja') : document.body).append(a); a.select(); a.setSelectionRange(0, t.length); let ok = false; try { ok = document.execCommand('copy'); } catch {} a.remove(); return ok; }
const copiar = async (t, ok) => { let bien = false; try { await navigator.clipboard.writeText(t); bien = true; } catch { bien = copiaVieja(t); } toast(bien ? ok : 'Este navegador no deja copiar. Mantén pulsado el texto'); return bien; };

let CH = { chollos: [] }, RA = { cerca: [] }, PR = { productos: [], familias: {}, reglas: {} }, C = null, sha = null, estadoC = 'cargando';
const F = Object.assign({ fam: '', orden: 'eur_dia', km: 25, max: 0 }, leer('reventa-filtros2', {})), ocultos = new Set(leer('reventa-ocultos', [])), guardados = leer('reventa-guardados', {});
const token = () => leer('radar-ajustes', {}).token || '', clave = () => leer('reventa-clave', '');
const prod = id => PR.productos.find(p => p.id === id), nom = p => p.nombre + (p.cap ? ' ' + p.cap : ''), fam = f => PR.familias[f] || { nombre: f, mirar: [], arreglo: {} };

// ---------- cuentas cifradas: solo se abren con la clave que se crea en este móvil
const te = new TextEncoder(), h256 = async t => new Uint8Array(await crypto.subtle.digest('SHA-256', te.encode(t)));
const b64 = u => { let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode(...u.subarray(i, i + 8192)); return btoa(s); }, d64 = s => Uint8Array.from(atob(s.replace(/\s/g, '')), c => c.charCodeAt(0));
const llave = async k => crypto.subtle.importKey('raw', await h256('reventa' + k), 'AES-GCM', false, ['encrypt', 'decrypt']);
async function cifrar(o, k) { const iv = crypto.getRandomValues(new Uint8Array(12)), c = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await llave(k), te.encode(JSON.stringify(o)))); return `RV1:${b64(iv)}:${b64(c)}`; }
async function abrir(t, k) { const [, iv, c] = t.trim().split(':'); return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: d64(iv) }, await llave(k), d64(c)))); }
const gh = (m, body) => fetch(`https://api.github.com/repos/${REPO}/contents/${FICHERO}` + (m === 'GET' ? '?ref=main&t=' + Date.now() : ''), { method: m, cache: 'no-store', body, headers: { Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token() } });
async function traerCuentas() {
  if (!token()) return void (estadoC = 'sin-token');
  const r = await gh('GET').catch(() => null);
  if (!r) return void (estadoC = C ? 'ok' : 'error');
  if (r.status === 404) return void (estadoC = clave() ? 'ok' : 'nueva', C = C || { aportes: [], cosas: [], gastos: [] }, sha = null);
  if (r.status === 401) return void (estadoC = 'sin-token');
  if (!r.ok) return void (estadoC = 'error');
  const j = await r.json(), t = atob(j.content.replace(/\s/g, ''));
  if (!clave()) return void (estadoC = 'falta-clave');
  try { C = await abrir(t, clave()); sha = j.sha; estadoC = 'ok'; } catch { estadoC = 'falta-clave'; }
}
async function guardar(fn, ok) {
  for (let i = 0; i < 4; i++) {
    await traerCuentas(); if (estadoC !== 'ok') { toast('No se ha guardado: revisa Ajustes'); return false; }
    const n = structuredClone(C); fn(n);
    const r = await gh('PUT', JSON.stringify({ message: 'Reventa: cuentas', branch: 'main', content: btoa(await cifrar(n, clave())), ...(sha ? { sha } : {}) })).catch(() => null);
    if (r?.ok) { C = n; sha = (await r.json()).content?.sha || null; toast(ok); pintar(); return true; }
    if (r && ![409, 422].includes(r.status)) break;
    await new Promise(s => setTimeout(s, 700));
  }
  toast('No se ha podido guardar. Prueba otra vez'); return false;
}
// con 3 ventas propias o más, las previsiones se ajustan a lo que él consigue de verdad
function ajuste() { const r = (C?.cosas || []).filter(x => x.venta && x.prev).map(x => x.venta / x.prev).sort((a, b) => a - b); return r.length < 3 ? null : Math.min(1.1, Math.max(.8, r[r.length >> 1])); }
const neta = v => v * (ajuste() ?? PR.reglas.regateo ?? .96);
const maximo = (n, coste) => Math.floor(Math.max(0, Math.min(n - coste - 30, (n - coste) / 1.2)));
function cuentas(c) { const n = neta(c.venta), coste = c.traer + c.arreglo, max = maximo(n, coste), paga = Math.min(c.p, max), ben = n - coste - paga; return { n, coste, max, paga, ben, ed: ben / (c.dias + 1), tipo: c.tipo === 'sospecha' ? 'sospecha' : c.p <= max ? 'chollo' : 'regatear' }; }

// precio de referencia: ventas confirmadas si las hay; si no, orientativo según lo que piden
const ref = p => !p ? null : p.venta ? { venta: p.venta, max: p.max, media: p.media, dias: p.dias, real: true, precios: p.precios, n: p.ventas } : p.prov ? { venta: p.prov.venta, max: p.prov.max, media: p.prov.media, dias: null, real: false, precios: p.prov.precios, n: p.prov.n } : null;
// cuánto deja un anuncio concreto. La misma cuenta en el radar, la ficha, la calculadora y el asistente
const MIN_SALIDA = 20;
function tiendaDe(c, p) { const g = Object.keys(PR.tiendas || {}).find(k => k.split(':')[0] === p.modelo && new RegExp(`\\b${k.split(':')[1]} ?(gb|mm)?\\b`, 'i').test(c.t || '')); return g ? PR.tiendas[g] : p.tienda; }
function cuentaDe(c) {
  const p = prod(c.prod), r = ref(p); if (!r) return null; const t = tiendaDe(c, p), venta = !r.real && t && t !== p.tienda ? Math.round(Math.min(p.prov.baja || 1e9, t.vende * .9)) : r.venta;
  const gas = 2 * c.km * 1.3 * .065 * 1.77, arr = arregloDe(c), n = neta(venta), max = maximo(n, gas + arr), ben = n - gas - arr - c.p, salida = t?.paga ? t.paga - gas - arr - c.p : -999;
  const tipo = fam(p.fam).veto ? 'no' : c.p < .5 * (r.media || venta) || c.p < .6 * (t?.paga || 0) ? 'raro' : salida >= MIN_SALIDA ? c.c === 'extras' ? 'raro' : 'segura' : c.p <= max ? 'buena' : ben > 0 ? 'justo' : 'no';
  return { venta, media: r.media, real: r.real, gas, arr, max, ben, salida, t, tipo, p };
}
const ORDT = { segura: 0, buena: 1, justo: 2, no: 3, raro: 4 };
const portes = (como, p, km, f) => como === 'mano' ? 2 * km * 6.5 / 100 * 1.77 : (PR.reglas.envio?.[f.envio] ?? 5) + (como === 'vinted' ? .7 + .05 * p : .69 + .075 * p);
const costeT = x => x.compra + (x.traer || 0) + (x.arreglo || 0);
