"""Lee el título y la descripción y decide si un anuncio sirve para comparar precios.

Clases: limpio (vale para el estudio), extras (lleva cosas que suben el precio), facil (fallo barato de arreglar),
nuevo (precintado), y las que se apartan: roto, bloqueado, replica, accesorio, busco, tienda, lote, dudoso.
"""
import re
import unicodedata

import catalogo


def norm(t):
    t = re.sub(r'(\d)[.,](\d)(?!\d\d)', r'\1p\2', t or '')           # 10,2 -> 10p2 (pulgadas), pero 1.200 no
    t = unicodedata.normalize('NFKD', t.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9+%€]+', ' ', t)).strip()


# «sin golpes», «nunca se ha reparado», «no tiene ningún arañazo»: se quitan antes de buscar averías
_MAL = (r'golpe\w*|aranaz\w*|aranad\w*|rasgun\w*|ray(a|as|on|ones|ado|ada|ados|adas|aduras?|azos?)|rot[oa]s?|rotura\w*|desperfecto\w*|dano\w*|fallo\w*|problema\w*|defecto\w*|averia\w*|'
        r'marca\w*|abolladura\w*|grieta\w*|drift|pixel\w* muerto\w*|bloqueo\w*|icloud|reparacion\w*|reparad[oa]|abiert[oa]|manipulad[oa]|mojad[oa]|quemad\w*|sobrecalent\w*|detalle\w*')
_NEG = re.compile(rf'\b(sin|ni|no|ningun|ninguna|nunca|jamas|cero|0|libre de|nada de)\b(?: (?!pero|aunque|excepto|salvo|menos|solo|carga|enciende|funciona|va|lee)\w+){{0,5}}? (?:{_MAL})(?: (?:ni|o|y) (?:\w+ )?(?:{_MAL}))*\b')

ROTO = re.compile(
    r'\b(para|por) (piezas|repuestos?|despiece|recambios?)\b|\bdespiece\b|\bpiezas sueltas\b|\bno (se )?(enciende|funciona|carga|va|arranca|prende|da imagen|lee|reconoce|conecta|gira|aspira|suena|coge)\b|'
    r'\b(averiad|estropead|defectuos|danad|rajad|reventad|partid|mojad|oxidad|quemad)[oa]s?\b|\brot[oa]s?\b|\brotura\b|\bcristal (roto|rajado|partido|astillado|picado)|\bpantalla (rota|rajada|partida|picada|quemada|negra|danada)|'
    r'\bpixel(es)? (muerto|quemado)|\b(linea|raya|franja|mancha|punto)s? (blanc\w+ |verde\w* |negr\w+ |vertical\w* )?en (la )?pantalla|\bburn ?in\b|\bsin imagen\b|\bplaca base\b|\bpara (arreglar|reparar)\b|'
    r'\b(hay|habria) que (arreglar|reparar|cambiarle (la pantalla|el cristal))|\bnecesita (reparacion|arreglo)|\bno le funciona|\bdejo de (funcionar|cargar|encender)|\bse (apaga|calienta|reinicia|sobrecalienta)\b|'
    r'\b(tuvo|tiene|lleva|con) un arreglo\b|\bcinta (aislante|gris|americana)\b|\bfalla\b|\btiene (un |algun )?(fallo|problema|defecto)|\bsolo funciona\b|\bfunciona a veces\b|\bpita\b|\bhuele a quemado\b|\btactil (no|falla)|\baltavoz (roto|no)|\bun (auricular|lado) no\b')
