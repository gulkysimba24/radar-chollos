"""Radar de coches: compara anuncios de España (Wallapop) con Alemania, Bélgica y Polonia.

Una pasada al día en GitHub. Se identifica con su nombre, va despacio, usa solo direcciones que el robots.txt de cada
web permite y, si una web lo rechaza, la deja y lo avisa: no intenta saltarse ningún bloqueo.
Guarda datos.json (anuncios vistos), historico.json (un punto por día y modelo) y resumen.json (lo que enseña la web).
"""
import datetime as dt
import html
import json
import math
import os
import re
import statistics as st
import subprocess
import sys
import time
import urllib.parse as up

AQUI = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(AQUI, 'modelos.json'), encoding='utf8'))
AHORA = dt.datetime.now(dt.timezone.utc)
HOY = AHORA.date().isoformat()
FIN = '2027-05-01'
UA = 'radar-coches/1.0 (uso personal; 1 pasada al dia)'
# Gastos por coche en euros, sin IVA. Estimados: cambiadlos cuando tengáis presupuestos reales
GASTOS = {'Inspección y viaje': 300, 'ITV de importación': 120, 'Tasa DGT y placas': 125, 'Gestoría': 150,
          'Impuesto de circulación': 130, 'Preparación': 300, 'Garantía mecánica': 300, 'Anuncios': 50}
TRANSPORTE = {'DE': 1200, 'BE': 1200, 'PL': 1700}
REGATEO = .95                 # se vende ~5 % por debajo de lo que se pide
MIN_NETO = 800
PCT = [100, 84, 67, 56, 47, 39, 34, 28, 24, 19, 17, 13, 10]   # Orden HAC/1501/2025, anexo IV
MALO = re.compile(r'unfall(?!frei)|defekt|bastler|motorschaden|getriebeschaden|ersatzteil|schlachtfest|averiad|accidentad|siniestr|para piezas|'
                  r'despiece|volante (ingl|a la der)|no arranca|culata|motor roto|uszkodzon|powypadk|anglik|schade\b|voor onderdelen|'
                  r'übernahme|cesja|\bsuche\b|alquiler|busco|compro\b|renting', re.I)
EXTRAS = {k: re.compile(v, re.I) for k, v in {
    'Techo panorámico': r'\bpano|schiebedach|techo (solar|practicable)|open dak|szyberdach', 'Cuero': r'\bleder|cuero|\bleer\b|lederen|sk[oó]r[az]',
    'Faros LED': r'\bled\b|matrix|xenon|xen[oó]n', 'Cuadro digital': r'virtual|digital|active ?info|live cockpit', 'Navegador': r'\bnav',
    'Cámara': r'kamera|c[aá]mara|camera|\brfk\b', 'Crucero adaptativo': r'\bacc\b|adaptive cruise|adaptativo|distronic',
    'Asientos calefactables': r'sitzh|\bshz\b|calefact|verwarmde', 'CarPlay': r'carplay|car play|app[- ]connect',
    'Automático': r'dsg|automat|s[- ]?tronic|steptronic', 'Bola de remolque': r'\bahk\b|anh[aä]ngerk|trekhaak|remolque|\bhak\b'}.items()}
AVISOS = {}


def get(url, *cab):
    o = subprocess.run(['curl', '-sL', '-m', '40', '-w', '\n%{http_code}', '-A', UA, *cab, url], capture_output=True)
    t, _, c = o.stdout.decode('utf8', 'ignore').rpartition('\n')
    time.sleep(1.5)
    return int(c or 0), t


def aviso(web, c):
    AVISOS[web] = f'{web} no ha dejado leer los anuncios (código {c}).'
    print('aviso:', web, c, file=sys.stderr)


def nextdata(t):
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    return json.loads(m[1])['props']['pageProps'] if m else {}


def num(s):
    s = re.sub(r'\D', '', str(s or ''))
    return int(s) if s else None


def anuncio(pais, i, m, titulo, texto, precio, km, ano, cv, sitio, url, pro=None, auto=False, opciones=''):
    t = f'{titulo} {texto}'
    if not (precio and km and ano) or MALO.search(t) or re.search(m['no'], titulo, re.I):
        return None
    if not (m['anos'][0] <= ano <= m['anos'][1] and 5000 <= km <= 220000 and 4000 <= precio <= 60000):
        return None
    if cv and not m['cv'][0] <= cv <= m['cv'][1]:
        return None
    e = [k for k, r in EXTRAS.items() if r.search(t + ' ' + opciones)]
    if auto and 'Automático' not in e:
        e.append('Automático')
    return dict(id=f'{pais}-{i}', m=m['id'], pais=pais, t=titulo.strip()[:90], p=round(precio), km=km, a=ano, cv=cv, z=sitio, u=url, pro=pro, x=e)


