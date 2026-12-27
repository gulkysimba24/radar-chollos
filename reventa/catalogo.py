"""Qué productos estudia el radar de reventa y cómo reconocer cada modelo exacto.

Cada modelo: (id, nombre, expresión sobre el título ya normalizado, precio mínimo y máximo creíble).
El orden importa: gana el primero que encaja, así que van primero los más específicos.
"""
import re

# familia: nombre, búsquedas, envío (S/M/L), arreglos fáciles con coste estimado, si la capacidad cambia el precio, falsificaciones, qué mirar
FAMILIAS = {
    'ipad': dict(nombre='iPad', busca=['ipad', 'ipad 9', 'ipad 10', 'ipad a16', 'ipad air', 'ipad air 5', 'ipad mini', 'ipad pro 11'], envio='S', cap=True,
                 arreglo={'cargador': 15}, mirar=['Que cierre su iCloud y lo restaure delante de ti', 'Que al encenderlo no diga que lo gestiona una empresa o un colegio', 'Toca toda la pantalla y prueba carga, wifi, cámaras y altavoces']),
    'watch': dict(nombre='Apple Watch', busca=['apple watch', 'apple watch se', 'apple watch ultra', 'apple watch series 7', 'apple watch series 8', 'apple watch series 9', 'apple watch series 10'], envio='S', cap=False,
                  arreglo={'cargador': 12, 'correa': 8}, mirar=['Que lo desenlace de su iPhone delante de ti', 'Batería: Ajustes › Batería › Salud, mejor por encima del 85 %', 'Mira que el cristal trasero no esté levantado']),
    'airpods': dict(nombre='AirPods', busca=['airpods pro', 'airpods max', 'airpods 3', 'airpods 4'], envio='S', cap=False, falsos=True, veto='El mercado está lleno de copias que se venden como originales: ni el precio de compra ni el de venta son de fiar.',
                    arreglo={}, mirar=['Hay muchísimos falsos: conéctalos a un iPhone y mira el número de serie en la web de Apple', 'Prueba la cancelación de ruido y los dos auriculares', 'Que los quite de su iCloud (Buscar)']),
    'ps': dict(nombre='PlayStation', busca=['ps5', 'ps5 slim', 'ps4 pro', 'ps4 slim', 'playstation portal'], envio='L', cap=False,
               arreglo={'mando': 40, 'cable': 8, 'drift': 12}, mirar=['Enciéndela y juega cinco minutos: que no pite ni se apague', 'Que entre en la tienda online (si está baneada, no entra)', 'Prueba el lector con un disco']),
    'xbox': dict(nombre='Xbox', busca=['xbox series s', 'xbox series x'], envio='L', cap=False,
                 arreglo={'mando': 40, 'cable': 8, 'drift': 12}, mirar=['Que cierre su cuenta y la restaure', 'Que entre en la tienda online', 'En la Series X, prueba el lector con un disco']),
    'switch': dict(nombre='Nintendo Switch', busca=['nintendo switch', 'nintendo switch oled', 'nintendo switch lite', 'nintendo switch 2'], envio='M', cap=False,
                   arreglo={'drift': 20, 'cargador': 15, 'cable': 8, 'mando': 55}, mirar=['Que entre en la eShop (si está baneada, no entra)', 'Mueve los joysticks en Ajustes › Mandos para ver si tienen drift', 'Prueba el dock en una tele si lo incluye']),
    'portatiles': dict(nombre='Consolas portátiles y realidad virtual', busca=['steam deck', 'meta quest 2', 'meta quest 3'], envio='M', cap=True,
                       arreglo={'cargador': 20}, mirar=['Que quite su cuenta y la restaure', 'Prueba los mandos o joysticks', 'Mira que las lentes o la pantalla no tengan arañazos']),
    'mandos': dict(nombre='Mandos', busca=['mando ps5', 'dualsense edge', 'mando xbox elite'], envio='S', cap=False, falsos=True,
                   arreglo={'drift': 12, 'bateria': 12}, mirar=['Conéctalo y suelta los joysticks: el personaje no debe moverse', 'Prueba gatillos, vibración y carga']),
    'gopro': dict(nombre='GoPro y cámaras de acción', busca=['gopro hero', 'gopro hero 11', 'gopro hero 12', 'dji osmo pocket 3', 'dji osmo action', 'insta360'], envio='S', cap=False,
                  arreglo={'bateria': 18, 'cargador': 10}, mirar=['Graba un vídeo y míralo', 'Que no tenga la lente rayada ni restos de agua', 'Que quite su cuenta']),
    'drones': dict(nombre='Drones DJI', busca=['dji mini'], envio='M', cap=False, arreglo={'helices': 12},
                   mirar=['Que lo desvincule de su cuenta de DJI', 'Hazlo volar un minuto y mira la imagen', 'Pregunta cuántas baterías trae y si se ha caído']),
    'garmin': dict(nombre='Relojes Garmin', busca=['garmin fenix', 'garmin forerunner', 'garmin venu', 'garmin instinct'], envio='S', cap=False,
                   arreglo={'cargador': 10, 'correa': 12}, mirar=['Que quite su cuenta de Garmin Connect', 'Pregunta cuántos días le dura la batería', 'Prueba el pulso y el GPS']),
    'dyson': dict(nombre='Dyson', busca=['dyson v8', 'dyson v10', 'dyson v11', 'dyson v15', 'dyson airwrap', 'dyson supersonic'], envio='L', cap=False, falsos=True,
                  arreglo={'bateria': 45, 'cargador': 25}, mirar=['Úsala dos minutos seguidos en potencia máxima', 'Airwrap y Supersonic: hay muchos falsos, pide la factura', 'Mira que el cepillo gire y no huela a quemado']),
    'altavoces': dict(nombre='Altavoces', busca=['jbl charge 5', 'jbl flip 6', 'jbl charge', 'jbl flip', 'jbl boombox', 'jbl xtreme', 'marshall altavoz', 'sonos', 'bose soundlink'], envio='M', cap=False, falsos=True,
                      arreglo={'cargador': 10}, mirar=['Ponlo alto: que no vibre ni se corte', 'JBL: hay falsos, conéctalo a la app JBL Portable', 'Que aguante sin el cargador puesto']),
    'cascos': dict(nombre='Auriculares', busca=['sony wh-1000xm4', 'sony wh-1000xm5', 'bose quietcomfort'], envio='S', cap=False, falsos=True,
                   arreglo={'almohadillas': 15}, mirar=['Conéctalos a la app de la marca: los falsos no aparecen', 'Prueba la cancelación de ruido y el micrófono', 'Mira que las bisagras no estén rajadas']),
    'camaras': dict(nombre='Cámaras de fotos', busca=['sony a6000', 'sony a6400', 'sony zv-1', 'sony zv-e10', 'canon m50', 'canon 250d', 'canon 2000d', 'instax mini'], envio='M', cap=False,
                    arreglo={'bateria': 20, 'cargador': 18}, mirar=['Haz fotos a una pared blanca: que no haya manchas', 'Pregunta cuántos disparos tiene', 'Prueba enfoque, flash y pantalla']),
    'lectores': dict(nombre='Libros electrónicos', busca=['kindle paperwhite', 'kindle oasis', 'kobo'], envio='S', cap=False,
                     arreglo={'cable': 6}, mirar=['Que quite su cuenta', 'Pasa varias páginas: que no queden rayas en la pantalla']),
    'cocina': dict(nombre='Cocina y robots', busca=['thermomix tm5', 'thermomix tm31', 'kitchenaid', 'roborock', 'roomba'], envio='L', cap=False,
                   arreglo={'bateria': 35}, mirar=['Enciéndelo y prueba todas las velocidades', 'Que incluya los accesorios principales', 'Robots: que limpie cinco minutos y vuelva solo a la base']),
    'retro': dict(nombre='Consolas retro', busca=['nintendo 3ds', 'new 3ds xl', 'nintendo 2ds', 'ps vita', 'psp', 'game boy advance', 'gamecube', 'nintendo 64', 'wii u'], envio='S', cap=False,
                  arreglo={'cargador': 10, 'bateria': 12}, mirar=['Mete un juego y juega cinco minutos', 'Prueba todos los botones y las dos pantallas', 'Mira que las bisagras no estén rajadas']),
    'cafe': dict(nombre='Cafeteras', busca=['cafetera delonghi magnifica', 'sage barista express', 'delonghi dedica', 'delonghi dinamica'], envio='L', cap=False,
                 arreglo={}, mirar=['Que haga dos cafés delante de ti', 'Que el vaporizador saque vapor', 'Mira debajo: que no pierda agua']),
    'dj': dict(nombre='Música y DJ', busca=['pioneer ddj', 'pioneer ddj 400', 'pioneer flx4', 'focusrite scarlett'], envio='M', cap=False,
               arreglo={'cable': 6}, mirar=['Conéctala a un portátil: que la reconozca', 'Mueve todos los controles', 'Que los deslizadores no salten solos']),
    'bebe': dict(nombre='Carritos de bebé', busca=['babyzen yoyo', 'bugaboo fox', 'bugaboo bee', 'bugaboo butterfly'], envio='L', cap=False,
                 arreglo={}, mirar=['Pliégalo y despliégalo tres veces', 'Prueba el freno y mira que las ruedas no bailen', 'Que los arneses cierren bien']),
}


