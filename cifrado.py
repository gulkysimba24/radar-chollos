"""registro.json (cuentas y clientes) va cifrado, porque el repositorio es público.

Formato: RC1:<iv>:<datos>:<sello>, en base64 (AES-256-CBC + HMAC-SHA256). La web hace lo mismo en index.html.
La clave está en el secreto CLAVE_DATOS de GitHub y en los ajustes de la web de cada móvil. Nunca en el código.
Si falta la clave se corta con un error, para no seguir como si las cuentas estuvieran vacías.
"""
import base64
import hashlib
import hmac
import json
import os
import subprocess

HUELLA = 'c07eb94ae65e2fbc'      # sirve para saber si la clave es la buena; de aquí no se puede sacar la clave


class ClaveError(Exception):
    pass


def _claves():
    k = os.environ.get('CLAVE_DATOS', '').strip().encode()
    if not k:
        raise ClaveError('falta el secreto CLAVE_DATOS')
    if hashlib.sha256(b'huella' + k).hexdigest()[:16] != HUELLA:
        raise ClaveError('el secreto CLAVE_DATOS no es la clave correcta')
    return hashlib.sha256(b'enc' + k).digest(), hashlib.sha256(b'mac' + k).digest()


def _aes(modo, datos, clave, iv):
    r = subprocess.run(['openssl', 'enc', '-aes-256-cbc', modo, '-K', clave.hex(), '-iv', iv.hex()],
                       input=datos, capture_output=True)
    if r.returncode:
        raise ClaveError('openssl no pudo abrir los datos')
    return r.stdout


def cifrar(obj):
    enc, mac = _claves()
    iv = os.urandom(16)
    ct = _aes('-e', json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), enc, iv)
    return 'RC1:' + ':'.join(base64.b64encode(x).decode() for x in (iv, ct, hmac.new(mac, iv + ct, hashlib.sha256).digest()))


def descifrar(texto):
    texto = texto.strip()
    if not texto.startswith('RC1:'):
        return json.loads(texto)          # todavía sin cifrar
    enc, mac = _claves()
    iv, ct, sello = (base64.b64decode(x) for x in texto.split(':')[1:])
    if not hmac.compare_digest(sello, hmac.new(mac, iv + ct, hashlib.sha256).digest()):
        raise ClaveError('los datos no pasan la comprobación')
    return json.loads(_aes('-d', ct, enc, iv))


def leer(ruta):
    with open(ruta, encoding='utf-8') as f:
        return descifrar(f.read())


def estado():
    try:
        _claves()
        return 'clave de datos: correcta'
    except ClaveError as e:
        return f'clave de datos: {e}'