BLOQ = re.compile(r'\bbloquead[oa]\b|\bicloud (bloqueado|activo|puesto)|\bbloqueo de activacion\b|\bcon icloud\b|\bmdm\b|\bbanead[oa]\b|\bbaneo\b|\bno (se|recuerdo|tengo) la (contrasena|clave|cuenta)\b|\bgestionado por\b|\badministrado por\b')
REPLICA = re.compile(r'\breplicas?\b|\bclon(es|ico|icos)?\b|\bimitacion\b|\bcalidad (aaa|1 1|premium original)\b|\bno (son|es) original(es)?\b|\btipo (airpods|dyson|jbl|apple)\b|\bestilo (airwrap|dyson|airpods)\b|\bcompatible con (apple|dyson)\b(?! (pencil|music|tv|watch|home|carplay|fitness))|\bfals[oa]s?\b|\bal por mayor\b')
BUSCO = re.compile(r'^(busco|compro|se busca|se compra|necesito|cambio|intercambio|se cambia|alquilo|alquiler|se alquila|reparo|reparamos|reparacion)\b|\b(compramos|compro) (tu|tus|consolas|moviles|ipads?|playstation|todo)\b|\bservicio de (reparacion|alquiler)\b|\bse alquila\b|\bsolo cambio\b')
ACCES = re.compile(r'^(\d+ )?(fundas?|carcasas?|cases?|correas?|cargador(es)?|cajas?|teclados?|lapiz|pencil|soportes?|cables?|baterias?|bolsas?|maletas?|maletin|filtros?|cepillos?|protector(es)?|cristal(es)?|adaptador(es)?|base|dock|tapas?|'
                   r'placas?|pantallas?|ventilador|fuente|lector|juegos?|almohadillas?|volante|helices?|vaso|cuchillas?|accesorios?|joycons?|joy cons?|cabezal|tubo|peine|difusor|estuche|vinilos?|skins?|pegatinas?|repuestos?|recambios?|carga|kit de|objetivo|tarjetas?|figuras?|amiibo|manual|estacion|magic keyboard|smart (folio|keyboard|cover)|apple pencil)\b|'
                   r'^(auricular|airpod) (izquierdo|derecho)|\b(auricular|airpod) (izquierdo|derecho)( suelto)?$|\bestuche de carga\b|\bsolo (la )?(caja|base|estuche|funda|carcasa|correa|mando)\b|\bcaja vacia\b|\bsolo el? (cargador|estuche)\b')
