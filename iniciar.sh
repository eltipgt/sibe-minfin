#!/usr/bin/env bash
# Levanta SIBE en primer plano con la configuración de .env (o los valores por omisión).
# La primera vez crea la base, los usuarios de demostración y los datos de ejemplo.
#   bash iniciar.sh
set -euo pipefail
RAIZ="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
if [ -f "$RAIZ/.env" ]; then set -a; . "$RAIZ/.env"; set +a; fi
[ -n "${SIBE_DATOS:-}" ] || unset SIBE_DATOS
DATOS="${SIBE_DATOS:-$RAIZ/app/datos}"
cd "$RAIZ/app"
if [ ! -f "$DATOS/sibe.sqlite" ]; then
  python3 -I servidor.py iniciar-datos
fi
exec python3 -I servidor.py
