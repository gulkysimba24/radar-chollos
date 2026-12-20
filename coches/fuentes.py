"""Lectura de anuncios. Cada función devuelve coches en el mismo formato.

El programa se identifica con su nombre, espera entre consultas, usa solo direcciones que permite el robots.txt de cada web
y, si una web lo rechaza, la deja hasta el día siguiente. No se disfraza ni busca otra entrada.
"""
import datetime as dt
import html
import json
import re
import subprocess
import sys
import time
import urllib.parse as up

UA = 'radar-coches/1.0 (uso personal; 1 pasada al dia)'
AVISOS = {}
MALO = re.compile(r'unfall(?!frei)|defekt|bastler|motorschaden|getriebeschaden|ersatzteil|schlachtfest|averiad|accidentad|siniestr|para piezas|'
                  r'despiece|volante (ingl|a la der)|no arranca|culata|motor roto|uszkodzon|powypadk|anglik|schade\b|voor onderdelen|'
                  r'übernahme|cesja|\bsuche\b|alquiler|busco|compro\b|renting', re.I)
EXTRAS = {k: re.compile(v, re.I) for k, v in {
    'Techo panorámico': r'\bpano|schiebedach|techo (solar|practicable)|open dak|szyberdach', 'Cuero': r'\bleder|cuero|\bleer\b|lederen|sk[oó]r[az]',
    'Faros LED': r'\bled\b|matrix|xenon|xen[oó]n', 'Cuadro digital': r'virtual|digital|active ?info|live cockpit', 'Navegador': r'\bnav',
    'Cámara': r'kamera|c[aá]mara|camera|\brfk\b', 'Crucero adaptativo': r'\bacc\b|adaptive cruise|adaptativo|distronic',
    'Asientos calefactables': r'sitzh|\bshz\b|calefact|verwarmde', 'CarPlay': r'carplay|car play|app[- ]connect',
    'Bola de remolque': r'\bahk\b|anh[aä]ngerk|trekhaak|remolque|\bhak\b'}.items()}
FAMILIAR = re.compile(r'touring|avant|variant|combi|kombi|sportstourer|sports tourer|\bst\b|sportbrake|estate|sportwagon|touring sports|sports wagon|\bsw\b|familiar|turnier|\bt-modell|caravan', re.I)
AUTO = re.compile(r'dsg|s[ -]?tronic|steptronic|tiptronic|automat|\baut\b|geartronic|multidrive|\bat\b|\bdct\b|xtronic|\bedc\b|powershift|\d{3}d?i?a\b|\bcvt\b', re.I)


def get(url, *cab, pausa=1.6):
    o = subprocess.run(['curl', '-sL', '--compressed', '-m', '45', '-w', '\n%{http_code}', '-A', UA, *cab, url], capture_output=True)
    t, _, c = o.stdout.decode('utf8', 'ignore').rpartition('\n')
    time.sleep(pausa)
    return int(c or 0), t


def aviso(web, c):
    AVISOS[web] = c
    print('aviso:', web, c, file=sys.stderr)


def num(s):
    s = re.sub(r'\D', '', str(s or ''))
    return int(s) if s else None


def nextdata(t):
    m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    return json.loads(m[1])['props']['pageProps'] if m else {}


def extras(t):
    return [k for k, r in EXTRAS.items() if r.search(t)]


def coche(pais, web, i, u, titulo, texto, precio, km, ano, cv, comb, sitio, url, foto, pub=None, auto=None, **mas):
    t = f'{titulo} {texto}'
    if not (precio and km and ano and cv and comb) or MALO.search(t) or not (2014 <= ano <= 2025 and 3000 <= km <= 230000 and 3500 <= precio <= 70000 and 60 <= cv <= 450):
        return None
    d = dict(id=f'{pais}-{i}', m=u['id'], pais=pais, web=web, t=re.sub(r'\s+', ' ', titulo).strip()[:80], p=round(precio), km=int(km), a=int(ano), cv=int(cv), f=comb,
             b=1 if FAMILIAR.search(titulo) else 0, at=bool(AUTO.search(t)) if auto is None else bool(auto), z=sitio or '', u=url, i=foto or '', x=extras(t), pub=(pub or '')[:10])
    d.update({k: v for k, v in mas.items() if v not in (None, '', False)})
    return d


