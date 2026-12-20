"""Sigue los anuncios de España: cuando uno deja de salir en las búsquedas, abre su página y mira si ya no está (vendido o retirado)."""
import datetime as dt
import random
import re
import time

import fuentes as F
from analizar import guardar, leer


def sigue(x):
    """True = el anuncio sigue puesto, False = ya no está, None = no se sabe."""
    c, t = F.get(x['u'])
    if c in (404, 410):
        return False
    if c != 200 or not t:
        return None
    ti = (re.findall(r'<title[^>]*>(.*?)</title>', t, re.S) or [''])[0]
    if x['web'] == 'coches.net':
        n = x['id'].split('cn')[-1]
        if re.search(r'rel="canonical"[^>]*' + n, t) or re.search(r'property="og:url"[^>]*' + n, t) or re.search(r'href="[^"]*' + n + r'[^"]*"[^>]*rel="canonical"', t):
            return True
        return False if re.search(r'Coches de segunda mano y ocasi', ti) else None
    if x['web'] == 'Wallapop':
        return None if not ti else 'ya no está disponible' not in ti
    return False if re.search(r'Compra coches top', ti) else x['id'].split('ah')[-1][:8] in t and True


PAUSA = {'coches.net': 6, 'Wallapop': 6}


def main(tope=1300, por_web=100):
    D, hoy = leer('datos.json', {}), dt.datetime.now(dt.timezone.utc).date().isoformat()
    ini, hechos = time.time(), dict(miradas=0, cerradas=0)
    for web in ('coches.net', 'Wallapop', 'Autohero'):
        if web in F.AVISOS:                                     # hoy ya ha dicho que no: no se insiste
            continue
        L = [x for x in D.values() if x['pais'] == 'ES' and x['web'] == web and not x.get('cerrado') and x['fin'] < hoy]
        random.shuffle(L)
        L.sort(key=lambda x: x['fin'])
        raras = 0
        for x in L[:por_web]:
            if time.time() - ini > tope or raras > 6:
                break
            s = sigue(x)
            time.sleep(PAUSA.get(web, 1.2))
            if s is None:
                raras += 1
                continue
            raras = 0
            hechos['miradas'] += 1
            if s:
                x['fin'] = hoy
            else:
                x['cerrado'] = hoy
                hechos['cerradas'] += 1
    guardar('datos.json', D)
    return hechos


if __name__ == '__main__':
    print(main())
