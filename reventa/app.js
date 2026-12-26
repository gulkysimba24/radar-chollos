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
let tt; const toast = t => { const e = $('#toast'); e.textContent = t; e.hidden = false; clearTimeout(tt); tt = setTimeout(() => e.hidden = true, 3200); };
const copiar = async (t, ok) => { try { await navigator.clipboard.writeText(t); toast(ok); } catch { prompt('Copia esto:', t); } };

let CH = { chollos: [] }, PR = { productos: [], familias: {}, reglas: {} }, C = null, sha = null, estadoC = 'cargando';
const F = Object.assign({ ver: 'todos', fam: '', orden: 'eur_dia' }, leer('reventa-filtros', {})), ocultos = new Set(leer('reventa-ocultos', []));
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
  if (r.status === 404) return void (estadoC = clave() ? 'ok' : 'nueva', C = C || { aportes: [], cosas: [] }, sha = null);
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

// ---------- piezas
const et = x => `<span class="et">${ed(x)}\u00a0€<small>al día</small></span>`;
function regla(p, max, venta) {
  const lo = Math.min(p, max) * .82, hi = venta * 1.04, x = v => Math.max(0, Math.min(100, (v - lo) / (hi - lo) * 100)), px = x(p), mx = x(max), vx = x(venta), ini = Math.min(px, mx);
  const al = v => v < 14 ? 'left:0' : v > 84 ? 'right:0' : `left:${v}%;transform:translateX(-50%)`;
  return `<div class="regla" role="img" aria-label="Piden ${eur(p)}, paga como máximo ${eur(max)}, se vende por ${eur(venta)}"><i></i><i class="g" style="left:${mx}%;right:${100 - vx}%"></i><b style="left:${px}%"></b><b style="left:${mx}%;background:var(--gana)"></b><b style="left:${vx}%"></b><span class="ar" style="${al(px)}">Piden <strong>${eur(p)}</strong></span><span class="ab" style="${al(Math.min(mx, 62))}">Máximo <strong>${eur(max)}</strong></span><span class="ar" style="right:0">Se vende por <strong>${eur(venta)}</strong></span></div>`;
}
const donde = c => c.como === 'envio' ? `Con envío, desde ${esc(c.z || 'España')}` : `${esc(c.z || 'Sin zona')}${c.km != null ? `, a ${c.km} km` : ''}`;
const cabecera = (t, s) => `<header class="cab"><div><h1>${t}</h1><p class="s">${s}</p></div><button class="btn x" data-a="ajustes" aria-label="Ajustes"><svg viewBox="0 0 24 24"><path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.6"/><circle cx="8" cy="17" r="2.6"/></svg></button></header>`;
const FIAB = { alta: 'Datos muy fiables', buena: 'Datos fiables', poca: 'Pocos datos todavía', estudiando: 'Estudiando' };

