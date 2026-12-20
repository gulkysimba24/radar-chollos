"""Modelos que estudia el radar. Cada línea: id | nombre | coches.net | Wallapop | filtro | Autohero | Instamotion | Otomoto | 2dehands | marca BOE | filtro BOE
El filtro es una expresión que debe cumplir el modelo del anuncio; «-» = esa web no se consulta para ese modelo."""
import re
T = r'''
golf|Volkswagen Golf|volkswagen/golf|volkswagen golf|^golf(?! (sportsvan|plus))|volkswagen-golf|volkswagen/golf|volkswagen/golf|volkswagen/golf|VOLKSWAGEN|golf
polo|Volkswagen Polo|volkswagen/polo|volkswagen polo|^polo|volkswagen-polo|volkswagen/polo|volkswagen/polo|volkswagen/polo|VOLKSWAGEN|polo
tiguan|Volkswagen Tiguan|volkswagen/tiguan|volkswagen tiguan|^tiguan(?! allspace)|volkswagen-tiguan|volkswagen/tiguan|volkswagen/tiguan|volkswagen/tiguan|VOLKSWAGEN|tiguan
troc|Volkswagen T-Roc|volkswagen/t-roc|volkswagen t-roc|^t-?roc|volkswagen-t-roc|volkswagen/t-roc|volkswagen/t-roc|volkswagen/t-roc|VOLKSWAGEN|t-roc
passat|Volkswagen Passat|volkswagen/passat|volkswagen passat|^passat|volkswagen-passat|volkswagen/passat|volkswagen/passat|volkswagen/passat|VOLKSWAGEN|passat
touran|Volkswagen Touran|volkswagen/touran|volkswagen touran|^touran|volkswagen-touran|volkswagen/touran|volkswagen/touran|volkswagen/touran|VOLKSWAGEN|touran
a1|Audi A1|audi/a1|audi a1|^a1|audi-a1|audi/a1|audi/a1|audi/a1|AUDI|^a1
a3|Audi A3|audi/a3|audi a3|^a3|audi-a3|audi/a3|audi/a3|audi/a3|AUDI|^a3
a4|Audi A4|audi/a4|audi a4|^a4(?! allroad)|audi-a4|audi/a4|audi/a4|audi/a4|AUDI|^a4
a5|Audi A5|audi/a5|audi a5|^a5|audi-a5|audi/a5|audi/a5|audi/a5|AUDI|^a5
q2|Audi Q2|audi/q2|audi q2|^q2|audi-q2|audi/q2|audi/q2|audi/q2|AUDI|^q2
q3|Audi Q3|audi/q3|audi q3|^q3|audi-q3|audi/q3|audi/q3|audi/q3|AUDI|^q3
q5|Audi Q5|audi/q5|audi q5|^q5|audi-q5|audi/q5|audi/q5|audi/q5|AUDI|^q5
serie1|BMW Serie 1|bmw/serie_1|bmw serie 1|^(serie 1|1er|1[1-4]\d)|bmw-1er|-|bmw/seria-1|bmw/118|BMW|^(m)?1[1-4]\d
serie3|BMW Serie 3|bmw/serie_3|bmw serie 3|^(serie 3|3er|3[1-4]\d)(?!.*gran turismo)|bmw-3er|-|bmw/seria-3|bmw/320|BMW|^(m)?3[1-4]\d
serie4|BMW Serie 4|bmw/serie_4|bmw serie 4|^(serie 4|4er|4[1-4]\d)|bmw-4er|-|bmw/seria-4|bmw/420|BMW|^(m)?4[1-4]\d
x1|BMW X1|bmw/x1|bmw x1|^x1|bmw-x1|bmw/x1|bmw/x1|bmw/x1|BMW|^x1
x3|BMW X3|bmw/x3|bmw x3|^x3|bmw-x3|bmw/x3|bmw/x3|bmw/x3|BMW|^x3
clasea|Mercedes Clase A|mercedes-benz/clase_a|mercedes clase a|^(clase a|a-klasse|a 1|a 2|a \d|a-class)|mercedes-benz-a-klasse|-|mercedes-benz/klasa-a|mercedes-benz/a klasse|MERCEDES|^a ?\d\d\d
clasec|Mercedes Clase C|mercedes-benz/clase_c|mercedes clase c|^(clase c(?!l)|c-klasse|c \d|c-class)|mercedes-benz-c-klasse|-|mercedes-benz/klasa-c|mercedes-benz/c klasse|MERCEDES|^c ?\d\d\d
gla|Mercedes GLA|mercedes-benz/clase_gla|mercedes gla|gla|mercedes-benz-gla|-|mercedes-benz/gla|mercedes-benz/gla|MERCEDES|gla
glc|Mercedes GLC|mercedes-benz/clase_glc|mercedes glc|glc|mercedes-benz-glc|-|mercedes-benz/glc|mercedes-benz/glc|MERCEDES|glc
mini|MINI 3 y 5 puertas|mini/mini|mini cooper|^(mini|cooper|one|3 p|5 p|3-t|5-t)(?!.*(countryman|clubman|paceman|cabrio))|mini-cooper|mini/cooper|-|mini/cooper|MINI|cooper|one
countryman|MINI Countryman|mini/countryman|mini countryman|countryman|mini-countryman|mini/countryman|mini/countryman|mini/countryman|MINI|countryman
leon|Seat León|seat/leon|seat leon|^le[oó]n|seat-leon|seat/leon|seat/leon|seat/leon|SEAT|le[oó]n
ibiza|Seat Ibiza|seat/ibiza|seat ibiza|^ibiza|seat-ibiza|seat/ibiza|seat/ibiza|seat/ibiza|SEAT|ibiza
ateca|Seat Ateca|seat/ateca|seat ateca|^ateca|seat-ateca|seat/ateca|seat/ateca|seat/ateca|SEAT|ateca
formentor|Cupra Formentor|cupra/formentor|cupra formentor|formentor|cupra-formentor|cupra/formentor|cupra/formentor|cupra/formentor|CUPRA|formentor
octavia|Skoda Octavia|skoda/octavia|skoda octavia|^octavia|skoda-octavia|skoda/octavia|skoda/octavia|skoda/octavia|SKODA|octavia
superb|Skoda Superb|skoda/superb|skoda superb|^superb|skoda-superb|skoda/superb|skoda/superb|skoda/superb|SKODA|superb
kodiaq|Skoda Kodiaq|skoda/kodiaq|skoda kodiaq|^kodiaq|skoda-kodiaq|skoda/kodiaq|skoda/kodiaq|skoda/kodiaq|SKODA|kodiaq
corolla|Toyota Corolla|toyota/corolla|toyota corolla|^corolla|toyota-corolla|toyota/corolla|toyota/corolla|toyota/corolla|TOYOTA|corolla
chr|Toyota C-HR|toyota/c-hr|toyota c-hr|^c-?hr|toyota-c-hr|toyota/c-hr|toyota/c-hr|toyota/c-hr|TOYOTA|c-hr
yaris|Toyota Yaris|toyota/yaris|toyota yaris|^yaris(?! cross)|toyota-yaris|toyota/yaris|toyota/yaris|toyota/yaris|TOYOTA|yaris
tucson|Hyundai Tucson|hyundai/tucson|hyundai tucson|^tucson|hyundai-tucson|hyundai/tucson|hyundai/tucson|hyundai/tucson|HYUNDAI|tucson
i30|Hyundai i30|hyundai/i30|hyundai i30|^i30|hyundai-i30|hyundai/i30|hyundai/i30|hyundai/i30|HYUNDAI|i30
sportage|Kia Sportage|kia/sportage|kia sportage|^sportage|kia-sportage|kia/sportage|kia/sportage|kia/sportage|KIA|sportage
focus|Ford Focus|ford/focus|ford focus|^focus|ford-focus|ford/focus|ford/focus|ford/focus|FORD|focus
kuga|Ford Kuga|ford/kuga|ford kuga|^kuga|ford-kuga|ford/kuga|ford/kuga|ford/kuga|FORD|kuga
astra|Opel Astra|opel/astra|opel astra|^astra|opel-astra|opel/astra|opel/astra|opel/astra|OPEL|astra
qashqai|Nissan Qashqai|nissan/qashqai|nissan qashqai|^qashqai|nissan-qashqai|nissan/qashqai|nissan/qashqai|nissan/qashqai|NISSAN|qashqai
xc40|Volvo XC40|volvo/xc40|volvo xc40|^xc ?40|volvo-xc40|volvo/xc40|volvo/xc-40|volvo/xc40|VOLVO|xc ?40
xc60|Volvo XC60|volvo/xc60|volvo xc60|^xc ?60|volvo-xc60|volvo/xc60|volvo/xc-60|volvo/xc60|VOLVO|xc ?60
mx5|Mazda MX-5|mazda/mx-5|mazda mx-5|^mx-?5|mazda-mx-5|mazda/mx-5|mazda/mx-5|mazda/mx-5|MAZDA|mx-?5
'''
K = ('id', 'nombre', 'cn', 'wp', 'f', 'ah', 'im', 'pl', 'be', 'boe', 'fb')
U = []
for l in T.strip().splitlines():
    p = l.split('|')
    i = next(k for k in range(5, len(p)) if __import__('re').fullmatch(r'[a-z0-9]+(-[a-z0-9]+)+', p[k]) and (p[k + 1] == '-' or '/' in p[k + 1]))     # el filtro puede llevar «|»
    j = next(k for k in range(len(p) - 1, 0, -1) if p[k].isupper())
    U.append(dict(zip(K, p[:4] + ['|'.join(p[4:i])] + p[i:j] + [p[j], '|'.join(p[j + 1:])])))