def cochesnet(u):
    """España. Año a año y hasta 4 páginas de cada uno (su robots.txt permite hasta la 6)."""
    for a, b in ((2015, 2016), (2017, 2017), (2018, 2018), (2019, 2019), (2020, 2020), (2021, 2021), (2022, 2022), (2023, 2023), (2024, 2025)):
        for n in range(1, 5):
            c, t = get(f"https://www.coches.net/{u['cn']}/segunda-mano/?MinYear={a}&MaxYear={b}" + (f'&pg={n}' if n > 1 else ''), pausa=8)     # despacio: si va deprisa, deja de enseñar anuncios
            if c != 200:
                return aviso('coches.net', c)
            m = re.search(r'__staticRouterHydrationData = JSON\.parse\((".*?")\);', t, re.S)
            L = []

            def busca(o):
                if isinstance(o, dict):
                    if o.get('title') and 'km' in o and o.get('url'):
                        L.append(o)
                    else:
                        [busca(v) for v in o.values()]
                elif isinstance(o, list):
                    [busca(v) for v in o]
            if not m:                                       # responde, pero sin anuncios: no quiere programas
                return aviso('coches.net', 'sin anuncios')
            busca(json.loads(json.loads(m[1])))
            L = [x for x in L if re.search(u['f'], x.get('model', ''), re.I) or x.get('model', '').lower().replace(' ', '-') == u['cn'].split('/')[1]]
            for x in L:
                g = (x.get('fuelType') or '').lower()
                f = 'p' if 'enchuf' in g else 'h' if 'híbr' in g or 'hibr' in g else 'e' if 'el' in g[:2] else 'd' if g.startswith('d') else 'g' if 'gasol' in g else None
                yield coche('ES', 'coches.net', 'cn' + str(x['id']), u, x['title'], '', x.get('price'), x.get('km'), x.get('year'), x.get('hp'), f, (x.get('location') or {}).get('mainProvince'),
                            'https://www.coches.net' + x['url'], x.get('imgUrl'), x.get('publicationDate'), pro=x.get('isProfessional'), med=x.get('priceAverageIndicator'))
            if len(L) < 20:
                break


def wallapop(u):
    for a, b in ((2015, 2019), (2020, 2025)):
        url = 'https://api.wallapop.com/api/v3/search?' + up.urlencode(dict(source='search_box', keywords=u['wp'], category_id=100, latitude=40.2842, longitude=-3.7942,
                                                                          order_by='newest', min_year=a, max_year=b, min_sale_price=3500))
        for _ in range(3):
            c, t = get(url, '-H', 'X-DeviceOS: 0', pausa=6)
            if c != 200:
                return aviso('Wallapop', c)
            j = json.loads(t)
            for x in j.get('data', {}).get('section', {}).get('payload', {}).get('items', []):
                y, l = x.get('type_attributes') or {}, x.get('location') or {}
                if not re.search(u['f'], y.get('model') or '', re.I) or (x.get('reserved') or {}).get('flag'):
                    continue
                g = (y.get('engine') or '').lower()
                f = {'gasoline': 'g', 'gasoil': 'd', 'electric': 'e'}.get(g) or ('h' if 'hybrid' in g else None)
                im = ((x.get('images') or [{}])[0].get('urls') or {}).get('small')
                yield coche('ES', 'Wallapop', x['id'], u, f"{y.get('brand')} {y.get('model')} {y.get('version') or ''}", f"{x.get('title')} {x.get('description')}", x['price']['amount'], y.get('km'),
                            y.get('year'), y.get('horsepower'), f, f"{l.get('city')} ({l.get('region2')})", 'https://es.wallapop.com/item/' + x['web_slug'], im,
                            dt.datetime.fromtimestamp(x['created_at'] / 1000, dt.timezone.utc).isoformat() if x.get('created_at') else '', y.get('gearbox') == 'Automatic')
            n = (j.get('meta') or {}).get('next_page')
            if not n:
                break
            url = 'https://api.wallapop.com/api/v3/search?next_page=' + up.quote(n)