def _ipad(n, extra=''):
    return rf'\bipad\b(?!.*\b(air|pro|mini)\b).*?\b({n})(\s?(a|gen\w*|th|g)\b|\b)(?!\s?(gb|p\d|pulgadas|inch)){extra}'


M = {
    'ipad': [
        ('ipad-pro11-m2', 'iPad Pro 11 M2', r'ipad pro.*\b11\b.*\bm2\b|ipad pro.*\bm2\b.*\b11\b', 300, 1000),
        ('ipad-pro11-m1', 'iPad Pro 11 M1', r'ipad pro.*\b11\b.*\bm1\b|ipad pro.*\bm1\b.*\b11\b', 220, 800),
        ('ipad-pro11-2020', 'iPad Pro 11 2020', r'ipad pro.*\b11\b.*\b2020\b|ipad pro.*\b2020\b.*\b11\b', 160, 600),
        ('ipad-pro11-2018', 'iPad Pro 11 2018', r'ipad pro.*\b11\b.*\b2018\b|ipad pro.*\b2018\b.*\b11\b', 130, 500),
        ('ipad-air-m2', 'iPad Air M2', r'ipad air.*\bm2\b', 280, 800),
        ('ipad-air5', 'iPad Air 5', r'ipad air.*(\bm1\b|\b5(a|th|gen\w*|g)?\b(?!\s?g)|quinta)', 180, 600),
        ('ipad-air4', 'iPad Air 4', r'ipad air.*(\b4(a|th|gen\w*|g)?\b(?!\s?g)|cuarta|\b2020\b)', 130, 480),
        ('ipad-air3', 'iPad Air 3', r'ipad air.*(\b3(a|th|gen\w*|g)?\b(?!\s?g)|tercera|\b2019\b)', 70, 320),
        ('ipad-mini7', 'iPad mini 7', r'ipad mini.*(\b7(a|th|gen\w*)?\b(?!\s?(p|g))|a17)', 260, 650),
        ('ipad-mini6', 'iPad mini 6', r'ipad mini.*(\b6(a|th|gen\w*)?\b(?!\s?g)|sexta)', 160, 520),
        ('ipad-mini5', 'iPad mini 5', r'ipad mini.*(\b5(a|th|gen\w*)?\b(?!\s?g)|quinta)', 80, 330),
        ('ipad-11', 'iPad 11 (A16)', _ipad('11|a16|undecima|2025'), 200, 520),
        ('ipad-10', 'iPad 10', _ipad('10|decima|10p9|2022'), 140, 480),
        ('ipad-9', 'iPad 9', _ipad('9|novena|2021'), 90, 380),
        ('ipad-8', 'iPad 8', _ipad('8|octava|2020'), 60, 300),
        ('ipad-7', 'iPad 7', _ipad('7|septima|2019'), 50, 240),
        ('ipad-6', 'iPad 6', _ipad('6|sexta|2018'), 35, 200),
    ],
    'watch': [
        ('aw-ultra3', 'Apple Watch Ultra 3', r'watch.*ultra ?3\b', 450, 1100),
        ('aw-ultra2', 'Apple Watch Ultra 2', r'watch.*ultra ?2\b', 300, 900),
        ('aw-ultra1', 'Apple Watch Ultra', r'watch.*ultra(?! ?[2-9])', 230, 750),
        ('aw-se2', 'Apple Watch SE 2', r'watch.*\bse\b.*(\b2(a|nd|gen\w*)?\b|segunda|2022|2023|2024)', 70, 300),
        ('aw-se1', 'Apple Watch SE 1', r'watch.*\bse\b(?!.*\b3\b)', 45, 220),
        ('aw-s10', 'Apple Watch 10', r'watch.*(\b10\b|\bs10\b)', 170, 550),
        ('aw-s9', 'Apple Watch 9', r'watch.*(\b9\b|\bs9\b)', 120, 420),
        ('aw-s8', 'Apple Watch 8', r'watch.*(\b8\b|\bs8\b)', 90, 350),
        ('aw-s7', 'Apple Watch 7', r'watch.*(\b7\b|\bs7\b)', 70, 300),
        ('aw-s6', 'Apple Watch 6', r'watch.*(\b6\b|\bs6\b)', 50, 240),
        ('aw-s5', 'Apple Watch 5', r'watch.*(\b5\b|\bs5\b)', 40, 200),
    ],
    'airpods': [
        ('airpods-max-c', 'AirPods Max USB-C', r'air ?pods? max.*(usb ?c|2024)', 170, 600), ('airpods-max', 'AirPods Max', r'air ?pods? max(?!.*\b2\b)', 150, 550),
        ('airpods-pro3', 'AirPods Pro 3', r'air ?pods? pro.*(\b3(a|gen\w*|rd)?\b|tercera)', 110, 270),
        ('airpods-pro2', 'AirPods Pro 2', r'air ?pods? pro.*(\b2(a|gen\w*|nd)?\b|segunda|usb ?c)', 60, 240),
        ('airpods-pro1', 'AirPods Pro 1', r'air ?pods? pro.*(\b1(a|gen\w*|st)?\b|primera)', 35, 150),
        ('airpods-4-anc', 'AirPods 4 con cancelación', r'air ?pods?.*\b4(a|gen\w*|th)?\b.*(\banc\b|cancelacion)', 60, 220),
        ('airpods-4', 'AirPods 4', r'air ?pods?.*\b4(a|gen\w*|th)?\b', 50, 190),
        ('airpods-3', 'AirPods 3', r'air ?pods?.*(\b3(a|gen\w*|rd)?\b|tercera)', 35, 160),
    ],
    'ps': [
        ('ps-portal', 'PlayStation Portal', r'(play ?station|ps ?5?) portal', 110, 280),
        ('ps5-pro', 'PS5 Pro', r'(ps ?5|play ?station ?5) pro\b', 450, 1300),
        ('ps5-slim-dig', 'PS5 Slim digital', r'(?=.*\bslim\b)(?=.*digital)(ps ?5|play ?station ?5)|(ps ?5|play ?station ?5)(?=.*\bslim\b)(?=.*digital)', 230, 800),
        ('ps5-slim', 'PS5 Slim con lector', r'(ps ?5|play ?station ?5).*\bslim\b|\bslim\b.*(ps ?5|play ?station ?5)', 260, 1000),
        ('ps5-dig', 'PS5 digital', r'(ps ?5|play ?station ?5).*digital|digital.*(ps ?5|play ?station ?5)', 200, 750),
        ('ps5-disco', 'PS5 con lector (primera)', r'(ps ?5|play ?station ?5)\b', 220, 900),
        ('ps4-pro', 'PS4 Pro', r'(ps ?4|play ?station ?4).*\bpro\b', 100, 380),
        ('ps4-slim', 'PS4 Slim', r'(ps ?4|play ?station ?4).*\bslim\b', 75, 300),
        ('ps4', 'PS4', r'(ps ?4|play ?station ?4)\b', 65, 260),
    ],
    'xbox': [
        ('xbox-x', 'Xbox Series X', r'xbox series x(?! ?s)|xbox.*\bseries x\b(?! ?s)', 200, 1000),
        ('xbox-s', 'Xbox Series S', r'xbox series s\b|xbox.*\bseries s\b', 110, 620),
    ],
    'switch': [
        ('switch-2', 'Nintendo Switch 2', r'switch ?2\b', 280, 650),
        ('switch-oled', 'Nintendo Switch OLED', r'switch.*\boled\b', 130, 400),
        ('switch-lite', 'Nintendo Switch Lite', r'switch.*\blite\b', 65, 230),
        ('switch', 'Nintendo Switch', r'\bswitch\b', 90, 320),
    ],
    'portatiles': [
        ('deck-oled', 'Steam Deck OLED', r'steam ?deck.*oled', 300, 900),
        ('deck-lcd', 'Steam Deck LCD', r'steam ?deck', 180, 600),
        ('quest-3s', 'Meta Quest 3S', r'quest ?3 ?s\b', 170, 420),
        ('quest-3', 'Meta Quest 3', r'quest ?3\b', 240, 620),
        ('quest-2', 'Meta Quest 2', r'quest ?2\b', 80, 300),
    ],
    'mandos': [
        ('dualsense-edge', 'DualSense Edge', r'dual ?sense edge', 80, 230),
        ('dualsense', 'Mando PS5 DualSense', r'dual ?sense|mandos? (de |para )?(la )?(ps ?5|play ?station ?5)', 18, 75),
        ('xbox-elite2', 'Mando Xbox Elite 2', r'elite.*(series )?2|elite.*xbox|xbox.*elite', 50, 180),
    ],
    'gopro': [
        *[(f'gopro-{n}', f'GoPro Hero {n}', rf'go ?pro.*\b(hero ?)?{n}\b(?! ?(session|gb|fps))', a, b) for n, a, b in
          ((13, 200, 480), (12, 150, 400), (11, 120, 350), (10, 95, 300), (9, 75, 260), (8, 60, 220), (7, 45, 190))],
        ('osmo-pocket3', 'DJI Osmo Pocket 3', r'(osmo )?pocket ?3', 270, 750),
        ('osmo-action5', 'DJI Osmo Action 5 Pro', r'action ?5', 170, 450),
        ('osmo-action4', 'DJI Osmo Action 4', r'action ?4', 110, 350),
        ('insta-x4', 'Insta360 X4', r'insta ?360.*\bx4\b(?! ?air)', 230, 550),
        ('insta-x3', 'Insta360 X3', r'insta ?360.*\bx3\b', 150, 420),
    ],
    'drones': [
        ('dji-mini4', 'DJI Mini 4 Pro', r'mini ?4 pro', 400, 1200), ('dji-mini3pro', 'DJI Mini 3 Pro', r'mini ?3 pro', 280, 850),
        ('dji-mini3', 'DJI Mini 3', r'dji(?!.*\bmic\b).*mini ?3\b', 200, 600), ('dji-mini4k', 'DJI Mini 4K', r'mini ?4k', 140, 400),
        ('dji-mini2se', 'DJI Mini 2 SE', r'mini ?2 se', 120, 380), ('dji-mini2', 'DJI Mini 2', r'dji(?!.*\bmic\b).*mini ?2\b', 150, 450),
    ],
    'garmin': [
        ('fenix-8', 'Garmin Fenix 8', r'fenix ?8', 420, 1100), ('fenix-7x', 'Garmin Fenix 7X', r'fenix ?7 ?x', 230, 800), ('fenix-7', 'Garmin Fenix 7', r'fenix ?7 ?s?\b', 210, 750), ('fenix-6x', 'Garmin Fenix 6X', r'fenix ?6 ?x', 130, 480), ('fenix-6', 'Garmin Fenix 6', r'fenix ?6 ?s?\b', 120, 450),
        *[(f'fr-{n}', f'Garmin Forerunner {n}', rf'(forerunner|fr|garmin).*\b{n}\b', a, b) for n, a, b in
          ((965, 280, 600), (955, 200, 480), (945, 120, 350), (265, 210, 430), (255, 120, 320), (245, 70, 230), (165, 130, 270), (55, 70, 190))],
        ('venu-3', 'Garmin Venu 3', r'venu ?3', 190, 430), ('venu-2', 'Garmin Venu 2', r'venu ?2', 90, 300),
        ('instinct-2', 'Garmin Instinct 2', r'instinct ?2 ?s?\b', 110, 330),
    ],
    'dyson': [
        ('airwrap-id', 'Dyson Airwrap i.d.', r'air ?wrap.*\bi ?d\b', 220, 600), ('airwrap', 'Dyson Airwrap', r'air ?wrap', 180, 550), ('supersonic', 'Dyson Supersonic', r'supersonic(?!.*(nural|\br\b))', 120, 380),
        ('dyson-v15', 'Dyson V15', r'dyson.*\bv ?15\b', 220, 650), ('dyson-v12', 'Dyson V12', r'dyson.*\bv ?12\b', 170, 500),
        ('dyson-v11', 'Dyson V11', r'dyson.*\bv ?11\b', 130, 430), ('dyson-v10', 'Dyson V10', r'dyson.*\bv ?10\b', 90, 350),
        ('dyson-v8', 'Dyson V8', r'dyson.*\bv ?8\b', 60, 280),
    ],
    'altavoces': [
        *[(f'jbl-{a}{n}', f'JBL {b} {n}', rf'(jbl )?{a} ?{n}\b', lo, hi) for a, b, n, lo, hi in
          (('boombox', 'Boombox', 3, 180, 450), ('boombox', 'Boombox', 2, 130, 350), ('xtreme', 'Xtreme', 4, 140, 330), ('xtreme', 'Xtreme', 3, 90, 260), ('xtreme', 'Xtreme', 2, 70, 200),
           ('charge', 'Charge', 6, 85, 200), ('charge', 'Charge', 5, 60, 170), ('charge', 'Charge', 4, 45, 140), ('flip', 'Flip', 7, 65, 150), ('flip', 'Flip', 6, 45, 125), ('flip', 'Flip', 5, 32, 100))],
        ('emberton-2', 'Marshall Emberton 2', r'emberton.*\b(2|ii)\b', 60, 170), ('emberton', 'Marshall Emberton', r'emberton(?!.*\b(3|iii)\b)', 45, 140),
        ('stanmore', 'Marshall Stanmore', r'stanmore', 100, 350), ('acton', 'Marshall Acton', r'marshall.*acton|acton.*marshall', 80, 260), ('kilburn', 'Marshall Kilburn', r'kilburn', 80, 260),
        ('sonos-one', 'Sonos One', r'sonos one', 60, 210), ('sonos-roam', 'Sonos Roam', r'sonos roam', 60, 180), ('sonos-beam', 'Sonos Beam', r'sonos beam', 150, 450),
        ('soundlink-flex', 'Bose SoundLink Flex', r'soundlink flex', 55, 160),
    ],
    'cascos': [
        ('xm6', 'Sony WH-1000XM6', r'\bxm6\b|1000 ?xm ?6', 210, 480), ('xm5', 'Sony WH-1000XM5', r'(?<!wf )(?<!wf1000)(wh.*xm ?5|1000 ?xm ?5|\bxm5\b)', 110, 330),
        ('xm4', 'Sony WH-1000XM4', r'wh.*xm ?4|1000 ?xm ?4|\bxm4\b', 80, 270), ('qc-ultra', 'Bose QC Ultra', r'(quiet ?comfort|qc) ?ultra', 140, 400), ('qc45', 'Bose QC45', r'(quiet ?comfort|qc) ?45', 80, 260),
    ],
    'camaras': [
        ('a6400', 'Sony A6400', r'(a|alpha|ilce) ?6400', 400, 1000), ('a6000', 'Sony A6000', r'(a|alpha|ilce) ?6000', 220, 600), ('zv-e10', 'Sony ZV-E10', r'zv ?e ?10(?! ?(ii|2|m2))', 350, 800), ('zv-1', 'Sony ZV-1', r'zv ?1\b(?! ?(ii|f))', 280, 700),
        ('m50', 'Canon M50', r'\bm ?50\b', 250, 700), ('250d', 'Canon 250D', r'\b250 ?d\b', 280, 700), ('2000d', 'Canon 2000D', r'\b2000 ?d\b', 160, 450),
        ('instax-12', 'Instax Mini 12', r'instax.*\b12\b', 35, 100), ('instax-11', 'Instax Mini 11', r'instax.*\b11\b', 28, 85),
    ],
    'lectores': [
        ('oasis', 'Kindle Oasis', r'kindle oasis', 70, 260), ('paperwhite-12', 'Kindle Paperwhite 12 (2024)', r'paper ?white.*(\b12(a|gen\w*)?\b|2024|2025)', 80, 230), ('paperwhite-11', 'Kindle Paperwhite 11 (2021)', r'paper ?white.*(\b11(a|gen\w*)?\b|2021|2022|6p8)', 55, 170), ('paperwhite', 'Kindle Paperwhite (anteriores)', r'paper ?white', 30, 130), ('kobo-libra', 'Kobo Libra', r'kobo libra', 65, 210), ('kobo-clara', 'Kobo Clara', r'kobo clara', 45, 160),
    ],
    'cocina': [
        ('tm5', 'Thermomix TM5', r'\btm ?5\b', 300, 800), ('tm31', 'Thermomix TM31', r'\btm ?31\b', 110, 400), ('kitchenaid', 'KitchenAid Artisan', r'kitchen ?aid.*artisan|artisan.*kitchen ?aid', 150, 500),
        *[(f'roborock-{n}', f'Roborock {n.upper()}', rf'roborock.*\b{n}\b(?! ?(max|pro|ultra|plus))', a, b) for n, a, b in (('s8', 180, 600), ('s7', 120, 450), ('s5', 80, 280))],
        ('roomba-i7', 'Roomba i7', r'roomba i ?7', 90, 350),
    ],
    'retro': [
        ('new-3ds-xl', 'New Nintendo 3DS XL', r'\bnew\b.*\b3 ?ds ?xl', 120, 420), ('new-2ds-xl', 'New Nintendo 2DS XL', r'\b2 ?ds ?xl', 90, 330), ('3ds-xl', 'Nintendo 3DS XL', r'\b3 ?ds ?xl', 70, 290),
        ('new-3ds', 'New Nintendo 3DS', r'\bnew\b.*\b3 ?ds\b', 90, 330), ('3ds', 'Nintendo 3DS', r'\b3 ?ds\b', 55, 230), ('2ds', 'Nintendo 2DS', r'\b2 ?ds\b', 40, 170),
        ('vita', 'PS Vita', r'\b(ps|play ?station) ?vita\b', 60, 270), ('psp', 'PSP', r'\bpsp\b', 30, 180),
        ('gba-sp', 'Game Boy Advance SP', r'\b(advance|gba) ?sp\b', 50, 210), ('gba', 'Game Boy Advance', r'game ?boy advance|\bgba\b', 35, 170),
        ('gamecube', 'GameCube', r'game ?cube', 45, 230), ('n64', 'Nintendo 64', r'nintendo 64\b(?! ?gb)|\bn ?64\b', 45, 230), ('wii-u', 'Wii U', r'\bwii ?u\b', 50, 230),
    ],
    'cafe': [
        ('magnifica-evo', "De'Longhi Magnifica Evo", r'magnifica evo', 150, 450), ('magnifica', "De'Longhi Magnifica S", r'(longhi|cafetera|ecam).*magnifica|magnifica.*(longhi|cafetera|ecam)', 90, 350),
        ('dinamica', "De'Longhi Dinamica", r'(longhi|cafetera).*dinamica', 180, 650), ('dedica', "De'Longhi Dedica", r'(longhi|cafetera).*dedica\b', 45, 200),
        ('barista-express', 'Sage Barista Express', r'barista express', 220, 650),
    ],
    'dj': [
        ('ddj-400', 'Pioneer DDJ-400', r'ddj ?400\b', 120, 330), ('ddj-flx4', 'Pioneer DDJ-FLX4', r'flx ?4\b', 160, 390), ('ddj-flx6', 'Pioneer DDJ-FLX6', r'flx ?6\b', 280, 700),
        ('ddj-200', 'Pioneer DDJ-200', r'ddj ?200\b', 55, 180), ('ddj-sb3', 'Pioneer DDJ-SB3', r'ddj ?sb ?3\b', 90, 270), ('ddj-sb2', 'Pioneer DDJ-SB2', r'ddj ?sb ?2\b', 70, 210),
        ('scarlett-2i2', 'Focusrite Scarlett 2i2', r'scarlett.*\b2i2\b', 55, 200), ('scarlett-solo', 'Focusrite Scarlett Solo', r'scarlett.*\bsolo\b', 40, 150),
    ],
    'bebe': [
        ('yoyo', 'Babyzen Yoyo', r'(babyzen|stokke).*yoyo|yoyo.*(babyzen|stokke)', 120, 480),
        *[(f'fox-{n}', f'Bugaboo Fox {n}', rf'bugaboo fox ?{n}\b', a, b) for n, a, b in ((5, 380, 1100), (3, 230, 800), (2, 170, 600))],
        ('bee-6', 'Bugaboo Bee 6', r'bugaboo bee ?6\b', 180, 600), ('bee-5', 'Bugaboo Bee 5', r'bugaboo bee ?5\b', 110, 450), ('butterfly', 'Bugaboo Butterfly', r'bugaboo butterfly', 180, 450),
    ],
}

