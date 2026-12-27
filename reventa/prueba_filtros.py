import filtros
C=[('iPad 9 64GB','Funciona perfectamente, sin golpes ni arañazos. Siempre con funda','ipad-9','limpio'),
('iPad 10ª generación 64 GB','Con caja y cargador original','ipad-10','limpio'),('iPad 10.2 2021 64gb','impecable','ipad-9','limpio'),
('iPad 9.7 2018 32GB','bien','ipad-6','limpio'),('Funda iPad 10','nueva','ipad-10','accesorio'),('iPad Air 5 M1 64GB','como nuevo','ipad-air5','limpio'),
('iPad Air 4 64 GB pantalla rota','','ipad-air4','roto'),('iPad mini 6 64GB','No tiene ningún golpe, nunca se ha reparado','ipad-mini6','limpio'),
('iPad 9 64GB','Está bloqueado por icloud','ipad-9','bloqueado'),('iPad 9 64GB','Libre de icloud, sin bloqueos','ipad-9','limpio'),
('iPad 10 + Apple Pencil','todo ok','ipad-10','extras'),('iPad 64gb','bien',None,'otro'),('iPad 10 64GB','no incluye cargador','ipad-10','facil'),
('iPad Pro 12.9 M1','x',None,'otro'),('iPad 8 32GB','La pantalla tiene un pixel muerto','ipad-8','roto'),
('Apple Watch Series 9 45mm','batería 92%','aw-s9','limpio'),('Apple Watch SE 2ª gen 44mm','','aw-se2','limpio'),('Apple Watch SE 40mm','','aw-se1','limpio'),('Correa Apple Watch 9','','aw-s9','accesorio'),
('AirPods Pro 2','originales con factura','airpods-pro2','limpio'),('AirPods Pro 2 calidad 1:1','','airpods-pro2','replica'),('Airpods pro 2 auricular izquierdo','','airpods-pro2','accesorio'),
('PS5 Slim 1TB','con su mando y cables','ps5-slim','limpio'),('PS5 Slim','con su mando y cables','ps5-slim','limpio'),('PlayStation 5 Slim Digital','','ps5-slim-dig','limpio'),('PS5 con 2 mandos y 3 juegos','','ps5-disco','extras'),
('Mando PS5 blanco','funciona perfecto','dualsense','limpio'),('Mando DualSense PS5 con drift','','dualsense','facil'),('Juego PS5 FIFA','','ps5-disco','accesorio'),
('Nintendo Switch OLED blanca','sin drift, sin rayas','switch-oled','limpio'),('Nintendo Switch 2','precintada','switch-2','nuevo'),('Nintendo Switch','los joycon tienen drift','switch','facil'),
('Dyson V11 Absolute','va genial pero la batería dura poco','dyson-v11','facil'),('Filtro Dyson V11','','dyson-v11','accesorio'),('Dyson Airwrap tipo dyson','réplica','airwrap','replica'),
('JBL Charge 5','no carga','jbl-charge5','roto'),('JBL Flip 6 negro','suena perfecto','jbl-flip6','limpio'),('Sony WH-1000XM4','sin almohadillas','xm4','facil'),('Sony WF-1000XM5','',None,'otro'),
('Compro PS5 averiada','','ps5-disco','busco'),('GoPro Hero 11 Black','sin golpes, sin problemas','gopro-11','limpio'),('Garmin Forerunner 255','','fr-255','limpio'),('Garmin Fenix 7 Solar','','fenix-7','extras'),
('iPad 9 64GB','Reacondicionado, 2 años de garantía','ipad-9','tienda'),('Meta Quest 3S 128GB','','quest-3s','limpio'),('Steam Deck 256GB','','deck-lcd','limpio'),('Thermomix TM5','no enciende','tm5','roto'),('Kindle Paperwhite','','paperwhite','limpio'),
('iPad 10 64GB azul','Pequeño arañazo en la esquina, no afecta','ipad-10','limpio'),('iPad 9 64GB','No funciona el botón home','ipad-9','roto'),('PS4 Pro 1TB','','ps4-pro','limpio'),('Xbox Series S 512GB','sin mando','xbox-s','facil'),
('iPad 2022 64gb 10.9 pulgadas','','ipad-10','limpio'),('iPad (10ª Gen) Wi-Fi 64GB','','ipad-10','limpio'),('iPad 11 pulgadas','',None,'otro'),('Ipad 10gen 256 gb','','ipad-10','limpio'),('Xenoblade Chronicles 2 (Nintendo Switch)','','switch','accesorio'),('JSAUX Dock Steam Deck','','deck-lcd','accesorio'),('iPad mini 5 64GB','Compatible con Apple Pencil','ipad-mini5','extras'),('PlayStation 5','Es la digital edition, poco uso','ps5-dig','limpio'),
('Secador de pelo Dyson Supersonic','','supersonic','limpio'),('Robot Aspirador y Fregasuelos Roborock S7','','roborock-s7','limpio'),('Apple Watch Ultra 2 49mm Titanio','','aw-ultra2','limpio'),('AirPods Max USB-C Midnight','','airpods-max-c','limpio'),('Gafas de Realidad Virtual Meta Quest 3','','quest-3','limpio'),('AirPod 3 Generación Izquierdo Nuevo','','airpods-3','accesorio'),
('PlayStation Portal (PS5)','','ps-portal','limpio'),('PS5 pro support','','ps5-pro','accesorio'),('GoPro Hero 11','con todos sus accesorios originales','gopro-11','limpio'),
('iPad 7 pantalla 10,2','','ipad-7','limpio'),('PlayStation VR2 (PS VR2) para PS5','Incluye los dos mandos de control','ps5-disco','accesorio'),('Nintendo Switch V1 Solo Consola','Solo consola, sin accesorios','switch','facil'),('Cámara Insta360 X4 Air 8K','',None,'otro'),('Insta360 X4','','insta-x4','limpio'),
('Consola Sony PlayStation 5 (PS5)','PlayStation 5 digital chasis E 825gb. Mando como nuevo','ps5-dig','limpio'),('Dyson Airwrap HS05','El cable tuvo un arreglo externo con cinta gris junto al mango','airwrap','roto'),('PS5 Pro 2TB','junto con PSVR2','ps5-pro','extras'),('New Nintendo 3DS XL azul','con cargador','new-3ds-xl','limpio'),('Nintendo 3DS XL','sin cargador','3ds-xl','facil'),('Pokemon Luna Nintendo 3DS','','3ds','accesorio'),('PS Vita Slim','','vita','limpio'),('Funda PSP','','psp','accesorio'),('Consola PSP 3004 con 5 juegos','','psp','extras'),
('Cafetera De'+"'"+'Longhi Magnifica S','','magnifica','limpio'),('Cafetera superautomática Delonghi Magnifica Evo','','magnifica-evo','limpio'),('Controladora Pioneer DDJ-400','','ddj-400','limpio'),('Focusrite Scarlett 2i2 3rd gen','','scarlett-2i2','limpio'),('Silla de paseo Babyzen Yoyo 2','','yoyo','limpio'),('Bugaboo Fox 3','con capazo','fox-3','extras'),('Capazo Bugaboo Fox 3','','fox-3','accesorio'),('Nintendo Switch 64 GB','','switch','limpio'),
('PS5 con mando','Los juegos digitales de mi cuenta no entran','ps5-disco','extras')]
mal=0
for ti,de,mo,cl in C:
    m,c,f,cap,mot=filtros.clasificar(ti,de)
    if ((m or {}).get('id'),c)!=(mo,cl): mal+=1; print('MAL',ti,'|',de,'->',(m or {}).get('id'),c,mot,'esperado',mo,cl)
print(len(C)-mal,'de',len(C))
