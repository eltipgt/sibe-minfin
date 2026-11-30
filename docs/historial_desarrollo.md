> **Nota de la entrega (30-nov-2026).** Este es el `LEEME.md` de trabajo del prototipo, tal como se escribió durante
> InnovaCon 2026 (23–25 nov), y se conserva como historial de decisiones. Se quitaron solo rutas internas del servidor.
> Varias piezas que menciona **no están en este repositorio**: `publicar/` y `deploy/montar.sh` (montaje de la versión
> estática; esa versión está en `estatica/`), `para-carlos/`, `correo/`, `respaldos/`, `video/` y las listas de usuarios y
> contraseñas. `catalogo.json.gz` está en `catalogo/`. Para instalar, vea el `LEEME.md` de la raíz.

# SIBE: Sistema de Intercambio de Bienes del Estado (prototipo para Innovacon MINFIN)

El nombre lo eligió Fabricio el 23 de noviembre de 2026; antes se llamó Bolsa de Bienes del Estado y TRAZA. Falta verificar que no lo use otro sistema.

Prototipo beta, iniciado el 23 de noviembre de 2026 por Fabricio Mencos.

## Qué es

Una página que muestra cómo una entidad pública podría ofrecer los bienes muebles que ya no usa
(mobiliario, computadoras, equipo) para que otra entidad los solicite en traslado, en lugar de comprarlos.

## Qué hay aquí

| Archivo | Qué es |
|---|---|
| `MINFIN.png` | Logotipo del Ministerio de Finanzas Públicas (blanco sobre negro). Debe estar en la misma carpeta que `index.html`. La copia del servidor salió de la imagen que Fabricio pegó en la conversación el 23-nov-2026; en su computadora se usa su archivo original. |
| `catalogo.json.gz` | Extracto del Catálogo de insumos que lee la página. |
| `herramientas/extraer_catalogo.py` | Rehace ese extracto. |
| `index.html` | El prototipo completo en un solo archivo. No necesita instalación. Con internet usa la letra DM Sans; sin internet funciona igual con la letra del sistema. |

## Cómo se abre

Doble clic sobre `index.html`. Se abre en el navegador (Chrome, Edge o Firefox).

## Qué hace

1. Bienes disponibles: buscador con filtros por categoría, entidad y situación.
2. Publicar un bien: formulario para ofrecer un lote.
3. Solicitudes y traslados: seguimiento en cuatro pasos (solicitado, aceptado, en trámite, entregado).
4. Cifras: lotes y unidades disponibles, traslados en trámite y entregados, y ahorro estimado en quetzales
   (valor de referencia de los lotes ya entregados).
5. El selector "Estoy entrando como" permite jugar el papel de cualquier entidad, sin usuarios ni claves.

## Diseño

Sigue el estilo del rediseño del portal SEGEPLAN (beta interna de SEGEPLAN):
lienzo blanco, marino y celeste, botones de píldora, tarjetas de esquinas redondeadas y cejas en versales.
No lleva emojis. La barra superior es marina y lleva el logotipo del Ministerio de Finanzas Públicas. Donde iría la fotografía de cada bien hay un recuadro con la palabra Foto.

## Con qué datos

Todos los bienes y traslados son ficticios: 10 lotes y 3 solicitudes de ejemplo. Los nombres de las
entidades son reales. Los cambios se guardan solo en el navegador de quien lo usa.

## Qué falta

- Confirmar la normativa de traslado de bienes muebles del Estado y ajustar los pasos al trámite real.
- Revisar las bases y el formato de postulación de Innovacon.
- Definir la regla cuando dos entidades piden el mismo bien.
- Permitir solicitar solo una parte de un lote.
- Fotografías de los bienes (hoy hay un recuadro que dice Foto).
- Para un uso real entre entidades haría falta usuarios, base de datos y respaldo institucional.

## Comprobado

La página se abrió en Firefox sin pantalla y las cifras iniciales cuadran (7 lotes disponibles, 174 unidades,
Q 66,750 de ahorro). Los botones y formularios no se probaron con clics reales.

## Publicación en el tablero (montado por Carlos el 23-nov-2026, 14:22)

Fabricio pidió montarlo en `tablero/eventos/innovacon/MINFIN`, igual que el bot de Carlos está en `tablero/botSAT/`.
Publicar en la web lo decide y lo hace Carlos, así que quedó preparado y sin ejecutar:

| Ruta | Qué es |
|---|---|
| `publicar/` | Copia de `index.html` y `MINFIN.png` que se serviría. Se actualiza a mano, copiando de nuevo los dos archivos. |
| `deploy/montar.sh` | Crea el enlace `/var/www/html/eventos/innovacon/MINFIN` hacia `publicar/`. Página estática: no toca nginx. |
| `deploy/desmontar.sh` | Quita ese enlace. |

Dirección pública que resultaría: https://katun2052.gt/tablero/eventos/innovacon/MINFIN/

A tener en cuenta antes de publicar: la página lleva el logotipo oficial del MINFIN y ya no dice que es un
prototipo (solo "Datos de ejemplo" en el pie); los bienes son ficticios.

### Cómo se hacen los cambios desde que está publicado

