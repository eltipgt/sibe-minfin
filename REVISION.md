# Revisión para Fabricio Mencos

Antes de subir este repositorio a GitHub, por favor revise y responda lo que sigue. Nada se ha subido todavía.

## 1. Qué se cambió respecto a su carpeta de trabajo

Su carpeta no se tocó: todo es una copia. El comportamiento de SIBE no cambió.

- [ ] `app/servidor.py`: solo se agregó `SIBE_HOST` (por omisión 127.0.0.1) y se ajustó el texto de ayuda.
- [ ] `app/static/index.html`, `app/semillas.json`, `app/static/MINFIN.png`: sin cambios.
- [ ] `estatica/`: su `index.html` de la raíz y `MINFIN.png`, sin cambios (iguales a `publicar/`).
- [ ] `herramientas/extraer_catalogo.py`: la base de origen ahora se pasa como argumento (antes era una ruta fija a la beta de Diego).
- [ ] `deploy/`: instalación nueva con plantillas y `.env`. Se quitaron `montar.sh`, `desmontar.sh` e `instalar_nginx.sh`,
      que eran propios del servidor del evento.
- [ ] Su `LEEME.md` pasó entero a `docs/historial_desarrollo.md`, con una nota arriba y sin rutas internas.
- [ ] `LEEME.md` de la raíz: redactado para la entrega. Revise que describa bien el producto.
- [ ] `pruebas/prueba_humo.py`: nueva, 15 comprobaciones.

## 2. Qué se dejó fuera

- La base en uso (`app/datos/`: solicitudes, fotos, resoluciones y mensajes de quienes probaron en el evento).
- `usuarios_prueba_SIBE.txt` y `app/datos/usuarios_demo.txt`: las contraseñas se generan al instalar.
- `para-carlos/`, `correo/`, `respaldos/`, `publicar/` y `video/`. El video se entrega aparte; su descripción está en `docs/video.md`.

## 3. Preguntas abiertas

1. **Nombre SIBE:** ¿se verificó que no lo use otro sistema del Estado?
2. **Versión:** se propuso `1.0.0-beta`. ¿Le parece?
3. **Catálogo de insumos:** ¿se queda en el repositorio (`catalogo/`, 1.1 MB, datos públicos del MAGA) o se quita, ya que la página no lo usa?
4. **Presentación:** el QR y la dirección de la lámina final apuntan a `katun2052.gt/tablero/eventos/innovacon/MINFIN`. ¿Se deja así?
5. **Decisiones que el historial marca como pendientes de su confirmación:**
   - El administrador es de solo consulta y no lee los mensajes.
   - Marca y modelo van una vez por publicación.
   - El código SICOIN es obligatorio en cada fila de un lote nuevo.
   - Los números de serie, chasis y motor se ven sin ingresar.
6. **Visibilidad:** si el repositorio va a ser público, los nombres de las entidades y el logotipo oficial del MINFIN
   quedan a la vista. ¿Hace falta permiso del MINFIN para usar el logotipo?
7. **Autoría:** ¿quién más figura como autor o autora, además de usted?
