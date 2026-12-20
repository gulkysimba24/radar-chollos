"""Recoge anuncios de todas las webs a la vez (cada web, una consulta detrás de otra). Uso: recoger.py [parte/total]"""
import json
import os
import random
import re
import sys
import threading
import time

import fuentes as F
from universo import U

AQUI = os.path.dirname(os.path.abspath(__file__))


def recoger(parte=0, total=1, tope=3000):
    """parte/total: para repartir los modelos entre varios días. Devuelve {id: coche}."""
    vivos, ini = {}, time.time()
    _, t = F.get('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml')
    c = re.search(r"PLN' rate='([\d.]+)", t)
    cambio = float(c[1]) if c else 4.4
    mios = [u for k, u in enumerate(U) if k % total == parte]
    random.shuffle(mios)                                    # si una web corta a medias, que no pierdan siempre los mismos
    anos = [a for k, a in enumerate(range(2016, 2025)) if k % total == parte]

    def web(nombre, trabajos):
        for tr in trabajos:
            if nombre in F.AVISOS or time.time() - ini > tope:
                return
            try:
                for x in tr():
                    if x:
                        vivos[x['id']] = x
            except Exception as e:
                print('error', nombre, type(e).__name__, e, file=sys.stderr)
                F.AVISOS.setdefault('lectura', nombre)
        print(nombre, 'listo en', round(time.time() - ini), 's', file=sys.stderr)

    W = {'coches.net': [lambda u=u: F.cochesnet(u) for u in mios], 'Wallapop': [lambda u=u: F.wallapop(u) for u in mios], 'Instamotion': [lambda u=u: F.instamotion(u) for u in mios],
         '2dehands': [lambda u=u: F.dosdehands(u) for u in mios], 'Otomoto': [lambda u=u: F.otomoto(u, cambio) for u in mios],
         'Autohero': [lambda a=a: F.autohero(U, 'ES', a, a) for a in anos] + [lambda a=a: F.autohero(U, 'DE', a, a) for a in anos]}
    H = [threading.Thread(target=web, args=kv) for kv in W.items()]
    [h.start() for h in H]
    [h.join() for h in H]
    return vivos, cambio


if __name__ == '__main__':
    p, n = (int(v) for v in (sys.argv[1] if len(sys.argv) > 1 else '0/1').split('/'))
    v, c = recoger(p, n, 5400)
    json.dump(dict(cambio=c, avisos=F.AVISOS, coches=v), open(os.path.join(AQUI, 'bruto.json'), 'w', encoding='utf8'), ensure_ascii=False)
    print(len(v), F.AVISOS)
