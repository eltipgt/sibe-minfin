# Cambios

## 1.0.0-beta · 30 nov 2026 · entrega InnovaCon 2026

Primera versión en control de versiones. Toma el prototipo tal como quedó al cierre del evento
(`app/servidor.py` del 24-nov 14:58, `app/static/index.html` del 24-nov 15:22).

Cambios de la entrega respecto a la carpeta de trabajo (el comportamiento no cambió):
- `app/servidor.py`: la dirección donde escucha se lee de `SIBE_HOST` (antes fija en 127.0.0.1; sigue siendo el valor por omisión).
- `herramientas/extraer_catalogo.py`: la base de origen se pasa como argumento o con `SIBE_CATALOGO_FUENTE`
  (antes era una ruta fija del servidor) y escribe en `catalogo/`.
- `deploy/`: el servicio systemd y el bloque de nginx salen de plantillas y de `.env`; `instalar.sh` ya no toca nginx;
  se quitaron `montar.sh` y `desmontar.sh` (eran para la página estática en el servidor del evento) y `instalar_nginx.sh`
  (editaba el sitio de ese servidor).
- Nuevos: `iniciar.sh`, `.env.ejemplo`, `requirements.txt`, `.gitignore`, `pruebas/prueba_humo.py`, `LEEME.md` de entrega.
- El `LEEME.md` de trabajo pasó a `docs/historial_desarrollo.md`, sin rutas internas del servidor.

## Durante el evento (23 y 24 nov 2026)

Ver `docs/historial_desarrollo.md`: de página estática a programa con usuarios y base de datos, número de gestión y
rastreo, fotos por artículo, códigos SICOIN, lotes parciales, vehículos, mensajes y consultas privadas, panel
Mi institución, administrador de solo consulta y presentación.