Fabricio indicó (23-nov-2026) que los cambios se hacen sobre la versión publicada.

1. Se edita `index.html` (archivo de trabajo) y se revisa con una captura.
2. Se guarda la versión publicada anterior en `respaldos/AAAAMMDD-HHMM/`.
3. Se copia `index.html` a `publicar/`. Desde ese momento el cambio se ve en la web.

## Catálogo de insumos (23-nov-2026)

A pedido de Fabricio, el buscador y el formulario de publicar usan el Catálogo de insumos del Estado.

- **Fuente:** la base del buscador de códigos de insumo de Diego Izaguirre
  (beta interna de SEGEPLAN), leída en solo lectura. Su origen es el
  catálogo que publica el sitio del MAGA, con corte al 19/11/2026.
- **Extracto:** 37,585 códigos de los renglones 321 a 329 (maquinaria y equipo), de 179,274 códigos del catálogo completo.
  Queda en `catalogo.json.gz` (1.1 MB). Se rehace con `python3 herramientas/extraer_catalogo.py RUTA/catalogo.sqlite`.
- **Publicar:** se busca el código por nombre, característica o número; al elegirlo se llenan el nombre, el renglón y las
  especificaciones. Si el catálogo no carga, se puede escribir a mano.
- **Buscar:** la búsqueda cubre nombre, especificaciones, código de insumo, ubicación y entidad. Si ningún lote coincide,
  muestra los códigos del catálogo que sí coinciden.
- Los 10 lotes de ejemplo llevan códigos reales del catálogo; cantidades, entidades y valores siguen siendo ficticios.
- La página lee el catálogo solo cuando se sirve por web (no al abrir el archivo con doble clic).
- Los nombres de los renglones 321 a 329 se escribieron de memoria según el clasificador presupuestario: falta verificarlos.

Probado en Firefox sin pantalla: carga del catálogo, búsqueda por palabras y por código, sugerencias cuando no hay lotes,
elección de un código y publicación de un lote (8 lotes disponibles tras publicar uno).

## Solicitudes con estados y visto bueno de las dos entidades (23-nov-2026)

A pedido de Fabricio, la vista Solicitudes y traslados se rehízo para la trazabilidad.

- Dos pestañas por entidad: Las que pedimos y Las que nos pidieron, con el número de solicitudes por atender.
- Cinco estados: Solicitud enviada, Solicitud recibida, Bien enviado, Bien recibido y Traslado culminado.
- Cada paso lo registra la entidad a la que le corresponde: la que entrega marca recibida (o rechaza) y enviado; la que
  recibe marca recibido. Después cada una da su visto bueno; con los dos, el traslado queda culminado y suma al ahorro.
- Al registrar el envío y la recepción se puede anotar el código de inventario del bien en cada entidad (el de origen y
  el nuevo). Cada paso admite una nota (oficio, acta).
- Cada solicitud guarda su historial: fecha, hecho, entidad y nota.
- Datos de ejemplo: 5 solicitudes ficticias (2 culminadas y 3 en trámite); 5 lotes disponibles con 138 unidades;
  ahorro de Q 66,750. Los códigos de inventario de ejemplo son inventados.

Probado en Firefox sin pantalla un traslado completo entre SEGEPLAN y MINEDUC (recibida, enviado, recibido y los dos
vistos buenos): el ahorro pasó de Q 66,750 a Q 93,450, que es el valor del lote (30 sillas a Q 890).

Falta: buscar un bien por su código de inventario, desglosar los lotes por unidad y ajustar los pasos a la normativa.

## Resolución de traslado adjunta (23-nov-2026)

- La entidad que entrega puede subir la resolución (PDF o imagen JPG/PNG, hasta 10 MB) al registrar Bien enviado, o
  después con Adjuntar resolución. Puede reemplazarla.
- Las dos entidades la ven con Ver resolución (visor dentro de la página, con botón Descargar). Queda anotada en el
  historial con el nombre del archivo.
- El archivo se guarda en el navegador de quien lo sube (IndexedDB), no en el servidor: otra computadora no lo ve.
  Para compartirlo de verdad entre entidades haría falta un servidor con almacenamiento y usuarios.
- Las solicitudes de ejemplo no traen resolución.

Probado en Firefox sin pantalla: un archivo .txt se rechaza sin registrar el paso; con un PDF de ensayo el envío se
registra, la resolución queda adjunta y el visor abre. No se comprobó a la vista cómo se dibuja el PDF dentro del visor.

## Se retiró el código de insumo (23-nov-2026)

En el evento no gustó la idea del código de insumo y recomendaron usar los códigos de SICOIN. A pedido de Fabricio:

- Se quitó de la página el Catálogo de insumos: el buscador de códigos al publicar, el código en cada ficha y las
  sugerencias del catálogo. `catalogo.json.gz` ya no se publica (queda en la carpeta del proyecto, con su extractor,
  por si se retoma).
- Al publicar hay un campo libre "Código del bien en SICOIN" (opcional) y un campo de especificaciones escritas a mano.
  El buscador encuentra por ese código.
- Los lotes de ejemplo conservan el nombre y las especificaciones, pero no llevan código SICOIN: no se conoce el formato
  real y no se inventó.