// ---------- secciones
function vChollos() {
  const l = CH.chollos.filter(c => !ocultos.has(c.id)).map(c => ({ ...c, k: cuentas(c) })).filter(c => (!F.fam || c.fam === F.fam) && (F.ver === 'todos' ? c.k.tipo !== 'sospecha' : F.ver === 'mano' ? c.como !== 'envio' && c.k.tipo === 'chollo' : F.ver === 'envio' ? c.como === 'envio' && c.k.tipo === 'chollo' : c.k.tipo === F.ver))
    .filter(c => c.k.tipo !== 'chollo' || c.k.ben >= 20).sort((a, b) => (a.k.tipo !== 'chollo') - (b.k.tipo !== 'chollo') || (a.fiab === 'poca') - (b.fiab === 'poca') || b.k.ed - a.k.ed);
  const fs = [...new Set(CH.chollos.map(c => c.fam))];
  const chips = [['todos', 'Todos'], ['mano', 'En mano'], ['envio', 'Con envío'], ['regatear', 'Para regatear'], ['sospecha', 'Sospechosos']];
  return cabecera('Qué comprar hoy', `Wallapop ${hace(CH.ms_wallapop)}, Milanuncios ${hace(CH.ms)}`) +
    `<div class="filtros">${chips.map(([k, t]) => `<button class="chip" data-ver="${k}" aria-pressed="${F.ver === k}">${t}</button>`).join('')}${fs.length > 1 ? `<select class="chip" id="f-fam" aria-label="Tipo de producto"><option value="">Todo tipo</option>${fs.map(f => `<option value="${f}" ${F.fam === f ? 'selected' : ''}>${esc(fam(f).nombre)}</option>`).join('')}</select>` : ''}</div>` +
    (l.length ? `<div class="lista">${l.slice(0, 80).map(card).join('')}</div>` : vacio());
}
function card(c) {
  return `<button class="card" data-chollo="${esc(c.id)}"><div class="top"><img class="foto" src="${img(c.foto) || 'icono.svg'}" alt="" loading="lazy"><div><h3>${esc(c.nombre)} ${esc(c.cap || '')}</h3><p class="s">${donde(c)}<br>${hace(c.pub)}</p></div>${et(c.k.ed)}</div>${regla(c.p, c.k.max, Math.round(c.venta))}
  <div class="pie"><span class="gana">Ganas unos <strong>${eur(c.k.ben)}</strong></span><span>Se vende en <strong>${dias(c.dias)}</strong></span>${c.k.tipo === 'regatear' ? '<span class="ojo">Hay que regatear</span>' : ''}${c.fallos.length ? `<span class="ojo">Falta o falla: ${esc(c.fallos.join(', '))}</span>` : ''}${c.fiab === 'poca' ? '<span class="ojo">Pocos datos</span>' : ''}${c.caro ? '<span class="ojo">Pasa de tu tope</span>' : ''}</div></button>`;
}
function vacio() {
  if (CH.chollos.length) return `<div class="vacio"><h2>Nada con este filtro</h2><p>Prueba con «Todos» o mira los que necesitan regateo.</p></div>`;
  const min = PR.reglas.min_ventas || 15, l = PR.productos.slice().sort((a, b) => b.ventas - a.ventas).slice(0, 8);
  return `<div class="vacio"><h2>Estudiando el mercado</h2><p>Sigue ${(PR.seguidos || 0).toLocaleString('es-ES')} anuncios y ya ha confirmado ${PR.confirmadas || 0} ventas. No recomienda nada hasta ver al menos ${min} ventas reales de ese mismo modelo.</p>${l.length ? `<h3 class="sec">Los que van más adelantados</h3>${l.map(p => `<div style="margin-top:12px"><div style="display:flex;justify-content:space-between"><span>${esc(nom(p))}</span><span class="n">${Math.min(p.ventas, min)} de ${min}</span></div><div class="barra"><i style="width:${Math.min(100, p.ventas / min * 100)}%"></i></div></div>`).join('')}` : ''}</div>`;
}
const ORD = { eur_dia: ['Más euros al día', (a, b) => b.eur_dia - a.eur_dia], rinde: ['Más por euro puesto', (a, b) => b.eur_dia / b.compra - a.eur_dia / a.compra], dias: ['Se vende antes', (a, b) => a.dias - b.dias], beneficio: ['Más ganancia por venta', (a, b) => b.beneficio - a.beneficio], chollos_semana: ['Más oportunidades', (a, b) => b.chollos_semana - a.chollos_semana] };
function vProductos() {
  const con = PR.productos.filter(p => p.venta && (!F.fam || p.fam === F.fam)), bien = con.filter(p => p.fiab !== 'poca').sort(ORD[F.orden][1]), poco = con.filter(p => p.fiab === 'poca').sort(ORD[F.orden][1]), est = PR.productos.filter(p => !p.venta && (!F.fam || p.fam === F.fam));
  const f = (p, i) => `<button class="card" data-prod="${esc(p.id)}"><div class="fila"><span class="pos">${i ?? ''}</span><div><h3>${esc(nom(p))}</h3><p class="s">Compra hasta <b>${eur(p.max)}</b>, vende por <b>${eur(p.venta)}</b><br>${p.dias_seguro ? dias(p.dias) : 'Más de ' + dias(p.dias)}, ${p.ventas} ventas vistas${p.max > (PR.reglas.tope || 300) ? '<br><span class="ojo">Pasa de tu tope por compra</span>' : ''}</p></div>${et(p.eur_dia)}</div></button>`;
  return cabecera('Qué da más dinero', `${PR.confirmadas || 0} ventas confirmadas desde el ${PR.inicio ? new Date(PR.inicio).toLocaleDateString('es-ES', { day: 'numeric', month: 'long' }) : 'inicio'}`) +
    `<div class="filtros"><select class="chip" id="f-ord" aria-label="Ordenar">${Object.entries(ORD).map(([k, v]) => `<option value="${k}" ${F.orden === k ? 'selected' : ''}>${v[0]}</option>`).join('')}</select><select class="chip" id="f-fam" aria-label="Tipo de producto"><option value="">Todo tipo</option>${Object.entries(PR.familias).map(([k, v]) => `<option value="${k}" ${F.fam === k ? 'selected' : ''}>${esc(v.nombre)}</option>`).join('')}</select></div>` +
    (bien.length ? `<div class="lista">${bien.map((p, i) => f(p, i + 1)).join('')}</div>` : `<div class="vacio"><h2>Aún no hay ninguno seguro</h2><p>Un producto entra en el ranking cuando el radar ha visto ${PR.reglas.min_ventas || 15} ventas reales.</p></div>`) +
    (poco.length ? `<h2 class="sec">Con pocos datos todavía</h2><p class="s" style="margin-bottom:10px">No compres fiándote de estos: pueden cambiar mucho.</p><div class="lista">${poco.map(p => f(p)).join('')}</div>` : '') +
    (est.length ? `<h2 class="sec">En estudio</h2><p class="s">${est.sort((a, b) => b.ventas - a.ventas || b.activos - a.activos).map(p => esc(nom(p)) + (p.ventas ? ` (${p.ventas})` : '')).join(', ')}.</p>` : '');
}
function vCalcular() {
  const l = PR.productos.filter(p => p.venta).sort((a, b) => nom(a).localeCompare(nom(b), 'es', { numeric: true }));
  return cabecera('¿Lo compro?', 'Para lo que encuentres tú, sobre todo en Vinted') + (l.length ? `<form class="vacio" id="f-calc" style="margin:0"><label class="c">Producto<select name="p">${l.map(p => `<option value="${esc(p.id)}">${esc(nom(p))}</option>`).join('')}</select></label>
  <div class="c2"><label class="c">Precio que piden<input name="precio" inputmode="decimal" placeholder="0" autocomplete="off"></label><label class="c">Cómo lo recibo<select name="como"><option value="vinted">Por Vinted</option><option value="wallapop">Por Wallapop</option><option value="mano">En mano</option></select></label></div>
  <div class="c2"><label class="c" id="l-km" hidden>Kilómetros de ida<input name="km" inputmode="decimal" value="10"></label><label class="c">Arreglo o lo que falte<input name="arreglo" inputmode="decimal" placeholder="0"></label></div></form><div id="calc-res" style="margin-top:12px" aria-live="polite"></div>` : `<div class="vacio"><h2>Todavía no hay precios</h2><p>La calculadora se activa en cuanto el radar tenga ventas reales de algún producto.</p></div>`);
}
const portes = (como, p, km, f) => como === 'mano' ? 2 * km * 6.5 / 100 * 1.77 : (PR.reglas.envio?.[f.envio] ?? 5) + (como === 'vinted' ? .7 + .05 * p : .69 + .075 * p);
function calcular() {
  const f = $('#f-calc'); if (!f) return; const p = prod(f.p.value), pr = num(f.precio.value); $('#l-km').hidden = f.como.value !== 'mano';
  if (!pr) return void ($('#calc-res').innerHTML = `<div class="nota az">Con ${esc(nom(p))}, no pagues más de <b>${eur(p.max)}</b> en total. Se vende por unos ${eur(p.venta)} en ${dias(p.dias)}.</div>`);
  const tr = portes(f.como.value, pr, num(f.km.value), fam(p.fam)), ar = num(f.arreglo.value), n = neta(p.venta), max = maximo(n, tr + ar), ben = n - tr - ar - pr;
  const v = pr <= max ? ['ok', 'Cómpralo', `Ganas unos ${eur(ben)}, ${ed(ben / (p.dias + 1))} € al día.`] : pr <= max * 1.15 ? ['', `Solo si baja a ${eur(max)}`, `A ${eur(pr)} ganarías ${eur(ben)}, menos de lo que te has puesto como mínimo.`] : ['', 'Pasa de este', `Tendría que bajar a ${eur(max)}. A ${eur(pr)} ${ben > 0 ? `solo ganarías ${eur(ben)}` : `perderías ${eur(-ben)}`}.`];
  $('#calc-res').innerHTML = `<div class="nota ${v[0]}"><h2>${v[1]}</h2><p style="margin-top:5px">${v[2]}</p></div>${p.fiab === 'poca' ? '<div class="nota">Este producto tiene pocas ventas vistas: el precio puede fallar.</div>' : ''}<div class="vacio" style="margin-top:10px"><div class="dl" style="margin:0"><div><span>Lo vendes por</span><b>${eur(n)}</b></div><div><span>${f.como.value === 'mano' ? 'Gasolina, ida y vuelta' : 'Envío y protección, aproximado'}</span><b>−${eur(tr, 2)}</b></div>${ar ? `<div><span>Arreglo</span><b>−${eur(ar)}</b></div>` : ''}<div><span>Lo que pagas</span><b>−${eur(pr)}</b></div><div class="tot"><span>${ben >= 0 ? 'Ganas' : 'Pierdes'}</span><b>${eur(Math.abs(ben))}</b></div></div><div class="btns"><button class="btn p w" data-a="comprado-calc">Lo he comprado</button></div></div>`;
}
const costeT = x => x.compra + (x.traer || 0) + (x.arreglo || 0);
function vDinero() {
  const T = 'Mi dinero';
  if (estadoC === 'cargando') return cabecera(T, 'Abriendo tus cuentas…');
  if (estadoC === 'sin-token') return cabecera(T, 'Solo para ti') + `<div class="vacio"><h2>Conecta este móvil</h2><p>Hace falta la misma clave de GitHub que usas en el radar de móviles.</p><div class="btns"><button class="btn p w" data-a="ajustes">Poner la clave</button></div></div>`;
  if (estadoC === 'nueva') return cabecera(T, 'Solo para ti') + `<div class="vacio"><h2>Crea tu clave</h2><p>Tus compras y ventas se guardan cifradas. La clave se crea en este móvil y nadie más la tiene, ni tu socio. Si la pierdes, no se pueden recuperar.</p><div class="btns"><button class="btn p w" data-a="crear-clave">Crear mi clave</button></div></div>`;
  if (estadoC === 'falta-clave') return cabecera(T, 'Solo para ti') + `<div class="vacio"><h2>Pega tu clave</h2><p>Es la que guardaste al empezar. Está en Ajustes en el otro móvil o PC.</p><form id="f-clave"><input name="k" autocomplete="off" aria-label="Tu clave" required><button class="btn p">Abrir mis cuentas</button></form></div>`;
  if (estadoC === 'error') return cabecera(T, 'Sin conexión') + `<div class="vacio"><h2>No se han podido abrir</h2><p>Comprueba la conexión y vuelve a probar.</p><div class="btns"><button class="btn p w" data-a="recargar">Volver a probar</button></div></div>`;
  const casa = C.cosas.filter(x => !x.venta), ven = C.cosas.filter(x => x.venta), ap = C.aportes.reduce((s, x) => s + x.importe, 0), stock = casa.reduce((s, x) => s + costeT(x), 0), ing = ven.reduce((s, x) => s + x.venta, 0), gan = ven.reduce((s, x) => s + x.venta - costeT(x), 0), caja = ap - C.cosas.reduce((s, x) => s + costeT(x), 0) + ing;
  const pct = ven.length ? gan / ven.reduce((s, x) => s + costeT(x), 0) * 100 : 0, dv = x => Math.max(0, Math.round((Date.parse(x.fventa || hoy()) - Date.parse(x.fecha)) / DIA)), a = ajuste();
  const cosa = x => { const d = dv(x), tarde = !x.venta && x.dias && d > x.dias * 1.5; return `<button class="card" data-cosa="${esc(x.id)}"><div style="display:flex;justify-content:space-between;gap:12px"><div><h3>${esc(x.nombre)}</h3><p class="s">${x.venta ? `Vendido en ${dias(d)}` : `${d ? 'Hace ' + dias(d) : 'Hoy'}. Te ha costado ${eur(costeT(x))}`}</p></div><b class="n ${x.venta ? (x.venta >= costeT(x) ? 'gana' : 'ojo') : ''}" style="font-size:19px;white-space:nowrap">${x.venta ? (x.venta >= costeT(x) ? '+' : '−') + eur(Math.abs(x.venta - costeT(x))) : x.prev ? eur(x.prev) : ''}</b></div>${tarde ? `<p class="nota">Lleva más de lo normal. Prueba a bajarlo un 5\u00a0%: tener ${eur(costeT(x))} parados también cuesta.</p>` : ''}</button>`; };
  return cabecera(T, C.cosas.length ? `${ven.length} vendidos, ${casa.length} en casa` : 'Apunta lo que pones para empezar') + `<div class="res"><div class="w"><span class="s">Ganado hasta ahora</span><div class="n ${gan < 0 ? 'ojo' : 'gana'}">${eur(gan)}</div>${ven.length ? `<span class="s">${pct.toFixed(0)} % sobre lo gastado</span>` : ''}</div><div><span class="s">Libre para comprar</span><div class="n">${eur(caja)}</div></div><div><span class="s">Metido en productos</span><div class="n">${eur(stock)}</div></div><div><span class="s">Has puesto</span><div class="n">${eur(ap)}</div></div><div><span class="s">Total ahora</span><div class="n">${eur(caja + stock)}</div></div></div>
  <div class="btns"><button class="btn p" data-a="comprar">Apuntar compra</button><button class="btn" data-a="aporte">Meter o sacar dinero</button></div>${a ? `<p class="nota az">Vendes al ${Math.round(a * 100)} % de lo que calcula el radar. Las ganancias previstas ya están ajustadas a eso.</p>` : ''}
  ${casa.length ? `<h2 class="sec">En casa</h2><div class="lista">${casa.sort((x, y) => x.fecha.localeCompare(y.fecha)).map(cosa).join('')}</div>` : ''}${ven.length ? `<h2 class="sec">Vendido</h2><div class="lista">${ven.sort((x, y) => y.fventa.localeCompare(x.fventa)).map(cosa).join('')}</div>` : ''}`;
}

