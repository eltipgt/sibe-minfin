#!/usr/bin/env bash
# Detiene y quita el servicio de usuario de SIBE. No borra la base ni los archivos de datos.
set -euo pipefail
RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
if [ -f "$RAIZ/.env" ]; then set -a; . "$RAIZ/.env"; set +a; fi
SERVICIO="${SIBE_SERVICIO:-sibe}"
systemctl --user disable --now "$SERVICIO" || true
UNIDAD="$HOME/.config/systemd/user/$SERVICIO.service"
if [ -f "$UNIDAD" ]; then mv "$UNIDAD" "$UNIDAD.retirado-$(date +%Y%m%d-%H%M%S)"; fi
systemctl --user daemon-reload
echo "Servicio $SERVICIO detenido. Si había bloque en nginx, quite su include y recargue nginx."
