"""Convierte los anuncios recogidos en precios, beneficios y oportunidades (resumen.json y estudio.json)."""
import datetime as dt
import json
import math
import os
import re
import statistics as st

from universo import U

try:
    import modelo
except ImportError:                                     # sin sklearn se sigue con la cuenta sencilla
    modelo = None

AQUI = os.path.dirname(os.path.abspath(__file__))
HOY = dt.datetime.now(dt.timezone.utc)
GASTOS = {'ITV de importación': 150, 'COC o ficha reducida': 80, 'Tasa 1.1 de la DGT': 99.77, 'Placas de matrícula': 30, 'Gestoría': 200, 'Impuesto de circulación': 130, 'Tasa 1.5 de la DGT': 55.70, 'Preparación': 300, 'Garantía mecánica': 300, 'Anuncios': 50}
# traerlo: o va uno de los dos a por él, o camión y perito. Nunca las dos cosas.
TRAER = {'ir': {'DE': {'Vuelo': 100, 'Gasolina': 300, 'Peajes': 100, 'Hotel, una noche': 50, 'Matrículas de exportación con seguro': 200, 'Tren o taxi': 50},
                'BE': {'Vuelo': 80, 'Gasolina': 230, 'Peajes': 90, 'Hotel, una noche': 50, 'Matrículas de exportación con seguro': 150, 'Tren o taxi': 50},
                'PL': {'Vuelo': 100, 'Gasolina': 420, 'Peajes': 130, 'Hotel, dos noches': 100, 'Matrículas de exportación con seguro': 150, 'Tren o taxi': 50}},
         'camion': {'DE': {'Camión': 1200, 'Perito que lo revisa allí': 300}, 'BE': {'Camión': 1200, 'Perito que lo revisa allí': 300}, 'PL': {'Camión': 1700, 'Perito que lo revisa allí': 300}}}
TRANSPORTE = {p: sum(v.values()) for p, v in TRAER['ir'].items()}
REGATEO, MIN_NETO = .95, 800
PCT = [100, 84, 67, 56, 47, 39, 34, 28, 24, 19, 17, 13, 10]            # Orden HAC/1501/2025, anexo IV
CORTES = [0, 100, 125, 145, 170, 215, 265, 330, 999]
COMB = {'g': 'gasolina', 'd': 'diésel', 'h': 'híbrido', 'p': 'enchufable', 'e': 'eléctrico'}


def leer(n, d):
    try:
        return json.load(open(os.path.join(AQUI, n), encoding='utf8'))
    except (OSError, ValueError):
        return d


def guardar(n, o):
    t = json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(AQUI, n), 'w', encoding='utf8') as f:
        f.write(t)


# primer año de cada generación: no se comparan coches de generaciones distintas, y ese año (mezcla) baja la fiabilidad
GEN = {'golf': [2020], 'polo': [2018], 'tiguan': [2024], 'passat': [2024], 'a1': [2019], 'a3': [2020], 'a5': [2017, 2024], 'q2': [], 'q3': [2019, 2025], 'q5': [2017, 2025], 'serie1': [2020, 2025], 'serie3': [2019], 'serie4': [2021],
       'x1': [2023], 'x3': [2018, 2025], 'clasea': [2018], 'clasec': [2021], 'gla': [2020], 'glc': [2023], 'mini': [2024], 'countryman': [2017, 2024], 'leon': [2020], 'ibiza': [2017], 'octavia': [2020], 'superb': [2024], 'kodiaq': [2024],
       'corolla': [2019], 'chr': [2024], 'yaris': [2020], 'tucson': [2021], 'i30': [2017], 'sportage': [2022], 'focus': [2018], 'kuga': [2020], 'astra': [2022], 'qashqai': [2021], 'xc60': [2017]}
TABLAS = leer('tablas.json', {})


def q(xs, p):
    xs = sorted(xs)
    k = p * (len(xs) - 1)
    i = int(k)
    return xs[i] + (xs[min(i + 1, len(xs) - 1)] - xs[i]) * (k - i)


