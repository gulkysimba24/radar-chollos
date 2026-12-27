#!/usr/bin/env bash
# Publica los datos en la rama reventa-datos, siempre con un solo commit.
set -e
d=$(mktemp -d)
cp reventa/datos/{productos,chollos,radar,muestra}.json "$d/"
gzip -9c reventa/datos/estado.json > "$d/estado.json.gz"
git -C "$d" init -q -b reventa-datos && git -C "$d" add -A
git -C "$d" -c user.name=radar-bot -c user.email=radar-bot@users.noreply.github.com commit -qm "Datos $(date -u '+%d/%m %H:%M')"
git fetch -q "$d" reventa-datos
git push -qf origin FETCH_HEAD:refs/heads/reventa-datos
# Copia de seguridad diaria, una por día de la semana: si algo se estropea, no se pierde el estudio.
case "$(date -u +%H)" in 03|04|05) git push -qf origin "FETCH_HEAD:refs/heads/reventa-copia-$(date -u +%u)" || true;; esac