MODELOS = {}
for fam, xs in M.items():
    for mid, nombre, rx, lo, hi in xs:
        MODELOS[mid] = dict(id=mid, nombre=nombre, fam=fam, rx=re.compile(rx), min=lo, max=hi)


# palabras normales delante de la marca; con otra cosa delante suele ser un juego o un accesorio
MARCA = {'ipad': r'\bipad', 'watch': r'\bapple ?watch|\bwatch', 'airpods': r'\bair ?pods?', 'ps': r'\bps ?[45]|\bplay ?station', 'xbox': r'\bxbox', 'switch': r'\bnintendo|\bswitch',
         'portatiles': r'\bsteam|\bmeta|\bquest|\boculus', 'mandos': r'\bmando|\bdual ?sense|\belite|\bxbox|\bps ?5', 'gopro': r'\bgo ?pro|\bdji|\bosmo|\binsta|\bpocket', 'drones': r'\bdji|\bmini', 'garmin': r'\bgarmin|\bfenix|\bforerunner|\bvenu|\binstinct',
         'dyson': r'\bdyson|\bair ?wrap|\bsupersonic', 'altavoces': r'\bjbl|\bmarshall|\bsonos|\bbose|\bflip|\bcharge|\bxtreme|\bboombox|\bemberton|\bstanmore|\bacton|\bkilburn', 'cascos': r'\bsony|\bbose|\bwh', 'camaras': r'\bsony|\bcanon|\bfuji\w*|\binstax|\ba ?6[04]00|\bzv',
         'lectores': r'\bkindle|\bkobo|\bamazon|\bpaper', 'cocina': r'\bthermomix|\bvorwerk|\btm ?\d|\bkitchen|\broborock|\broomba|\birobot|\bxiaomi',
         'retro': r'\bnintendo|\bnew (nintendo )?[23] ?ds|\b[23] ?ds|\bps ?vita|\bplay ?station|\bpsp|\bgame ?(boy|cube)|\bgba|\bn ?64|\bwii', 'cafe': r'\bcafetera|\bde ?longhi|\bsage|\bbreville|\bmagnifica',
         'dj': r'\bpioneer|\bddj|\bfocusrite|\bscarlett', 'bebe': r'\bbugaboo|\bbabyzen|\bstokke|\byoyo'}