Pendiente: conseguir la estructura del código de bienes de SICOIN y saber si hay datos públicos. Lo averiguado está en la
conversación del 23-nov: no se halló un conjunto de datos abiertos del inventario; cada entidad publica su inventario por
la Ley de Acceso a la Información Pública; y el MINFIN desarrolla un portal de bienes dados de baja.

## Número de gestión y rastreo (23-nov-2026)

Pedido en el evento: un número de gestión, como el de una paquetería, para que cualquiera consulte el estado.

- Cada solicitud recibe al crearse un número con la forma `SIBE-AAAA-00000` (año de la solicitud y correlativo). No cambia.
  Aparece en el aviso al solicitar, en cada ficha de Solicitudes y en las ventanas de cada paso.
- Vista nueva Rastrear gestión (menú y enlace en la portada): se escribe el número y muestra, en solo lectura, el bien,
  las dos entidades, los cinco estados, los vistos buenos, la resolución, qué falta y el historial completo. No depende
  de la entidad con la que se entra y no ofrece botones para registrar pasos.
- Acepta el número con guiones, espacios o minúsculas, y también solo el correlativo.
- El buscador de la portada reconoce un número de gestión y lleva al rastreo.
- Un enlace con `?gestion=SIBE-2026-00053` abre directamente esa gestión.
- El menú se acortó (Bienes, Solicitudes, Rastrear gestión) para que quepa en una línea.

Probado en Firefox sin pantalla: rastreo desde la portada, por número completo, con espacios, por correlativo, número
inexistente, enlace directo y número asignado a una solicitud nueva (SIBE-2026-00100). En la prueba se halló y corrigió
un error: la lista de Solicitudes mostraba algunas fichas en solo lectura.

Límite: los datos viven en el navegador, así que una gestión creada en una computadora no se puede rastrear desde otra.
Las cinco gestiones de ejemplo (SIBE-2026-00050 a 00054) sí se pueden rastrear desde cualquiera.

## Versión con usuarios y base de datos (23-nov-2026): carpeta `app/`

Fabricio pidió que cada institución entre con usuario y contraseña y que lo que haga una lo vea la otra. Para eso SIBE
pasó de página estática a programa. **Está construido y probado dentro del servidor; falta que Carlos lo monte.**
Mientras tanto sigue en línea la página estática de `publicar/`.

| Ruta | Qué es |
|---|---|
| `app/servidor.py` | El programa: usuarios, sesiones, bienes, solicitudes, pasos, archivos y rastreo. Solo biblioteca estándar de Python y SQLite. |
| `app/static/index.html` | La página. **Desde ahora los cambios de diseño se hacen aquí**, no en `index.html` de la raíz (que es la versión estática anterior). |
| `app/semillas.json` | Los datos de ejemplo: 10 lotes y 5 solicitudes ficticias. |
| `app/datos/` | La base (`sibe.sqlite`), los archivos adjuntos y `usuarios_demo.txt` con las contraseñas. No se copia ni se publica. |
| `deploy/instalar_servicio.sh` | Paso 1: servicio de usuario en 127.0.0.1:8842. |
| `deploy/instalar_nginx.sh` y `sibe-locations.conf` | Paso 2 (sudo): la ruta pública. Adaptados del botSAT de Carlos. |

Qué hace distinto de la versión estática:

- Siete usuarios, uno por institución (mineduc, micivi, mspas, minfin, mingob, maga, segeplan), con contraseñas al azar.
- Sin sesión se pueden ver los bienes y rastrear una gestión. Para publicar, solicitar o registrar pasos hay que ingresar.
- El servidor comprueba cada acción: solo la entidad que entrega marca recibida, enviado y adjunta la resolución; solo
  la que recibe marca recibido; cada una da su propio visto bueno; un tercero no ve ni toca solicitudes ajenas.
- La resolución (PDF, JPG o PNG, hasta 10 MB) se guarda en el servidor y la ven las dos entidades de la solicitud.
- La página consulta el servidor cada 15 segundos, así que lo que registra otra institución aparece sin recargar.

Órdenes útiles, desde `app/`:

    python3 -I servidor.py reiniciar-datos    vuelve a los datos de ejemplo (conserva usuarios)
    python3 -I servidor.py claves-nuevas      contraseñas nuevas para todos

Comprobado dentro del servidor, con una base de prueba aparte: 41 comprobaciones del programa (ingreso, clave errada,
freno de intentos, permisos por paso, validación de datos y archivos, traslado completo, rastreo) y un recorrido en
Firefox sin pantalla con SEGEPLAN y MINEDUC hasta culminar un traslado. No se probó detrás de nginx, desde fuera del
servidor ni en teléfono.

Falta: que Carlos lo monte; definir qué significa "ceder" (ofrecer un bien a una entidad en particular); códigos SICOIN.

## Presentación con QR en la página de inicio (24-nov-2026)

Para las pruebas con otras personas, al final de la página de inicio hay una presentación de seis láminas (enlace
"Ver la presentación" en la portada, o la dirección terminada en `#presentacion`):

1. Portada. 2. La idea. 3. Quién entra. 4. Cinco estados y dos vistos buenos. 5. Número de gestión.
6. Ingrese a SIBE, con el código QR y la dirección.