def wallapop(m, _, paginas=4):
    u = 'https://api.wallapop.com/api/v3/search?' + up.urlencode(dict(source='search_box', keywords=m['es'][0], category_id=100, latitude=40.2842,
        longitude=-3.7942, order_by='newest', min_year=m['anos'][0], max_year=m['anos'][1], min_sale_price=4000))
    for _ in range(paginas):
        c, t = get(u, '-H', 'X-DeviceOS: 0')
        if c != 200:
            return aviso('Wallapop', c)
        j = json.loads(t)
        for x in j.get('data', {}).get('section', {}).get('payload', {}).get('items', []):
            a, l = x.get('type_attributes') or {}, x.get('location') or {}
            s = f"{a.get('brand', '')} {a.get('model', '')} {a.get('version', '')}"
            if not re.search(m['es'][1], f"{s} {x.get('title', '')}", re.I) or (x.get('reserved') or {}).get('flag'):
                continue
            g = a.get('engine')
            if (m['comb'] == 'g' and g == 'Gasoil') or (m['comb'] == 'd' and g == 'Gasoline'):
                continue
            yield anuncio('ES', x['id'], m, s, f"{x.get('title')} {x.get('description')}", x['price']['amount'], a.get('km'), a.get('year'), a.get('horsepower'),
                          f"{l.get('city')} ({l.get('region2')})", 'https://es.wallapop.com/item/' + x['web_slug'], None, a.get('gearbox') == 'Automatic')
        n = (j.get('meta') or {}).get('next_page')
        if not n:
            return
        u = 'https://api.wallapop.com/api/v3/search?next_page=' + up.quote(n)


FEAT = {'PANORAM': 'Techo panorámico', 'INTERIORMATERIAL_FULL_LEATHER': 'Cuero', 'INTERIORMATERIAL_LEATHER': 'Cuero', 'HEADLIGHTSTYPE_LED': 'Faros LED', 'DIGITAL_COCKPIT': 'Cuadro digital',
        'NAVIGATION': 'Navegador', 'CAMERA': 'Cámara', 'CRUISECONTROL_ADAPTIVE': 'Crucero adaptativo', 'SEATS_HEATED': 'Asientos calefactables', 'APPLE_CARPLAY': 'CarPlay',
        'TRANSMISSION_AUTO': 'Automático', 'TRAILER': 'Bola de remolque'}


def instamotion(m, _, paginas=4):
    """Concesionarios alemanes, con CO2, extras y si el IVA es desglosable."""
    for n in range(1, paginas + 1):
        c, t = get(f"https://www.instamotion.com/de/autos/{m['im']}?registration-date-from={m['anos'][0]}&registration-date-to={m['anos'][1]}" + (f'&page={n}' if n > 1 else ''))
        if c == 404:
            return
        if c != 200:
            return aviso('Instamotion', c)
        L = (nextdata(t).get('searchResults') or {}).get('items', [])
        for x in L:
            F = ' '.join(x.get('catalog_features') or [])
            f = 'h' if 'HYBRID' in F else 'd' if 'FUELTYPE_DIESEL' in F else 'g'
            if x.get('location_country') != 'COUNTRY_GERMANY' or f != m['comb'] or not re.search(m['re'], x['title'], re.I) or 'DAMAGED' in F:
                continue
            r = anuncio('DE', x['id'], m, x['title'], '', x['price_information']['nice_price_data']['price'], x.get('mileage'), num((x.get('registration_date') or '')[:4]),
                        x.get('power_hp'), 'Alemania', f"https://www.instamotion.com/de/auto/{x['id']}/{x['slug']}", True)
            if r:
                r.update(x=sorted({v for k, v in FEAT.items() if k in F}), co2=(x.get('emission') or {}).get('co2'), iva=bool(x.get('vat_reclaimable')))
                yield r
        if len(L) < 20:
            return


