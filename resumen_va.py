"""Totales de VapeLab para el plan de vida de Ibrahim, sin clientes ni ventas sueltas.

Lee registro.json (cifrado con CLAVE_DATOS) y guarda resumen_va.enc cifrado con otra clave,
RESUMEN_CLAVE, porque el repositorio es público. Con --plano lo escribe sin cifrar para el repo
privado «vapelab» (lo usa el flujo «Catálogo VapeLab»). Solo totales: dinero movido, beneficio por mes,
ventas por día, semana y mes, y el sabor que más se vende.

  python3 resumen_va.py            # crea resumen_va.enc (necesita CLAVE_DATOS y RESUMEN_CLAVE)
  python3 resumen_va.py --leer     # muestra el resumen descifrado (necesita RESUMEN_CLAVE)
"""
import base64, hashlib, hmac, json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import cifrado

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resumen_va.enc')


def _n(v):
    try:
        return float(v) if v not in (None, '') else 0.0
    except (TypeError, ValueError):
        return 0.0


def _claves():
    k = os.environ.get('RESUMEN_CLAVE', '').strip().encode()
    if not k:
        raise SystemExit('falta RESUMEN_CLAVE')
    return hashlib.sha256(b'enc' + k).digest(), hashlib.sha256(b'mac' + k).digest()


def _aes(modo, datos, clave, iv):
    r = subprocess.run(['openssl', 'enc', '-aes-256-cbc', modo, '-K', clave.hex(), '-iv', iv.hex()],
                       input=datos, capture_output=True)
    if r.returncode:
        raise SystemExit('openssl no pudo cifrar o descifrar')
    return r.stdout


def resumen(registro, hoy):
    va = (registro or {}).get('va') or {}
    comp, coste = {}, {}
    for k in va.get('cajas') or []:
        comp[k.get('producto')] = comp.get(k.get('producto'), 0) + _n(k.get('cajas')) * _n(k.get('unidades'))
        coste[k.get('producto')] = coste.get(k.get('producto'), 0) + _n(k.get('total'))
    cu = {p: coste[p] / comp[p] for p in comp if comp[p]}
    nombres = {p.get('id'): p.get('nombre') for p in va.get('productos') or []}
    vend = [x for x in va.get('ventas') or [] if x.get('estado') == 'vendido' and str(x.get('fecha') or '')[:10]]
    lunes = hoy - timedelta(days=hoy.weekday())
    meses, por_prod = {}, {}
    tot = {'movido': 0.0, 'beneficio': 0.0, 'ventas': 0, 'unidades': 0}
    hoy_u = semana_u = 0
    hoy_s, ini = hoy.isoformat(), None
    for x in vend:
        f = str(x['fecha'])[:10]
        u, pr = _n(x.get('unidades')), _n(x.get('precio'))
        ing, ben = u * pr, u * (pr - cu.get(x.get('producto'), 0))
        m = meses.setdefault(f[:7], {'movido': 0.0, 'beneficio': 0.0, 'ventas': 0, 'unidades': 0})
        for d in (m, tot):
            d['movido'] += ing; d['beneficio'] += ben; d['ventas'] += 1; d['unidades'] += int(u)
        por_prod[x.get('producto')] = por_prod.get(x.get('producto'), 0) + u
        if f == hoy_s: hoy_u += int(u)
        if lunes.isoformat() <= f <= hoy_s: semana_u += int(u)
        ini = f if ini is None or f < ini else ini
    mes = meses.get(hoy_s[:7], {'unidades': 0})
    mejor = max(por_prod, key=por_prod.get) if por_prod else None
    r = lambda d: {k: round(v, 2) if isinstance(v, float) else v for k, v in d.items()}
    return {'actualizado': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'hoy': hoy_s, 'desde': ini,
            'total': r(tot), 'meses': {k: r(meses[k]) for k in sorted(meses)[-6:]},
            'unidades': {'hoy': hoy_u, 'semana': semana_u, 'mes': mes['unidades'],
                         'media_dia_mes': round(mes['unidades'] / hoy.day, 1)},
            'mejor': {'nombre': nombres.get(mejor) or 'Sin nombre', 'unidades': int(por_prod[mejor])} if mejor else None}


def guardar(obj):
    enc, mac = _claves()
    iv = os.urandom(16)
    ct = _aes('-e', json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), enc, iv)
    with open(SALIDA, 'w') as f:
        f.write('RV1:' + ':'.join(base64.b64encode(x).decode() for x in (iv, ct, hmac.new(mac, iv + ct, hashlib.sha256).digest())))


def leer(ruta=SALIDA):
    enc, mac = _claves()
    iv, ct, sello = (base64.b64decode(x) for x in open(ruta).read().strip().split(':')[1:])
    if not hmac.compare_digest(sello, hmac.new(mac, iv + ct, hashlib.sha256).digest()):
        raise SystemExit('la clave RESUMEN_CLAVE no es la buena')
    return json.loads(_aes('-d', ct, enc, iv))


if __name__ == '__main__':
    if '--plano' in sys.argv:          # para el repo privado vapelab: sin cifrar, solo totales
        hoy = datetime.now(ZoneInfo('Europe/Madrid')).date()
        print(json.dumps(resumen(cifrado.leer('registro.json'), hoy), ensure_ascii=False))
    elif '--leer' in sys.argv:
        print(json.dumps(leer(), ensure_ascii=False))
    else:
        hoy = datetime.now(ZoneInfo('Europe/Madrid')).date()
        guardar(resumen(cifrado.leer('registro.json'), hoy))
        print('resumen_va.enc actualizado')