- Diseño: de la plantilla de informes solo se tomó la estructura (antetítulo en versales, título grande, filete). El
  abanico NO se usa: es el motivo del K'atun y Fabricio lo señaló el 24-nov. El distintivo propio de SIBE es un cuadro
  marino de esquinas redondeadas con dos flechas de traspaso (una celeste hacia la derecha y una blanca hacia la
  izquierda). La primera propuesta, dos bloques unidos por una flecha, no gustó por ancha.
- Botones Anterior y Siguiente, flechas del teclado y botón Pantalla completa para proyectar.
- El QR lleva a https://katun2052.gt/tablero/eventos/innovacon/MINFIN/ y está dibujado dentro de la página (SVG). Se
  generó con segno, usando un entorno de Python del servidor solo para ese dibujo.

Revisado en capturas de las seis láminas. No se comprobó leyendo el QR con un teléfono ni la pantalla completa.

## La presentación va en el tablero, no dentro de SIBE (24-nov-2026)

Fabricio aclaró que la presentación no va dentro de la plataforma, sino en el tablero K'atun, en la vista del evento
InnovaCon 2026 · MINFIN.

- En SIBE la presentación ya no se ve ni tiene enlace. Solo aparece, sola y sin el resto de la página, al abrir la
  dirección con `?presentacion=1`. Así se puede incrustar en un marco.