def seg(x):
    """Versiones comparables: mismo modelo, combustible, potencia parecida y carrocería."""
    k = next(i for i in range(len(CORTES) - 1) if CORTES[i] <= x['cv'] < CORTES[i + 1])
    return x['m'], x['f'], k, x.get('b', 0) if x['m'] not in ('mx5', 'mini') else 0, sum(x['a'] >= y for y in GEN.get(x['m'], []))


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


class Precio:
    """Precio pedido en España de una versión según año, km y cambio. Aprende de los anuncios y quita los raros."""

    def __init__(self, L):
        D = [(x['a'] - 2019, x['km'] / 1e5, 1 if x['at'] else 0, math.log(x['p'])) for x in L]
        ini = [st.median(p - .08 * a + .28 * k for a, k, _, p in D), .08, -.28, .04]      # depreciación típica de partida
        c = ini
        for _ in range(5):
            D2 = [d for d in D if abs(d[3] - c[0] - c[1] * d[0] - c[2] * d[1] - c[3] * d[2]) < .25]
            if len(D2) < 8:
                break
            X = [(1, a, k, t) for a, k, t, _ in D2]
            pr = [0, 6, 4, 8]                                                              # empuje hacia lo típico si hay pocos coches
            A = [[sum(r[i] * r[j] for r in X) + (pr[i] if i == j else 0) for j in range(4)] for i in range(4)]
            c2 = resolver(A, [sum(r[i] * d[3] for r, d in zip(X, D2)) + pr[i] * ini[i] for i in range(4)])
            if max(abs(u - v) for u, v in zip(c, c2)) < 1e-4:
                break
            c = c2
        self.c, self.n = c, len(D2)
        e = [abs(d[3] - c[0] - c[1] * d[0] - c[2] * d[1] - c[3] * d[2]) for d in D2] or [.2]
        self.err = round(st.median(e) * 100, 1)
        ks, as_ = [d[1] for d in D2] or [1], [d[0] for d in D2] or [0]
        self.k0, self.a0, self.a1 = q(ks, .05), min(as_), max(as_)
        self.conf = 'alta' if self.n >= 40 and self.err < 8 else 'media' if self.n >= 18 else 'baja'

    def __call__(self, a, km, at):
        c = self.c
        return math.exp(c[0] + c[1] * min(max(a - 2019, self.a0 - 1), self.a1) + c[2] * max(km / 1e5, self.k0) + c[3] * (1 if at else 0))


def tabla(x):
    """Valor de Hacienda más parecido: mismo combustible y potencia, a la venta en el año del coche."""
    T = TABLAS.get(x['m'], [])
    f = {'h': 'gh', 'p': 'ph'}.get(x['f'], x['f'])
    L = [(abs(t[1] - x['cv']) + max(0, t[0] - x['a']) * 20 + max(0, x['a'] - t[0] - 4) * 4, t[3]) for t in T if t[2] in f]
    if not L:
        return 30000
    m = min(d for d, _ in L)
    return st.median(v for d, v in L if d <= m + 4)


def cuentas(x, pedido):
    edad = max(0, HOY.year + HOY.month / 12 - (x['a'] + .5))
    co2 = x.get('co2')
    if x['f'] in ('e', 'p'):
        tipo = 0
    elif co2:
        tipo = 0 if co2 <= 120 else .0475 if co2 < 160 else .0975 if co2 < 200 else .1475
    else:
        tipo = .0975 if x['cv'] >= 215 else 0 if x['f'] == 'h' and x['cv'] < 200 else .0475
    matr = tabla(x) * PCT[min(12, int(edad))] / 100 / (1.21 + tipo) * tipo
    g, v = sum(GASTOS.values()) + TRANSPORTE[x['pais']] + matr, pedido * REGATEO
    if x.get('iva'):
        ext = {'DE': 1.19, 'BE': 1.21, 'PL': 1.23}[x['pais']]
        neto, iva, tope = v / 1.21 - x['p'] / ext - g, v - v / 1.21, (v / 1.21 - g - MIN_NETO) * ext
    else:
        iva = max(0, v - x['p']) * 21 / 121
        neto, tope = v - x['p'] - iva - g, v - (g + MIN_NETO) * 1.21
    return dict(venta=round(v), gastos=round(g), matr=round(matr), tipo=tipo, ivaes=round(iva), neto=round(neto), max=round(tope))


