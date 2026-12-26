"""Avisa en Discord de cada venta de VA que se apunta en la web: foto del vaper, cliente, ingreso y beneficio.

Lo lanza .github/workflows/ventas.yml cada vez que cambia registro.json. Recuerda qué ventas ya ha avisado en
ventas_avisadas.json; la primera vez solo las apunta (no avisa de las antiguas). Usa el secreto DISCORD_WEBHOOK.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

import cifrado

RAIZ = os.path.dirname(os.path.abspath(__file__))
ESTADO = os.path.join(RAIZ, 'ventas_avisadas.json')
REPO = os.environ.get('GITHUB_REPOSITORY', 'gulkysimba24/radar-chollos')


def _n(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _eur(x):
    return f"{x:,.2f} €".replace(',', 'X').replace('.', ',').replace('X', '.')


def _post(cuerpo, params):
    url = os.environ['DISCORD_WEBHOOK'].strip().rstrip('/') + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'DiscordBot (radar-chollos, 1.0)'})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {}


def enviar(embed, estado):
    """Canal normal: se manda tal cual. Canal foro: todo va al hilo «🥤 Ventas VA» (se crea la primera vez)."""
    cuerpo = {'embeds': [embed], 'allowed_mentions': {'parse': []}}
    if estado.get('hilo'):
        code, r = _post(cuerpo, {'wait': 'true', 'thread_id': estado['hilo']})
        if code in (200, 201):
            return True
        estado.pop('hilo', None)
    code, r = _post(cuerpo, {'wait': 'true'})
    if code in (200, 201):
        return True
    if code == 400 and 'thread' in json.dumps(r).lower():
        code, r = _post({**cuerpo, 'thread_name': '🥤 Ventas VA'}, {'wait': 'true'})
        if code in (200, 201):
            estado['hilo'] = r.get('channel_id')
            return True
    print(f'aviso: Discord respondió {code}: {r}', file=sys.stderr)
    return False


def main():
    reg = cifrado.leer(os.path.join(RAIZ, 'registro.json'))
    va = reg.get('va') or {}
    try:
        estado = json.load(open(ESTADO))
    except Exception:
        estado = None
    vendidas = [x for x in va.get('ventas') or [] if x.get('estado') == 'vendido']
    if estado is None:                       # primera vez: no avisar de todo lo antiguo
        json.dump({'ids': [x['id'] for x in vendidas]}, open(ESTADO, 'w'))
        print(f'primera vez: {len(vendidas)} ventas antiguas apuntadas sin avisar')
        return
    if not os.environ.get('DISCORD_WEBHOOK'):
        print('falta DISCORD_WEBHOOK')
        return
    prods = {p['id']: p for p in va.get('productos') or []}
    comp, coste = {}, {}
    for k in va.get('cajas') or []:
        comp[k['producto']] = comp.get(k['producto'], 0) + _n(k.get('cajas')) * _n(k.get('unidades'))
        coste[k['producto']] = coste.get(k['producto'], 0) + _n(k.get('total'))
    ya = set(estado.get('ids') or [])
    nuevas = [x for x in vendidas if x['id'] not in ya]
    for x in nuevas[:20]:                    # como mucho 20 por vez, por si acaso
        p = prods.get(x.get('producto'), {})
        cu = coste.get(x.get('producto'), 0) / comp[x['producto']] if comp.get(x.get('producto')) else 7.0
        u, pr = _n(x.get('unidades')), _n(x.get('precio'))
        ingreso, ben = u * pr, u * (pr - cu)
        cobro = {'bizum': '📱 Bizum', 'efectivo': '💵 Efectivo'}.get(x.get('cobro'), '—')
        embed = {'title': f"💶 Venta · {p.get('nombre', 'Vaper')}", 'color': 0x23C38A,
                 'fields': [{'name': 'Cliente', 'value': (x.get('cliente') or '—')[:60], 'inline': True},
                            {'name': 'Unidades', 'value': str(int(u)), 'inline': True},
                            {'name': 'Cobro', 'value': cobro, 'inline': True},
                            {'name': 'Ingreso', 'value': _eur(ingreso), 'inline': True},
                            {'name': 'Beneficio', 'value': ('+' if ben >= 0 else '') + _eur(ben), 'inline': True},
                            {'name': 'Vende', 'value': (x.get('quien') or '—')[:40], 'inline': True}],
                 'footer': {'text': x.get('fecha', '')}}
        if p.get('foto', '').startswith('va/'):
            embed['image'] = {'url': f"https://raw.githubusercontent.com/{REPO}/main/{p['foto']}"}
        if enviar(embed, estado):
            ya.add(x['id'])
    estado['ids'] = [x['id'] for x in vendidas if x['id'] in ya]
    json.dump(estado, open(ESTADO, 'w'))
    print(f'{len(nuevas)} ventas nuevas')


if __name__ == '__main__':
    main()
