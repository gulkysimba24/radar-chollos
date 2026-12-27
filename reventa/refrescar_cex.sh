#!/usr/bin/env bash
# Una vez al día, dentro de una pasada completa: el horario propio de GitHub no es fiable.
set -e
edad=$(python3 -c "import json,time;print(int((time.time()*1000-json.load(open('reventa/cex.json'))['ms'])/3600000))" 2>/dev/null || echo 999)
[ "$edad" -lt 22 ] && exit 0
python3 reventa/cex.py
git add reventa/cex.json && git diff --cached --quiet && exit 0
git -c user.name=radar-bot -c user.email=radar-bot@users.noreply.github.com commit -qm "Reventa: precios de tienda"
for i in 1 2 3; do git pull -q --rebase origin main && git push -q origin HEAD:main && exit 0; sleep 3; done; exit 1