PARA = re.compile(r'\b(funda|carcasa|correa|cargador|teclado|soporte|bateria|filtro|cepillo|protector|bolsa|maleta|base|dock|juegos?|accesorios?|repuestos?|recambios?|volante|auriculares|disco duro|camara)\b.{0,25}\b(para|de|compatible) (la |el |tu )?(ipad|apple watch|airpods|ps ?[45]|play|xbox|switch|nintendo|steam|quest|go ?pro|dji|garmin|dyson|jbl|kindle|roomba|roborock|thermomix)')
LOTE = re.compile(r'\blote\b|\bpack de \d|\bvarios\b|\bvarias\b|\b(dos|tres|2|3|4|5) (ipads?|consolas?|relojes|altavoces|kindles?|gopros?|dysons?|airpods)\b|\bunidades\b')
TIENDA = re.compile(r'\breacondicionad[oa]s?\b|\brefurbished\b|\bgarantia de (3|6|12|18|24|36|un|dos|tres|1|2)\b|\b(1|2|3|un|dos|tres|6|12|24|36) (anos?|meses) de garantia\b|\bsomos (una )?(tienda|empresa)|\bnuestra (tienda|web)|\bvisitanos\b|\btienda fisica\b|\bfinanciacion\b|\bcash converters\b|\bcex\b|\bfactura con iva\b')
NUEVO = re.compile(r'\bprecintad[oa]s?\b|\bsin (abrir|estrenar|desprecintar)\b|\ba estrenar\b|\bnuev[oa] sin (usar|abrir)\b|\bsealed\b|\bno (se ha )?(abierto|estrenado)\b')
EXTRAS = {
    'ipad': r'\b(apple |con )?pencil\b|\blapiz\b|\bteclado\b|\bkeyboard\b|\bcellular\b|\b[45]g\b|\blte\b|\bsim\b',
    'airpods': r'$^',
    'watch': r'\bcellular\b|\blte\b|\b4g\b|\bcorreas\b|\bacero\b|\btitanio\b|\bhermes\b|\bnike\b',
    'ps': r'\b\d* ?juegos\b|\bcon (el )?juego|\b(2|dos|3|tres) mandos\b|\b(ps ?)?vr ?2?\b|\brealidad virtual\b|\bauriculares\b|\bvolante\b|\b[248] ?tb\b|\bedicion\b|\bgta\b|\bfifa\b|\bfc ?2\d\b',
    'xbox': r'\b\d* ?juegos\b|\b(2|dos) mandos\b|\b2 ?tb\b|\bvolante\b|\bedicion\b', 'switch': r'\b\d* ?juegos\b|\bcon (el )?juego|\b(2|dos) mandos\b|\bpro controller\b|\bmando pro\b|\bedicion\b|\bzelda\b|\bpokemon\b|\bmario\b|\banimal crossing\b|\bpirat\w+|\bchip\b',
    'portatiles': r'\bjuegos\b|\bestacion\b|\bdock\b|\belite strap\b|\bcorrea elite\b', 'mandos': r'\b(2|dos|3|tres) mandos\b|\bestacion\b|\bbase de carga\b|\bedicion\b',
    'gopro': r'\b(muchos |varios |todos los )?accesorios\b|\bcreator\b|\bcombo\b|\b(2|3|dos|tres) baterias\b|\bmedia mod\b|\bpalo\b|\bkit\b', 'drones': r'\bcombo\b|\bfly more\b|\b(2|3|dos|tres) baterias\b|\brc\b',
    'garmin': r'\bsolar\b|\bsapphire\b|\bzafiro\b|\bpro\b|\btitanio\b|\bmusic\b|\bcorreas\b', 'dyson': r'\b(2|dos) baterias\b|\bestacion\b|\bsoporte de pie\b',
    'altavoces': r'\bpareja\b|\b(2|dos)\b (unidades|altavoces|sonos)|\bpar de\b', 'cascos': r'$^',
    'camaras': r'\bobjetivos\b|\b(2|dos|varios) objetivos\b|\b(50|35|55 210|16 50|18 55|15 45|sigma|tamron)\b.{0,20}\b(y|\+|mas)\b|\bkit\b|\btripode\b|\baccesorios\b|\bcarretes?\b|\bfilm\b|\bsolo cuerpo\b',
    'lectores': r'\bsignature\b|\b(32|64) ?gb\b', 'cocina': r'\bcook ?key\b|\bvarom\b.*\bextra\b|\b(2|dos) vasos\b|\baccesorios\b',
    'retro': r'\b\d* ?juegos?\b|\b(2|dos|3|tres|4) mandos\b|\bedicion\b|\bzelda\b|\bpokemon\b|\bmario\b|\banimal crossing\b|\bpirat\w+|\bluma\b|\bchip\b|\br4\b|\bflashcard\b|\bips\b|\bliberada\b|\bhack\w*|\bcfw\b',
    'cafe': r'\bmolinillo aparte\b|\baccesorios extra\b', 'dj': r'\bflightcase\b|\bmaleta\b|\baltavoces\b|\bcascos\b|\bauriculares\b|\bmicro\w*|\bstudio\b|\bpack\b',
    'bebe': r'\bcapazo\b|\bhuevo\b|\bmaxi ?cosi\b|\bgrupo 0\b|\bturtle\b|\btrio\b|\bduo\b|\bpatinete\b|\bnewborn\b|\b0 ?\+',
}
EXTRAS = {k: re.compile(v) for k, v in EXTRAS.items()}
FACIL = {
    'drift': re.compile(r'\bdrift\w*|\bjoysticks? (se mueve|falla|desgastad\w+|roto)|\bse mueve sol[oa]\b'),
    'bateria': re.compile(r'\bbateria (dura poco|gastada|agotada|desgastada|muerta|mal|floja|para cambiar|no (dura|aguanta))|\b(cambiar|cambiarle) la bateria\b|\bsin bateria\b|\bfalta la bateria\b'),
    'cargador': re.compile(r'\bsin (el )?cargador\b|\bno (incluye|tiene|lleva|trae|dispone de) (el )?cargador\b|\bfalta (el )?cargador\b|\bcargador no incluido\b'),
    'cable': re.compile(r'\bsin (los )?cables?\b|\bno (incluye|tiene|trae) (los )?cables?\b|\bfaltan? (el |los )?cables?\b'),
    'mando': re.compile(r'\bsin (el )?(mandos?|joycons?|joy cons?)\b|\bno (incluye|tiene|trae) (el )?mando\b|\bfalta (el )?mando\b'),
    'correa': re.compile(r'\bsin (la )?correa\b|\bfalta (la )?correa\b|\bcorrea (rota|gastada)\b'),
    'almohadillas': re.compile(r'\balmohadillas? (rotas?|gastadas?|peladas?|desgastadas?)|\bsin almohadillas\b'),
    'helices': re.compile(r'\bhelices? (rotas?|gastadas?)|\bsin helices\b|\bfalta una helice\b'),
}
CAPS = re.compile(r'\b(16|32|64|128|256|512|825)\s?(?:gb|gigas?|g)\b|\b([12])\s?tb\b')