def dias(x):
    try:
        return (HOY.date() - dt.date.fromisoformat(x['pub'])).days
    except (ValueError, KeyError):
        return None


def unicos(L):
    """El mismo coche anunciado en dos webs cuenta una vez."""
    v, out = set(), []
    for x in L:
        k = (x['m'], x['a'], x['km'], x['p']) if x['km'] % 1000 else (x['m'], x['a'], x['km'], x['p'], x['cv'])
        if k not in v:
            v.add(k)
            out.append(x)
    return out


def espana(datos):
    return unicos([x for x in datos.values() if x['pais'] == 'ES' and not re.search(r'palmas|tenerife|canaria|ceuta|melilla|lanzarote|fuerteventura', x['z'], re.I)])


def examina():
    """Cuánto falla al adivinar el precio de coches que no ha visto. Se guarda cada día para ver si mejora."""
    if not modelo:
        return
    L = espana(leer('datos.json', {}))
    e = modelo.examen(L, GEN)
    M = {}
    for x, v in zip(L, e):
        M.setdefault(x['m'], []).append(abs(float(v)))
    a = sorted(abs(float(v)) for v in e)
    h = [x for x in leer('acierto.json', {}).get('dias', []) if x['f'] != HOY.date().isoformat()]
    h.append(dict(f=HOY.date().isoformat(), n=len(L), medio=round(st.median(a) * 100, 1), d10=round(sum(v < .1 for v in a) / len(a) * 100)))
    guardar('acierto.json', dict(dias=h[-200:], m={k: round(st.median(v) * 100, 1) for k, v in M.items()}))
    print('acierto', h[-1])


_CACHE = {}


def mercado(datos):
    if modelo and 'm' not in _CACHE:
        _CACHE['m'] = modelo.Mercado(espana(datos), GEN).aprende(espana(datos))
    return _CACHE.get('m')