// ---------- hojas
const hoja = h => { $('#hoja-in').innerHTML = h; const d = $('#hoja'); if (!d.open) d.showModal(); d.scrollTop = 0; }, cerrar = () => $('#hoja').open && $('#hoja').close();
const hc = t => `<div class="hc"><h2>${t}</h2><button class="btn x" data-a="cerrar" aria-label="Cerrar"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>`;
const mirar = f => `<h3 class="sec">Antes de pagar</h3><ul class="mirar">${fam(f).mirar.map(m => `<li><label><input type="checkbox"><span>${esc(m)}</span></label></li>`).join('')}</ul>`;
function hChollo(id) {
  const c = CH.chollos.find(x => x.id === id); if (!c) return; const k = cuentas(c), of = Math.min(c.oferta, k.max);
  const msg = `Hola, ¿sigue disponible? Me interesa. ${c.como === 'envio' ? `Si te va bien ${of} €, te lo compro hoy con envío.` : `Podría ir a recogerlo hoy o mañana y pagarte en el momento. ¿Me lo dejarías en ${of} €?`}`;
  hoja(hc(esc(c.nombre) + ' ' + esc(c.cap || '')) + `<p class="s">${esc(c.titulo)}</p>${c.foto ? `<img class="grande" src="${img(c.foto)}" alt="Foto del anuncio">` : ''}${regla(c.p, k.max, Math.round(c.venta))}
  ${k.tipo === 'sospecha' ? '<p class="nota"><b>Demasiado barato.</b> Puede ser una estafa, un producto falso o roto. No pagues nada fuera de la web ni por adelantado.</p>' : ''}${c.falsos ? '<p class="nota">De este producto hay muchas copias. Compruébalo en mano o compra solo con envío protegido.</p>' : ''}${c.nota ? `<p class="nota">${esc(c.nota)}</p>` : ''}${c.extras ? `<p class="nota az">El anuncio ${esc(c.extras)}: el cálculo no lo cuenta, así que puede valer más.</p>` : ''}${c.fiab === 'poca' ? `<p class="nota">Solo se han visto ${c.ventas} ventas de este modelo. Tómalo como una pista.</p>` : ''}
  <div class="dl"><div><span>Lo vendes por, con algo de regateo</span><b>${eur(k.n)}</b></div><div><span>${c.como === 'envio' ? 'Envío y protección' : 'Gasolina, ida y vuelta'}</span><b>−${eur(c.traer, 2)}</b></div>${c.arreglo ? `<div><span>Arreglar ${esc(c.fallos.join(', '))}, aproximado</span><b>−${eur(c.arreglo)}</b></div>` : ''}<div><span>${c.p > k.max ? 'Si lo bajas a' : 'Lo que piden'}</span><b>−${eur(k.paga)}</b></div><div class="tot"><span>Ganas</span><b class="gana">${eur(k.ben)}</b></div></div>
  <div class="btns"><a class="btn p w" href="${url(c.url)}" target="_blank" rel="noopener">Ver el anuncio</a><button class="btn w" data-copiar="${esc(msg)}">Copiar mensaje ofreciendo ${eur(of)}</button><button class="btn" data-comprado="${esc(c.id)}">Lo he comprado</button><button class="btn" data-ocultar="${esc(c.id)}">No me interesa</button></div>${mirar(c.fam)}<div class="btns"><button class="btn w" data-prod="${esc(c.prod)}">Ver el estudio de este producto</button></div>`);
}
function hist(p) {
  const v = p.precios, lo = v[0], hi = v[v.length - 1], n = Math.min(12, Math.max(4, Math.round(Math.sqrt(v.length) * 1.4))), w = (hi - lo) / n || 1, b = Array(n).fill(0); v.forEach(x => b[Math.min(n - 1, Math.floor((x - lo) / w))]++);
  const m = Math.max(...b), W = 340 / n, x = q => (q - lo) / (hi - lo || 1) * 340;
  return `<svg class="hist" viewBox="0 0 340 118" role="img" aria-label="Precios de venta entre ${lo} y ${hi} euros">${b.map((c, i) => `<rect class="h" x="${i * W + 1.5}" y="${88 - c / m * 68}" width="${W - 3}" height="${c / m * 68}" rx="3"/>`).join('')}<path d="M${x(p.venta)} 14V90" stroke="var(--gana)" stroke-width="2.5"/><text x="${Math.min(300, Math.max(40, x(p.venta)))}" y="10" text-anchor="middle" style="fill:var(--gana);font-weight:700">Cuenta con ${eur(p.venta)}</text><text x="0" y="108">${eur(lo)}</text><text x="340" y="108" text-anchor="end">${eur(hi)}</text></svg>`;
}
const AP = { roto: 'rotos', bloqueado: 'bloqueados', replica: 'réplicas', extras: 'con extras', tienda: 'de tiendas', nuevo: 'precintados', lote: 'lotes', dudoso: 'dudosos', facil: 'con algún fallo', accesorio: 'accesorios', busco: 'que no venden' };
function hProd(id) {
  const p = prod(id); if (!p?.venta) return; const f = fam(p.fam), q = encodeURIComponent(nom(p).replace(' con lector', '').replace(' (primera)', '')), ap = Object.entries(p.apartados || {}).sort((a, b) => b[1] - a[1]), tot = ap.reduce((s, x) => s + x[1], 0), mv = Math.max(0, Math.floor((maximo(neta(p.venta), (PR.reglas.envio?.[f.envio] ?? 5) + .7)) / 1.05));
  hoja(hc(esc(nom(p))) + `<p class="s">${FIAB[p.fiab]}: ${p.ventas} ventas confirmadas</p><div class="res" style="grid-template-columns:1fr 1fr;margin-top:14px"><div style="background:var(--gana-f)"><span class="s">Compra hasta</span><div class="n gana">${eur(p.max)}</div></div><div style="background:var(--fondo)"><span class="s">Vende por</span><div class="n">${eur(p.venta)}</div></div><div style="background:var(--fondo)"><span class="s">Tarda en venderse</span><div class="n">${p.dias_seguro ? '' : '+'}${dias(p.dias)}</div></div><div style="background:var(--fondo)"><span class="s">Oportunidades</span><div class="n">${ed(p.chollos_semana)}</div><span class="s">por semana en España</span></div></div>
  <h3 class="sec">Que te avisen al momento</h3><p class="s">Abre la búsqueda con tu precio máximo y guárdala allí. Te avisará su propia app, más rápido que este radar.</p><div class="btns"><a class="btn p" target="_blank" rel="noopener" href="https://es.wallapop.com/app/search?keywords=${q}&max_sale_price=${p.max}&order_by=newest&latitude=40.2842&longitude=-3.7942">Wallapop, ${eur(p.max)}</a><a class="btn p" target="_blank" rel="noopener" href="https://www.vinted.es/catalog?search_text=${q}&price_to=${mv}&currency=EUR&order=newest_first">Vinted, ${eur(mv)}</a></div>
  <h3 class="sec">A cuánto se ha vendido</h3>${hist(p)}<p class="s">La mitad se vende entre ${eur(p.baja)} y ${eur(p.alta)}. Ahora mismo piden ${eur(p.pedido || p.media)} de media. Es el último precio del anuncio: Wallapop no publica cuánto se regateó.</p>
  <h3 class="sec">Últimas ventas</h3><div class="dl">${p.ultimas.map(u => `<div><span>${esc(u.t)}<br><span class="s">${u.d < 1 ? 'En menos de un día' : 'En ' + dias(u.d)}${u.z ? ', ' + esc(u.z) : ''}${u.p0 > u.p ? `, bajó desde ${eur(u.p0)}` : ''}</span></span><b>${eur(u.p)}</b></div>`).join('')}</div>
  ${tot ? `<h3 class="sec">Lo que no ha contado</h3><p class="s">${tot} anuncios apartados para no falsear el precio: ${ap.map(([k, n]) => `${n} ${AP[k] || k}`).join(', ')}.${p.no_vendidos ? ` Además, ${p.no_vendidos} llevan un mes sin venderse.` : ''}</p>` : ''}${f.veto ? `<p class="nota"><b>No lo recomiendo.</b> ${esc(f.veto)}</p>` : ''}${f.falsos ? '<p class="nota">De este producto hay muchas copias. Compruébalo antes de pagar.</p>' : ''}${mirar(p.fam)}`);
}
let borrador = {};
function hCompra(b = {}) {
  borrador = b; hoja(hc(b.id ? 'Editar compra' : 'Apuntar compra') + `<form id="f-compra"><label class="c">Qué es<input name="nombre" required maxlength="80" list="l-prods" value="${esc(b.nombre || '')}" autocomplete="off"></label><datalist id="l-prods">${PR.productos.filter(p => p.venta).map(p => `<option value="${esc(nom(p))}">`).join('')}</datalist><div class="c2"><label class="c">Has pagado<input name="compra" inputmode="decimal" required value="${b.compra ?? ''}"></label><label class="c">Gasolina o envío<input name="traer" inputmode="decimal" value="${b.traer ?? ''}" placeholder="0"></label></div><div class="c2"><label class="c">Arreglo<input name="arreglo" inputmode="decimal" value="${b.arreglo || ''}" placeholder="0"></label><label class="c">Día<input type="date" name="fecha" required value="${b.fecha || hoy()}"></label></div><button class="btn p">Guardar compra</button></form>`);
}
function hCosa(id) {
  const x = C.cosas.find(c => c.id === id); if (!x) return;
  hoja(hc(esc(x.nombre)) + `<div class="dl"><div><span>Comprado el ${new Date(x.fecha).toLocaleDateString('es-ES')}</span><b>${eur(x.compra)}</b></div>${x.traer ? `<div><span>Gasolina o envío</span><b>${eur(x.traer, 2)}</b></div>` : ''}${x.arreglo ? `<div><span>Arreglo</span><b>${eur(x.arreglo)}</b></div>` : ''}<div class="tot"><span>Te ha costado</span><b>${eur(costeT(x))}</b></div>${x.prev && !x.venta ? `<div><span>Anúncialo por</span><b>${eur(Math.ceil(x.prev * 1.05 / 5) * 5)}</b></div><div><span>No bajes de</span><b>${eur(costeT(x) * 1.1)}</b></div>` : ''}</div>
  <h3 class="sec">${x.venta ? 'Venta' : '¿Lo has vendido?'}</h3><form id="f-venta" data-id="${esc(x.id)}"><div class="c2"><label class="c">Te han pagado<input name="venta" inputmode="decimal" required value="${x.venta || ''}"></label><label class="c">Día<input type="date" name="fventa" required value="${x.fventa || hoy()}"></label></div><button class="btn p">Guardar venta</button></form><div class="btns"><button class="btn" data-editar="${esc(x.id)}">Editar compra</button><button class="btn ojo" data-borrar="${esc(x.id)}">Borrar</button></div>`);
}
const hAporte = () => hoja(hc('Meter o sacar dinero') + `<form id="f-aporte"><label class="c">Movimiento<select name="t"><option value="1">Meto dinero</option><option value="-1">Saco dinero</option></select></label><div class="c2"><label class="c">Cuánto<input name="importe" inputmode="decimal" required></label><label class="c">Día<input type="date" name="fecha" value="${hoy()}" required></label></div><button class="btn p">Guardar</button></form>${C.aportes.length ? `<h3 class="sec">Movimientos</h3><div class="dl">${C.aportes.slice().reverse().map(a => `<div><span>${new Date(a.fecha).toLocaleDateString('es-ES')} <button class="btn" style="min-height:34px;padding:3px 10px;font-size:14px" data-borrar-ap="${esc(a.id)}">Borrar</button></span><b>${a.importe < 0 ? '−' : '+'}${eur(Math.abs(a.importe))}</b></div>`).join('')}</div>` : ''}`);
const hAjustes = () => hoja(hc('Ajustes') + `<form id="f-aj"><label class="c">Clave de GitHub<span class="s">La misma del radar de móviles. Se comparte sola si ya entraste allí con este navegador.</span><input type="password" name="t" value="${esc(token())}" autocomplete="off" placeholder="github_pat_…"></label><button class="btn p">Guardar</button></form>${clave() ? `<h3 class="sec">Tu clave de las cuentas</h3><p class="s" style="margin-bottom:8px">Pégala en tus otros dispositivos y guárdala fuera del móvil. Sin ella no se pueden abrir tus cuentas.</p><p class="clave" id="k-ver">••••••••••••</p><div class="btns"><button class="btn" data-a="ver-clave">Mostrar</button><button class="btn" data-a="copiar-clave">Copiar</button></div>` : ''}<h3 class="sec">Cómo decide el radar</h3><p class="s">Solo cuenta ventas que Wallapop marca como vendidas, del mismo modelo y sin averías ni extras. Te avisa si ganas al menos ${PR.reglas.min_eur || 30} € y un ${Math.round((PR.reglas.min_pct || .2) * 100)} %, con un tope de ${PR.reglas.tope || 300} € por compra.</p>${ocultos.size ? `<div class="btns"><button class="btn w" data-a="mostrar-ocultos">Volver a mostrar ${ocultos.size} descartados</button></div>` : ''}`);