- La vista del evento en el tablero principal la arma el guion de Carlos
  (guion del tablero K'atun, fuera de este repositorio). Es producción: no se tocó.
- En `para-carlos/` quedó el guion con el cambio (marco de la presentación debajo de la plataforma y dos textos
  corregidos), la copia del original y el `cambio.diff`. Se probó sobre una copia del `index.html` de producción.
- Aplicado por Carlos el 24-nov-2026.

## Menú desplegable en teléfono (24-nov-2026)

En pantallas de hasta 860 px de ancho la barra superior queda en una sola línea (logotipo, SIBE y botón Menú). El botón
despliega Inicio, Bienes, Solicitudes, Rastrear gestión y Publicar un bien; se cierra al elegir una opción o con Escape.
En computadora la barra no cambia. Revisado en capturas a 390 px de ancho: la barra pasó a medir 69 px cerrada.

## Fotos de los bienes (24-nov-2026)

- Al publicar un bien se puede agregar una foto (JPG o PNG). La entidad que lo publicó también puede agregarla o
  cambiarla después desde la ficha del bien, esté disponible o no. Los bienes sin foto dicen "Sin foto".
- La página reduce la foto antes de enviarla (lado mayor de 1600 px, JPG): pesa menos y no lleva los datos que la cámara
  guarda en el archivo, como la ubicación. El servidor acepta hasta 5 MB y solo JPG o PNG.
- Las fotos son públicas, igual que los bienes. Se guardan en `app/datos/fotos/`.
- Cambió `app/servidor.py` (rutas `api/bienes/<id>/foto`), así que se reinició el servicio (`systemctl --user restart sibe`)
  el 24-nov a las 10:52; las sesiones abiertas se conservaron.

Probado con una copia del programa y una base aparte: las 41 comprobaciones anteriores, 12 de fotos (permisos, tipos,
tamaño, reemplazo) y un recorrido en Firefox sin pantalla publicando con foto (una imagen de 3200 x 2000 quedó en
1600 x 1000). No se probó con la cámara de un teléfono.

## Ver la contraseña al ingresar (24-nov-2026)

En la ventana de ingreso, el campo de la contraseña tiene un botón Ver que la muestra y pasa a decir Ocultar. La ventana
siempre abre con la contraseña oculta. Probado en Firefox sin pantalla. Solo cambió la página; no hubo reinicio.

## Usuario administrador (24-nov-2026)

A pedido de Fabricio hay un usuario `admin` ("Administración de SIBE"). Fabricio no precisó qué debía poder hacer, así
que se dejó como **supervisión de solo consulta** (decisión de Claude, pendiente de que Fabricio la confirme):

- Ve las solicitudes de todas las instituciones, en dos pestañas (en trámite; culminadas o rechazadas), con su historial.
- Puede abrir cualquier resolución adjunta.
- No publica, no solicita, no registra pasos, no adjunta ni sube fotos: el servidor lo rechaza. Así no puede dar un
  visto bueno en nombre de una institución.
- No figura en la lista de instituciones.

Se crea o se le cambia la contraseña con `python3 -I servidor.py crear-admin` (no toca a los demás usuarios). Su
contraseña queda en `app/datos/usuarios_demo.txt`; no está en `usuarios_prueba_SIBE.txt`, que es el que se reparte.
Cambió `servidor.py`: reinicio del servicio el 24-nov a las 11:02, con las sesiones conservadas.

Probado en una copia: 41 comprobaciones anteriores, 12 de fotos y 12 del administrador, más la vista en Firefox sin
pantalla. En línea se comprobó el ingreso, que ve todas las solicitudes y que publicar le devuelve 403.

## Mensajes privados dentro de cada solicitud (24-nov-2026)

A pedido de Fabricio, cada solicitud tiene un hilo de mensajes entre la institución que entrega y la que recibe.

- En la ficha de la solicitud hay un apartado Mensajes, plegado. Al abrirlo se ven los mensajes (los propios a la derecha)
  y un campo para escribir. Hasta 1,000 caracteres por mensaje.
- **Privados:** solo los ven las dos instituciones de la solicitud; el servidor lo comprueba. Un tercero no los ve, el
  rastreo público no los trae y el administrador solo ve cuántos hay, no su contenido (decisión de Claude, por lo de
  "privado"; Fabricio puede pedir que el administrador sí los lea).
- Mensajes nuevos: aviso con la cuenta junto a Solicitudes en la barra, en la pestaña y en el hilo. Al abrir el hilo se
  dan por leídos.
- Lo que se está escribiendo no se pierde cuando la página se actualiza sola.
- Límite: quien administra el servidor puede leer la base de datos; los mensajes no van cifrados de extremo a extremo.
  Un mensaje es "de la institución", no de una persona, porque las cuentas son por institución.
- Cambió `servidor.py` (tablas `mensajes` y `lecturas`): reinicio del servicio el 24-nov, con las sesiones conservadas.

Probado en una copia: 18 comprobaciones de mensajes (quién escribe, quién lee, no leídos, que no se filtren al rastreo ni
a terceros), las 65 anteriores, y un recorrido en Firefox sin pantalla.

## Panel Mi institución (24-nov-2026)

A Fabricio no le convencía la pestaña Solicitudes: lo recibido y lo solicitado tenían poco peso y no era fácil ver lo
publicado. Se rehízo como panel de la institución (en el menú: Mi institución).

- Tres tarjetas grandes arriba, cada una con su cifra, y que funcionan como pestañas: **Nos solicitaron** (solicitudes
  sobre los bienes propios), **Solicitamos** (lo pedido a otras) y **Publicamos** (los bienes propios, con cuántos están
  disponibles, solicitados y trasladados). Llevan los avisos de por atender y de mensajes nuevos.
- Las solicitudes que requieren una acción de la institución van primero y con borde resaltado.
- **Publicamos** lista cada bien publicado con su foto, su situación y su recorrido de izquierda a derecha: publicado,
  solicitado por quién, aceptado, enviado, recibido, traslado culminado, cada paso con su fecha. Desde ahí se salta a la
  solicitud del bien y se agrega o cambia la foto. Al publicar un bien, la página lleva a esta lista.
- El administrador ve dos tarjetas: En trámite y Cerradas, bajo el título Supervisión.
- Solo cambió la página (sin reinicio).

Revisado en capturas de las tres tarjetas y de la vista del administrador, en una copia con base aparte. El navegador sin
pantalla entregó imágenes desactualizadas al cambiar de vista; se resolvió quitando de la página de prueba las vistas
ocultas antes de capturar. No se probó en teléfono.

## El rastreo pasa al tope de Mi institución (24-nov-2026)

A pedido de Fabricio, Rastrear gestión salió del menú y quedó como buscador en lo más alto del panel Mi institución,
bajo el nombre de la institución. El resultado aparece ahí mismo, con un enlace Cerrar. El menú queda en Inicio, Bienes y
Mi institución. Quien no ha ingresado sigue rastreando desde la portada: el buscador reconoce un número de gestión y el
enlace Rastrear una gestión lleva a la vista de rastreo, que se conserva (también la dirección con `?gestion=`).
Probado en Firefox sin pantalla: número con espacios, número inexistente y Cerrar.

## Retroalimentación de la prueba del 24-nov-2026 (puntos 2 a 5)

Fabricio trajo cuatro pedidos de quienes probaron la plataforma (la lista empezaba en el 2).

**2. Ver la publicación foto por foto.** Cada bien admite hasta 100 fotos, una por artículo del lote. Al publicar se
eligen varias a la vez. Tocar la foto de una ficha o Ver detalle abre la ficha de detalle: foto grande con flechas,
"Foto 3 de 12", miniaturas, todas las especificaciones y los datos. La entidad que publicó agrega o quita fotos ahí. Si
hay menos fotos que unidades, lo dice. La primera foto es la portada. Los bienes que ya tenían una foto la conservan.

**3. Subir Excel con la lista de códigos SICOIN.** Al publicar, o después desde el detalle, se sube un `.xlsx` o `.csv`.
El servidor toma la columna titulada SICOIN o Código (si no hay título, la primera), quita repetidos y guarda hasta 2,000
códigos. Se ven en el detalle y el buscador encuentra el bien por cualquiera de ellos. El `.xlsx` se lee con la biblioteca
estándar (es un zip con XML); el `.xls` antiguo no se acepta y se pide guardarlo como `.xlsx`. No se guarda el archivo
original, solo la lista y su nombre.

**4. Cancelar solicitudes, con motivo.** Cualquiera de las dos entidades puede cancelar una solicitud mientras el bien no
se haya recibido, y debe escribir el motivo. El bien vuelve a estar disponible; la solicitud queda como Cancelada, con el
motivo y quién canceló a la vista, en el historial y en el rastreo. Rechazar también exige motivo desde ahora.

**5. Mensajes antes de solicitar.** En el detalle de un bien ajeno hay un hilo Consultar antes de solicitar, privado entre
quien pregunta y quien publicó. Quien publicó ve las consultas en el detalle de su bien y en una cuarta tarjeta del panel
Mi institución (Consultas), con aviso de mensajes nuevos. Solo responde a quien ya le escribió. Ni terceros ni el
administrador ven las consultas.

Cambió `servidor.py` (tablas `consultas` y `lecturas_c`; rutas de fotos, códigos y consultas): reinicio del servicio.

Probado en una copia con base aparte: 42 comprobaciones nuevas del programa, las 71 anteriores (las 12 de fotos antiguas
quedaron sustituidas por las nuevas) y un recorrido en Firefox sin pantalla con tres instituciones: subir tres fotos y
recorrerlas, subir una lista de códigos y buscar por uno, consultar y responder, y cancelar con motivo. La prueba halló y
se corrigió un fallo: al cerrar una ficha de detalle y abrir otra de inmediato, la segunda dejaba de actualizarse.
No se probó en teléfono ni con un Excel real de SICOIN.

## Códigos SICOIN por artículo y reserva del bien (24-nov-2026)

Aclaraciones de Fabricio sobre los puntos 3 y 4:

- **Cada artículo del lote tiene su propio código SICOIN.** El detalle del bien lista todos los códigos cargados,
  numerados, y dice cuántos hay frente a las unidades del lote (y cuántos faltan o sobran). Cada código se empareja por
  orden con su foto (el primero con la primera): la fila lleva Ver su foto, y bajo la galería se lee el código del
  artículo que se está viendo. El emparejamiento por orden es un supuesto; habría que confirmarlo con quien cargue datos.
- **Reserva y cancelación.** Al solicitar un bien, este queda en reserva y ninguna otra institución puede solicitarlo
  (el servidor lo rechaza). Si el traslado no se va a realizar, cualquiera de las dos partes cancela con su motivo y el
  bien vuelve a quedar disponible para todas. Eso ya funcionaba así; se ajustaron los textos para decirlo: la situación
  se llama En reserva, la ventana de solicitar avisa de la reserva y la de cancelar explica el efecto.

Solo cambió la página (sin reinicio). Probado en Firefox sin pantalla con la misma prueba del cambio anterior.

## Formulario de publicar: archivo de códigos y una foto por unidad (24-nov-2026)

- **Campo del Excel rediseñado.** En vez del botón del navegador hay un recuadro con la insignia del tipo de archivo
  (XLSX o CSV), el nombre, el peso y Examinar o Cambiar. Con archivo elegido se pone en verde.
- **Una foto por cada unidad, obligatoria.** Las fotos elegidas se acumulan (se pueden agregar varias a la vez o una por
  una con la cámara) y se ven en miniaturas numeradas, cada una con Quitar. Un contador dice "2 de 3 fotos: falta 1" y
  se pone en verde al completar. Si el número de fotos no es igual al de unidades, no se puede publicar y se avisa.
- Por esa regla, la cantidad por publicación queda en 100 unidades como máximo (el tope de fotos por bien).
- La regla se aplica en el formulario. El servidor no la exige, porque el bien y sus fotos se guardan en pasos
  separados; los bienes ya publicados sin fotos no se ven afectados.

Probado en Firefox sin pantalla: con 2 de 3 fotos y con 4 de 3 no publica; al quitar una queda completo y publica con
sus 3 fotos y sus 3 códigos; el formulario queda limpio después. El último ajuste (centrar el texto del recuadro de fotos)
se publicó sin volver a capturar.

## Eslogan nuevo (24-nov-2026)

A pedido de Fabricio, el eslogan pasó de "Antes de comprar, revise lo que el Estado ya tiene" a "Antes de realizar
procesos de adquisición pública de bienes muebles, revise lo que el Estado ya tiene". Se cambió en la portada (con letra
algo menor, para que quepa en tres líneas en computadora y cuatro en teléfono) y en la lámina 2 de la presentación.
Revisado en capturas a 1300 y 390 px de ancho.