def dosdehands(m, _, paginas=3):
    for n in range(1, paginas + 1):
        c, t = get(f"https://www.2dehands.be/l/auto-s/q/{up.quote_plus(m['be'])}/" + ('' if n == 1 else f'p/{n}/'))
        if c != 200:
            return aviso('2dehands', c)
        L = (nextdata(t).get('searchRequestAndResponse') or {}).get('listings', [])
        for x in L:
            a = {k['key']: k.get('value') for k in x.get('extendedAttributes', []) + x.get('attributes', [])}
            op = ' '.join(v for k in x.get('attributes', []) if k['key'] == 'options' for v in k.get('values', []))
            l = x.get('location') or {}
            if not re.search(m['re'], x['title'], re.I) or {'Benzine': 'g', 'Diesel': 'd'}.get(a.get('fuel'), 'h') != m['comb'] or l.get('abroad'):
                continue
            yield anuncio('BE', x['itemId'], m, x['title'], x.get('description') or '', (x['priceInfo'].get('priceCents') or 0) / 100, num(a.get('mileage')),
                          num(a.get('constructionYear')), None, l.get('cityName'), 'https://www.2dehands.be' + x['vipUrl'], None, a.get('transmission') == 'Automaat', op)
        if len(L) < 25:
            return


def otomoto(m, cambio, paginas=2):
    for n in range(1, paginas + 1):
        q = {'search[filter_float_year:to]': m['anos'][1], 'search[filter_float_engine_power:from]': m['cv'][0], 'search[filter_float_engine_power:to]': m['cv'][1]}
        if n > 1:
            q['page'] = n
        c, t = get(f"https://www.otomoto.pl/osobowe/{m['pl'][0]}/{m['pl'][1]}/od-{m['anos'][0]}?" + up.urlencode(q))
        if c != 200:
            return aviso('Otomoto', c)
        E = []
        for v in (nextdata(t).get('urqlState') or {}).values():
            if 'advertSearch' in (v.get('data') or ''):
                E = json.loads(v['data'])['advertSearch']['edges']
                break
        for e in E:
            x = e['node']
            a, pr = {k['key']: k['value'] for k in x['parameters']}, x['price']['amount']
            s = f"{x['title']} {x.get('shortDescription') or ''} {a.get('version', '').replace('ver-', '').replace('-', ' ')}"
            if {'petrol': 'g', 'diesel': 'd', 'hybrid': 'h'}.get(a.get('fuel_type')) != m['comb'] or not re.search(m['re'], s, re.I) or re.search(m['no'], s, re.I):
                continue
            yield anuncio('PL', x['id'], m, x['title'], s, pr['units'] / (cambio if pr['currencyCode'] == 'PLN' else 1), num(a.get('mileage')), num(a.get('year')),
                          num(a.get('engine_power')), ((x.get('location') or {}).get('city') or {}).get('name'), x['url'],
                          x['seller']['__typename'] == 'ProfessionalSeller', a.get('gearbox') == 'automatic')
        if len(E) < 30:
            return


# ------------------------------------------------------------------ cuentas
def resolver(A, b):
    n = len(b)
    Q = [r[:] + [v] for r, v in zip(A, b)]
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(Q[r][i]))
        Q[i], Q[k] = Q[k], Q[i]
        for r in range(n):
            if r != i:
                f = Q[r][i] / Q[i][i]
                Q[r] = [a - f * c for a, c in zip(Q[r], Q[i])]
    return [Q[i][n] / Q[i][i] for i in range(n)]


