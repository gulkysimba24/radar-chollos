"""Referencia de tienda: a cuánto vende CeX España un producto usado con garantía (techo) y cuánto paga en efectivo (suelo).

Solo consulta fichas sueltas, con calma y una vez al día. No usa su buscador (no admite bots) y, si la web dice que no, para."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'radar-reventa/1.0 (consulta diaria de unas pocas fichas, uso personal)', 'Accept': 'application/json'}
# modelo (y capacidad) -> ficha y una palabra que tiene que salir en su nombre. Siempre la versión barata: sin caja o estado «B»
FICHAS = {
    'ps5-slim': ('SPS5S1TBW002', 'Slim'), 'ps5-slim-dig': ('SPS5SD1TBW002', 'Digital'), 'ps5-disco': ('SPS5825GBW002', 'Playstation 5, 825'), 'ps5-dig': ('SPS5D825GBW002', 'Digital'), 'ps5-pro': ('SPS5P2TBW002', 'Pro'),
    'ps4-pro': ('SPS4P1TB002', '4 Pro'), 'ps4-slim': ('SPS4S500GB002', '4 Slim'), 'ps4': ('SPS4500GB002', 'Playstation 4'),
    'xbox-series-s': ('SXSS512GBW002', 'Series S'), 'xbox-series-x': ('SXSX1TBB002', 'Series X'),
    'switch-oled': ('0454964NS64V3WH02', 'OLED'), 'switch-lite': ('0454964NSL32GR02', 'Lite'), 'switch-v2': ('0454964NS32V2NE02', 'Switch'), 'switch-2': ('0454963NS2256B002', 'Switch 2'),
    'quest-2': ('SVROCUQUE2128GBB', 'Quest 2'), 'quest-2b': ('SVROCUQUE2256GBB', 'Quest 2'), 'quest-3': ('SVRMETQUE3128GBB', 'Quest 3'), 'quest-3b': ('SVRMETQUE3512GBB', 'Quest 3'), 'quest-3s': ('SVRMETQUE3S128GBB', '3S'),
    'steam-deck-oled': ('SHGPVSDO512GNB', 'OLED'), 'steam-deck': ('SHGPVSD512GNB', 'Steam Deck'), 'steam-deck64': ('SHGPVSD64GNB', 'Steam Deck'), 'steam-deck256': ('SHGPVSD256GNB', 'Steam Deck'),
    'ipad-10|64 GB': ('SAPPA269664GAZUWIFB', '10.'), 'ipad-9|64 GB': ('SAPPA260264GGEWIFIB', '9.'), 'ipad-air5|64 GB': ('SAPPA258864GAZB', 'Air 5'), 'ipad-11|128 GB': ('SAPPA3354128GAZWIFB', 'A16'), 'ipad-6|128 GB': ('SAPPIPA18128GPWIFB', '6.'), 'ipad-air3|64 GB': ('SAPPA215264GSGWIFB', 'Air 3'),
    'aw-ultra2': ('SAWATU2CTI49B', 'Ultra 2'), 'aw-ultra1': ('SAWATUCTI49B', 'Ultra'), 'aw-s9': ('SAWAT9GMEAL41B', 'Series 9'), 'aw-s8': ('SAWAT8GMEAL41B', 'Series 8'), 'aw-s8b': ('SAWAT8GMEAL45B', 'Series 8'), 'aw-se2': ('SAWATSE2GGPLAL40B', 'SE 2'), 'aw-se2b': ('SAWATSE2GGPLAL44B', 'SE 2'), 'aw-se1': ('SAWATSEGALP40B', 'SE'),
    'sony-xm4': ('4548736112117B', 'XM4'), 'sony-xm5': ('4548736132580B', 'XM5'), 'gopro-9': ('SDVCGOPHER9BB', 'Hero9'), 'gopro-10': ('SDVCGOPHER10BB', 'Hero10'), 'gopro-11': ('SDVCGOPHER11BB', '11'), 'gopro-12': ('SDVCGOPHER12BB', '12'), 'gopro-13': ('SDVCGOPHER13BB', '13'),
}


def main():
    out, malas = {}, 0
    for k, (i, pal) in FICHAS.items():
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://wss2.cex.es.webuy.io/v3/boxes/{urllib.parse.quote(i)}/detail', headers=UA), timeout=20) as r:
                d = ((json.load(r).get('response') or {}).get('data') or {}).get('boxDetails') or []
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                print('CeX no deja seguir:', e.code)
                break
            d = []
        except Exception as e:
            print(k, i, 'fallo', e)
            d = []
        b = d[0] if d else None
        if not b or pal.lower() not in b['boxName'].lower() or not b.get('sellPrice'):
            malas += 1
            print('SIN FICHA', k, i, b and b['boxName'])
        else:
            out[k] = {'id': i, 'nombre': b['boxName'], 'vende': round(b['sellPrice']), 'paga': round(b.get('cashPrice') or 0) if b.get('webBuyAllowed', 1) else 0, 'cambio': (b.get('lastPriceUpdatedDate') or '')[:10]}
            print(k, out[k])
        time.sleep(1.2)
    if len(out) >= 10:
        json.dump({'ms': int(time.time() * 1000), 'precios': out}, open(os.path.join(AQUI, 'cex.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(out), 'fichas,', malas, 'sin encontrar')


if __name__ == '__main__':
    main()
