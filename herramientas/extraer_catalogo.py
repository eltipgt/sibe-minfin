#!/usr/bin/env python3
"""Extrae del Catálogo de insumos los códigos de maquinaria y equipo (renglones 321 a 329)
y los deja en catalogo/catalogo.json.gz.

OPCIONAL: la versión actual de SIBE ya no usa el catálogo de insumos (en el evento se pidió usar
los códigos de SICOIN). El extracto y este guion se conservan por si se retoma.

Fuente: una base SQLite del Catálogo de insumos que publica el MAGA, con las tablas
`info(clave, valor)` (con `corte` y `fuente`) e `insumos(codigo, renglon, nombre, caracteristicas)`.
Se abre en solo lectura.

Uso:  python3 herramientas/extraer_catalogo.py RUTA/catalogo.sqlite
      (o con la variable SIBE_CATALOGO_FUENTE)
"""
import gzip, json, os, sqlite3, sys
from pathlib import Path

fuente = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SIBE_CATALOGO_FUENTE", "")
if not fuente:
    sys.exit(__doc__)
BASE = Path(fuente).expanduser()
if not BASE.is_file():
    sys.exit(f"No existe la base: {BASE}")
SALIDA = Path(__file__).resolve().parent.parent / "catalogo" / "catalogo.json.gz"
SALIDA.parent.mkdir(exist_ok=True)

con = sqlite3.connect(f"file:{BASE}?mode=ro", uri=True)
info = dict(con.execute("select clave, valor from info"))
filas = con.execute(
    "select codigo, renglon, nombre, caracteristicas from insumos "
    "where renglon between 321 and 329 order by nombre, codigo").fetchall()

codigos = [f[0] for f in filas]
if len(codigos) != len(set(codigos)):
    sys.exit("Hay códigos repetidos; no se escribió nada.")

datos = {"corte": info["corte"], "fuente": info["fuente"], "total": len(filas),
         "insumos": [[c, r, n.strip(), (k or "").strip()] for c, r, n, k in filas]}
crudo = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
with gzip.GzipFile(SALIDA, "wb", compresslevel=9, mtime=0) as f:
    f.write(crudo)
print(f"{len(filas):,} códigos, corte {info['corte']}; {len(crudo)/1e6:.1f} MB sin comprimir, "
      f"{SALIDA.stat().st_size/1e6:.1f} MB en {SALIDA.relative_to(SALIDA.parent.parent)}")
