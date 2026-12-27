"""Radar de reventa: una pasada. Busca anuncios nuevos, sigue los que hay, estudia y publica.

Guarda en reventa/datos/: estado.json (memoria del bot), productos.json y chollos.json (lo que lee la web).
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import urllib.parse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.dirname(AQUI)]
import analisis
import catalogo
import config
import estudio as E
import filtros
import milanuncios
import wallapop

DATOS = os.path.join(AQUI, 'datos')
WEB = 'https://gulkysimba24.github.io/radar-chollos/reventa/'
MAX_POR_PRODUCTO = 260       # anuncios seguidos a la vez de cada modelo; si se llenara de viejos, no se verían los que vuelan
REVISAR = int(os.environ.get('REVISAR', 700))
DIAS_SEGUIR, DIAS_ESTUDIO = 30, 75
AVISOS_DIA, SILENCIO = 10, (0, 8)
ahora = int(time.time() * 1000)
RAPIDO = '--rapido' in sys.argv         # pasada corta entre dos completas: solo lo más nuevo
MA_PASADA = 16                          # búsquedas de Milanuncios por pasada, por turnos


def cargar(n, d):
    try:
        with open(os.path.join(DATOS, n), encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def guardar(n, x):
    os.makedirs(DATOS, exist_ok=True)
    with open(os.path.join(DATOS, n), 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, separators=(',', ':'))


def usa_cap(m):
    return catalogo.FAMILIAS[m['fam']]['cap'] and not m['id'].startswith('quest')


def clasificado(tit, desc, tienda, p):
    m, clase, fallos, cap, motivo = filtros.clasificar(tit, desc, tienda)
    if not m:
        return None
    if clase in ('limpio', 'extras', 'facil', 'nuevo') and not m['min'] * .6 <= p <= m['max'] * 1.3:
        clase, motivo = 'dudoso', 'precio que no cuadra con ese modelo'
    return {'m': m['id'], 'cap': (cap if cap != '?' else None) if usa_cap(m) else None, 'c': clase, 'mo': motivo, 'ff': fallos}


def repasar(est):
    """Si han cambiado los filtros, se vuelve a leer todo lo guardado con las reglas nuevas."""
    import hashlib
    v = hashlib.sha256(b''.join(open(os.path.join(AQUI, f), 'rb').read() for f in ('filtros.py', 'catalogo.py'))).hexdigest()[:12]
    if est.get('reglas') == v:
        return
    def otra(x):
        k = clasificado(x['t'], x['de'], x.get('ti'), x['p']) if 'de' in x else None
        if k:
            if x.get('est') in ('has_given_it_all', 'un_opened', 'unopened') and k['c'] == 'limpio':
                k['c'] = 'roto' if x['est'] == 'has_given_it_all' else 'nuevo'
            x.update(k)
        return bool(k)
    est['seguidos'] = {i: x for i, x in est['seguidos'].items() if otra(x)}
    est['sueltos'] = {i: x for i, x in est.get('sueltos', {}).items() if otra(x)}
    est['cerrados'] = [x for x in est['cerrados'] if otra(x)]
    est['reglas'] = v
    print('filtros nuevos: repasado todo, quedan', len(est['seguidos']), 'seguidos')


def rumbo(lat, lng):
    """Hacia dónde queda desde casa, en grados (0 = norte, 90 = este). Para pintarlo en el radar."""
    if lat is None or lng is None:
        return None
    a1, o1, a2, o2 = map(math.radians, (*config.ORIGEN, lat, lng))
    y, x = math.sin(o2 - o1) * math.cos(a2), math.cos(a1) * math.sin(a2) - math.sin(a1) * math.cos(a2) * math.cos(o2 - o1)
    return round(math.degrees(math.atan2(y, x))) % 360


def cercanos(est, prods):
    """Lo que hay a la venta cerca de casa, para el radar de la web. No son recomendaciones: solo se compara con lo que suelen pedir."""
    try:
        pueblos = json.load(open(os.path.join(os.path.dirname(AQUI), 'municipios.json')))
    except Exception:
        pueblos = {}
    out = []
    for a in list(est['seguidos'].values()) + list(est['sueltos'].values()):
        if a['c'] not in ('limpio', 'extras', 'facil') or a.get('res') or a.get('km') is None or a['km'] > 60 or a['pub'] < ahora - 14 * E.DIA:
            continue
        b = a.get('b')
        if b is None and pueblos.get(a.get('z')):
            b = rumbo(*pueblos[a['z']])
        p = prods.get(clave(a)) or {}
        ref = p.get('venta') or (p.get('prov') or {}).get('media') or (p.get('prov') or {}).get('venta')
        if b is None or not ref or catalogo.FAMILIAS[catalogo.MODELOS[a['m']]['fam']].get('veto') or a['p'] < .4 * ref:
            continue
        out.append({'id': a['id'], 'prod': p['id'], 'fam': p['fam'], 'nombre': p['nombre'], 'cap': p.get('cap'), 't': a['t'], 'p': a['p'], 'km': a['km'], 'b': b, 'z': a['z'], 'pub': a['pub'],
                    'foto': a.get('foto', ''), 'url': a['url'], 'r': round(a['p'] / ref, 2), 'c': a['c'], 'mo': a['mo'], 'ff': a['ff'] + (['mando'] if filtros.sin_mando(a) else []), 'sm': filtros.sin_mando(a)})
    return sorted(out, key=lambda x: x['r'])[:260]


def preparar(it):
    try:
        p = float(it['price']['amount'])
    except (KeyError, TypeError, ValueError):
        return None
    loc, sh = it.get('location') or {}, it.get('shipping') or {}
    tit, desc = it.get('title') or '', it.get('description') or ''
    tienda = wallapop.flag(it.get('is_top_profile')) or wallapop.flag(it.get('is_refurbished')) or wallapop.flag(it.get('has_warranty'))
    k = clasificado(tit, desc, tienda, p)
    if not k:
        return None
    fotos = [((x.get('urls') or {}).get('medium') or '') for x in (it.get('images') or [])[:1]]
    return {'id': it['id'], **k, 'de': desc[:900], 'ti': tienda,
            'p': p, 'p0': p, 'pub': int(it.get('created_at') or ahora), 'vis': ahora, 'rev': ahora, 'z': loc.get('city'),
            'km': analisis.km(loc.get('latitude'), loc.get('longitude')), 'b': rumbo(loc.get('latitude'), loc.get('longitude')), 'u': it.get('user_id'),
            'envio': bool(sh.get('user_allows_shipping', sh.get('item_is_shippable'))), 't': tit[:120], 'foto': fotos[0] if fotos else '',
            'url': it.get('url') or f"https://es.wallapop.com/item/{it.get('web_slug')}", 'res': wallapop.flag(it.get('reserved'))}


def deja_entrar():
    """Wallapop rechaza muchas pasadas (403). Se prueba una vez: si dice que no, esta pasada no se insiste."""
    code, _ = wallapop._get(wallapop.API + '/search?source=search_box&keywords=ipad&latitude=40.2842&longitude=-3.7942&order_by=newest')
    print('Wallapop responde', code)
    return code == 200


def buscar(est, wp):
    """Lo más nuevo de cada producto en toda España; la primera vez, varias páginas para arrancar con datos."""
    primera = not est['seguidos']
    consultas, con = [], {catalogo.MODELOS[x['m']]['fam'] for x in est['seguidos'].values() if x['m'] in catalogo.MODELOS}
    for k, f in catalogo.FAMILIAS.items():
        for q in f['busca']:
            consultas.append((q, 5 if primera or k not in con and not RAPIDO else 1 if RAPIDO else 2, 700, 'newest'))
    # cerca de casa también, para no perder ningún chollo que se pueda recoger en mano (por turnos)
    todas = [q for f in catalogo.FAMILIAS.values() for q in f['busca']]
    k = est.get('turno', 0)
    consultas += [(todas[(k + i) % len(todas)], 1, 30, 'newest') for i in range(14)]
    est['turno'] = (k + MA_PASADA) % len(todas)

    def uno(c):
        time.sleep(random.random())
        return wallapop.buscar(c[0], c[1], radio_km=c[2], orden=c[3], precio_max=1300, precio_min=18, categoria=None)
    with ThreadPoolExecutor(2) as ex:
        res = [x for l in ex.map(uno, consultas) for x in l] if wp else []
    ma = []
    for q in [todas[(k + i) % len(todas)] for i in range(MA_PASADA)]:
        try:
            code, j = milanuncios._get(milanuncios.API + '?' + urllib.parse.urlencode({'text': q, 'province': 28, 'sort': 'date', 'limit': 60, 'offset': 0}))
            ads = (j.get('ads') or []) if isinstance(j, dict) else []
            ma += [milanuncios.a_item(ad) for ad in ads if ad.get('transaction', 'supply') == 'supply']
            if code != 200:
                print('aviso: Milanuncios respondió', code, file=sys.stderr)
                break
            time.sleep(0.8)
        except Exception as e:
            print('aviso: Milanuncios', q, e, file=sys.stderr)
    unicos = {x['id']: x for x in res + ma if x.get('id')}
    print(f'{len(consultas)} búsquedas, {len(res)} de Wallapop, {len(ma)} de Milanuncios, {len(unicos)} distintos')
    if res:
        x = res[0]
        print('campos:', sorted(x), 'envío:', x.get('shipping'))
    return list(unicos.values())


def revisar(est):
    """Mira si los anuncios seguidos se han vendido. Solo «vendido» confirmado cuenta para los precios."""
    S = est['seguidos']
    lote = [i for i, x in sorted(S.items(), key=lambda kv: kv[1]['rev']) if ahora - x['rev'] > int(os.environ.get('MINUTOS', 60)) * 60000][:REVISAR]
    with ThreadPoolExecutor(4) as ex:
        dets = list(ex.map(lambda i: (i, wallapop.detalle(i)), lote))
    n = defaultdict(int)
    if dets and sum(d == 'error' for _, d in dets) > len(dets) * .5:
        print('aviso: demasiados errores al revisar; esta pasada no se toca nada')
        return

    def cerrar(i, como, fin):
        x = S.pop(i)
        x.update(como=como, fin=max(min(fin, ahora), x['vis']))
        for k in ('foto', 'rev', 'envio', 'res'):
            x.pop(k, None)
        est['cerrados'].append(x)
        n[como] += 1
    for i, d in dets:
        x = S[i]
        if d == 'error':
            n['error'] += 1
            continue
        if d is None:
            cerrar(i, 'retirado', (x['rev'] + ahora) // 2)
            continue
        p = ((d.get('price') or {}).get('cash') or {}).get('amount')
        if p:
            x['p'] = float(p)
        cond = ((d.get('type_attributes') or {}).get('condition') or {}).get('value')
        if cond and not x.get('est'):
            x['est'] = cond
            if x['c'] == 'limpio' and cond in ('has_given_it_all', 'un_opened', 'unopened'):
                x['c'] = 'roto' if cond == 'has_given_it_all' else 'nuevo'
        if wallapop.flag(d.get('sold')):
            md = d.get('modified_date') or ahora / 1000
            cerrar(i, 'vendido', int(md if md > 1e12 else md * 1000))
        elif ahora - x['pub'] > DIAS_SEGUIR * E.DIA:
            cerrar(i, 'no', ahora)
        else:
            x['rev'], x['res'] = ahora, wallapop.flag(d.get('reserved'))
    est['cerrados'] = [x for x in est['cerrados'] if x['fin'] > ahora - DIAS_ESTUDIO * E.DIA]
    print('revisados', len(lote), dict(n))


def clave(x):
    return x['m'] + ('|' + x['cap'] if x.get('cap') else '')


def tienda():
    """Precios de CeX (los refresca cex.py una vez al día). Con más de 10 días no se usan."""
    try:
        j = json.load(open(os.path.join(AQUI, 'cex.json')))
        return j['precios'] if ahora - j['ms'] < 10 * E.DIA else {}
    except Exception:
        return {}


def estudiar(est):
    ce, ac = defaultdict(list), defaultdict(list)
    for x in est['cerrados']:
        ce[clave(x)].append(x)
    for x in est['seguidos'].values():
        ac[clave(x)].append(x)
    prods, cex = {}, tienda()
    for k in set(ce) | set(ac) | {k for k in cex if ':' not in k}:
        mid, _, cap = k.partition('|')
        m = catalogo.MODELOS.get(mid)
        if not m:
            continue
        fam = catalogo.FAMILIAS[m['fam']]
        if usa_cap(m) and not cap:
            continue                              # sin saber la capacidad no se puede comparar
        prods[k] = E.producto(m, cap or None, fam, ce[k], ac[k], ahora, cex.get(k) or cex.get(m['id']))
        con_foto = [x['foto'] for x in ac[k] if x['c'] == 'limpio' and x.get('foto')]
        prods[k]['foto'] = con_foto[len(con_foto) // 2] if con_foto else ''
        if fam.get('veto') and prods[k].get('venta'):
            prods[k]['fiab'] = 'poca'
    return prods


def valorar(a, prods):
    """¿Es chollo? Devuelve la ficha para la web o None."""
    if a['c'] not in ('limpio', 'extras', 'facil') or a.get('res'):
        return None
    m = catalogo.MODELOS[a['m']]
    fam = catalogo.FAMILIAS[m['fam']]
    k, nota = clave(a), ''
    if usa_cap(m) and not a.get('cap'):          # no dice la capacidad: se calcula con la más barata y se avisa
        op = [p for p in prods.values() if p['modelo'] == a['m'] and p.get('venta')]
        if not op:
            return None
        pr = min(op, key=lambda p: p['venta'])
        nota = f"No dice la capacidad: calculado como {pr['cap']}. Pregúntala."
    else:
        pr = prods.get(k)
    if not pr or not pr.get('venta') or fam.get('veto'):
        return None
    traer, como = E.coste_compra(a, fam)
    if traer is None:
        return None
    arreglo = sum(fam['arreglo'].get(f, 20) for f in a['ff'])
    neta = pr['venta'] * E.REGATEO
    maxp = E.maximo(neta, traer + arreglo)
    if a['p'] > maxp * 1.10 or maxp < 15:
        return None
    paga = min(a['p'], maxp)
    ben = neta - traer - arreglo - paga
    riesgo = a['p'] < .55 * pr['media']
    return {'id': a['id'], 'prod': pr['id'], 'nombre': pr['nombre'], 'cap': pr['cap'], 'fam': m['fam'], 'titulo': a['t'], 'foto': a['foto'], 'url': a['url'],
            'p': a['p'], 'p0': a['p0'], 'max': maxp, 'oferta': int(min(a['p'] * .9, maxp) // 5 * 5) if a['p'] > 40 else int(min(a['p'] * .9, maxp)), 'venta': pr['venta'], 'traer': round(traer, 1), 'como': como, 'arreglo': arreglo, 'fallos': a['ff'],
            'ben': round(ben), 'dias': pr['dias'], 'eur_dia': round(ben / (pr['dias'] + 1), 2), 'km': a['km'], 'z': a['z'], 'pub': a['pub'],
            'tipo': 'sospecha' if riesgo else 'regatear' if a['p'] > maxp else 'chollo', 'fiab': pr['fiab'], 'ventas': pr['ventas'],
            'extras': a['mo'] if a['c'] == 'extras' else '', 'nota': nota, 'falsos': bool(fam.get('falsos')), 'caro': paga > E.TOPE}


def avisar(ch, est):
    url = os.environ.get('DISCORD_REVENTA', '').strip()
    hora = datetime.now(ZoneInfo('Europe/Madrid'))
    dia = hora.strftime('%Y-%m-%d')
    av = est.setdefault('avisos', {'dia': dia, 'n': 0, 'ids': []})
    if av['dia'] != dia:
        av.update(dia=dia, n=0)
    if not url:
        print('avisos: falta el secreto DISCORD_REVENTA')
        return
    if SILENCIO[0] <= hora.hour < SILENCIO[1]:
        return
    buenos = [c for c in ch if c['tipo'] == 'chollo' and not c['caro'] and c['fiab'] in ('buena', 'alta') and c['id'] not in av['ids'] and c['pub'] > ahora - 2 * E.DIA]
    for c in buenos[:max(0, min(3, AVISOS_DIA - av['n']))]:
        donde = f"{c['z'] or '?'}, a {c['km']} km" if c['como'] != 'envio' else f"Con envío desde {c['z'] or '?'}"
        lineas = [f"Piden **{c['p']:.0f} €**. Ofrece {c['oferta']} €, máximo {c['max']} €.", f"Se vende por {c['venta']} € en unos {c['dias']:.0f} días.",
                  f"Ganas unos **{c['ben']} €** ({c['eur_dia']:.1f} € al día).", donde]
        lineas += [f"Arreglo: {', '.join(c['fallos'])}, unos {c['arreglo']} €."] if c['fallos'] else []
        lineas += [c['nota']] if c['nota'] else []
        emb = {'title': f"{c['nombre']} {c['cap'] or ''}".strip(), 'url': c['url'], 'description': '\n'.join(lineas), 'color': 0x1F6FEB}
        if c['foto']:
            emb['thumbnail'] = {'url': c['foto']}
        r = subprocess.run(['curl', '-s', '-m', '20', '-o', '/dev/null', '-w', '%{http_code}', '-H', 'Content-Type: application/json', '-d',
                            json.dumps({'embeds': [emb], 'content': f"[Ver en tu radar]({WEB}#{c['id']})"}), url], capture_output=True, text=True).stdout
        if r.startswith('2'):
            av['n'] += 1
            av['ids'] = (av['ids'] + [c['id']])[-400:]
        else:
            print('aviso: Discord respondió', r, file=sys.stderr)


def main():
    est = cargar('estado.json', {'seguidos': {}, 'cerrados': [], 'inicio': ahora})
    repasar(est)
    S, cerr = est['seguidos'], {x['id'] for x in est['cerrados']}
    primera = not S
    pas = est.setdefault('pasadas', [])
    if RAPIDO:                                    # si Wallapop ha dicho que no en la completa, aquí no se vuelve a llamar
        wp = bool(pas and pas[-1][1] and ahora - pas[-1][0] < 9 * 60000) and deja_entrar()
    else:
        wp = deja_entrar()
    pas.append([ahora, int(wp)])
    est['pasadas'] = est['pasadas'][-200:]
    hoy = datetime.now(ZoneInfo('Europe/Madrid')).strftime('%Y-%m-%d')
    ac = est.setdefault('acceso', {}).setdefault(hoy, [0, 0])   # pasadas del día y cuántas ha dejado Wallapop
    ac[0], ac[1] = ac[0] + 1, ac[1] + int(wp)
    items = buscar(est, wp)
    cuenta, clases = defaultdict(int), defaultdict(int)
    sueltos = est.setdefault('sueltos', {})       # posibles chollos que no hace falta seguir para el estudio
    for x in S.values():
        cuenta[clave(x)] += 1
    for it in items:
        a = preparar(it)
        if not a:
            clases['otro'] += 1
            continue
        clases[a['c']] += 1
        if a['id'] in S:
            v = S[a['id']]
            v.update(p=a['p'], res=a['res'], b=a['b'], c=a['c'] if not v.get('est') else v['c'], mo=a['mo'], ff=a['ff'], m=a['m'], cap=a['cap'], de=a['de'], ti=a['ti'], envio=a['envio'])
            continue
        if a['id'].startswith('ma-'):              # Milanuncios no dice si algo se ha vendido: sirve para comprar, no para el estudio
            if a['c'] in ('limpio', 'extras', 'facil'):
                sueltos[a['id']] = a
            continue
        if a['id'] in cerr or ahora - a['pub'] > 25 * E.DIA or a['c'] in ('accesorio', 'busco'):
            continue
        interesa = a['c'] in ('limpio', 'extras', 'facil')
        if cuenta[clave(a)] < MAX_POR_PRODUCTO * (1 if interesa else .3):
            S[a['id']] = a
            cuenta[clave(a)] += 1
        elif interesa:
            sueltos[a['id']] = a
    vistos = [a for a in map(preparar, items) if a]
    print('clases', dict(clases), '· seguidos', len(S))
    if wp and not primera and not RAPIDO:
        revisar(est)
    prods = estudiar(est)
    if wp and hoy not in est.setdefault('historia', {}):          # foto diaria de lo que se pide, para ver si suben o bajan los precios
        est['historia'][hoy] = {k: [p['activos'], p['pedido'], p['ventas']] for k, p in prods.items() if p.get('pedido')}
        est['historia'] = dict(sorted(est['historia'].items())[-75:])
    ch = [c for a in list(S.values()) + list(sueltos.values()) if a['pub'] > ahora - 12 * E.DIA for c in [valorar(a, prods)] if c]
    ch.sort(key=lambda c: ({'chollo': 0, 'regatear': 1, 'sospecha': 2}[c['tipo']], -c['eur_dia']))
    # los sueltos solo se guardan si son chollo y tienen menos de 3 días; se comprueba que sigan a la venta
    vivos = {c['id'] for c in ch}
    for i in [i for i, a in sueltos.items() if (i not in vivos and (a.get('km') is None or a['km'] > 60)) or a['pub'] < ahora - 3 * E.DIA]:
        if est['cerrados'] and (sueltos[i]['pub'] < ahora - 3 * E.DIA or any('venta' in p for p in prods.values())):
            del sueltos[i]
    if wp:
        for c in [c for c in ch if c['id'] in sueltos and not c['id'].startswith('ma-')][:40]:
            d = wallapop.detalle(c['id'])
            if d is None or (isinstance(d, dict) and (wallapop.flag(d.get('sold')) or wallapop.flag(d.get('reserved')))):
                del sueltos[c['id']]
                ch.remove(c)
    avisar(ch, est)
    ultima = max((x[0] for x in est['pasadas'] if x[1]), default=None)
    guardar('estado.json', est)
    lista = sorted(prods.values(), key=lambda p: (p.get('fiab') in (None, 'estudiando', 'poca'), -(p.get('eur_dia') or 0), -p['ventas']))
    guardar('productos.json', {'ms': ahora, 'ms_wallapop': ultima, 'inicio': est['inicio'], 'tiendas': {k: v for k, v in tienda().items() if ':' in k}, 'seguidos': len(S), 'cerrados': len(est['cerrados']), 'confirmadas': sum(x['como'] == 'vendido' for x in est['cerrados']),
                              'familias': {k: {'nombre': f['nombre'], 'mirar': f['mirar'], 'arreglo': f['arreglo'], 'envio': f['envio'], 'falsos': bool(f.get('falsos')), 'veto': f.get('veto', '')} for k, f in catalogo.FAMILIAS.items()},
                              'reglas': {'tope': E.TOPE, 'min_eur': E.MIN_EUR, 'min_pct': E.MIN_PCT, 'min_ventas': E.MIN_VENTAS, 'regateo': E.REGATEO, 'envio': E.ENVIO, 'km': E.KM_MANO}, 'productos': lista})
    guardar('chollos.json', {'ms': ahora, 'ms_wallapop': ultima, 'chollos': ch[:250]})
    guardar('radar.json', {'ms': ahora, 'cerca': cercanos(est, prods)})
    # muestra para revisar a mano que los filtros aciertan
    muestra = defaultdict(list)
    for x in random.sample(list(S.values()), min(len(S), 900)) or list(sueltos.values()) + vistos:
        if len(muestra[x['c']]) < 40:
            muestra[x['c']].append([x['m'], x.get('cap'), x['p'], x['t'], x['mo']])
    marcas = [re.compile(x) for x in catalogo.MARCA.values()]      # de estas marcas, pero sin modelo reconocido: para ampliar el catálogo
    muestra['sin_reconocer'] = [[x['p'], x['t']] for x in ({'p': (i.get('price') or {}).get('amount'), 't': (i.get('title') or '')[:90]} for i in items) if not catalogo.reconocer(filtros.norm(x['t'])) and any(m.search(filtros.norm(x['t'])) for m in marcas)][:250]
    guardar('muestra.json', muestra)
    print('productos', len(prods), '· con precio', sum('venta' in p for p in prods.values()), '· chollos', len(ch), '· vendidos', sum(x['como'] == 'vendido' for x in est['cerrados']))


if __name__ == '__main__':
    main()