## Lote completo o cantidades parciales (24-nov-2026)

A pedido de Fabricio: quien publica decide cómo entrega el lote, eso se ve en la publicación, y quien solicita indica
cuántas unidades quiere cuando se permite.

- **Al publicar** se elige Solo el lote completo (por omisión) o Se aceptan cantidades parciales. Quien publicó puede
  cambiarlo después desde el detalle del bien.
- **En la publicación** (ficha, detalle y lista de lo publicado) se lee la modalidad en una etiqueta, y cuántas unidades
  quedan cuando una parte ya se pidió o se trasladó ("10 unidades; quedan 2 disponibles").
- **Al solicitar** un lote parcial aparece el campo ¿Cuántas unidades solicita?, de 1 a las que queden. En un lote
  completo no hay campo: se piden todas.
- **La reserva es por unidades.** Cada solicitud reserva las suyas; varias instituciones pueden pedir partes del mismo
  lote. El lote sigue Disponible mientras quede alguna unidad libre; queda En reserva cuando todas están pedidas y
  Trasladado cuando todas se trasladaron. Cancelar o rechazar libera solo las unidades de esa solicitud.
- La solicitud muestra "8 de 10 unidades" y el ahorro cuenta solo las unidades trasladadas.
- El servidor rechaza pedir más de lo que queda, pedir una parte de un lote completo y pedir un lote completo que ya
  tiene una parte reservada.
