# SIBE · Sistema de Intercambio de Bienes del Estado

Prototipo para el desafío del **Ministerio de Finanzas Públicas (MINFIN)** en el hackatón **InnovaCon 2026**
(23 al 25 de noviembre de 2026, Universidad Rafael Landívar). Lo organizaron SEGEPLAN y El Taller de Innovación Pública,
con el apoyo de Diálogos.

- **Responsable:** Fabricio Mencos · Programador SEGEPLAN
- **Versión:** ver `VERSION` (1.0.0-beta; el prototipo no tenía número durante el evento y este se propuso en la entrega)
- **Estado:** prototipo beta con **datos ficticios**. No es un sistema oficial del MINFIN.

## Qué es

Una plataforma donde una entidad pública ofrece los bienes muebles y vehículos que ya no usa, para que otra entidad los
solicite en traslado antes de iniciar un proceso de adquisición. Su lema: «Antes de realizar procesos de adquisición
pública de bienes muebles, revise lo que el Estado ya tiene».

- **Bienes:** buscador público con filtros; cada publicación es individual o por lote, con una foto y un código SICOIN
  por artículo, y se entrega completa o en cantidades parciales.
- **Solicitudes y traslados:** cinco estados (enviada, recibida, bien enviado, bien recibido, culminado), visto bueno de
  las dos entidades, resolución adjunta (PDF o imagen), cancelación con motivo y reserva de unidades.
- **Número de gestión** con la forma `SIBE-AAAA-00000` y rastreo público en solo lectura (`?gestion=…`).
- **Mi institución:** panel con lo que le solicitaron, lo que solicitó, lo que publicó y las consultas.
- **Mensajes privados** entre las dos entidades de cada solicitud, y consultas antes de solicitar.
- **Usuarios por institución** (siete ministerios y SEGEPLAN) y un administrador de solo consulta.
- **Presentación** de 8 láminas para proyectar, al abrir la dirección con `?presentacion=1`.

Lo que hace cada pieza, y por qué se decidió así, está en `docs/historial_desarrollo.md`.

## Qué hay aquí

| Ruta | Qué es |
|---|---|
| `app/servidor.py` | El programa: usuarios, sesiones, bienes, solicitudes, pasos, archivos, mensajes y rastreo. Solo usa la biblioteca estándar de Python y SQLite. |
| `app/static/` | La página (`index.html`, en un solo archivo) y el logotipo del MINFIN. |
| `app/semillas.json` | Datos de ejemplo: 10 lotes y 5 solicitudes ficticias. Las entidades son reales; los bienes, cantidades, valores y códigos de inventario son inventados. |
| `estatica/` | La primera versión, una página estática sin servidor: los datos viven en el navegador. Se abre con doble clic. |
| `catalogo/` y `herramientas/extraer_catalogo.py` | Extracto del Catálogo de insumos (opcional; la versión actual no lo usa). Ver más abajo. |
| `deploy/` | Instalación como servicio systemd de usuario y bloque de nginx, armados desde `.env`. |
| `pruebas/prueba_humo.py` | Prueba de humo: levanta el programa con una base temporal y recorre lo básico. |
| `iniciar.sh` | Levanta el programa en primer plano. |
| `.env.ejemplo` | Configuración. |

## Requisitos

- Linux con Python 3.9 o más reciente. Se probó con Python 3.13. No hay dependencias que instalar (ver `requirements.txt`).
- Para dejarlo como servicio: systemd. Para publicarlo: nginx u otro proxy inverso con HTTPS.
- La página carga la letra DM Sans de Google Fonts; sin internet usa la letra del sistema.

## Instalación paso a paso

```bash
git clone <este repositorio> sibe && cd sibe
cp .env.ejemplo .env          # ajuste puerto, carpeta de datos y ruta pública
```

**Para probar en la propia computadora:**

```bash
bash iniciar.sh               # la primera vez crea la base y los usuarios de demostración
# abra http://127.0.0.1:8842/  (o el puerto de .env)
```

**Como servicio en un servidor:**

```bash
bash deploy/instalar.sh       # servicio systemd de usuario, sin sudo
```

`instalar.sh` crea la base si no existe, arma `deploy/generado/sibe.service` y `deploy/generado/sibe-locations.conf`,
arranca el servicio y prueba la dirección local. **No toca nginx:** imprime los tres comandos (con sudo) para incluir el
bloque en el sitio. La página usa rutas relativas, así que funciona bajo cualquier prefijo (`SIBE_RUTA_COOKIE`).
Para retirarlo: `bash deploy/desinstalar.sh` (no borra datos).