DELANTE = set('''vendo se vende venta mi un una unos unas el la los las de del con y en para e o por oferta urgente super nuevo nueva nuevos nuevas como casi seminuevo seminueva usado usada impecable perfecto perfecta estado buen buena gran ocasion chollo rebajado rebajada
 original originales autentico autentica apple sony microsoft nintendo samsung amazon google bose canon fujifilm meta oculus dji consola consolas videoconsola video tablet tableta reloj relojes inteligente smartwatch deportivo gps auriculares cascos inalambricos inalambrico bluetooth diadema altavoz altavoces portatil speaker
 camara camaras fotos digital accion deportiva instantanea mirrorless evil reflex dron drone aspirador aspiradora aspirapolvo inalambrica sin cable escoba vertical robot fregasuelos friegasuelos secador pelo moldeador rizador plancha set gafas vr realidad virtual lector libro libros electronico electronicos ebook ereader e-reader
 amasadora batidora cocina procesador mando controller controlador mandos 1 pack blanco blanca negro negra gris azul rojo rosa verde dorado plata version edicion edition 2 3 dos tres par juego de auricular noise cancelling cancelacion ruido alpha estabilizador gimbal modelo marca producto smart
 new controladora mesa mezclas interfaz tarjeta sonido superautomatica espresso automatica silla paseo carrito carro cochecito bebe retro clasica'''.split())


def algo_delante(t, fam):
    m = re.search(MARCA[fam], t)
    if not m:
        return ''
    raras = [w for w in t[:m.start()].split() if w not in DELANTE and len(w) > 1 and not w.isdigit()]
    return raras[0] if raras else ''


def reconocer(t, fam=None):
    """Modelo exacto a partir del título normalizado, o None."""
    if fam is None:
        if re.search(r'dual ?sense|\bmandos? (de |para )?(la )?(ps ?5|play)', t) and not re.search(r'consola|\b(1|2|3|con|y|un|dos) mandos?\b|lector|digital|slim', t):
            return next((m for m in MODELOS.values() if m['fam'] == 'mandos' and m['rx'].search(t)), None)
    for m in MODELOS.values():
        if m['fam'] == 'mandos' and not re.search(r'dual ?sense|elite', t):
            continue
        if m['fam'] == 'ipad' and re.search(r'\b12p9\b|\b13\b', t):
            continue
        if m['rx'].search(t):
            return m
    return None