- Al arrancar, el programa completa los datos anteriores: cada solicitud vieja vale por el lote entero.

Cambió `servidor.py`: reinicio del servicio. Falta decidir qué artículos concretos (con su foto y su código SICOIN)
corresponden a cada solicitud parcial; hoy se pide una cantidad, no unidades determinadas.

Probado en una copia: 24 comprobaciones nuevas, las 113 anteriores y un recorrido en Firefox sin pantalla (publicar un
lote parcial de 4, pedir 3 con una institución y ver que a la otra le queda 1).

## Editar una publicación (24-nov-2026)

A propuesta de Fabricio, quien publicó un bien puede editarlo.

- Botón Editar en la lista de lo publicado (Mi institución, Publicamos) y Editar la publicación en el detalle del bien.
- Abre el mismo formulario de publicar, ya lleno, con el título Editar la publicación y el botón Guardar cambios. Se
  corrigen nombre, renglón, estado, código SICOIN, especificaciones, observaciones, ubicación, valor, cantidad y forma de
  entrega. Las fotos y la lista de códigos se siguen cambiando desde el detalle, y al editar no se exige la regla de una
  foto por unidad.
- **Trazabilidad:** el detalle muestra cuándo se editó por última vez y qué campos cambiaron, y cada solicitud abierta
  del bien recibe en su historial "Publicación editada" con los campos, para que la otra institución se entere.
- **Límites:** la cantidad no puede bajar de las unidades ya solicitadas o trasladadas; un lote ya trasladado completo no
  se edita; solo edita la entidad que publicó.
- Publicar un bien, en el menú, siempre abre el formulario en blanco.

Cambió `servidor.py` (ruta `api/bienes/<id>/editar`): reinicio del servicio.
Probado en una copia: 14 comprobaciones nuevas, las anteriores, y un recorrido en Firefox sin pantalla.

## Portada con contenido (24-nov-2026)

A Fabricio la pantalla de inicio le parecía vacía, y pidió llenarla con buen diseño, sin emojis ni adornos típicos de IA.
Se llenó con contenido real de la plataforma, sin elementos decorativos:

- La portada pasa a dos columnas. A la izquierda, el eslogan, el buscador y los enlaces. A la derecha, **Recién
  publicado**: los cuatro lotes disponibles más recientes, con su foto (o el número de renglón si no tiene), unidades,
  institución, fecha y forma de entrega. Cada uno abre su detalle.
- Bajo el buscador, **Disponibles por renglón**: hasta cinco accesos con cuántos lotes hay en cada renglón; llevan a la
  lista ya filtrada.
- En teléfono queda en una columna y la etiqueta de forma de entrega se omite en esa lista.

Solo cambió la página. Revisado en capturas a 1300 y 390 px de ancho; el último ajuste (ocultar la etiqueta en teléfono)
se publicó sin volver a capturar.

**Descartada el mismo día.** A Fabricio le pareció muy fea y pidió regresarla. Se restauró la portada anterior (eslogan
centrado, buscador y franja de cifras). La versión descartada quedó guardada en `respaldos/`, en la carpeta que termina en
`-app-portada-descartada`, por si se quiere retomar alguna pieza. No repetir ese planteamiento: lista de recién publicados
a la derecha y accesos por renglón bajo el buscador.

## 24 de noviembre de 2026: mobiliario flotante en la portada

Fabricio aprobó en captura (se le mostró antes de publicar) una ilustración para llenar la portada: mobiliario blanco
con volumen (estantería, archivo, escritorio con silla y cajas), dibujado en SVG dentro de la misma página.

- En pantallas de más de 980 px el eslogan, el buscador y los enlaces quedan a la izquierda y a la derecha flota un
  objeto a la vez; cada 3.6 segundos sale hacia la izquierda y entra el siguiente (clases `.escena`, `.pasa`, `.flota`).
- En teléfono el texto sigue centrado y el objeto queda debajo de los enlaces.
- Con las animaciones desactivadas en el equipo se muestra solo la estantería, quieta.
- Solo cambió `app/static/index.html`; no hubo reinicio. Respaldo de lo anterior: `respaldos/20261124-144304-app/`.
- Revisado con capturas en computadora (1366 px) y teléfono (390 px) y comprobado en el servicio que atiende la dirección pública (puerto 8842).

## 24 de noviembre de 2026: artículos por lote, vehículos y consultas en lista

Cambios pedidos por Fabricio tras las pruebas con otras instituciones.

1. **Publicar: individual o por lote.** El formulario pregunta primero qué se publica (bien mueble o vehículo) y cómo
   (individual o por lote). En lote, un botón abre una cuadrícula con una fila por artículo: código SICOIN, estado y
   precio unitario, más los datos propios del tipo. La cantidad del lote ya no se escribe: es el número de filas llenas.
   Se pueden pegar filas copiadas de Excel y llenar la columna de códigos desde un archivo Excel o CSV
   (`POST api/codigos/leer`). Sigue la regla de una foto por unidad.
