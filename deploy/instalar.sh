#!/usr/bin/env bash
# Instala SIBE en este servidor como servicio systemd de usuario (sin sudo) y arma el bloque de nginx.
#
#   cp .env.ejemplo .env      # y ajústelo
#   bash deploy/instalar.sh
#
# Qué hace:
#   1. Lee .env (debe existir).
#   2. Si no hay base, la crea con usuarios de demostración y datos de ejemplo (servidor.py iniciar-datos).
#   3. Arma deploy/generado/<servicio>.service y deploy/generado/sibe-locations.conf.
#   4. Instala y arranca el servicio de usuario, y prueba http://127.0.0.1:<puerto>/
#   5. NO toca nginx: imprime cómo incluir el bloque (eso pide sudo y lo decide quien administra el servidor).
# Se puede ejecutar más de una vez: no borra datos.
set -euo pipefail
RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
[ -f "$RAIZ/.env" ] || { echo "Falta $RAIZ/.env  (cp .env.ejemplo .env)" >&2; exit 1; }
set -a; . "$RAIZ/.env"; set +a

PUERTO="${SIBE_PUERTO:-8842}"
SERVICIO="${SIBE_SERVICIO:-sibe}"
RUTA="${SIBE_RUTA_COOKIE:-/}"
DATOS="${SIBE_DATOS:-}"
[ -n "$DATOS" ] || DATOS="$RAIZ/app/datos"
export SIBE_DATOS="$DATOS"

for c in python3 systemctl curl; do
  command -v "$c" >/dev/null || { echo "Falta el programa: $c" >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "Se necesita Python 3.9 o más reciente." >&2; exit 1; }

if [ ! -f "$DATOS/sibe.sqlite" ]; then
  (cd "$RAIZ/app" && python3 -I servidor.py iniciar-datos)
fi

GEN="$RAIZ/deploy/generado"
mkdir -p "$GEN"
esc() { printf '%s' "$1" | sed 's/[&|]/\\&/g'; }
sed -e "s|{{RAIZ}}|$(esc "$RAIZ")|g" -e "s|{{SERVICIO}}|$(esc "$SERVICIO")|g" \
  "$RAIZ/deploy/sibe.service.plantilla" > "$GEN/$SERVICIO.service"
if [ "$RUTA" = "/" ]; then
  echo "# SIBE en la raíz: use 'location / { proxy_pass http://127.0.0.1:$PUERTO/; ... }' (ver la plantilla)." > "$GEN/sibe-locations.conf"
else
  sed -e "s|{{RUTA}}|$(esc "$RUTA")|g" -e "s|{{PUERTO}}|$PUERTO|g" \
    "$RAIZ/deploy/sibe-locations.conf.plantilla" > "$GEN/sibe-locations.conf"
fi

mkdir -p "$HOME/.config/systemd/user"
install -m 644 "$GEN/$SERVICIO.service" "$HOME/.config/systemd/user/$SERVICIO.service"
systemctl --user daemon-reload
systemctl --user enable --now "$SERVICIO"
sleep 1
systemctl --user --no-pager status "$SERVICIO" | head -5 || true
curl -s -o /dev/null -w "Prueba local http://127.0.0.1:$PUERTO/ -> %{http_code}\n" "http://127.0.0.1:$PUERTO/" || true
echo "Usuarios y contraseñas de demostración: $DATOS/usuarios_demo.txt (solo lectura del dueño)"
echo
echo "Para publicarlo con nginx (pide sudo):"
echo "  sudo install -m 644 $GEN/sibe-locations.conf /etc/nginx/sibe-locations.conf"
echo "  # agregue 'include /etc/nginx/sibe-locations.conf;' dentro del bloque server del sitio"
echo "  sudo nginx -t && sudo systemctl reload nginx"
echo "Para que el servicio siga corriendo sin sesión abierta:  sudo loginctl enable-linger $USER"