def _ah_datos(t):
    i = t.find('window.__APOLLO_STATE__')
    if i < 0:
        return None
    r, _ = json.JSONDecoder().raw_decode(t[t.index('=', i) + 1:].lstrip())
    out = []

    def w(o):
        if isinstance(o, dict):
            for v in o.values():
                if isinstance(v, dict) and 'total' in v and isinstance(v.get('data'), list) and (not v['data'] or 'offerPrice' in v['data'][0]):
                    out.append(v)
                else:
                    w(v)
        elif isinstance(o, list):
            [w(v) for v in o]
        elif isinstance(o, str) and '"offerPrice"' in o and o[:1] in '{[':
            w(json.loads(o))
    w(r)
    return max(out, key=lambda v: len(v['data'])) if out else dict(total=0, data=[])


AH_F = {1039: 'g', 1040: 'd', 1044: 'e', 1046: 'p', 1045: 'h'}


def autohero(U, pais='DE', lo=2016, hi=2024):
    """Cadena con 8.800 coches en Alemania y también en España. Se parte por año y precio hasta que caben en pantalla."""
    pend = [(a, 4000, 70000) for a in range(lo, hi + 1)]
    while pend:
        a, p0, p1 = pend.pop()
        q = f'yearMin={a}&yearMax={a}&priceMin={p0}&priceMax={p1}'
        for orden in ('price_asc', 'price_desc'):
            c, t = get(f"https://www.autohero.com/{pais.lower()}/search/?{q}&sort={orden}")
            if c != 200:
                return aviso('Autohero', c)
            r = _ah_datos(t)
            if r is None:
                return aviso('Autohero', 'sin datos')
            for x in r['data']:
                mod = f"{x['model']} {x.get('subType') or ''}"
                u = next((u for u in U if u['cn'].split('/')[0].replace('-', ' ')[:6] == x['manufacturer'].lower().replace('-', ' ')[:6] and re.search(u['f'], mod, re.I)), None)
                if not u:
                    continue
                f = AH_F.get(x.get('fuelType'))
                if f in ('g', 'd') and re.search(r'hybrid', x.get('subType') or '', re.I) and 'ild' not in (x.get('subType') or ''):
                    f = 'h'
                im = (x.get('mainImageUrl') or '').replace('{size}', '650x433-')
                tit = f"{x['manufacturer']} {mod} {x.get('subTypeExtra') or ''}"
                yield coche(pais, 'Autohero', 'ah' + x['id'], u, tit, '', x['offerPrice']['amountMinorUnits'] / 100, x['mileage']['distance'], x['builtYear'], x.get('horsePower'), f,
                            'Alemania' if pais == 'DE' else (x.get('esBranch') or {}).get('city') or 'España', f"https://www.autohero.com/{pais.lower()}/{x['carUrlTitle']}/id/{x['id']}/", im,
                            re.sub(r'^(\d{4})(\d\d)(\d\d).*', r'\1-\2-\3', x.get('firstPublishedAt') or ''), x.get('gearType') == 1139, pro=True, co2=x.get('co2Value'),
                            iva=x.get('vatType') == 1054, dan=x.get('numberOfDamages'), acc=x.get('numberOfAccidents'), due=x.get('carPreownerCount'))
            if r['total'] <= 24:
                break
            if r['total'] > 48:
                if p1 - p0 > 300:
                    L = sorted(x['offerPrice']['amountMinorUnits'] / 100 for x in r['data'])
                    med = int((p0 + p1) / 2) if p1 < 70000 else max(int(L[-1]) + 1, int(p0 * 1.6))
                    med = min(med, p1 - 1)
                    pend += [(a, p0, med), (a, med + 1, p1)]
                break


