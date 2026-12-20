"""Desperfectos que declara Autohero en cada coche, con foto de cerca, en español y con coste orientativo de arreglo."""
import datetime as dt
import re
import sys
import time

import fuentes as F
from analizar import guardar, leer

PIEZAS = [('Türinnenverkleidung', 'panel de la puerta'), ('Türgriff', 'tirador'), ('Türscheibe', 'ventanilla'), ('Laderaumabdeckung', 'bandeja del maletero'), ('Hutablage', 'bandeja del maletero'), ('Kofferraumboden', 'suelo del maletero'), ('Tankdeckel', 'tapa del depósito'), ('Seitenverkleidung', 'revestimiento interior'),
          ('Fahrersitz', 'asiento del conductor'), ('Beifahrer', 'asiento del copiloto'), ('Scheibenwischer', 'limpiaparabrisas'), ('Dachträger', 'barras del techo'), ('Scheibe', 'cristal'), ('Stoßstange', 'paragolpes'), ('Stoßfänger', 'paragolpes'), ('Kotflügel', 'aleta'), ('Motorhaube', 'capó'), ('Heckklappe', 'portón'), ('Kofferraum', 'maletero'), ('Felge', 'llanta'), ('Reifen', 'neumático'),
          ('Türschwelle', 'talonera'), ('Schweller', 'talonera'), ('Türverkleidung', 'panel de la puerta'), ('Außenspiegel', 'retrovisor'), ('Spiegel', 'retrovisor'), ('Tür', 'puerta'), ('Dachhimmel', 'techo interior'), ('Dach', 'techo'),
          ('Windschutzscheibe', 'parabrisas'), ('Frontscheibe', 'parabrisas'), ('Scheinwerfer', 'faro'), ('Rückleuchte', 'piloto'), ('Lenkrad', 'volante'), ('Armaturen', 'salpicadero'), ('Mittelkonsole', 'consola central'), ('Sitz', 'asiento'),
          ('Teppich', 'moqueta'), ('Fußmatte', 'alfombrilla'), ('Säule', 'pilar'), ('Zierleiste', 'moldura'), ('Kühlergrill', 'parrilla'), ('Seitenwand', 'lateral'), ('Seitenteil', 'lateral'), ('Innenraum', 'interior'), ('Schalt', 'palanca de cambios')]
TIPOS = [('Brandfleck', 'quemadura', 40), ('Verblasst', 'decolorado', 60), ('Desod', 'necesita quitar olor', 60), ('folierung', 'lleva vinilo', 150), ('Löcher', 'agujeros', 80), ('Steinschl', 'picadas de piedra', 40), ('Kratzer', 'arañazo', 60), ('zerkratzt', 'arañazo', 60), ('Schramme', 'roce', 60), ('Delle', 'bollo', 80), ('Beule', 'bollo', 80), ('Rost', 'óxido', 120), ('korro', 'corrosión', 60), ('geriss', 'grieta', 150),
         ('Riss', 'grieta', 150), ('lackier', 'mal repintado', 200), ('Lack', 'pintura dañada', 100), ('Fleck', 'mancha', 25), ('verschmutz', 'sucio', 25), ('verfärb', 'decolorado', 30), ('abgenutzt', 'desgaste', 40), ('Abnutz', 'desgaste', 40),
         ('Verschlei', 'desgaste', 40), ('Verschliss', 'desgaste', 40), ('Loch', 'agujero', 80), ('gebrochen', 'roto', 150), ('defekt', 'roto', 150), ('beschädigt', 'dañado', 80), ('Schaden', 'dañado', 80), ('fehl', 'falta', 100), ('Haare', 'pelos de animal', 40)]
LADOS = [('vorne', 'delantero'), ('hinten', 'trasero'), ('links', 'izquierdo'), ('rechts', 'derecho')]


def traduce(pieza, tipo):
    p = next((b for a, b in PIEZAS if a.lower() in pieza.lower()), pieza)
    n, eur = next(((b, c) for a, b, c in TIPOS if a.lower() in tipo.lower()), (tipo, 60))
    fem = p in ('ventanilla', 'aleta', 'llanta', 'puerta', 'talonera', 'moldura', 'moqueta', 'consola central', 'parrilla')
    l = [(b[:-1] + 'a' if fem and b.endswith('o') else 'trasera' if fem and b == 'trasero' else b) for a, b in LADOS if a in pieza.lower()]
    l = [x.replace('delantera', 'delantera') for x in l]
    if p == 'llanta':
        eur = 85
    elif p == 'parabrisas':
        eur = 90 if 'picad' in n else 300
    elif p in ('asiento del conductor', 'asiento del copiloto', 'tirador', 'bandeja del maletero', 'suelo del maletero', 'revestimiento interior', 'volante', 'salpicadero', 'consola central', 'asiento', 'panel de la puerta', 'interior', 'moqueta', 'alfombrilla'):
        eur = min(eur, 40)
    return f"{' '.join([p] + l).capitalize()}: {n}", eur


def coste(L):
    """Varios daños en la misma pieza se pagan una vez; en el mismo taller baja el precio por pieza."""
    P = {}
    for t, e in L:
        k = t.split(':')[0]
        P[k] = max(P.get(k, 0), e) + (20 if k in P else 0)
    s = sorted(P.values(), reverse=True)
    return int(round(sum(v * (1 if i < 3 else .6) for i, v in enumerate(s)) / 10) * 10)


def main(tope=70):
    D, vivas = leer('danos.json', {}), {o['id']: o for o in leer('resumen.json', {}).get('ops', []) if o['web'] == 'Autohero'}
    lim = (dt.date.today() - dt.timedelta(days=45)).isoformat()
    D = {k: v for k, v in D.items() if k in vivas or v['f'] >= lim}
    for i in [i for i in vivas if i not in D][:tope]:
        r = F.fotos_autohero(vivas[i]['u'])
        time.sleep(1.5)
        if not r or (vivas[i].get('dan') and not r[0]):                                   # ficha vacía o retirada
            continue
        T = [(*traduce(a, b), u) for a, b, u in r[0]]
        D[i] = dict(f=dt.date.today().isoformat(), d=[[t, u] for t, _, u in T], b=r[2], c=coste([(t, e) for t, e, _ in T]), fs=r[1][:12], o=[[a, b] for a, b, _ in r[0]] if '--origen' in sys.argv else None)
    guardar('danos.json', D)
    return D


if __name__ == '__main__':
    import collections
    D = main()
    print(len(D), collections.Counter(re.sub(r'(vorne|hinten|links|rechts| )', '', a) for v in D.values() for a, b in v['o'] or []).most_common(60))
    print(collections.Counter(b for v in D.values() for a, b in v['o'] or []).most_common(40), sorted(v['c'] for v in D.values()))
