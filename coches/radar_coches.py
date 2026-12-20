"""Radar de coches: recoge, guarda y analiza. Uso: radar_coches.py [parte/total]. Termina solo el 1 de mayo de 2027."""
import datetime as dt
import json
import os
import sys

import cierres
import danos
import fuentes as F
from analizar import AQUI, examina, guardar, leer, main as analizar
from recoger import recoger
from universo import es_el_modelo

HOY = dt.datetime.now(dt.timezone.utc).date()


def guardar_vivos(vivos, avisos):
    datos, cfg = leer('datos.json', {}), leer('estado.json', {})
    datos = {i: x for i, x in datos.items() if 'web' in x}
    for i, x in vivos.items():
        v = datos.get(i) or {}
        datos[i] = {**x, 'p0': v.get('p0', x['p']), 'ini': v.get('ini', HOY.isoformat()), 'fin': HOY.isoformat()}
    lim = (HOY - dt.timedelta(days=60)).isoformat()
    # coches.net y Wallapop casi no se dejan leer a diario: sus precios se guardan más tiempo como referencia
    lim2 = (HOY - dt.timedelta(days=140)).isoformat()
    datos = {i: x for i, x in datos.items() if (x['fin'] >= (lim2 if x['web'] in ('coches.net', 'Wallapop') else lim) or x.get('cerrado')) and es_el_modelo(x)}
    webs = cfg.get('webs', {})
    for x in vivos.values():
        webs[x['web'] + (' España' if x['web'] == 'Autohero' and x['pais'] == 'ES' else '')] = HOY.isoformat()
    av = [f"{w} no ha dejado leer anuncios hoy. Sus precios son del {'/'.join(reversed(webs[w].split('-')))}." if w in webs else f'{w} no ha dejado leer anuncios hoy.' for w in avisos if w != 'lectura']
    if 'lectura' in avisos:
        av.append(f"{avisos['lectura']} ha cambiado su página y hay anuncios sin leer.")
    guardar('datos.json', datos)
    guardar('estado.json', dict(webs=webs, avisos=av))


if __name__ == '__main__':
    if HOY >= dt.date(2027, 5, 1):
        sys.exit(print('El radar terminaba en abril de 2027.'))
    if sys.argv[1:] == ['--bruto']:
        b = json.load(open(os.path.join(AQUI, 'bruto.json'), encoding='utf8'))
        guardar_vivos(b['coches'], b['avisos'])
    elif sys.argv[1:] != ['--analizar']:
        total = 3
        parte = HOY.toordinal() % total
        if len(sys.argv) > 1:
            parte, total = (int(v) for v in sys.argv[1].split('/'))
        vivos, _ = recoger(parte, total, 1700)
        import collections
        print(len(vivos), 'coches leídos', collections.Counter(x['web'] + ' ' + x['pais'] for x in vivos.values()), F.AVISOS)
        guardar_vivos(vivos, F.AVISOS)
    if sys.argv[1:] not in (['--bruto'], ['--analizar']):
        print('seguimiento', cierres.main())
        examina()
    analizar()
    danos.main()
    analizar()