2. **Vehículo y bien mueble.** Marca y modelo son de la publicación. Por artículo: bien mueble lleva número de serie;
   vehículo lleva número de chasis, número de motor, color y kilometraje (además de código, estado y valor).
   Al elegir vehículo se propone el renglón 325.
3. **Datos.** Cada bien guarda `tipo`, `forma`, `marca`, `modelo` y `articulos`; de ahí se deducen `cantidad`,
   `valor` (precio medio), `valorTotal`, `estado` (uno, o Varios) y `codigos` (función `resumir`). Lo publicado antes
   se convirtió al arrancar (`poner_al_dia`): un artículo por unidad, con el estado y el valor que tenía el lote.
   La forma antigua de publicar (cantidad, estado y valor sueltos) se sigue aceptando en el servidor.
4. **Avisos en las consultas.** Cuando quien publicó cambia la forma de entrega (desde el detalle o al editar), o
   cuando cambia cuántas unidades quedan disponibles (otra institución solicita, cancela o se rechaza), el sistema
   deja un aviso dentro de cada consulta abierta sobre ese bien. Cuenta como mensaje nuevo para la otra parte.
   En la tabla `consultas` los avisos llevan en `entidad` el prefijo `aviso|` seguido de quien actuó.
5. **Consultas: recibidas y enviadas, en lista.** La pestaña Consultas separa las recibidas de las enviadas y muestra
   un renglón por conversación (institución, bien, último mensaje, cuántos nuevos). Al elegir una se abre su chat, con
   enlace para volver. Lo mismo en el detalle de un bien propio. Una consulta se da por leída al abrirla, no al listarla.
6. Se quitó del detalle la opción de subir la lista de códigos (ahora se hace en la cuadrícula al publicar o editar);
   la ruta `api/bienes/<id>/codigos` se conserva y reemplaza los códigos de los artículos por orden.

Decisiones tomadas sin consultar, por confirmar con Fabricio: marca y modelo van una vez por publicación y no por
fila; en un lote nuevo el código SICOIN es obligatorio en cada fila (al editar no, para no bloquear lo publicado
antes); el aviso no dice qué institución solicitó; los números de serie, chasis y motor son visibles sin ingresar,
como el resto de la publicación.

Pruebas (copia en el puerto 8843): las anteriores siguen pasando (41, 12, 18, 42 y 24 comprobaciones) y 42 nuevas
de lotes por artículo, vehículos y avisos. En el navegador se comprobó publicar un lote de vehículos pegando filas,
el detalle con la tabla de artículos, editar agregando una fila, y la lista y el chat de consultas, en 1366 y 390 px.
No probado: pegado real desde Excel (se simuló), un Excel real de SICOIN y un teléfono real.

Cambiaron `app/servidor.py` y `app/static/index.html`; se reinició el servicio. Respaldo de lo anterior, con copia de
la base: `respaldos/20261124-145803-app/`.

## 24 de noviembre de 2026: presentación actualizada

La presentación (`?presentacion=1`) pasó de 6 a 8 láminas, con el mismo diseño, para reflejar lo que cambió hoy.

- Lámina nueva, Publicar: bien mueble o vehículo, individual o por lote, cada artículo con su código SICOIN, estado y
  precio, una foto por unidad, lote completo o cantidades parciales.
- Lámina nueva, Antes de solicitar: consultas privadas, avisos de cambios en la conversación, reserva al solicitar y
  cancelación con motivo.
- El traslado: se agregó que cualquiera de las dos instituciones puede cancelar mientras el bien no se haya recibido.
- Seguimiento: se agregó el panel de cada institución. Quién entra: se agregó consultar.
- Solo cambió `app/static/index.html`; sin reinicio. Revisado en captura de cada lámina.
  Respaldo de lo anterior: `respaldos/20261124-150606-app/`.

## 24 de noviembre de 2026: barra superior dinámica y sesión dentro de la barra

- La barra se compacta al bajar (de 92 a 62 px, logo más pequeño, sin subtítulo y con sombra) y vuelve a su tamaño
  arriba; solo en pantallas de más de 860 px (`ajustarBarra`, clase `.nav.compacta`).
- La pastilla de la sección actual se desliza entre Inicio, Bienes y Mi institución (`#nav-desliza`, `moverIndicador`).
- El contador de mensajes da dos pulsos cuando aumenta (`.punto.pulso`).
- El ingreso pasó a la barra: sin sesión, botón Ingresar a la derecha; con sesión, la sigla de la institución y Salir.
  Se quitó la franja clara que había debajo de la barra. En teléfono queda dentro del menú desplegable.
- Con las animaciones desactivadas en el equipo, todo cambia sin movimiento.
- Solo cambió `app/static/index.html`; sin reinicio. Respaldo de lo anterior: `respaldos/20261124-152200-app/`.
- Revisado en capturas (1366 y 390 px): barra sin sesión, con sesión, compacta y menú de teléfono. El navegador de
  prueba no desplaza la página ni avanza transiciones: el compactado al bajar, el deslizamiento y el pulso se
  comprobaron por su estado final, no en movimiento.

## 24 de noviembre de 2026: video de recorrido

Video de 121 segundos en `video/SIBE-recorrido.mp4`, con su `video/LEEME.md`. No cambió nada de la plataforma en línea.
