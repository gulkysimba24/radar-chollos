"""Cuentas del estudio: a cuánto y en cuánto se vende de verdad cada producto, y hasta cuánto pagar.

Reglas:
  * Solo cuentan para el PRECIO los anuncios que Wallapop marca como «vendido» y que están limpios
    (sin averías, extras, lotes, tiendas, precintados ni réplicas). Los que solo desaparecen no cuentan.
  * Para los DÍAS se usa la curva de supervivencia (Kaplan-Meier con entrada tardía): los que siguen sin
    venderse también pesan. Mirar solo los vendidos haría parecer que todo vuela.
"""
import statistics as st
import filtros

DIA = 86400000
REGATEO = 0.96              # al vender suelen pedir rebaja: se cuenta un 4 % menos (la web lo afina con sus ventas)
MIN_VENTAS = 15             # con menos ventas confirmadas no se avisa
MIN_EUR, MIN_PCT = 30, 0.20
TOPE = 300                  # lo que quiere gastar como máximo en una sola compra
CONSUMO, LITRO, CARRETERA = 6.5, 1.77, 1.3
KM_MANO = 25                # más lejos, solo con envío
ENVIO = {'S': 4, 'M': 6, 'L': 11}
TECHO = 0.90                # un particular vende sin garantía: como mucho, un 10 % menos que la tienda (CeX)