def main():
    datos, cfg = leer('datos.json', {}), leer('estado.json', {})
    fotos, danos = leer('fotos.json', {}), leer('danos.json', {})
    hoy = HOY.date()
    reciente = {p: (hoy - dt.timedelta(days=n)).isoformat() for p, n in (('ES', 30), ('DE', 8), ('BE', 8), ('PL', 8))}
    for i, d in danos.items():                                                             # la ficha dice si es familiar; el listado no
        if i in datos and d.get('b'):
            datos[i]['b'] = 1
    # coches.net y Wallapop casi no se dejan leer a diario: valen como referencia más tiempo
    largo = (hoy - dt.timedelta(days=140)).isoformat()
    vivos = [x for x in datos.values() if x['fin'] >= (largo if x['web'] in ('coches.net', 'Wallapop') else reciente[x['pais']]) and not x.get('cerrado') and not (x['pais'] == 'ES' and re.search(r'palmas|tenerife|canaria|ceuta|melilla|lanzarote|fuerteventura', x['z'], re.I))]   # Canarias paga otros impuestos
    G = {}
    for x in unicos(vivos):
        G.setdefault(seg(x), {}).setdefault(x['pais'], []).append(x)
    nom = {u['id']: u['nombre'] for u in U}
    MK, fuera = mercado(datos), [x for x in vivos if x['pais'] != 'ES']
    arb = dict(zip([x['id'] for x in fuera], MK.precio(fuera))) if MK else {}
    ac = leer('acierto.json', {})
    cer = [x for x in datos.values() if x.get('cerrado')]
    modelos, ops = {}, []
    for (m, f, k, b, g), D in G.items():
        E = D.get('ES', [])
        if len(E) < 10:
            continue
        P = Precio(E)
        bien = [x for x in E if .72 < x['p'] / P(x['a'], x['km'], x['at']) < 1.4]           # sin averiados ni precios absurdos
        if len(bien) < 8:
            continue
        cvs = [x['cv'] for x in bien]
        fila = dict(f=COMB[f], cv=[min(cvs), max(cvs)], cvm=round(st.median(cvs)), fam=b, n=len(bien), conf=P.conf, err=P.err, anos=[], paises={})
        for a in sorted({x['a'] for x in bien}):
            L = [x for x in bien if x['a'] == a]
            if len(L) < 3:
                continue
            ps, d = [x['p'] for x in L], [v for v in map(dias, L) if v is not None]
            r = dict(a=a, n=len(L), min=min(ps), baja=round(q(ps, .25)), med=round(st.median(ps)), alta=round(q(ps, .75)), venta=round(st.median(ps) * REGATEO), km=round(st.median(x['km'] for x in L)))
            if d:
                r['dias'] = round(st.median(d))
            for p in ('DE', 'BE', 'PL'):
                F = [x for x in D.get(p, []) if x['a'] == a and x['p'] / P(x['a'], x['km'], x['at']) > .64]
                if len(F) >= 3:
                    z = [x['p'] for x in F]
                    n2 = [cuentas(x, P(x['a'], x['km'], x['at']))['neto'] for x in F]
                    r[p] = dict(n=len(F), min=min(z), med=round(st.median(z)), km=round(st.median(x['km'] for x in F)), neto=round(st.median(n2)), mejor=round(q(n2, .9)))
            fila['anos'].append(r)
        for p in ('DE', 'BE', 'PL'):
            F = D.get(p, [])
            if len(F) < 4:
                continue
            N = []
            vale = {x['id']: float(P(x['a'], x['km'], x['at']) ** (.35 if x['id'] in arb else 1) * arb.get(x['id'], 1) ** .65) for x in F}     # dos maneras de calcularlo, juntas aciertan más
            R = [x['p'] / vale[x['id']] - 1 for x in F]
            md = st.median(R)
            for x, d in zip(F, R):
                pe = float(vale[x['id']])
                c = cuentas(x, pe)
                raro = d < -.36 or d < md - .2
                if not raro:
                    N.append(c['neto'])
                par = sorted(bien, key=lambda e: abs(e['a'] - x['a']) * 18000 + abs(e['km'] - x['km']) + (9000 if e['at'] != x['at'] else 0) - 1500 * len(set(e['x']) & set(x['x'])))[:3]
                c['peor'] = cuentas(x, min([pe] + [e['p'] for e in par]))['neto']
                if c['neto'] < 300 or c['peor'] < -600 or re.search(r'\bGL \d', x['t']):
                    continue
                o = {z: x[z] for z in ('id', 'm', 'pais', 'web', 't', 'p', 'p0', 'km', 'a', 'cv', 'f', 'at', 'z', 'u', 'i', 'x', 'ini', 'pub') if z in x}
                o.update({z: x[z] for z in ('co2', 'iva', 'pro', 'dan', 'acc', 'due', 'fs') if z in x})
                o.update(c, dif=round(d * 100), err=ac.get('m', {}).get(m), conf='baja' if x['a'] in GEN.get(m, []) else P.conf, dosgen=x['a'] in GEN.get(m, []), raro=raro, dias=dias(x), par=[{z: e[z] for z in ('t', 'p', 'km', 'a', 'z', 'u', 'web', 'i')} for e in par])
                ops.append(o)
            if len(N) < 4:
                continue
            fila['paises'][p] = dict(n=len(F), dif=round(md * 100, 1), neto=round(st.median(N)), mejor=round(q(N, .9)), salen=sum(v >= MIN_NETO for v in N))
        d = [v for v in map(dias, bien) if v is not None]
        fila['dias'] = round(st.median(d)) if d else None
        r = P(2020, 80000, 0)
        fila['ref'] = round(r) if P.a0 <= 1 <= P.a1 else None
        fila['c'] = [round(v, 5) for v in P.c] + [round(P.k0, 3), P.a0, P.a1]
        co = [x['co2'] for p in D for x in D[p] if x.get('co2')]
        fila['tab'] = round(tabla(dict(m=m, f=f, cv=fila['cvm'], a=round(st.median(x['a'] for x in bien)))))
        if co:
            fila['co2'] = round(st.median(co))
        modelos.setdefault(m, []).append(fila)
    orden = {u['id']: n for n, u in enumerate(U)}
    est = []
    for m, L in sorted(modelos.items(), key=lambda kv: orden[kv[0]]):
        L.sort(key=lambda r: -r['n'])
        u = next(u for u in U if u['id'] == m)
        K = [x for x in cer if x['m'] == m]
        dv = [(dt.date.fromisoformat(x['cerrado']) - dt.date.fromisoformat(x['pub'])).days for x in K if x.get('pub')]
        est.append(dict(id=m, cer=dict(n=len(K), dias=round(st.median(dv)) if dv else None, baja=round(st.mean((x['p0'] - x['p']) / x['p0'] for x in K) * 100, 1)) if K else None, nombre=nom[m], cn=u['cn'], wp=u['wp'], be=u['be'], n=sum(r['n'] for r in L), v=L))
    for o in ops:
        d, r = danos.get(o['id']), fotos.get(o['id'])
        if d:
            o['dl'], o['fs'], c = d['d'], d['fs'], d['c']
        if r and r.get('no'):
            o['raro'], o['no'] = True, r['no']
        if r:
            o['rev'], c = {k: v for k, v in r.items() if k != 'fs'}, r.get('coste', 0)
            o['fs'] = o.get('fs') or r.get('fs') or []
        if d or r:
            o['arr'], o['mas'] = c, max(0, c - GASTOS['Preparación'])                      # la preparación ya cubre los primeros arreglos
            o['neto'], o['peor'], o['max'] = o['neto'] - o['mas'], o['peor'] - o['mas'], o['max'] - round(o['mas'] * 1.21)
    ops.sort(key=lambda o: (o['raro'], o['conf'] == 'baja', -(min(o['peor'], o['neto']) * .6 + o['neto'] * .4 - min(o.get('acc') or 0, 4) * 250)))
    # además de los mejores, unos cuantos de cada tramo de precio para que haya donde elegir con cualquier presupuesto
    bue = [o for o in ops if o['neto'] > 0]
    sel = {o['id']: o for p, n in (('DE', 60), ('BE', 30), ('PL', 30)) for o in [o for o in bue if o['pais'] == p][:n]}
    for lo, hi in ((0, 6500), (6500, 8500), (8500, 10500), (10500, 12500), (12500, 15000), (15000, 18000), (18000, 22000), (22000, 28000), (28000, 99999)):
        for p, n in (('DE', 14), ('BE', 6), ('PL', 10)):
            for o in [o for o in bue if o['pais'] == p and lo <= o['p'] < hi and not o['raro']][:n]:
                sel[o['id']] = o
    sel = list(sel.values())
    for o in sel:
        o['fs'] = o.get('fs', [])[:8]
    tot = {}
    for x in vivos:
        tot.setdefault(x['pais'], {}).setdefault(x['web'], 0)
        tot[x['pais']][x['web']] += 1
    hist = [h for h in leer('historico.json', []) if h.get('f') != hoy.isoformat() and 'v' in h]
    hist.append(dict(f=hoy.isoformat(), v={e['id']: next((r['ref'] for r in e['v'] if r['ref']), None) for e in est}))
    guardar('historico.json', hist)
    guardar('estudio.json', dict(fecha=HOY.isoformat(timespec='minutes'), modelos=est))
    guardar('resumen.json', dict(fecha=HOY.isoformat(timespec='minutes'), total=tot, gastos=GASTOS, traer=TRAER, regateo=REGATEO, minimo=MIN_NETO, pct=PCT, ops=sel, avisos=cfg.get('avisos', []),
                                 webs=cfg.get('webs', {}), dias=len(hist), acierto=ac.get('dias', [])[-60:], cerrados=len(cer), seguidos=sum(x['pais'] == 'ES' for x in vivos)))
    buenas = [o for o in sel if o['neto'] >= MIN_NETO and o['peor'] > 0 and not o['raro'] and o['conf'] != 'baja']
    print(len(vivos), 'coches ·', len(est), 'modelos ·', sum(len(e['v']) for e in est), 'versiones ·', {p: sum(o['pais'] == p for o in buenas) for p in ('DE', 'BE', 'PL')})


if __name__ == '__main__':
    main()