if __name__ == '__main__':
    for u in U: print(u)

# Cómo tiene que llamarse cada modelo en el título: Otomoto cuela a veces otros coches en la búsqueda
NOMBRE = {'golf': 'golf',
          'polo': 'polo',
          'tiguan': 'tiguan',
          'troc': 't-? ?roc',
          'passat': 'passat',
          'touran': 'touran',
          'a1': '\\ba1\\b',
          'a3': '\\ba3\\b',
          'a4': '\\ba4\\b',
          'a5': '\\ba5\\b',
          'q2': '\\bq2\\b',
          'q3': '\\bq3\\b',
          'q5': '\\bs?q5\\b',
          'serie1': '(serie|seria|series) ?1\\b|1er|\\bm?1[1-4]\\d',
          'serie3': '(serie|seria) ?3\\b|3er|\\bm?3[1-4]\\d',
          'serie4': '(serie|seria) ?4\\b|4er|\\bm?4[1-4]\\d',
          'x1': '\\bx1\\b',
          'x3': '\\bx3\\b',
          'clasea': 'clase a\\b|klasa a|a-klasse|\\ba ?\\d{2,3}',
          'clasec': 'clase c\\b|klasa c|c-klasse|\\bc ?\\d{2,3}',
          'gla': '\\bgla',
          'glc': '\\bglc',
          'mini': 'mini|cooper|one|jcw',
          'countryman': 'countryman',
          'leon': 'le[oó]n',
          'ibiza': 'ibiza',
          'ateca': 'ateca',
          'formentor': 'formentor',
          'octavia': 'octavia',
          'superb': 'superb',
          'kodiaq': 'kodiaq',
          'corolla': 'corolla',
          'chr': 'c-?hr',
          'yaris': 'yaris',
          'tucson': 'tucson',
          'i30': 'i ?30',
          'sportage': 'sportage',
          'focus': 'focus',
          'kuga': 'kuga',
          'astra': 'astra',
          'qashqai': 'qashqai',
          'xc40': 'xc ?40',
          'xc60': 'xc ?60',
          'mx5': 'mx-? ?5|miata'}


def es_el_modelo(x):
    return x['web'] != 'Otomoto' or bool(re.search(NOMBRE[x['m']], x['t'], re.I))
