import json, urllib.request, urllib.parse
UA = {'User-Agent': 'radar-reventa/1.0 (consulta semanal de precios, uso personal)', 'Accept': 'application/json'}
for u in ('https://es.webuy.com/robots.txt', 'https://wss2.cex.es.webuy.io/v3/boxes?q=' + urllib.parse.quote('meta quest 2') + '&firstRecord=1&count=10&sortBy=relevance&sortOrder=desc', 'https://wss2.cex.es.webuy.io/v3/boxes/SVROCUQUE2256GBB/detail'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20) as r:
            print(u, r.status, r.read(1500).decode('utf8', 'replace'))
    except Exception as e:
        print(u, 'ERROR', e, getattr(e, 'read', lambda *_: b'')(300))
