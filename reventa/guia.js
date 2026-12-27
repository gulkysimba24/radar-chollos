'use strict';
// ---------- revisión paso a paso. Cada paso: [qué, cómo se hace, cuándo está mal, efecto]
// efecto: 'no' = no se compra; un número = lo que hay que descontar; 'clave' = usa el coste de arreglo de la familia
const CUENTA = (q, c) => ['Que cierre su cuenta', c, `Si ${q} o no sabe la contraseña, puede ser robado y no podrás venderlo.`, 'no'];
const GUIA = {
  ipad: { min: 10, lleva: 'tu móvil con internet compartido y un cargador USB-C o Lightning', pide: 'una foto de Ajustes › General › Información con el número de serie, y otra de la pantalla encendida en blanco', pasos: [
    CUENTA('pide el Apple ID de otra persona', 'Que entre en Ajustes, pulse su nombre y cierre sesión. Luego Ajustes › General › Transferir o restablecer › Borrar contenidos. Al volver a encender tiene que salir «Hola» sin pedir la cuenta de nadie.'),
    ['Que no sea de una empresa o un colegio', 'Con wifi, avanza por la configuración inicial después del borrado.', 'Sale «Administración remota» o «gestionado por…». Se vuelve a bloquear siempre.', 'no'],
    ['Número de serie', 'Compara el de Ajustes con el de la trasera o la caja, y búscalo en checkcoverage.apple.com.', 'No coincide o Apple no lo reconoce.', 'no'],
    ['Pantalla táctil', 'Mantén pulsado un icono y arrástralo despacio por toda la pantalla, también por los bordes.', 'El icono se suelta en alguna zona o salta solo.', 'no'],
    ['Manchas en la pantalla', 'Abre una página en blanco con el brillo al máximo y mírala de frente y de lado.', 'Hay manchas claras, líneas o una zona amarilla.', 50],
    ['Que no esté doblado', 'Apóyalo boca abajo en una mesa plana y mira a ras.', 'Baila o deja hueco: está doblado o con la batería hinchada.', 'no'],
    ['Carga', 'Enchúfalo y mueve un poco el conector.', 'Deja de cargar al moverlo.', 40],
    ['Sonido, cámaras y wifi', 'Pon un vídeo de internet, haz una foto con cada cámara y graba una nota de voz.', 'Algo de eso falla.', 40],
    ['Botones y huella', 'Prueba volumen, bloqueo y registra tu huella o tu cara.', 'La huella o la cara no se pueden registrar.', 40]] },
  watch: { min: 8, lleva: 'tu iPhone si tienes, y el cargador del reloj si él no lo trae', pide: 'una foto de Ajustes › Batería › Salud de la batería y otra de la parte trasera', pasos: [
    CUENTA('pide el Apple ID de otra persona', 'Que lo desenlace delante de ti desde la app Watch de su iPhone: Todos los relojes › (i) › Desenlazar. El reloj se queda en la pantalla de elegir idioma.'),
    ['Salud de la batería', 'Antes de desenlazarlo: Ajustes › Batería › Salud de la batería.', 'Está por debajo del 80 %.', 45],
    ['Cristal y tapa trasera', 'Mira los bordes con la linterna y pasa la uña por la unión.', 'El cristal o la tapa están levantados o rajados.', 'no'],
    ['Pantalla', 'Desliza en las cuatro direcciones y sube el brillo.', 'No responde en alguna zona o tiene marcas quemadas.', 'no'],
    ['Corona y botón', 'Gira la corona en una lista y pulsa los dos botones.', 'La corona va a saltos o está dura.', 25],
    ['Sensores', 'Póntelo y mide el pulso un minuto.', 'No lee el pulso o apaga la luz verde.', 30],
    ['Carga', 'Ponlo en el cargador un minuto.', 'No empieza a cargar o se calienta mucho.', 'no'],
    ['Medida y versión', 'Mira la talla y si es GPS o Cellular en Ajustes › General › Información.', 'No es lo que ponía el anuncio.', 20]] },
  airpods: { min: 8, lleva: 'un iPhone', pide: 'una foto del interior de la tapa con el número de serie', pasos: [
    ['Que no sean falsos', 'Conéctalos a un iPhone y mira Ajustes › (nombre de los AirPods). Busca ese número en checkcoverage.apple.com.', 'Apple no lo reconoce, o el iPhone avisa de que no puede verificarlos.', 'no'],
    ['Que los quite de su cuenta', 'En su iPhone: Ajustes › (nombre) › Omitir dispositivo.', 'Siguen apareciendo a nombre de otro.', 'no'],
    ['Cancelación de ruido', 'Ve cambiando entre cancelación y transparencia con ruido alrededor.', 'No notas diferencia o se oye un pitido.', 'no'],
    ['Los dos lados y el micro', 'Pon música y graba una nota de voz con cada uno.', 'Uno suena más bajo.', 40]] },
  ps: { min: 15, lleva: 'un juego en disco y tu móvil para compartir internet', pide: 'un vídeo corto encendiéndola, con el menú y el sonido del ventilador', pasos: [
    ['Que arranque bien', 'Enciéndela en frío, conectada a su tele.', 'Se apaga, pita tres veces o no da imagen.', 'no'],
    ['Que no esté baneada', 'Conéctala a internet, entra en PlayStation Store y abre un juego cualquiera.', 'Da error de consola suspendida o no entra con ninguna cuenta.', 'no'],
    ['Lector de discos', 'Mete tu disco, espera a que lo lea y sácalo. Si es la versión digital, salta este paso.', 'No lo lee, hace ruido o no lo expulsa.', 60],
    ['Diez minutos jugando', 'Pon un juego exigente y toca la salida de aire.', 'Se congela, sale aviso de temperatura o ruge muchísimo.', 'no'],
    ['Mando', 'Suelta los joysticks en el menú o en un juego y prueba todos los botones, gatillos y la carga.', 'El personaje se mueve solo: tiene drift.', 'drift'],
    ['HDMI y USB', 'Mueve un poco el cable HDMI y conecta el mando en cada USB.', 'La imagen se corta al mover el cable.', 60],
    ['Tornillos y pegatinas', 'Mira por debajo y por detrás.', 'Hay tornillos comidos o falta la pegatina del modelo: la han abierto.', 40],
    CUENTA('su usuario no se puede quitar', 'Ajustes › Usuarios y cuentas, que cierre sesión. Luego restablecer la consola desde Ajustes › Sistema.')] },
  xbox: { min: 15, lleva: 'tu móvil para compartir internet, y un disco si es la Series X', pide: 'un vídeo corto encendiéndola y el nombre exacto del modelo con los GB', pasos: [
    ['Que arranque bien', 'Enciéndela en frío, conectada a la tele.', 'Se apaga sola o no da imagen.', 'no'],
    ['Que no esté baneada', 'Conéctala a internet y entra en la tienda con una cuenta.', 'Sale un error de que la consola no puede usar Xbox.', 'no'],
    ['Lector de discos', 'Solo en la Series X: mete un disco y sácalo.', 'No lo lee o no lo expulsa.', 70],
    ['Diez minutos jugando', 'Pon un juego y toca la salida de aire de arriba.', 'Se apaga o el ventilador ruge.', 'no'],
    ['Mando', 'Prueba botones, gatillos y joysticks. Mira las pilas y su tapa.', 'El personaje se mueve solo: tiene drift.', 'drift'],
    ['Memoria', 'Configuración › Sistema › Almacenamiento.', 'Tiene menos GB de los anunciados.', 40],
    CUENTA('la consola sigue a su nombre', 'Configuración › Sistema › Información de la consola › Restablecer la consola y quitar todo.')] },
  switch: { min: 12, lleva: 'un juego en cartucho y tu móvil para compartir internet', pide: 'una foto de la pantalla encendida y otra del número de serie de abajo', pasos: [
    ['Que no esté baneada', 'Conéctala a internet y abre la Nintendo eShop.', 'Sale un código de error que dice que la consola no puede usar los servicios.', 'no'],
    ['Joysticks', 'Configuración de la consola › Mandos y sensores › Calibrar palancas. Suelta cada una.', 'La cruz no se queda en el centro: tiene drift.', 'drift'],
    ['Lector de cartuchos', 'Mete tu juego y ábrelo.', 'No lo reconoce a la primera.', 35],
    ['Pantalla', 'Pon fondo blanco con el brillo alto y toca por todas partes.', 'Hay píxeles muertos, marcas o zonas que no responden.', 40],
    ['En la tele', 'Si trae base, ponla y espera la imagen. La Lite no se conecta a la tele.', 'No da imagen en la tele.', 40],
    ['Mandos sueltos', 'Quita y pon los Joy-Con y úsalos separados.', 'Se desconectan o bailan en el raíl.', 55],
    ['Carga', 'Enchúfala y mira que suba el porcentaje.', 'No carga o el conector baila.', 40],
    ['Que no esté pirateada', 'Mira el menú de inicio y pregunta si tiene chip.', 'Tiene chip o menú raro: puede quedar baneada en cualquier momento.', 'no'],
    CUENTA('su usuario sigue dentro', 'Configuración › Consola › Opciones de formateo › Restablecer consola.')] },
  portatiles: { min: 15, lleva: 'tu móvil, dos pilas AA si son gafas y un cargador USB-C', pide: 'una foto de las lentes o la pantalla de cerca, y otra de la memoria en los ajustes', pasos: [
    CUENTA('pide la cuenta de otra persona', 'Que la quite de su app y la restaure de fábrica delante de ti. Al encender tiene que empezar desde cero.'),
    ['Memoria real', 'Mira en los ajustes, en Almacenamiento.', 'Tiene menos GB de los anunciados.', 25],
    ['Mandos y joysticks', 'Suelta las palancas y prueba botones y gatillos uno a uno.', 'Se mueve solo o pierde la conexión.', 40],
    ['Batería', 'Úsala diez minutos sin enchufar y mira cuánto baja.', 'Baja más de un 10 % en diez minutos.', 35],
    ['Carga', 'Enchúfala y mueve el conector.', 'Deja de cargar.', 40]],
    extra: [[/Quest/, [['Lentes', 'Con la linterna, mira las dos de lado. Luego póntelas y busca puntos en una pantalla blanca.', 'Hay arañazos o quemaduras de sol. No se pueden arreglar.', 'no'], ['Seguimiento', 'Muévete y levanta las manos por encima de la cabeza y a los lados.', 'La imagen tiembla o los mandos salen volando: falla una cámara.', 'no'], ['Sonido y espuma', 'Escucha por los dos lados y mira la espuma y la correa.', 'La espuma está rota o suena solo un lado.', 15]]], [/Deck/, [['Pantalla y táctil', 'Fondo blanco, brillo alto, y toca las esquinas y los dos paneles.', 'Hay manchas o zonas que no responden.', 60], ['Que mueva un juego', 'Abre un juego y juega cinco minutos.', 'Se apaga o el ventilador rasca.', 'no']]]] },
  mandos: { min: 5, lleva: 'nada: pruébalo en su consola', pide: 'un vídeo de la prueba de los joysticks', pasos: [
    ['Joysticks', 'Suéltalos en un juego. Luego gíralos en círculo despacio.', 'Se mueve solo o no llega a los bordes.', 'drift'],
    ['Botones y gatillos', 'Pulsa todos, a medias y a fondo.', 'Alguno se queda pegado o los gatillos no hacen fuerza.', 15],
    ['Vibración, altavoz y micro', 'Abre un juego que vibre.', 'No vibra un lado.', 10],
    ['Carga y sin cable', 'Quita el cable y úsalo cinco minutos.', 'Se apaga o no conecta sin cable.', 'bateria'],
    ['Que sea original', 'Mira el logo, los tornillos y que la consola lo reconozca sin avisos.', 'El plástico es brillante, faltan funciones o el logo está mal.', 'no']] },
  gopro: { min: 10, lleva: 'una tarjeta microSD y tu móvil', pide: 'un vídeo grabado hoy con ella y una foto de la lente', pasos: [
    ['Graba y mira', 'Graba un minuto a la máxima calidad moviéndote y míralo entero.', 'Se corta, tiembla o sale desenfocado.', 'no'],
    ['Lente', 'Mírala con la linterna y graba hacia una pared clara.', 'Hay rayas o niebla por dentro.', 'no'],
    ['Restos de agua', 'Abre la tapa de la batería y mira los contactos y la goma.', 'Hay óxido o manchas verdes.', 'no'],
    ['Batería y carga', 'Cárgala un minuto y úsala diez.', 'Está hinchada o baja muy rápido.', 'bateria'],
    ['Pantallas y botones', 'Toca todas las opciones y prueba el sonido.', 'La pantalla no responde.', 40],
    ['Que la quite de su cuenta', 'Que la desvincule de su app y la restaure.', 'La app dice que ya tiene dueño.', 'no']] },
  drones: { min: 20, lleva: 'tu móvil con la app DJI Fly instalada', pide: 'una captura de la app con las horas de vuelo y los ciclos de cada batería', pasos: [
    ['Que lo desvincule', 'En su app DJI Fly, desde su perfil, que quite el dron de su cuenta.', 'Sigue a su nombre: no podrás activarlo.', 'no'],
    ['Brazos y carcasa', 'Abre y cierra los brazos y mira las juntas con luz.', 'Hay grietas o un brazo baila: se ha caído.', 'no'],
    ['Cámara y estabilizador', 'Enciéndelo y mira cómo se nivela. Muévelo con la mano.', 'La cámara vibra, está torcida o da error.', 'no'],
    ['Vuelo de prueba', 'Que lo levante él dos metros y lo deje quieto un minuto, en un sitio permitido.', 'Se va hacia un lado o salen avisos.', 'no'],
    ['Baterías', 'Mira que no estén hinchadas y cuántos ciclos llevan en la app.', 'Alguna está hinchada.', 50],
    ['Mando', 'Mueve las palancas y conecta el móvil.', 'No conecta o la palanca no vuelve al centro.', 60],
    ['Hélices', 'Pasa el dedo por los bordes.', 'Tienen muescas.', 'helices']] },
  garmin: { min: 8, lleva: 'tu móvil con Garmin Connect', pide: 'una foto de la pantalla encendida y otra del cristal con luz', pasos: [
    ['Que lo quite de su cuenta', 'Que lo elimine de Garmin Connect y lo restaure en el reloj.', 'No deja enlazarlo con tu móvil.', 'no'],
    ['Pantalla y cristal', 'Míralo de lado con luz y prueba el táctil si tiene.', 'Hay arañazos profundos o zonas apagadas.', 40],
    ['Botones', 'Pulsa todos varias veces.', 'Alguno está duro o no responde.', 40],
    ['Pulso y GPS', 'Póntelo, mide el pulso y sal a la calle a buscar señal.', 'No lee el pulso o no encuentra señal en cinco minutos.', 'no'],
    ['Batería', 'Mira los días que marca con la carga que tiene.', 'Marca muchos menos de los que le tocan.', 50],
    ['Carga', 'Conecta el cable y muévelo.', 'Los contactos están verdes o se corta.', 25]] },
  dyson: { min: 10, lleva: 'algo de harina o migas para probarla', pide: 'un vídeo funcionando en potencia máxima y una foto del número de serie', pasos: [
    ['Que sea original', 'Mira el número de serie en la pegatina y pide la factura. Regístralo en la web de Dyson.', 'No hay número, no lo reconoce o no quiere enseñarlo.', 'no'],
    ['Olor y ruido', 'Escúchalo de cerca y huele la salida de aire.', 'Huele a quemado o silba raro.', 'no']],
    extra: [[/V\d/, [['Dos minutos a tope', 'Con la batería cargada, úsala en potencia máxima dos minutos seguidos.', 'Se para o va a tirones: la batería está gastada.', 'bateria'], ['Cepillo', 'Aspira algo del suelo.', 'El cepillo no gira con el motor en marcha.', 40], ['Filtro y depósito', 'Ábrelos.', 'El filtro está negro o el depósito rajado.', 25], ['Accesorios', 'Cuenta tubo, cepillo, base y cargador.', 'Falta el cargador.', 'cargador']]], [/Airwrap|Supersonic/, [['Calor y aire', 'Prueba todas las temperaturas y velocidades durante cinco minutos.', 'Se apaga, no cambia o la luz parpadea en rojo.', 'no'], ['Accesorios', 'Pon y quita todos los cabezales.', 'No encajan firmes o faltan los principales.', 35], ['Cable', 'Dóblalo cerca del mango y del enchufe con el aparato en marcha.', 'Se corta.', 'no']]]] },
  altavoces: { min: 6, lleva: 'tu móvil con una canción con graves', pide: 'un vídeo sonando sin el cable', pasos: [
    ['A volumen alto', 'Ponlo al 80 % con graves durante dos minutos, sin enchufar.', 'Vibra, distorsiona o se apaga.', 'no'],
    ['Que sea original', 'Conéctalo a la app oficial de la marca.', 'La app no lo encuentra o pesa muy poco.', 'no'],
    ['Batería', 'Mira cuánto baja en diez minutos.', 'Baja más de un 10 %.', 35],
    ['Conector y agua', 'Abre la tapa del conector y agítalo suavemente.', 'Hay óxido o suena algo suelto.', 'no'],
    ['Botones y bluetooth', 'Pruébalos todos y aléjate unos metros.', 'Se corta cerca.', 25]] },
  cascos: { min: 8, lleva: 'tu móvil con la app de la marca', pide: 'una foto de las almohadillas y de las bisagras', pasos: [
    ['Que sean originales', 'Conéctalos a la app oficial de la marca.', 'La app no los reconoce.', 'no'],
    ['Bisagras y diadema', 'Ábrelos y ciérralos mirando las juntas con luz.', 'Hay grietas. En los Sony XM5 es el punto débil.', 'no'],
    ['Cancelación de ruido', 'Actívala y desactívala con ruido cerca.', 'No cambia nada o pita.', 'no'],
    ['Los dos lados y el micro', 'Pon música y haz una llamada.', 'Uno suena más bajo o no te oyen.', 'no'],
    ['Batería', 'Úsalos diez minutos y mira el porcentaje.', 'Baja más de un 5 %.', 25],
    ['Almohadillas', 'Apriétalas y mira la piel.', 'Están peladas.', 'almohadillas'],
    ['Que los desvincule', 'Que los borre de su móvil y de su cuenta.', 'Se siguen conectando a su móvil.', 0]] },
  camaras: { min: 12, lleva: 'una tarjeta SD y un papel blanco', pide: 'una foto original recién hecha, sin pasar por WhatsApp, para ver cuántos disparos lleva', pasos: [
    ['Sensor', 'Haz una foto a un papel blanco con el diafragma muy cerrado (f/16) y amplíala.', 'Hay rayas o píxeles de color fijos. Los puntos borrosos son polvo y se limpian.', 'no'],
    ['Hongos en la lente', 'Mira a través del objetivo con la linterna.', 'Hay hilos o niebla por dentro.', 80],
    ['Enfoque y zoom', 'Enfoca algo cerca y algo lejos varias veces.', 'No engancha o hace ruido raro.', 'no'],
    ['Disparador', 'Haz una ráfaga y un vídeo de un minuto.', 'Sale un error o fotos negras.', 'no'],
    ['Pantalla y botones', 'Prueba el táctil, las ruedas y la pantalla abatible.', 'Alguno no responde.', 50],
    ['Flash y zapata', 'Saca una foto con flash.', 'No salta.', 25],
    ['Batería y carga', 'Mira que cargue.', 'La batería está hinchada.', 'bateria']] },
  lectores: { min: 5, lleva: 'tu móvil para compartir internet', pide: 'una foto de la pantalla encendida con texto', pasos: [
    ['Que quite su cuenta', 'Que lo restaure de fábrica en los ajustes y entra tú con internet.', 'Pide su cuenta o está denunciado y no se registra.', 'no'],
    ['Pantalla', 'Pasa diez páginas y mira una en blanco.', 'Quedan líneas o zonas que no cambian. No se arregla.', 'no'],
    ['Luz', 'Sube y baja la luz a oscuras.', 'Hay manchas o puntos de luz.', 20],
    ['Táctil y botones', 'Toca las cuatro esquinas y escribe algo.', 'No responde en alguna zona.', 'no'],
    ['Carga', 'Enchúfalo un minuto.', 'No carga o el conector baila.', 'no']] },
  cocina: { min: 15, lleva: 'nada: pide probarlo con agua o en el suelo', pide: 'un vídeo funcionando y una foto de todos los accesorios', pasos: [
    ['Ruido y olor', 'Déjalo en marcha cinco minutos.', 'Huele a quemado o hace un ruido metálico.', 'no'],
    ['Accesorios', 'Cuéntalos con la lista del fabricante en el móvil.', 'Falta alguno principal.', 40]],
    extra: [[/Thermomix/, [['Calienta y pesa', 'Pon agua, súbela a 100 grados y prueba la báscula con un paquete de un kilo.', 'No calienta, salta un error o pesa mal.', 'no'], ['Cuchillas y vaso', 'Sube la velocidad poco a poco con agua dentro.', 'Vibra mucho, pierde agua o las cuchillas bailan.', 70], ['Cierre de la tapa', 'Abre y cierra varias veces.', 'No cierra a la primera: es un tema de seguridad.', 'no'], ['Junta de la tapa', 'Mira la goma verde o gris.', 'Está rajada o cedida. Cámbiala siempre antes de venderlo.', 15]]], [/Roomba|Roborock/i, [['Que limpie y vuelva', 'Que limpie cinco minutos y pulsa volver a la base.', 'Da vueltas, se para o no encuentra la base.', 'no'], ['Batería', 'Mira cuánto baja en esos cinco minutos.', 'Se apaga pronto.', 'bateria'], ['Que lo quite de su cuenta', 'Que lo borre de su app y enlázalo con tu móvil.', 'No deja enlazarlo.', 'no']]], [/Kitchen/i, [['Todas las velocidades', 'Pruébala de la 1 a la 10 con el cabezal bajado.', 'Se para, da tirones o el cabezal sube solo.', 'no'], ['Aceite', 'Mira debajo del cabezal.', 'Gotea aceite: hay que abrirla y engrasarla.', 45]]]] },
  retro: { min: 10, lleva: 'un juego de esa consola si tienes', pide: 'un vídeo con un juego funcionando y una foto de la etiqueta de abajo', pasos: [
    ['Que lea juegos', 'Mete un juego y juega cinco minutos.', 'No lo lee, se cuelga o hay que moverlo para que arranque.', 'no'],
    ['Pantallas', 'Mira cada pantalla con el brillo al máximo.', 'Hay líneas, manchas amarillas o puntos muertos.', 35],
    ['Botones y palancas', 'Pulsa todos, también los de arriba, y mueve la palanca en círculo.', 'Alguno falla o el personaje se mueve solo.', 20],
    ['Bisagra', 'Abre y cierra despacio, mirando las esquinas.', 'Está rajada o la tapa cae sola.', 35],
    ['Carga y batería', 'Enchúfala y mira que se encienda la luz. Mira si la tapa de atrás está abombada.', 'No carga o la batería está hinchada.', 'bateria'],
    ['Que sea original', 'Mira la etiqueta de abajo y los tornillos.', 'Carcasa cambiada o etiqueta borrosa: vale bastante menos.', 30]] },
  cafe: { min: 12, lleva: 'un paquete de café en grano', pide: 'un vídeo haciendo un café y una foto del contador de cafés si lo tiene', pasos: [
    ['Hace café', 'Que haga dos cafés seguidos delante de ti.', 'Sale frío, muy lento o salta un aviso.', 'no'],
    ['Molinillo', 'Escúchalo mientras muele, si lleva.', 'Chirría o muele en vacío.', 60],
    ['Vaporizador', 'Saca vapor durante veinte segundos.', 'No sale o sale solo agua.', 35],
    ['Fugas', 'Seca la mesa y mírala después de los dos cafés.', 'Hay agua debajo.', 40],
    ['Cal y limpieza', 'Saca el grupo y el depósito.', 'Hay moho o mucha cal: hay que limpiarla a fondo.', 15],
    ['Piezas', 'Cuenta depósito, bandeja, cajón de posos y cazos.', 'Falta alguna.', 25]] },
  dj: { min: 12, lleva: 'un portátil con el programa instalado', pide: 'un vídeo con las luces encendidas y conectada al ordenador', pasos: [
    ['Que la reconozca', 'Conéctala al portátil y abre el programa.', 'No aparece o se desconecta al mover el cable.', 'no'],
    ['Deslizadores', 'Mueve cada uno despacio de punta a punta mirando la pantalla.', 'El valor salta o no llega al final.', 30],
    ['Ruedas y botones', 'Toca los platos y pulsa todos los botones.', 'Alguno no responde.', 40],
    ['Sonido', 'Pon música y prueba la salida y los auriculares.', 'Suena por un solo lado o con ruido.', 'no'],
    ['Que quite su licencia', 'Pregunta si el programa va unido a su cuenta.', 'La clave ya está usada: avísalo al venderla.', 0]] },
  bebe: { min: 8, lleva: 'nada', pide: 'una foto de la etiqueta con el número de serie y otra de las ruedas', pasos: [
    ['Plegado', 'Pliégalo y despliégalo tres veces.', 'Se atasca o no queda bloqueado.', 'no'],
    ['Freno', 'Ponlo y empuja con fuerza.', 'Se mueve.', 'no'],
    ['Arnés', 'Cierra y abre todos los enganches y tira de ellos.', 'Alguno se suelta: es un tema de seguridad.', 'no'],
    ['Ruedas', 'Empújalo diez metros y suéltalo.', 'Se va a un lado o las ruedas bailan.', 45],
    ['Telas', 'Mira la capota, el asiento y las costuras.', 'Hay roturas o manchas que no salen.', 35],
    ['Retiradas del fabricante', 'Busca el modelo y el número de serie en la web de la marca.', 'Está en una lista de piezas retiradas y no se ha cambiado.', 'no']] },
};
const pasosDe = p => { const g = GUIA[p.fam]; return g ? [...(g.extra || []).filter(e => e[0].test(p.nombre)).flatMap(e => e[1]), ...g.pasos] : []; };
const costeP = (p, e) => typeof e === 'string' && e !== 'no' ? fam(p.fam).arreglo?.[e] || 15 : e;
let REV = null;   // { p, precio, km, id, r: [] }
function abreRevision(pid, precio, km, id) { const p = prod(pid); if (!p || !GUIA[p.fam]) return; const k = id || pid, g = leer('reventa-revision', {}); REV = { p, k, precio: +precio || 0, km: km === undefined || km === '' ? null : +km, r: g[k] || [] }; pintaRevision(); }
function dictamen() {
  const ps = pasosDe(REV.p), hechos = ps.filter((_, i) => REV.r[i]).length, malos = ps.filter((_, i) => REV.r[i] === 'm'), no = malos.find(x => x[3] === 'no'), desc = malos.reduce((s, x) => s + (x[3] === 'no' ? 0 : costeP(REV.p, x[3])), 0), r = ref(REV.p), max = r ? Math.max(0, maximo(neta(r.venta), (REV.km ? portes('mano', 0, REV.km, {}) : 4) + desc)) : 0;
  return { n: ps.length, hechos, malos, no, desc, max, r };
}
function vDictamen() {
  const d = dictamen(), p = REV.precio; if (d.no) return `<div class="dict coral"><h3>No la compres</h3><p>Ha fallado «${esc(d.no[0].toLowerCase())}». ${esc(d.no[2])}</p></div>`;
  if (!d.hechos) return `<div class="dict"><h3>${d.r ? `Si todo va bien, paga hasta ${eur(d.max)}` : 'Marca cada paso'}</h3><p class="s">Al marcar los fallos, el precio baja solo.</p></div>`;
  const t = d.hechos < d.n ? `Te quedan ${d.n - d.hechos} pasos` : d.malos.length ? 'Revisada, con fallos' : 'Está en buen estado';
  return `<div class="dict ${d.hechos < d.n ? '' : !p || p <= d.max ? 'menta' : 'mango'}"><h3>${t}</h3><p>${d.r ? `${d.desc ? `Descuenta ${eur(d.desc)} por los fallos. ` : ''}No pagues más de <b>${eur(d.max)}</b>${p ? p <= d.max ? `, y piden ${eur(p)}.` : `. Piden ${eur(p)}: ofrece menos o déjalo.` : '.'}` : ''}</p></div>`;
}
function pintaRevision() {
  const p = REV.p, g = GUIA[p.fam], ps = pasosDe(p);
  hoja(hc('Revisar ' + esc(nom(p))) + `<p class="s" style="margin-top:12px">Unos ${g.min} minutos. Lleva ${esc(g.lleva)}. No pagues hasta acabar.</p><div id="dict" aria-live="polite">${vDictamen()}</div>
  <div class="caja" style="margin-top:14px"><h3>Antes de ir</h3><p class="s" style="margin-top:6px">Pídele ${esc(g.pide)}. Si pone pegas, no pierdas el viaje.</p><div class="btns"><button class="btn" data-copiar="${esc(`Hola, me interesa. Antes de ir, ¿me puedes enviar ${g.pide}? Y dime si tiene algún fallo o se ha reparado alguna vez. Gracias.`)}">Copiar mensaje</button></div></div>
  <ol class="pasos">${ps.map((x, i) => `<li data-r="${REV.r[i] || ''}"><h3>${esc(x[0])}</h3><p>${esc(x[1])}</p><p class="s"><b>Mal si:</b> ${esc(x[2])}</p><div class="bm"><button data-rev="${i}" data-v="b" aria-pressed="${REV.r[i] === 'b'}">Bien</button><button data-rev="${i}" data-v="m" aria-pressed="${REV.r[i] === 'm'}">Mal</button><span class="s">${x[3] === 'no' ? 'Si falla, no la compres' : costeP(p, x[3]) ? `Si falla, descuenta ${eur(costeP(p, x[3]))}` : ''}</span></div></li>`).join('')}</ol><p class="s" style="margin-top:18px">Los descuentos son aproximados. Si está todo bien, guarda una captura del chat y paga en el momento, nunca antes. Si lo compras con envío, haz esta misma revisión nada más recibirlo: en Wallapop solo tienes 48 horas para reclamar.</p><button class="texto" data-a="rev-cero">Empezar la revisión de nuevo</button>`);
}
function marcaPaso(i, v) {
  REV.r[i] = REV.r[i] === v ? '' : v; const g = leer('reventa-revision', {}); g[REV.k] = REV.r; const ks = Object.keys(g); if (ks.length > 40) delete g[ks[0]]; escribir('reventa-revision', g);
  const li = $$('.pasos li')[i]; li.dataset.r = REV.r[i]; li.querySelectorAll('[data-rev]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === REV.r[i])); $('#dict').innerHTML = vDictamen(); if (REV.r[i] === 'b') { const s = $$('.pasos li')[i + 1]; s?.scrollIntoView({ block: 'center', behavior: calmo.matches ? 'auto' : 'smooth' }); }
}