FEAT = {'PANORAM': 'Techo panorámico', 'INTERIORMATERIAL_FULL_LEATHER': 'Cuero', 'INTERIORMATERIAL_LEATHER': 'Cuero', 'HEADLIGHTSTYPE_LED': 'Faros LED', 'DIGITAL_COCKPIT': 'Cuadro digital',
        'NAVIGATION': 'Navegador', 'CAMERA': 'Cámara', 'CRUISECONTROL_ADAPTIVE': 'Crucero adaptativo', 'SEATS_HEATED': 'Asientos calefactables', 'APPLE_CARPLAY': 'CarPlay', 'TRAILER': 'Bola de remolque'}


def instamotion(u):
    if u['im'] == '-':
        return
    for n in range(1, 5):
        c, t = get(f"https://www.instamotion.com/de/autos/{u['im']}?registration-date-from=2016&registration-date-to=2024" + (f'&page={n}' if n > 1 else ''))
        if c == 404:
            return
        if c != 200:
            return aviso('Instamotion', c)
        L = (nextdata(t).get('searchResults') or {}).get('items', [])
        for x in L:
            F = ' '.join(x.get('catalog_features') or [])
            if x.get('location_country') != 'COUNTRY_GERMANY' or not re.search(u['f'], x.get('model') or '', re.I):
                continue
            f = 'p' if 'PLUG' in F else 'h' if 'HYBRID' in F else 'd' if 'FUELTYPE_DIESEL' in F else 'e' if 'ELECTRIC' in F.split('FUELTYPE_')[-1][:8] else 'g'
            r = coche('DE', 'Instamotion', 'im' + str(x['id']), u, x['title'], '', x['price_information']['nice_price_data']['price'], x.get('mileage'), num((x.get('registration_date') or '')[:4]), x.get('power_hp'),
                      f, 'Concesionario alemán', f"https://www.instamotion.com/de/auto/{x['id']}/{x['slug']}", (x.get('images') or [''])[0], '', 'TRANSMISSION_AUTO' in F, pro=True,
                      co2=(x.get('emission') or {}).get('co2'), iva=x.get('vat_reclaimable'))
            if r:
                r['x'] = sorted({v for k, v in FEAT.items() if k in F})
                r['b'] = int('ESTATE' in F)
                r['fs'] = (x.get('images') or [])[:14]
                yield r
        if len(L) < 20:
            return


def dosdehands(u):
    for n in range(1, 5):
        c, t = get(f"https://www.2dehands.be/l/auto-s/{u['be'].split('/')[0]}/q/{up.quote_plus(u['be'].split('/')[1].replace('-', ' '))}/" + ('' if n == 1 else f'p/{n}/'))
        if c == 404:
            return
        if c != 200:
            return aviso('2dehands', c)
        L = (nextdata(t).get('searchRequestAndResponse') or {}).get('listings', [])
        for x in L:
            a = {k['key']: k.get('value') for k in x.get('extendedAttributes', []) + x.get('attributes', [])}
            op = ' '.join(v for k in x.get('attributes', []) if k['key'] == 'options' for v in k.get('values', []))
            l, tx = x.get('location') or {}, f"{x['title']} {x.get('description') or ''}"
            if l.get('abroad') or not re.search(u['f'], a.get('model') or '', re.I):
                continue
            cv = re.search(r'\b(\d{2,3}) ?(pk|cv|ch|hp)\b', tx, re.I)
            kw = re.search(r'\b(\d{2,3}) ?kw\b', tx + ' ' + str(a.get('enginePower') or a.get('engineHorsepower') or ''), re.I)
            cv = int(cv[1]) if cv else round(int(kw[1]) * 1.36) if kw else None
            g = a.get('fuel') or ''
            f = {'Benzine': 'g', 'Diesel': 'd', 'Elektrisch': 'e'}.get(g) or ('p' if 'lug' in g else 'h' if 'ybri' in g else None)
            im = ['https:' + i if i.startswith('//') else i for i in x.get('imageUrls') or []]
            r = coche('BE', '2dehands', x['itemId'], u, x['title'], x.get('description') or '', (x['priceInfo'].get('priceCents') or 0) / 100, num(a.get('mileage')), num(a.get('constructionYear')), cv, f,
                      l.get('cityName'), 'https://www.2dehands.be' + x['vipUrl'], im[0] if im else '', '', a.get('transmission') == 'Automaat')
            if r:
                r['x'], r['b'], r['fs'] = extras(tx + ' ' + op), int(bool(FAMILIAR.search(x['title'])) or 'Break' in str(a.get('body'))), im[:10]
                yield r
        if len(L) < 25:
            return


