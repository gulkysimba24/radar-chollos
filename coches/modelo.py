"""Precio de un coche en España aprendido de todos los anuncios a la vez (árboles de decisión). Mide su propio fallo con coches que no ha visto."""
import math
import re

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor as Arboles

VERS = ['gti', r'\bgtd\b', r'\br\b(?!-?line)', 'clubsport|tcr', r'r[- ]?line', r's[- ]?line|black line', r'\bfr\b', 'cupra', r'\bvz\b', r'\brs\b', 'amg', r'm[- ]?sport|pack m|paquete m', r'\bn[- ]?line', r'\bn\b(?! ?line)|performance', 'gt[- ]?line', 'st[- ]?line', r'\bst\b',
        'john cooper|jcw', 'cooper s|cooper sd', 'x-?line|xcellence|xperience|xperience', 'highline|style|first edition|advance|inscription|sport|advanced|laurin|titanium|elegance|avantgarde', 'life|edition|comfortline|ambition|trend|business|momentum|active', 'advance|feel|reference|trendline|basic',
        'quattro|xdrive|4motion|4matic|4x4|4drive|awd|all4|4wd', 'cabrio|roadster|descapotable', r'coup[eé]', 'sportback|gran coup', '7 ?plazas|7-zits|7-sitz', r'\bdkg|dsg|s.?tronic|steptronic|7g|9g|automat|aut\.?\b', r'\b3p\b|3 ?puertas|3-?t[uü]r', 'allspace', 'cross|allstreet|outdoor|scout', 'tsi|tfsi|tgdi|tce|turbo|tb']
VERS = [re.compile(v, re.I) for v in VERS]
COMB = 'gdhpe'
EXTRAS = ['Techo panorámico', 'Cuero', 'Faros LED', 'Cuadro digital', 'Navegador', 'Cámara', 'Crucero adaptativo', 'Asientos calefactables', 'CarPlay', 'Bola de remolque']


class Mercado:
    def __init__(self, L, GEN):
        self.M, self.GEN = {m: i for i, m in enumerate(sorted({x['m'] for x in L}))}, GEN

    def fila(self, x, es=True):
        # vendedor: en España particular, profesional o cadena; un coche de fuera se valora como si lo vendiera un particular, que sale algo más bajo
        ven = 2 if x['web'] == 'Autohero' else 1 if x.get('pro') else 0
        t = x['t']
        return [self.M.get(x['m'], -1), COMB.find(x['f']), x['a'], math.log(x['km']), x['km'] / max(1, 2027 - x['a']), x['cv'], 1 if x['at'] else 0, x.get('b', 0), sum(x['a'] >= y for y in self.GEN.get(x['m'], [])), ven if es else 0] + [1 if v.search(t) else 0 for v in VERS]

    def aprende(self, L, n=None):
        X, y = np.array([self.fila(x) for x in L], float), np.log([x['p'] for x in L])
        cat = [0, 1]
        kw = dict(loss='absolute_error', max_iter=700, learning_rate=.06, max_leaf_nodes=40, min_samples_leaf=8, l2_regularization=2., categorical_features=cat, random_state=1)
        for _ in range(2):                                  # segunda vuelta sin averiados ni precios absurdos
            self.a = [Arboles(**{**kw, 'random_state': s, 'max_features': .5}).fit(X, y) for s in (1, 2, 3)]
            r = np.abs(y - self.log(X))
            ok = r < .33
            if ok.all():
                break
            X, y = X[ok], y[ok]
        return self

    def log(self, X):
        return np.mean([a.predict(X) for a in self.a], axis=0)

    def precio(self, L, es=False):
        return np.exp(self.log(np.array([self.fila(x, es) for x in L], float))) if L else np.array([])


def examen(L, GEN, k=5):
    """Esconde una quinta parte de los coches cada vez y mira cuánto se equivoca al adivinar su precio."""
    import random
    ids = list(range(len(L)))
    random.Random(7).shuffle(ids)
    e = np.zeros(len(L))
    for j in range(k):
        s = set(ids[j::k])
        m = Mercado(L, GEN).aprende([L[i] for i in ids if i not in s])
        T = sorted(s)
        e[T] = m.precio([L[i] for i in T], True) / np.array([L[i]['p'] for i in T]) - 1
    return e