// ---------- navegación y acciones
const V = { chollos: vChollos, productos: vProductos, calcular: vCalcular, dinero: vDinero }; let sec = 'chollos';
function pintar() { $('#main').innerHTML = V[sec](); $$('nav a').forEach(a => a.getAttribute('href') === '#' + sec ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); if (sec === 'calcular') calcular(); }
function ruta() { const h = decodeURIComponent(location.hash.slice(1)); if (V[h]) { if (h !== sec) scrollTo(0, 0); sec = h; } pintar(); if (h && !V[h] && CH.chollos.some(c => c.id === h)) hChollo(h); }
const desdeChollo = c => ({ nombre: `${c.nombre} ${c.cap || ''}`.trim(), compra: c.p, traer: c.traer, arreglo: c.arreglo, prev: Math.round(c.venta), dias: c.dias, prod: c.prod });
const ACC = {
  cerrar, ajustes: hAjustes, comprar: () => hCompra(), aporte: hAporte, recargar: () => cargar(),
  'crear-clave': async () => { const k = b64(crypto.getRandomValues(new Uint8Array(24))).replace(/\+/g, '-').replace(/\//g, '_'); escribir('reventa-clave', k); estadoC = 'ok'; pintar(); if (await guardar(() => {}, 'Clave creada')) hoja(hc('Guarda esta clave') + `<p class="s" style="margin:8px 0 12px">Apúntala fuera de este móvil. Es la única forma de abrir tus cuentas en otro dispositivo o si borras el navegador.</p><p class="clave">${esc(k)}</p><div class="btns"><button class="btn p w" data-a="copiar-clave">Copiar clave</button></div>`); else { localStorage.removeItem('reventa-clave'); await traerCuentas(); pintar(); } },
  'ver-clave': () => $('#k-ver').textContent = clave(), 'copiar-clave': () => copiar(clave(), 'Clave copiada'),
  'mostrar-ocultos': () => { ocultos.clear(); escribir('reventa-ocultos', []); cerrar(); pintar(); },
  'comprado-calc': () => { const f = $('#f-calc'), p = prod(f.p.value), pr = num(f.precio.value); comprado({ nombre: nom(p), compra: pr, traer: Math.round(portes(f.como.value, pr, num(f.km.value), fam(p.fam)) * 100) / 100, arreglo: num(f.arreglo.value), prev: p.venta, dias: p.dias, prod: p.id }); },
};
function comprado(b) { if (estadoC !== 'ok') { cerrar(); location.hash = 'dinero'; return toast('Primero prepara tus cuentas'); } hCompra(b); }
document.addEventListener('click', async e => {
  const b = e.target.closest('button,[data-a]'); if (e.target.id === 'hoja') return cerrar(); if (!b) return; const d = b.dataset;
  if (d.a) ACC[d.a]?.(); else if (d.ver) { F.ver = d.ver; escribir('reventa-filtros', F); pintar(); } else if (d.chollo) hChollo(d.chollo); else if (d.prod) hProd(d.prod); else if (d.cosa) hCosa(d.cosa); else if (d.copiar) copiar(d.copiar, 'Mensaje copiado');
  else if (d.comprado) comprado(desdeChollo(CH.chollos.find(c => c.id === d.comprado))); else if (d.ocultar) { ocultos.add(d.ocultar); escribir('reventa-ocultos', [...ocultos].slice(-500)); cerrar(); pintar(); toast('Descartado'); }
  else if (d.editar) hCompra(C.cosas.find(x => x.id === d.editar)); else if (d.borrar) { if (confirm('¿Borrar esta compra y su venta?') && await guardar(n => n.cosas = n.cosas.filter(x => x.id !== d.borrar), 'Borrado')) cerrar(); }
  else if (d.borrarAp) { if (confirm('¿Borrar este movimiento?') && await guardar(n => n.aportes = n.aportes.filter(x => x.id !== d.borrarAp), 'Borrado')) hAporte(); }
});
document.addEventListener('change', e => { if (e.target.id === 'f-fam') { F.fam = e.target.value; escribir('reventa-filtros', F); pintar(); } if (e.target.id === 'f-ord') { F.orden = e.target.value; escribir('reventa-filtros', F); pintar(); } });
document.addEventListener('input', e => { if (e.target.form?.id === 'f-calc') calcular(); });
document.addEventListener('submit', async e => {
  e.preventDefault(); const f = e.target, bt = f.querySelector('button.p'), id = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  if (f.id === 'f-calc') return; if (bt) bt.disabled = true;
  try {
    if (f.id === 'f-compra') { const p = PR.productos.find(p => p.venta && nom(p) === f.nombre.value.trim()), b = borrador, x = { ...b, nombre: f.nombre.value.trim(), compra: num(f.compra.value), traer: num(f.traer.value), arreglo: num(f.arreglo.value), fecha: f.fecha.value, prev: b.prev || p?.venta || 0, dias: b.dias || p?.dias || 0, prod: b.prod || p?.id || '' }; if (!x.compra) return toast('Pon lo que has pagado'); x.id = b.id || id(); if (await guardar(n => { const i = n.cosas.findIndex(c => c.id === x.id); i < 0 ? n.cosas.push(x) : n.cosas[i] = x; }, 'Compra guardada')) { cerrar(); location.hash = 'dinero'; } }
    if (f.id === 'f-venta') { const v = num(f.venta.value), fv = f.fventa.value; if (!v) return toast('Pon lo que te han pagado'); if (await guardar(n => { const c = n.cosas.find(c => c.id === f.dataset.id); c.venta = v; c.fventa = fv; }, 'Venta guardada')) cerrar(); }
    if (f.id === 'f-aporte') { const v = num(f.importe.value) * +f.t.value, fe = f.fecha.value; if (!v) return toast('Pon la cantidad'); if (await guardar(n => n.aportes.push({ id: id(), importe: v, fecha: fe }), 'Guardado')) cerrar(); }
    if (f.id === 'f-aj') { escribir('radar-ajustes', { ...leer('radar-ajustes', {}), token: f.t.value.trim() }); cerrar(); await traerCuentas(); pintar(); toast(estadoC === 'sin-token' ? 'Esa clave no vale' : 'Guardado'); }
    if (f.id === 'f-clave') { escribir('reventa-clave', f.k.value.trim()); await traerCuentas(); if (estadoC !== 'ok') { localStorage.removeItem('reventa-clave'); toast('Esa clave no abre tus cuentas'); } pintar(); }
  } finally { if (bt) bt.disabled = false; }
});
async function cargar() {
  const g = n => fetch(DATOS + n + '?t=' + Math.floor(Date.now() / 6e4), { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
  const cu = traerCuentas(); const [c, p] = await Promise.all([g('chollos.json'), g('productos.json')]); if (c) CH = c; if (p) PR = p; if (!c || !p) toast('No se han podido cargar los datos nuevos');
  if (!$('#hoja').open) ruta(); await cu; if (!$('#hoja').open) pintar();
}
addEventListener('hashchange', () => { cerrar(); ruta(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - (CH.ms || 0) > 9e5 && sec !== 'calcular') cargar(); });
document.addEventListener('error', e => { if (e.target.tagName === 'IMG') e.target.classList.contains('grande') ? e.target.remove() : e.target.src = 'icono.svg'; }, true);
pintar(); cargar();