def otomoto(u, cambio):
    if u['pl'] == '-':
        return
    for a, b in ((2015, 2018), (2019, 2021), (2022, 2024)):
        c, t = get(f"https://www.otomoto.pl/osobowe/{u['pl']}/od-{a}?" + up.urlencode({'search[filter_float_year:to]': b}))
        if c == 404:
            return
        if c != 200:
            return aviso('Otomoto', c)
        E = []
        for v in (nextdata(t).get('urqlState') or {}).values():
            if 'advertSearch' in (v.get('data') or ''):
                E = json.loads(v['data'])['advertSearch']['edges']
                break
        for e in E:
            x = e['node']
            y, pr = {k['key']: k['value'] for k in x['parameters']}, x['price']['amount']
            f = {'petrol': 'g', 'diesel': 'd', 'hybrid': 'h', 'plugin-hybrid': 'p', 'electric': 'e'}.get(y.get('fuel_type'))
            s = f"{x['title']} {y.get('version', '').replace('ver-', '').replace('-', ' ')}"
            yield coche('PL', 'Otomoto', x['id'], u, x['title'], f"{s} {x.get('shortDescription') or ''}", pr['units'] / (cambio if pr['currencyCode'] == 'PLN' else 1), num(y.get('mileage')), num(y.get('year')),
                        num(y.get('engine_power')), f, ((x.get('location') or {}).get('city') or {}).get('name'), x['url'], (x.get('thumbnail') or {}).get('x2'), x.get('createdAt'), y.get('gearbox') == 'automatic',
                        pro=x['seller']['__typename'] == 'ProfessionalSeller')


def fotos_autohero(url):
    """Daños que declara Autohero en la ficha, con su foto de cerca, y fotos del coche: [(pieza, tipo, foto)], [fotos]."""
    c, t = get(url)
    if c != 200:
        return None
    t = re.sub(r'\\+', '', t.replace('\\u002F', '/').replace('\\u003C', '<'))
    img = {a: b.replace('{size}', '864x576-') for a, b in re.findall(r'"CarDetailsImage:([^"]+)":\{[^{}]*?"fullUrl":"([^"]*?\{size\}[^"]*)"', t)}
    cerca = {d: img.get(i) for i, d in re.findall(r'"closeUpImage":\{"__ref":"CarDetailsImage:([^"]+)"\},"damage":\{"__ref":"CarDetailsDamage:([^"]+)"', t)}
    dan = [(a, b, cerca.get(i)) for i, a, b in re.findall(r'"__typename":"CarDetailsDamage","id":"([^"]*)","part":"([^"]*)","type":"([^"]*)"', t)]
    return dan, list(dict.fromkeys(re.findall(r'https://[^"\s,{}]+?autohero\.com/[^"\s,{}]+?/864x576-[^"\s,{}]+?\.jpg', t))), 1 if '"bodyType":"Kombi"' in t else 0