def cuantil(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    i = q * (len(xs) - 1)
    a = int(i)
    return xs[a] + (xs[min(a + 1, len(xs) - 1)] - xs[a]) * (i - a)


def sin_raros(vs, campo='p'):
    """Quita precios absurdos: se compara con la mediana del propio producto (desviación absoluta)."""
    for _ in range(3):
        if len(vs) < 5:
            return vs
        med = st.median(v[campo] for v in vs)
        mad = max(st.median(abs(v[campo] - med) for v in vs), med * 0.05)
        ok = [v for v in vs if abs(v[campo] - med) <= 3.5 * 1.4826 * mad and 0.5 * med <= v[campo] <= 1.6 * med]
        if len(ok) == len(vs):
            break
        vs = ok
    return vs


def sin_repetidos(vs):
    vistos, out = set(), []
    for v in sorted(vs, key=lambda v: v['fin'] or 0):
        k = (v.get('u') or v['id'], v['p'])
        if k not in vistos:
            vistos.add(k)
            out.append(v)
    return out


def dias_venta(casos):
    """casos: (entrada, salida, vendido) en días desde que se publicó. -> días para que se venda la mitad (o None)."""
    s, tiempos = 1.0, sorted({b for a, b, v in casos if v})
    for t in tiempos:
        riesgo = sum(1 for a, b, _ in casos if a < t <= b) or 1
        muertes = sum(1 for a, b, v in casos if v and b == t)
        if riesgo < 5:
            continue
        s *= 1 - min(1, muertes / riesgo)
        if s <= 0.5:
            return round(t, 1)
    return None


def maximo(venta, coste):
    """Lo máximo que se puede pagar para ganar al menos 30 € y un 20 %."""
    return int(max(0, min(venta - coste - MIN_EUR, (venta - coste) / (1 + MIN_PCT))))


def gasolina(km):
    return round(2 * km * CARRETERA * CONSUMO / 100 * LITRO, 2)


def coste_compra(a, fam):
    """Lo que cuesta traerlo a casa: en mano si está cerca; si no, envío + protección de Wallapop (0,69 € + 7,5 %)."""
    if a.get('km') is not None and a['km'] <= KM_MANO:
        return gasolina(a['km']), 'mano'
    if a.get('envio'):
        return round(ENVIO[fam['envio']] + 0.69 + 0.075 * a['p'], 2), 'envio'
    if a.get('km') is not None and a['km'] <= 45:
        return gasolina(a['km']), 'lejos'
    return None, None


def a_tiro(anuncios, fam, venta):
    """De los anuncios de ahora, cuántos dejarían el beneficio mínimo contando traerlo y arreglarlo."""
    vistos = bien = 0
    for a in anuncios:
        if a['c'] not in ('limpio', 'extras', 'facil') or a.get('res') or a['p'] < 0.45 * venta:
            continue
        c, _ = coste_compra(a, fam)
        if c is None:
            continue
        vistos += 1
        bien += a['p'] <= maximo(venta * REGATEO, c + sum(fam['arreglo'].get(f, 0) for f in (a.get('ff') or []) + (['mando'] if filtros.sin_mando(a) else [])))
    return vistos, bien


def producto(m, cap, fam, cerrados, activos, ahora, tienda=None):
    """Resumen de un modelo exacto. cerrados/activos: anuncios seguidos de ese modelo y capacidad."""
    conf = sin_raros(sin_repetidos([v for v in cerrados if v['como'] == 'vendido' and v['c'] == 'limpio']))
    ps = [v['p'] for v in conf]
    act = sin_raros([v for v in activos if v['c'] == 'limpio'])
    r = {'id': m['id'] + ('|' + cap if cap else ''), 'modelo': m['id'], 'nombre': m['nombre'], 'cap': cap, 'fam': m['fam'],
         'ventas': len(conf), 'activos': len(act), 'pedido': round(st.median(v['p'] for v in act)) if act else None,
         'apartados': {}}
    if tienda:
        r['tienda'] = {k: tienda[k] for k in ('vende', 'paga', 'nombre', 'id')}
    # Mientras no haya ventas: lo que sigue anunciado es justo lo que NO se ha vendido, así que la media engaña. Para vender
    # rápido hay que ponerse entre los baratos (1 de cada 4 pide menos) y por debajo de la tienda que da garantía.
    pp = [v['p'] for v in act]
    techo = tienda['vende'] * TECHO if tienda else None
    if len(act) >= 6 or techo:
        v0 = min(x for x in (cuantil(pp, .25) if len(pp) >= 6 else st.median(pp) if pp else None, techo) if x)
        r['prov'] = {'n': len(act), 'media': round(st.median(pp)) if pp else None, 'baja': round(cuantil(pp, .25)) if len(pp) >= 6 else None, 'venta': round(v0), 'max': maximo(v0 * REGATEO, 4), 'precios': sorted(round(p) for p in pp)[:130]}
        r['vistos'], r['a_tiro'] = a_tiro(activos, fam, v0)
    for v in cerrados + activos:
        if v['c'] != 'limpio':
            r['apartados'][v['c']] = r['apartados'].get(v['c'], 0) + 1
    if len(conf) < 4:
        r['fiab'] = 'estudiando'
        return r
    casos = []
    for v in cerrados + activos:
        if v['c'] != 'limpio':
            continue
        a, b = (v['vis'] - v['pub']) / DIA, ((v.get('fin') or v['rev']) - v['pub']) / DIA
        if b > a >= 0 and a < 30:
            casos.append((a, min(b, 45), v.get('como') == 'vendido' and b <= 45))
    dias = dias_venta(casos)
    rapidos = [(v['fin'] - v['pub']) / DIA for v in conf]
    venta = cuantil(ps, 0.40)                      # precio con el que se vende sin esperar al comprador perfecto
    neta = venta * REGATEO
    maxp = maximo(neta, 4)
    d = dias if dias is not None else max(30, st.median(rapidos))
    # a cuánto se puede comprar de verdad: los anuncios limpios que salieron por debajo del máximo en los últimos 14 días
    recientes = sin_repetidos([dict(v, fin=v.get('fin') or 0) for v in cerrados + activos if v['c'] in ('limpio', 'facil', 'extras') and v['pub'] > ahora - 14 * DIA and v['p'] >= 0.5 * venta])
    buenos = [v['p'] for v in recientes if v['p'] <= maxp * 1.06]
    desde = max(min((v['pub'] for v in recientes), default=ahora), ahora - 14 * DIA)
    semanas = max((ahora - desde) / (7 * DIA), 0.3)
    compra = round(min(st.median(buenos), maxp)) if buenos else maxp
    ben = neta - 4 - compra
    fin_n = sum(1 for v in cerrados if v['c'] == 'limpio' and v['como'] == 'no')
    n = len(conf)
    disp = (cuantil(ps, .75) - cuantil(ps, .25)) / st.median(ps)
    r['vistos'], r['a_tiro'] = a_tiro(activos, fam, venta)
    r.update({
        'venta': round(venta), 'media': round(st.median(ps)), 'baja': round(cuantil(ps, .25)), 'alta': round(cuantil(ps, .75)),
        'dias': round(d, 1), 'dias_seguro': dias is not None, 'dias_vendidos': round(st.median(rapidos), 1),
        'no_vendidos': fin_n, 'max': maxp, 'compra': compra, 'beneficio': round(ben), 'eur_dia': round(ben / (d + 1), 2),
        'chollos_semana': round(len(buenos) / semanas, 1), 'dispersion': round(disp, 2),
        'fiab': 'alta' if n >= 40 and disp < .3 else 'buena' if n >= MIN_VENTAS and disp < .45 else 'poca',
        'precios': sorted(round(p) for p in ps)[-200:],
        'ultimas': [{'p': round(v['p']), 'p0': round(v['p0']), 'd': round((v['fin'] - v['pub']) / DIA, 1), 'z': v.get('z'), 'f': v['fin'], 't': v.get('t', '')[:70], 'url': v.get('url')} for v in sorted(conf, key=lambda v: -v['fin'])[:12]],
    })
    return r