def capacidad(t):
    c = {(a + ' GB') if a else (b + ' TB') for a, b in CAPS.findall(t)}
    return c.pop() if len(c) == 1 else ('?' if c else None)


def clasificar(titulo, desc, tienda=False):
    """-> (modelo o None, clase, [fallos fáciles], capacidad, motivo)"""
    t, d = norm(titulo), norm(desc)[:1500]
    m = catalogo.reconocer(t)
    if not m:
        return None, 'otro', [], None, ''
    fam, todo = m['fam'], (t + ' . ' + d)
    # título genérico («PlayStation 5», «Nintendo Switch») pero la descripción dice que es otro modelo
    if m['id'] == 'ps5-disco':
        dig, slim = re.search(r'\b(digital edition|edicion digital|version digital|sin lector|modelo digital|es (la )?digital|(ps ?5|play ?station ?5)\)? (blanca |slim )?digital|digital (de )?(chasis|825))\b', d), re.search(r'\bslim\b', d)
        m = catalogo.MODELOS['ps5-slim-dig' if dig and slim else 'ps5-dig' if dig else 'ps5-slim' if slim else 'ps5-disco']
    elif m['id'] == 'ps5-slim' and re.search(r'\b(digital edition|edicion digital|version digital|sin lector|modelo digital)\b', d):
        m = catalogo.MODELOS['ps5-slim-dig']
    elif m['id'] == 'switch' and re.search(r'\b(oled|lite)\b', d):
        m = catalogo.MODELOS['switch-oled' if 'oled' in d else 'switch-lite']
    elif m['id'] == 'airpods-4' and re.search(r'\bcon cancelacion|\banc\b', d):
        m = catalogo.MODELOS['airpods-4-anc']
    cap = capacidad(t) or capacidad(d)
    def sale(clase, motivo, f=()):
        return m, clase, list(f), cap, motivo
    if BUSCO.search(t) or re.match(r'(busco|compro|se busca)\b', d):
        return sale('busco', 'busca o cambia, no vende')
    if ACCES.search(t) and not re.match(r'(caja|kit|pack) .*(incluye|con) ', t):
        return sale('accesorio', 'es un accesorio')
    if re.search(r'\b(izquierd[oa]|derech[oa]|left|right)\b', t) and fam in ('airpods', 'switch', 'portatiles', 'cascos'):
        return sale('accesorio', 'solo es una pieza')
    raro = catalogo.algo_delante(t, fam)
    if raro:
        return sale('accesorio', f'puede ser un juego o accesorio («{raro}»)')
    if re.search(r'(?<!con )(?<!y )(?<!mas )(?<!\+ )(?<!incluye )\b(soportes?|support|fundas?|case|skins?|carcasas?|organizador|recambios?)\b', t):
        return sale('accesorio', 'es un accesorio')
    if fam == 'ps' and re.search(r'\b(ps ?)?vr ?2?\b|\bpsvr ?2?\b|\brealidad virtual\b', t) and not re.search(r'\bconsola\b|\bslim\b|\bpro\b|\b(1 ?tb|825|500) ?gb\b|\+', t):
        return sale('accesorio', 'son las gafas, no la consola')
    if PARA.search(t):
        return sale('accesorio', 'es un accesorio')
    if REPLICA.search(todo):
        return sale('replica', f'dice «{REPLICA.search(todo).group(0)}»')
    if BLOQ.search(_NEG.sub(' ', todo)):
        return sale('bloqueado', f'dice «{BLOQ.search(_NEG.sub(chr(32), todo)).group(0)}»')
    if re.search(r'\b(reservad[oa]|vendid[oa])\b', t):
        return sale('dudoso', 'pone reservado o vendido')
    limpio = _NEG.sub(' ', todo)                  # «sin drift» no es drift; «sin cargador» sí es que falta
    faciles = [k for k in catalogo.FAMILIAS[fam]['arreglo'] if k in FACIL and FACIL[k].search(limpio if k in ('drift', 'bateria') else todo)]
    otros = [k for k in FACIL if k not in catalogo.FAMILIAS[fam]['arreglo'] and k != 'cable' and FACIL[k].search(limpio)]
    if re.search(r'\bsolo (la )?consola\b|\bsin (ningun )?accesorios?\b', todo) and fam in ('switch', 'ps', 'xbox') and m['id'] != 'ps-portal':
        faciles = [k for k in catalogo.FAMILIAS[fam]['arreglo'] if k in faciles or k in ('cargador', 'cable') or (k == 'mando' and m['id'] != 'switch-lite')]
    for k in faciles:
        limpio = FACIL[k].sub(' ', limpio)
    limpio = re.sub(r'\b(cristal|vidrio) templado\b|\bfunda (rota|gastada)|\bcaja (rota|abierta|golpeada)', ' ', limpio)
    r = ROTO.search(limpio)
    if r:
        return sale('roto', f'dice «{r.group(0).strip()}»')
    if LOTE.search(t):
        return sale('lote', 'son varios productos')
    if tienda or TIENDA.search(todo):
        return sale('tienda', 'lo vende una tienda')
    if NUEVO.search(todo):
        return sale('nuevo', 'precintado')
    if otros:
        return sale('roto', f'le falta o falla: {otros[0]}')
    if faciles:
        return sale('facil', ', '.join(faciles), faciles)
    if cap == '?' and catalogo.FAMILIAS[fam]['cap']:
        return sale('dudoso', 'pone varias capacidades')
    todo = re.sub(r'\b(todos )?(sus|los|con sus) accesorios( originales)?\b|\baccesorios originales\b', ' ', todo)
    e = None if m['id'].startswith('aw-ultra') else EXTRAS[fam].search(todo)
    if e:
        return sale('extras', f'lleva «{e.group(0).strip()}»')
    return sale('limpio', '')


def sin_mando(a):
    """Una consola que en ningún sitio dice que lleve mando: se cuenta como que falta hasta que lo aclare."""
    fam = catalogo.MODELOS[a['m']]['fam'] if a['m'] in catalogo.MODELOS else ''
    if fam not in ('ps', 'xbox', 'switch') or a['m'] in ('ps-portal', 'switch-lite') or 'mando' in (a.get('ff') or []):
        return False
    t = (a['t'] + ' ' + (a.get('de') or '')).lower()
    return not re.search(r'mando|dual ?sense|dual ?shock|controlador|controller|gamepad|complet[ao]|joy|todo incluido|todos sus accesorios', t)