## Usuarios y contraseñas

No hay ninguna contraseña en el repositorio. La primera vez, `iniciar-datos` crea ocho usuarios (`mineduc`, `micivi`,
`mspas`, `minfin`, `mingob`, `maga`, `segeplan` y `admin`) con contraseñas al azar, guardadas con scrypt, y deja la lista
en `<carpeta de datos>/usuarios_demo.txt`, legible solo por el dueño. Órdenes, desde `app/`:

```bash
python3 -I servidor.py iniciar-datos     # base nueva con usuarios y datos de ejemplo
python3 -I servidor.py reiniciar-datos   # vuelve a los datos de ejemplo (conserva usuarios)
python3 -I servidor.py claves-nuevas     # contraseñas nuevas para todos (cierra las sesiones)
python3 -I servidor.py crear-admin       # crea el administrador o le cambia la contraseña
```

Para repartir usuarios a quienes prueban, copie de `usuarios_demo.txt` solo la línea de cada institución.

## Configuración (`.env`)

| Variable | Por omisión | Qué es |
|---|---|---|
| `SIBE_HOST` | `127.0.0.1` | Dirección donde escucha. Detrás de nginx, déjela así. |
| `SIBE_PUERTO` | `8842` | Puerto. |
| `SIBE_DATOS` | `app/datos` | Carpeta (ruta absoluta) de la base, las fotos, las resoluciones y `usuarios_demo.txt`. |
| `SIBE_RUTA_COOKIE` | `/` | Ruta pública (por ejemplo `/eventos/innovacon/MINFIN`): Path de la cookie y ruta de nginx. |
| `SIBE_SERVICIO` | `sibe` | Nombre del servicio systemd de usuario. |

El programa no manda correos ni usa credenciales de terceros.

## Cómo probar

```bash
python3 -I pruebas/prueba_humo.py 8871   # 15 comprobaciones; base temporal, no toca la suya
```

Comprueba que se crea la base, que la página y el logotipo cargan, el estado sin sesión, el rastreo de una gestión
de ejemplo, que un POST sin el encabezado `X-SIBE` se rechaza, el ingreso, que el administrador no puede publicar y el
reinicio de datos. Las pruebas más amplias del evento (permisos, fotos, mensajes, lotes y vehículos, y recorridos en
Firefox, descritas en el historial) se hicieron sobre copias y sus guiones no se guardaron.

## Catálogo de insumos (opcional)

`catalogo/catalogo.json.gz` es un extracto de **datos públicos**: 37,585 códigos de los renglones 321 a 329 (maquinaria y
equipo) del Catálogo de insumos que publica el sitio del MAGA, con corte al 19/11/2026. Durante el evento se retiró de la
página porque se recomendó usar los códigos de SICOIN; se conserva por si se retoma. Se rehace con
`python3 herramientas/extraer_catalogo.py RUTA/catalogo.sqlite`, a partir de una base SQLite del catálogo
(estructura en el encabezado del guion).

## Qué NO incluye y por qué

- **La base en uso y sus archivos** (solicitudes, fotos, resoluciones y mensajes de quienes probaron en el evento): son
  datos de uso, no del producto.
- **Usuarios y contraseñas** de la instalación del evento: se generan al instalar.
- **El video de recorrido** (121 s, 4.6 MB): se entrega aparte.
- **Respaldos, notas internas y guiones del tablero K'atun** que se usaron para publicarlo en el evento.

## Límites conocidos

- Las cuentas son por institución, no por persona. Los mensajes no van cifrados de extremo a extremo.
- Los pasos del traslado no están ajustados a la normativa real de traslado de bienes muebles del Estado.
- El formato real de los códigos SICOIN no se conoce: el campo es libre.
- No se probó en teléfono real ni con un Excel real de SICOIN.
- La presentación (`?presentacion=1`) lleva un QR y una dirección fijos hacia la publicación del evento
  (`katun2052.gt/tablero/eventos/innovacon/MINFIN`). En otra instalación hay que cambiarlos en `app/static/index.html`.

## Pregunta abierta

- **El nombre SIBE:** falta verificar que no lo use ya otro sistema del Estado.