def precio_espana(L):
    """Precio pedido en España según año y km, aprendido de los anuncios. (función, nº usados, error típico %) o None."""
    L = [(x['a'] - 2018, x['km'] / 1e5, math.log(x['p'])) for x in L]
    if len(L) < 12:
        return None
    med = st.median(z for *_, z in L)
    L = [l for l in L if abs(l[2] - med) < .6]
    for _ in range(4):
        X = [(1, a, k) for a, k, _ in L]
        A = [[sum(r[i] * r[j] for r in X) + (.3 if i == j and i else 0) for j in range(3)] for i in range(3)]
        c = resolver(A, [sum(r[i] * l[2] for r, l in zip(X, L)) for i in range(3)])
        res = [l[2] - sum(u * v for u, v in zip(c, r)) for r, l in zip(X, L)]
        L2 = [l for l, e in zip(L, res) if abs(e) < .22]
        if len(L2) == len(L) or len(L2) < 12:
            break
        L = L2
    if c[2] > 0 or c[1] < 0:              # muestra rara: se usa una depreciación típica (7 % por año, 25 % cada 100.000 km)
        c = [st.median(p - .07 * a + .28 * k for a, k, p in L), .07, -.28]
        res = [p - c[0] - .07 * a + .28 * k for a, k, p in L]
    # Fuera de los años y km que se han visto no se inventa un precio más alto: se usa el borde de la muestra
    ks, as_ = sorted(k for _, k, _ in L), sorted(a for a, *_ in L)
    k0, a1 = ks[len(ks) // 10], as_[-1 - len(as_) // 10]
    return (lambda a, km: math.exp(c[0] + c[1] * min(a - 2018, a1) + c[2] * max(km / 1e5, k0))), len(L), round(st.median(abs(e) for e in res) * 100, 1)


def cuentas(m, x, pedido_es):
    edad = max(0, AHORA.year + AHORA.month / 12 - (x['a'] + .5))
    co2 = x.get('co2')
    tipo = m['iedmt'] if not co2 else 0 if co2 <= 120 else .0475 if co2 < 160 else .0975 if co2 < 200 else .1475
    matr = m['tabla'] * PCT[min(12, int(edad))] / 100 / (1.21 + tipo) * tipo
    g, v = sum(GASTOS.values()) + TRANSPORTE[x['pais']] + matr, pedido_es * REGATEO
    if x.get('iva'):                      # IVA desglosable: se compra sin IVA alemán y se vende con el 21 % sobre todo el precio
        neto, iva, tope = v / 1.21 - x['p'] / 1.19 - g, v - v / 1.21, (v / 1.21 - g - MIN_NETO) * 1.19
    else:                                 # régimen de margen (REBU)
        iva = max(0, v - x['p']) * 21 / 121
        neto, tope = v - x['p'] - iva - g, v - (g + MIN_NETO) * 1.21
    return dict(venta=round(v), gastos=round(g), matr=round(matr), tipo=tipo, ivaes=round(iva), neto=round(neto), max=round(tope))


def leer(n, d):
    try:
        return json.load(open(os.path.join(AQUI, n), encoding='utf8'))
    except (OSError, ValueError):
        return d


def guardar(n, o):
    with open(os.path.join(AQUI, n), 'w', encoding='utf8') as f:
        json.dump(o, f, ensure_ascii=False, separators=(',', ':'))


def main(leer_webs=True):
    if HOY >= FIN:
        return print('El radar terminaba en abril de 2027. Cambia FIN para seguir.')
    datos, hist = leer('datos.json', {}), leer('historico.json', [])
    _, t = get('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml')
    c = re.search(r"PLN' rate='([\d.]+)", t)
    cambio, vivos = float(c[1]) if c else 4.4, {}
    for f, web in () if not leer_webs else ((wallapop, 'Wallapop'), (instamotion, 'Instamotion'), (dosdehands, '2dehands'), (otomoto, 'Otomoto')):
        for m in M:
            if web in AVISOS:             # si una web rechaza al radar, no se insiste
                break
            try:
                vivos.update({x['id']: x for x in f(m, cambio) if x})
            except Exception as e:
                print('error', web, m['id'], type(e).__name__, e, file=sys.stderr)
                AVISOS['lectura'] = f'{web} ha cambiado su página y no se ha leído entera.'
    for i, x in vivos.items():
        v = datos.get(i) or {}
        datos[i] = {**x, 'p0': v.get('p0', x['p']), 'ini': v.get('ini', HOY), 'fin': HOY}
    # Anuncios españoles que ya no salen: ¿se han vendido?
    pend = [i for i, x in sorted(datos.items(), key=lambda kv: kv[1].get('rev', '')) if x['pais'] == 'ES' and not x.get('cerrado') and x['fin'] < HOY]
    for i in pend[:100] if 'Wallapop' not in AVISOS else []:
        c, t = get('https://api.wallapop.com/api/v3/items/' + i[3:], '-H', 'X-DeviceOS: 0')
        x = datos[i]
        x['rev'] = HOY
        if c in (404, 410):
            x['cerrado'] = HOY
        elif c == 200:
            s = json.loads(t).get('sold')
            x['cerrado' if (s.get('flag') if isinstance(s, dict) else s) else 'fin'] = HOY
    dia = lambda n: (AHORA.date() - dt.timedelta(days=n)).isoformat()
    datos = {i: x for i, x in datos.items() if x['fin'] >= dia(150)}

    if 'Wallapop' in AVISOS:              # sin datos nuevos de España se usan los últimos, diciendo de cuándo son
        u = max((x['fin'] for x in datos.values() if x['pais'] == 'ES'), default='')
        AVISOS['Wallapop'] = f"Wallapop no deja leer anuncios desde GitHub. Los precios de España son del {'/'.join(reversed(u.split('-')))}."
    filas, ops = [], []
    for m in M:
        D = {p: [x for x in datos.values() if x['m'] == m['id'] and x['pais'] == p and x['fin'] >= dia(45 if p == 'ES' and 'Wallapop' in AVISOS else 3) and not x.get('cerrado')] for p in ('ES', 'DE', 'BE', 'PL')}
        f, R = dict(id=m['id'], nombre=m['nombre'], anos=m['anos'], paises={}), precio_espana(D['ES'])
        if D['ES']:
            f['es'] = dict(n=len(D['ES']), mediana=round(st.median(x['p'] for x in D['ES'])), km=round(st.median(x['km'] for x in D['ES'])),
                           min=min(x['p'] for x in D['ES']), max=max(x['p'] for x in D['ES']))
            cer = [x for x in datos.values() if x['m'] == m['id'] and x.get('cerrado')]
            if len(cer) >= 5:
                f['es'].update(cerrados=len(cer), dias=round(st.median((dt.date.fromisoformat(x['cerrado']) - dt.date.fromisoformat(x['ini'])).days for x in cer)))
        if R:
            pred, nr, err = R
            ano = round(sum(m['anos']) / 2)
            conf = 'alta' if nr >= 40 and err < 7 else 'media' if nr >= 20 else 'baja'
            f['ref'] = dict(ano=ano, km=100000, precio=round(pred(ano, 100000)), n=nr, error=err, conf=conf)
            for p in ('DE', 'BE', 'PL'):
                L = D[p]
                if len(L) < 4:
                    continue
                q = [x['p'] / pred(x['a'], x['km']) - 1 for x in L]
                med = st.median(q)
                f['paises'][p] = dict(n=len(L), dif=round(med * 100, 1), mediana=round(st.median(x['p'] for x in L)))
                for x, d in zip(L, q):
                    k = cuentas(m, x, pred(x['a'], x['km']))
                    if k['neto'] <= 0:
                        continue
                    par = sorted(D['ES'], key=lambda e: abs(e['a'] - x['a']) * 15000 + abs(e['km'] - x['km']) - 3000 * len(set(e['x']) & set(x['x'])))[:3]
                    k['peor'] = cuentas(m, x, min([pred(x['a'], x['km'])] + [e['p'] for e in par]))['neto']   # igualando al parecido más barato
                    ops.append({**{z: x[z] for z in ('id', 'm', 'pais', 't', 'p', 'p0', 'km', 'a', 'cv', 'z', 'u', 'pro', 'x', 'ini')}, 'co2': x.get('co2'), 'iva': x.get('iva'), **k, 'dif': round(d * 100), 'conf': conf,
                                'raro': d < -.38 or d < med - .22, 'par': [{z: e[z] for z in ('t', 'p', 'km', 'a', 'z', 'u', 'x')} for e in par]})
        filas.append(f)
        hist = [h for h in hist if (h['f'], h['m']) != (HOY, m['id'])] + [dict(f=HOY, m=m['id'], es=f.get('ref', {}).get('precio'), **{p.lower(): v['dif'] for p, v in f['paises'].items()})]
    ops.sort(key=lambda o: (o['raro'], o['conf'] == 'baja', -o['peor']))
    ops = [o for p in ('DE', 'BE', 'PL') for o in [o for o in ops if o['pais'] == p][:25]]
    guardar('datos.json', datos)
    guardar('historico.json', hist)
    guardar('resumen.json', dict(fecha=AHORA.isoformat(timespec='minutes'), cambio=cambio, anuncios={p: sum(x['pais'] == p and x['fin'] == HOY for x in datos.values()) for p in ('ES', 'DE', 'BE', 'PL')},
                                 gastos=GASTOS, transporte=TRANSPORTE, regateo=REGATEO, minimo=MIN_NETO, pct=PCT, modelos=filas, ops=ops, avisos=list(AVISOS.values()), dias=len({h['f'] for h in hist})))
    print(HOY, len(vivos), 'anuncios ·', sum(o['neto'] >= MIN_NETO and not o['raro'] and o['conf'] != 'baja' and o['peor'] > 0 for o in ops), 'posibles oportunidades ·', AVISOS)


if __name__ == '__main__':
    main('--sin-leer' not in sys.argv)
