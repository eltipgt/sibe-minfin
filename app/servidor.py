#!/usr/bin/env python3
"""SIBE · Sistema de Intercambio de Bienes del Estado (prototipo para InnovaCon 2026, reto MINFIN).

Servidor con usuarios por institución y base de datos compartida. Solo usa la biblioteca estándar de Python.

    python3 -I servidor.py                 levanta el servidor (por omisión en 127.0.0.1:8842)
    python3 -I servidor.py iniciar-datos   crea la base, los usuarios de demostración y los datos de ejemplo
    python3 -I servidor.py reiniciar-datos vuelve a los datos de ejemplo (conserva usuarios y contraseñas)
    python3 -I servidor.py claves-nuevas   genera contraseñas nuevas para todos los usuarios
    python3 -I servidor.py crear-admin     crea el usuario administrador (o le pone contraseña nueva), sin tocar los demás

Variables de entorno: SIBE_HOST, SIBE_PUERTO, SIBE_DATOS (carpeta de la base y los archivos), SIBE_RUTA_COOKIE.
Ver .env.ejemplo en la raíz del repositorio.
"""
import csv
import datetime
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
import zipfile
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

AQUI = Path(__file__).resolve().parent
ESTATICO = AQUI / "static"
DATOS = Path(os.environ.get("SIBE_DATOS") or AQUI / "datos")
HOST = os.environ.get("SIBE_HOST", "127.0.0.1")   # detrás de nginx conviene dejarlo en 127.0.0.1
PUERTO = int(os.environ.get("SIBE_PUERTO", "8842"))
RUTA_COOKIE = os.environ.get("SIBE_RUTA_COOKIE", "/")
COOKIE = "sibe_sesion"
HORAS_SESION = 12
LIMITE_ARCHIVO = 10 * 1024 * 1024
LIMITE_JSON = 64 * 1024
LIMITE_FOTO = 5 * 1024 * 1024
LIMITE_LISTA = 2 * 1024 * 1024      # Excel o CSV con la lista de códigos de un lote
MAX_FOTOS = 100                     # una por artículo del lote
MAX_CODIGOS = 2000
MAX_ARTICULOS = 100                 # artículos de un lote: cada uno lleva su foto
ESTADOS = ("Bueno", "Regular")
TIPOS = ("mueble", "vehiculo")
# Datos propios de cada artículo según el tipo de bien (además de código SICOIN, estado y precio).
CAMPOS_ARTICULO = {"mueble": (("serie", 60),), "vehiculo": (("chasis", 40), ("motor", 40), ("color", 30))}
AVISO = "aviso|"                    # marca, en una consulta, los avisos que escribe el sistema (sigue la entidad que actuó)

# usuario -> institución
ENTIDADES = {
    "mineduc": "Ministerio de Educación (MINEDUC)",
    "micivi": "Ministerio de Comunicaciones, Infraestructura y Vivienda (MICIVI)",
    "mspas": "Ministerio de Salud Pública y Asistencia Social (MSPAS)",
    "minfin": "Ministerio de Finanzas Públicas (MINFIN)",
    "mingob": "Ministerio de Gobernación (MINGOB)",
    "maga": "Ministerio de Agricultura, Ganadería y Alimentación (MAGA)",
    "segeplan": "Secretaría de Planificación y Programación de la Presidencia (SEGEPLAN)",
}
# El administrador no es una institución: ve todas las solicitudes, pero no publica, solicita ni registra pasos.
ADMIN, ADMIN_NOMBRE = "admin", "Administración de SIBE"

RENGLONES = {
    321: "Maquinaria y equipo de producción",
    322: "Mobiliario y equipo de oficina",
    323: "Mobiliario y equipo médico-sanitario y de laboratorio",
    324: "Equipo educacional, cultural y recreativo",
    325: "Equipo de transporte",
    326: "Equipo para comunicaciones",
    327: "Maquinaria y equipo para la construcción",
    328: "Equipo de cómputo",
    329: "Otras maquinarias y equipos",
}
FIRMAS = ((b"%PDF-", "application/pdf"), (b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"))

candado = threading.Lock()          # una sola escritura a la vez
intentos = {}                       # ip -> momentos de ingresos fallidos


class Fallo(Exception):
    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo, self.mensaje = codigo, mensaje


# ---------------------------------------------------------------- base de datos

def conectar():
    con = sqlite3.connect(DATOS / "sibe.sqlite", timeout=10)
    con.row_factory = sqlite3.Row
    return con


def crear_tablas(con):
    con.executescript("""
        pragma journal_mode = wal;
        create table if not exists usuarios(usuario text primary key, entidad text not null, sal blob not null, clave blob not null);
        create table if not exists sesiones(ficha text primary key, usuario text not null, vence real not null);
        create table if not exists bienes(id integer primary key autoincrement, datos text not null);
        create table if not exists solicitudes(id integer primary key autoincrement, datos text not null);
        create table if not exists archivos(solicitud integer primary key, nombre text not null, tipo text not null,
                                            tamano integer not null, archivo text not null, fecha text not null);
        create table if not exists mensajes(id integer primary key autoincrement, solicitud integer not null,
                                            entidad text not null, texto text not null, momento text not null);
        create index if not exists mensajes_por_solicitud on mensajes(solicitud, id);
        create table if not exists lecturas(solicitud integer not null, entidad text not null, ultimo integer not null,
                                            primary key (solicitud, entidad));
        create table if not exists consultas(id integer primary key autoincrement, bien integer not null, interesado text not null,
                                             entidad text not null, texto text not null, momento text not null);
        create index if not exists consultas_por_bien on consultas(bien, interesado, id);
        create table if not exists lecturas_c(bien integer not null, interesado text not null, entidad text not null,
                                              ultimo integer not null, primary key (bien, interesado, entidad));
    """)


def resumen_clave(clave, sal):
    return hashlib.scrypt(clave.encode("utf-8"), salt=sal, n=2 ** 14, r=8, p=1, dklen=32)


def clave_nueva(con, usuario, entidad):
    clave = "-".join(secrets.choice(PALABRAS) for _ in range(3)) + "-" + str(secrets.randbelow(90) + 10)
    sal = secrets.token_bytes(16)
    con.execute("insert or replace into usuarios(usuario, entidad, sal, clave) values(?,?,?,?)",
                (usuario, entidad, sal, resumen_clave(clave, sal)))
    con.execute("delete from sesiones where usuario = ?", (usuario,))
    return f"{usuario:<10} {clave:<34} {entidad}"


def poner_clave_admin(con):
    """Crea el administrador o le cambia la contraseña; actualiza su línea en usuarios_demo.txt."""
    linea = clave_nueva(con, ADMIN, ADMIN_NOMBRE)
    ruta = DATOS / "usuarios_demo.txt"
    previas = [l for l in ruta.read_text(encoding="utf-8").splitlines() if not l.startswith(ADMIN + " ")] if ruta.exists() else []
    ruta.touch(mode=0o600, exist_ok=True)
    os.chmod(ruta, 0o600)
    ruta.write_text("\n".join(previas + [linea]) + "\n", encoding="utf-8")
    return ruta


def poner_claves(con):
    """Asigna una contraseña nueva al azar a cada usuario y deja la lista en usuarios_demo.txt (solo lectura del dueño)."""
    lineas = ["SIBE · usuarios de demostración", "Generados el " + datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), ""]
    for usuario, entidad in list(ENTIDADES.items()) + [(ADMIN, ADMIN_NOMBRE)]:
        lineas.append(clave_nueva(con, usuario, entidad))
    con.execute("delete from sesiones")
    ruta = DATOS / "usuarios_demo.txt"
    ruta.touch(mode=0o600, exist_ok=True)
    os.chmod(ruta, 0o600)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


PALABRAS = ("mesa silla libro puente cerro lago maiz ceiba jade volcan monja quetzal marimba barro tejido "
            "camino plaza fuente arco tinta papel sello norte sur cedro pino laguna valle risco nube").split()


def cargar_semillas(con):
    semillas = json.loads((AQUI / "semillas.json").read_text(encoding="utf-8"))
    for tabla in ("bienes", "solicitudes", "archivos", "mensajes", "lecturas", "consultas", "lecturas_c"):
        con.execute(f"delete from {tabla}")
    for carpeta in ("archivos", "fotos"):
        for f in (DATOS / carpeta).glob("*"):
            f.unlink()
    for b in semillas["bienes"]:
        con.execute("insert into bienes(id, datos) values(?,?)", (b["id"], json.dumps(b, ensure_ascii=False)))
    for s in semillas["solicitudes"]:
        con.execute("insert into solicitudes(id, datos) values(?,?)", (s["id"], json.dumps(s, ensure_ascii=False)))
    # Las solicitudes nuevas empiezan en 100, para no confundirse con las de ejemplo.
    con.execute("update sqlite_sequence set seq = 99 where name = 'solicitudes'")
    con.execute("update sqlite_sequence set seq = 99 where name = 'bienes'")
    poner_al_dia(con)


def leer(con, tabla, id_):
    fila = con.execute(f"select datos from {tabla} where id = ?", (id_,)).fetchone()
    return json.loads(fila["datos"]) if fila else None


def guardar(con, tabla, objeto):
    con.execute(f"update {tabla} set datos = ? where id = ?", (json.dumps(objeto, ensure_ascii=False), objeto["id"]))


def todos(con, tabla):
    return [json.loads(f["datos"]) for f in con.execute(f"select datos from {tabla} order by id")]


# ---------------------------------------------------------------- reglas del traslado

def hoy():
    return datetime.date.today().isoformat()


def gestion_de(s):
    return f"SIBE-{s['fecha'][:4]}-{s['id']:05d}"


def anotar(s, entidad, hecho, nota=""):
    s["historial"].append({"fecha": hoy(), "entidad": entidad, "hecho": hecho, "nota": nota})


def con_extras(con, s, entidad=None, admin=False):
    """La solicitud tal como la recibe la página: con su número de gestión y los datos del archivo adjunto.

    Los mensajes son privados de las dos instituciones de la solicitud: solo se agregan cuando se indica `entidad`
    (que ya se comprobó que es una de las dos). El administrador recibe solo cuántos hay, no su contenido."""
    s = dict(s, gestion=gestion_de(s))
    a = con.execute("select nombre, tipo, tamano, fecha from archivos where solicitud = ?", (s["id"],)).fetchone()
    s["resolucion"] = {"nombre": a["nombre"], "tipo": a["tipo"], "tamano": a["tamano"], "fecha": a["fecha"]} if a else None
    if entidad is not None:
        filas = con.execute("select id, entidad, texto, momento from mensajes where solicitud = ? order by id", (s["id"],)).fetchall()
        s["mensajesTotal"] = len(filas)
        if not admin:
            visto = con.execute("select ultimo from lecturas where solicitud = ? and entidad = ?", (s["id"], entidad)).fetchone()
            ultimo = visto["ultimo"] if visto else 0
            s["mensajes"] = [dict(f) for f in filas]
            s["noLeidos"] = sum(1 for f in filas if f["entidad"] != entidad and f["id"] > ultimo)
    return s


def escribir_mensaje(con, entidad, id_, cuerpo):
    s, _, _, _ = partes(con, entidad, id_)          # falla si la entidad no es una de las dos de la solicitud
    mensaje = texto(cuerpo, "texto", 1000, True)
    if con.execute("select count(*) from mensajes where solicitud = ?", (s["id"],)).fetchone()[0] >= 500:
        raise Fallo(409, "Esta solicitud ya tiene demasiados mensajes.")
    cur = con.execute("insert into mensajes(solicitud, entidad, texto, momento) values(?,?,?,?)",
                      (s["id"], entidad, mensaje, datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")))
    marcar_leido(con, entidad, s["id"], cur.lastrowid)


def marcar_leido(con, entidad, id_, hasta=None):
    if hasta is None:
        partes(con, entidad, id_)
        hasta = con.execute("select coalesce(max(id), 0) from mensajes where solicitud = ?", (id_,)).fetchone()[0]
    con.execute("insert or replace into lecturas(solicitud, entidad, ultimo) values(?,?,?)", (id_, entidad, hasta))


def cifras(bienes, solicitudes):
    por_id = {b["id"]: b for b in bienes}
    disponibles = [b for b in bienes if b.get("disponibles", 0) > 0]
    vivas = [s for s in solicitudes if not s["rechazada"] and s["bienId"] in por_id]
    culminadas = [s for s in vivas if s["estado"] == 4]
    return {
        "lotes": len(disponibles),
        "unidades": sum(b["disponibles"] for b in disponibles),
        "tramite": len(vivas) - len(culminadas),
        "culminados": len(culminadas),
        "ahorro": sum(por_id[s["bienId"]]["valor"] * s.get("cantidad", por_id[s["bienId"]]["cantidad"]) for s in culminadas),
    }


def actualizar_situacion(con, bien):
    """Recalcula, a partir de las solicitudes, cuántas unidades del lote siguen disponibles y su situación.

    Cada solicitud abierta reserva sus unidades; una culminada las da por trasladadas; una rechazada o cancelada las
    libera. El lote está disponible mientras quede alguna unidad libre."""
    reservadas = trasladadas = 0
    for s in todos(con, "solicitudes"):
        if s.get("bienId") != bien["id"] or s.get("rechazada"):
            continue
        n = s.get("cantidad", bien["cantidad"])
        if s["estado"] == 4:
            trasladadas += n
        else:
            reservadas += n
    bien["disponibles"] = max(0, bien["cantidad"] - reservadas - trasladadas)
    bien["reservadas"], bien["trasladadas"] = reservadas, trasladadas
    bien["situacion"] = "disponible" if bien["disponibles"] > 0 else ("reservado" if reservadas else "trasladado")
    bien.setdefault("parcial", False)
    guardar(con, "bienes", bien)
    return bien


def poner_al_dia(con):
    """Al arrancar: completa los datos guardados antes de que existieran las solicitudes parciales."""
    bienes = {b["id"]: b for b in todos(con, "bienes")}
    for s in todos(con, "solicitudes"):
        if "cantidad" not in s and s.get("bienId") in bienes:
            s["cantidad"] = bienes[s["bienId"]]["cantidad"]
            guardar(con, "solicitudes", s)
    for b in bienes.values():
        if not isinstance(b.get("articulos"), list) or not b["articulos"]:
            codigos = b.get("codigos") or []
            b["articulos"] = [{"codigo": codigos[i] if i < len(codigos) else "", "estado": b.get("estado", "Bueno"),
                               "valor": b.get("valor", 0), "serie": ""} for i in range(b["cantidad"])]
            b.setdefault("tipo", "mueble")
            b.setdefault("forma", "lote" if b["cantidad"] > 1 else "individual")
            b.setdefault("marca", "")
            b.setdefault("modelo", "")
            if b["forma"] == "individual" and not b["articulos"][0]["codigo"]:
                b["articulos"][0]["codigo"] = b.get("codigoSicoin", "")
            resumir(b)
        actualizar_situacion(con, b)


def texto(cuerpo, campo, maximo, obligatorio=False):
    valor = cuerpo.get(campo, "")
    if not isinstance(valor, str):
        raise Fallo(400, f"El campo {campo} no es válido.")
    valor = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", valor).strip()
    if obligatorio and not valor:
        raise Fallo(400, f"Falta el campo {campo}.")
    if len(valor) > maximo:
        raise Fallo(400, f"El campo {campo} admite hasta {maximo} caracteres.")
    return valor


def numero(cuerpo, campo, minimo, maximo, entero=False):
    valor = cuerpo.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor != valor:
        raise Fallo(400, f"El campo {campo} debe ser un número.")
    if entero and int(valor) != valor:
        raise Fallo(400, f"El campo {campo} debe ser un número entero.")
    if not minimo <= valor <= maximo:
        raise Fallo(400, f"El campo {campo} debe estar entre {minimo} y {maximo}.")
    return int(valor) if entero else round(float(valor), 2)


def leer_articulos(cuerpo, tipo, forma, exigir_codigo):
    """Los artículos de la publicación: cada uno con su código SICOIN, su estado, su precio y los datos de su tipo."""
    lista = cuerpo.get("articulos")
    if lista is None:
        # Forma antigua de publicar: una cantidad con un solo estado y un solo valor.
        n = numero(cuerpo, "cantidad", 1, 9999, entero=True)
        estado, valor = texto(cuerpo, "estado", 10, True), numero(cuerpo, "valor", 0, 100_000_000)
        lista = [{"estado": estado, "valor": valor} for _ in range(n)]
        if n == 1:
            lista[0]["codigo"] = texto(cuerpo, "codigoSicoin", 40)
        exigir_codigo = False
    elif not isinstance(lista, list) or not lista:
        raise Fallo(400, "Indique al menos un artículo.")
    elif len(lista) > MAX_ARTICULOS:
        raise Fallo(400, f"Un lote admite hasta {MAX_ARTICULOS} artículos.")
    if forma == "individual" and len(lista) != 1:
        raise Fallo(400, "Una publicación individual lleva un solo artículo.")
    articulos, vistos = [], set()
    for i, a in enumerate(lista, 1):
        if not isinstance(a, dict):
            raise Fallo(400, f"El artículo {i} no es válido.")
        try:
            art = {"codigo": texto(a, "codigo", 40, exigir_codigo), "estado": texto(a, "estado", 10, True),
                   "valor": numero(a, "valor", 0, 100_000_000)}
            if art["estado"] not in ESTADOS:
                raise Fallo(400, "el estado debe ser Bueno o Regular.")
            for campo, largo in CAMPOS_ARTICULO[tipo]:
                art[campo] = texto(a, campo, largo)
            if tipo == "vehiculo":
                art["km"] = numero(a, "km", 0, 5_000_000, entero=True) if a.get("km") is not None else None
        except Fallo as e:
            raise Fallo(e.codigo, f"Artículo {i}: {e.mensaje}")
        if art["codigo"]:
            if art["codigo"] in vistos:
                raise Fallo(400, f"El código {art['codigo']} está repetido en la lista de artículos.")
            vistos.add(art["codigo"])
        articulos.append(art)
    return articulos


def resumir(bien):
    """Datos del lote que se deducen de sus artículos: cantidad, valor medio y total, estado y lista de códigos."""
    arts = bien["articulos"]
    total = round(sum(a["valor"] for a in arts), 2)
    estados = {a["estado"] for a in arts}
    bien["cantidad"], bien["valorTotal"], bien["valor"] = len(arts), total, round(total / len(arts), 2)
    bien["estado"] = estados.pop() if len(estados) == 1 else "Varios"
    codigos = [a["codigo"] for a in arts]
    while codigos and not codigos[-1]:                # sin los vacíos del final; el orden es el de los artículos
        codigos.pop()
    bien["codigos"] = codigos
    if bien.get("forma") == "individual":
        bien["codigoSicoin"] = arts[0]["codigo"]
    return bien


def datos_publicacion(cuerpo, exigir_codigo):
    """Lo que escribe quien publica o edita, ya comprobado."""
    renglon = numero(cuerpo, "renglon", 321, 329, entero=True)
    tipo = texto(cuerpo, "tipo", 10) or "mueble"
    if tipo not in TIPOS:
        raise Fallo(400, "El tipo debe ser bien mueble o vehículo.")
    forma = texto(cuerpo, "forma", 12)
    if forma not in ("lote", "individual"):
        if "articulos" in cuerpo:
            raise Fallo(400, "Indique si se publica un lote o un bien individual.")
        forma = "lote" if cuerpo.get("cantidad") != 1 else "individual"
    datos = {
        "nombre": texto(cuerpo, "nombre", 80, True), "renglon": renglon, "tipo": tipo, "forma": forma,
        "marca": texto(cuerpo, "marca", 60), "modelo": texto(cuerpo, "modelo", 60),
        "codigoSicoin": texto(cuerpo, "codigoSicoin", 40) if forma == "lote" else "",
        "caracteristicas": texto(cuerpo, "caracteristicas", 600).replace("\n", "; "),
        "ubicacion": texto(cuerpo, "ubicacion", 80, True), "descripcion": texto(cuerpo, "descripcion", 300),
        # False: se entrega solo el lote completo. True: se aceptan solicitudes por una parte de las unidades.
        "parcial": cuerpo.get("parcial") is True and forma == "lote",
        "articulos": leer_articulos(cuerpo, tipo, forma, exigir_codigo and forma == "lote"),
    }
    return resumir(datos)


def publicar_bien(con, entidad, cuerpo):
    bien = datos_publicacion(cuerpo, True)
    bien.update({"categoria": f"{bien['renglon']} · {RENGLONES[bien['renglon']]}", "entidad": entidad, "fecha": hoy(),
                 "situacion": "disponible"})
    bien["disponibles"], bien["reservadas"], bien["trasladadas"] = bien["cantidad"], 0, 0
    cur = con.execute("insert into bienes(datos) values('{}')")
    bien["id"] = cur.lastrowid
    guardar(con, "bienes", bien)
    return bien


def fotos_de(bien):
    """Lista de fotos del bien. Los bienes guardados cuando solo había una foto se convierten al vuelo."""
    if "fotos" not in bien:
        bien["fotos"] = [{"f": bien["foto"], "t": bien.get("fotoTipo", "image/jpeg")}] if bien.get("foto") else []
    return bien["fotos"]


def bien_publico(bien):
    """El bien como lo recibe la página: con su lista de fotos y la primera como portada."""
    if bien:
        fotos = fotos_de(bien)
        bien["foto"] = fotos[0]["f"] if fotos else None
        bien.pop("fotoTipo", None)
    return bien


def bien_propio(con, entidad, id_):
    bien = leer(con, "bienes", id_)
    if not bien:
        raise Fallo(404, "Ese bien no existe.")
    if bien["entidad"] != entidad:
        raise Fallo(403, "Eso solo lo hace la entidad que publicó el bien.")
    return bien


ROTULOS = {"nombre": "nombre", "renglon": "renglón", "estado": "estado", "codigoSicoin": "código SICOIN",
           "caracteristicas": "especificaciones", "cantidad": "cantidad", "ubicacion": "ubicación", "valor": "valor",
           "descripcion": "observaciones", "parcial": "forma de entrega", "tipo": "tipo de bien",
           "forma": "lote o individual", "marca": "marca", "modelo": "modelo", "articulos": "datos de los artículos"}


def aviso_consultas(con, bien, actor, mensaje, salvo=None):
    """Deja un aviso del sistema en cada consulta abierta sobre el bien, para que quien preguntó se entere del cambio."""
    momento = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")
    for f in con.execute("select distinct interesado from consultas where bien = ?", (bien["id"],)).fetchall():
        if f["interesado"] != salvo:
            con.execute("insert into consultas(bien, interesado, entidad, texto, momento) values(?,?,?,?,?)",
                        (bien["id"], f["interesado"], AVISO + actor, mensaje, momento))


def aviso_disponibles(con, bien, antes, actor, salvo=None):
    """Avisa en las consultas cuando cambia cuántas unidades quedan disponibles."""
    ahora, total = bien["disponibles"], bien["cantidad"]
    if ahora == antes:
        return
    if ahora == 0:
        mensaje = "Ya no quedan unidades disponibles de esta publicación."
    elif ahora < antes:
        mensaje = f"Quedan menos unidades disponibles: {ahora} de {total}."
    else:
        mensaje = f"Hay más unidades disponibles: {ahora} de {total}."
    aviso_consultas(con, bien, actor, mensaje, salvo)


def aviso_modalidad(con, bien, actor):
    aviso_consultas(con, bien, actor, "Cambió la forma de entrega: ahora se aceptan cantidades parciales." if bien["parcial"]
                    else "Cambió la forma de entrega: ahora se entrega solo el lote completo.")


def editar_bien(con, entidad, id_, cuerpo):
    """Quien publicó corrige su publicación. Queda anotado qué cambió, también en las solicitudes abiertas del bien."""
    bien = actualizar_situacion(con, bien_propio(con, entidad, id_))
    if bien["situacion"] == "trasladado":
        raise Fallo(409, "Ese lote ya se trasladó completo; no se puede editar.")
    nuevo = datos_publicacion(cuerpo, False)
    comprometidas = bien["reservadas"] + bien["trasladadas"]
    if nuevo["cantidad"] < comprometidas:
        raise Fallo(409, f"La cantidad no puede bajar de {comprometidas}: son las unidades ya solicitadas o trasladadas.")
    cambios = [ROTULOS[k] for k, v in nuevo.items() if k in ROTULOS and bien.get(k, False if k == "parcial" else "") != v]
    if not cambios:
        return bien_publico(bien)
    antes, era_parcial = bien["disponibles"], bien["parcial"]
    bien.update(nuevo)
    bien["categoria"] = f"{bien['renglon']} · {RENGLONES[bien['renglon']]}"
    bien["ediciones"] = (bien.get("ediciones") or [])[-49:] + [{"fecha": hoy(), "cambios": cambios}]
    nota = "Cambió: " + ", ".join(cambios)
    for s in todos(con, "solicitudes"):                 # las instituciones con una solicitud abierta deben enterarse
        if s.get("bienId") == bien["id"] and not s.get("rechazada") and s["estado"] < 4:
            anotar(s, entidad, "Publicación editada", nota[:160])
            guardar(con, "solicitudes", s)
    bien = actualizar_situacion(con, bien)
    if bien["parcial"] != era_parcial:
        aviso_modalidad(con, bien, entidad)
    aviso_disponibles(con, bien, antes, entidad)
    return bien_publico(bien)


def cambiar_modalidad(con, entidad, id_, cuerpo):
    """Quien publicó decide si entrega solo el lote completo o acepta cantidades parciales."""
    bien = bien_propio(con, entidad, id_)
    if not isinstance(cuerpo.get("parcial"), bool):
        raise Fallo(400, "Indique si se aceptan cantidades parciales.")
    if cuerpo["parcial"] and bien.get("forma") == "individual":
        raise Fallo(409, "Una publicación individual no admite cantidades parciales.")
    cambio = bien.get("parcial", False) != cuerpo["parcial"]
    bien["parcial"] = cuerpo["parcial"]
    bien = actualizar_situacion(con, bien)
    if cambio:
        aviso_modalidad(con, bien, entidad)
    return bien_publico(bien)


def agregar_foto(con, entidad, id_, contenido):
    """Agrega una foto al bien (una por artículo del lote). Solo la entidad que lo publicó; JPG o PNG."""
    bien = bien_propio(con, entidad, id_)
    tipo = next((t for firma, t in FIRMAS if contenido.startswith(firma) and t.startswith("image/")), None)
    if not tipo:
        raise Fallo(400, "La foto debe ser JPG o PNG.")
    fotos = fotos_de(bien)
    if len(fotos) >= MAX_FOTOS:
        raise Fallo(409, f"Este bien ya tiene {MAX_FOTOS} fotos, que es el máximo.")
    carpeta = DATOS / "fotos"
    carpeta.mkdir(exist_ok=True)
    ficha = secrets.token_hex(8)
    (carpeta / f"{id_}-{ficha}").write_bytes(contenido)
    fotos.append({"f": ficha, "t": tipo})
    guardar(con, "bienes", bien)
    return bien_publico(bien)


def quitar_foto(con, entidad, id_, ficha):
    bien = bien_propio(con, entidad, id_)
    fotos = fotos_de(bien)
    if not any(f["f"] == ficha for f in fotos):
        raise Fallo(404, "Esa foto no existe.")
    bien["fotos"] = [f for f in fotos if f["f"] != ficha]
    guardar(con, "bienes", bien)
    (DATOS / "fotos" / f"{id_}-{ficha}").unlink(missing_ok=True)
    return bien_publico(bien)


def filas_xlsx(contenido):
    """Filas de la primera hoja de un .xlsx, leídas con la biblioteca estándar (el .xlsx es un zip con XML)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(contenido))
        if sum(i.file_size for i in z.infolist()) > 40 * 1024 * 1024:
            raise Fallo(400, "El archivo de Excel es demasiado grande.")
        nombres = z.namelist()
        textos = []
        if "xl/sharedStrings.xml" in nombres:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")):
                textos.append("".join(e.text or "" for e in si.iter() if e.tag.endswith("}t")))
        hojas = sorted(n for n in nombres if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        if not hojas:
            raise Fallo(400, "El archivo de Excel no tiene hojas.")
        hoja = "xl/worksheets/sheet1.xml" if "xl/worksheets/sheet1.xml" in hojas else hojas[0]
        filas = []
        for fila in ET.fromstring(z.read(hoja)).iter():
            if not fila.tag.endswith("}row"):
                continue
            celdas = {}
            for c in fila:
                letras = re.match(r"[A-Z]+", c.get("r", "A"))
                col = 0
                for letra in (letras.group(0) if letras else "A"):
                    col = col * 26 + ord(letra) - 64
                v = next((e for e in c if e.tag.endswith("}v")), None)
                if c.get("t") == "s" and v is not None and (v.text or "").isdigit() and int(v.text) < len(textos):
                    valor = textos[int(v.text)]
                elif c.get("t") == "inlineStr":
                    valor = "".join(e.text or "" for e in c.iter() if e.tag.endswith("}t"))
                else:
                    valor = (v.text or "") if v is not None else ""
                    try:                              # 12345.0 o 1.2345E+4 -> 12345
                        n = float(valor)
                        if n == int(n) and abs(n) < 1e15:
                            valor = str(int(n))
                    except ValueError:
                        pass
                celdas[col - 1] = valor
            if celdas:
                filas.append([celdas.get(i, "") for i in range(max(celdas) + 1)])
            if len(filas) > MAX_CODIGOS + 50:
                break
        return filas
    except Fallo:
        raise
    except Exception:
        raise Fallo(400, "No se pudo leer el archivo de Excel. Guárdelo como .xlsx o como .csv.")


def leer_codigos(contenido):
    """Extrae la lista de códigos de un Excel (.xlsx) o un CSV: la columna titulada SICOIN o Código, o la primera."""
    if contenido[:4] == b"\xd0\xcf\x11\xe0":
        raise Fallo(400, "Ese es un Excel antiguo (.xls). Guárdelo como .xlsx o como .csv.")
    if contenido[:2] == b"PK":
        filas = filas_xlsx(contenido)
    else:
        try:
            texto_csv = contenido.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto_csv = contenido.decode("latin-1")
        if "\x00" in texto_csv:
            raise Fallo(400, "El archivo debe ser Excel (.xlsx) o CSV.")
        primera = texto_csv.split("\n", 1)[0]
        separador = max(";,\t", key=primera.count)
        filas = list(csv.reader(io.StringIO(texto_csv), delimiter=separador))[:MAX_CODIGOS + 50]
    filas = [[str(c).strip() for c in f] for f in filas if any(str(c).strip() for c in f)]
    columna, desde = 0, 0
    for clave in ("sicoin", "codigo", "código"):
        hallado = next(((i, j) for i, f in enumerate(filas[:5]) for j, c in enumerate(f) if clave in c.lower()), None)
        if hallado:
            desde, columna = hallado[0] + 1, hallado[1]
            break
    codigos = []
    for f in filas[desde:]:
        c = re.sub(r"[\x00-\x1f\x7f]", "", f[columna]) if columna < len(f) else ""
        if c and len(c) <= 40 and c not in codigos:
            codigos.append(c)
    if not codigos:
        raise Fallo(400, "No se encontraron códigos en el archivo.")
    if len(codigos) > MAX_CODIGOS:
        raise Fallo(400, f"El archivo trae más de {MAX_CODIGOS} códigos.")
    return codigos


def poner_codigos(con, entidad, id_, nombre, contenido):
    bien = bien_propio(con, entidad, id_)
    codigos = leer_codigos(contenido)
    if len(codigos) > len(bien["articulos"]):
        raise Fallo(400, f"El archivo trae {len(codigos)} códigos y la publicación tiene {len(bien['articulos'])} artículos.")
    for i, articulo in enumerate(bien["articulos"]):              # se emparejan por orden: el primero con el primero
        articulo["codigo"] = codigos[i] if i < len(codigos) else ""
    resumir(bien)
    bien["codigosArchivo"] = re.sub(r"[\x00-\x1f\x7f/\\\\]", "", nombre).strip()[:120] or "lista"
    guardar(con, "bienes", bien)
    return bien_publico(bien)


# Consultas: mensajes sobre un bien ANTES de solicitarlo, entre la entidad interesada y la que lo publicó.
def hilo_consulta(con, entidad, bien_id, cuerpo):
    """Devuelve (bien, interesado) y comprueba que la entidad puede usar ese hilo."""
    bien = leer(con, "bienes", bien_id)
    if not bien:
        raise Fallo(404, "Ese bien no existe.")
    if bien["entidad"] != entidad:
        return bien, entidad                       # quien pregunta siempre habla en su propio hilo
    interesado = texto(cuerpo, "con", 120, True)   # quien publicó responde a una entidad que ya le escribió
    if not con.execute("select 1 from consultas where bien = ? and interesado = ? limit 1", (bien_id, interesado)).fetchone():
        raise Fallo(409, "Esa institución no ha consultado por este bien.")
    return bien, interesado


def escribir_consulta(con, entidad, bien_id, cuerpo):
    bien, interesado = hilo_consulta(con, entidad, bien_id, cuerpo)
    mensaje = texto(cuerpo, "texto", 1000, True)
    if con.execute("select count(*) from consultas where bien = ? and interesado = ?", (bien_id, interesado)).fetchone()[0] >= 300:
        raise Fallo(409, "Esta consulta ya tiene demasiados mensajes.")
    cur = con.execute("insert into consultas(bien, interesado, entidad, texto, momento) values(?,?,?,?,?)",
                      (bien_id, interesado, entidad, mensaje, datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")))
    con.execute("insert or replace into lecturas_c(bien, interesado, entidad, ultimo) values(?,?,?,?)",
                (bien_id, interesado, entidad, cur.lastrowid))


def consulta_leida(con, entidad, bien_id, cuerpo):
    _, interesado = hilo_consulta(con, entidad, bien_id, cuerpo)
    ultimo = con.execute("select coalesce(max(id), 0) from consultas where bien = ? and interesado = ?", (bien_id, interesado)).fetchone()[0]
    con.execute("insert or replace into lecturas_c(bien, interesado, entidad, ultimo) values(?,?,?,?)", (bien_id, interesado, entidad, ultimo))


def consultas_de(con, entidad, por_id):
    """Hilos de consulta en los que participa la entidad: los que abrió y los que le abrieron sobre sus bienes."""
    hilos = {}
    for f in con.execute("select id, bien, interesado, entidad, texto, momento from consultas order by id"):
        bien = por_id.get(f["bien"])
        if bien and (f["interesado"] == entidad or bien["entidad"] == entidad):
            aviso = f["entidad"].startswith(AVISO)
            hilos.setdefault((f["bien"], f["interesado"]), []).append(
                {"id": f["id"], "entidad": f["entidad"][len(AVISO):] if aviso else f["entidad"], "texto": f["texto"],
                 "momento": f["momento"], "aviso": aviso})
    salida = []
    for (bien_id, interesado), mensajes in hilos.items():
        visto = con.execute("select ultimo from lecturas_c where bien = ? and interesado = ? and entidad = ?",
                            (bien_id, interesado, entidad)).fetchone()
        ultimo = visto["ultimo"] if visto else 0
        salida.append({"bienId": bien_id, "interesado": interesado, "mensajes": mensajes,
                       "noLeidos": sum(1 for m in mensajes if m["entidad"] != entidad and m["id"] > ultimo)})
    return salida


def solicitar(con, entidad, cuerpo):
    bien = leer(con, "bienes", numero(cuerpo, "bienId", 1, 10 ** 9, entero=True))
    if not bien:
        raise Fallo(404, "Ese bien no existe.")
    if bien["entidad"] == entidad:
        raise Fallo(400, "Ese bien lo publicó su propia entidad.")
    bien = actualizar_situacion(con, bien)
    libres = bien["disponibles"]
    if libres <= 0:
        raise Fallo(409, "Ese bien ya no está disponible: otra entidad lo solicitó antes.")
    if bien["parcial"]:
        cantidad = numero(cuerpo, "cantidad", 1, 100000, entero=True) if "cantidad" in cuerpo else libres
        if cantidad > libres:
            raise Fallo(409, f"Solo quedan {libres} unidades disponibles de ese lote.")
    else:
        cantidad = bien["cantidad"]
        if "cantidad" in cuerpo and cuerpo["cantidad"] != cantidad:
            raise Fallo(400, f"Ese bien se entrega solo por lote completo: {cantidad} unidades.")
        if libres < cantidad:
            raise Fallo(409, "Ese bien ya no está disponible: otra entidad lo solicitó antes.")
    s = {
        "cantidad": cantidad,
        "bienId": bien["id"], "solicitante": entidad, "justificacion": texto(cuerpo, "justificacion", 300, True),
        "fecha": hoy(), "estado": 0, "rechazada": False, "vistoEntrega": False, "vistoRecibe": False,
        "invOrigen": "", "invDestino": "", "historial": [],
    }
    anotar(s, entidad, "Solicitud enviada")
    cur = con.execute("insert into solicitudes(datos) values('{}')")
    s["id"] = cur.lastrowid
    guardar(con, "solicitudes", s)
    bien = actualizar_situacion(con, bien)
    aviso_disponibles(con, bien, libres, entidad, salvo=entidad)
    return s


def partes(con, entidad, id_):
    """Devuelve (solicitud, bien, entrega, recibe) o falla si la entidad no participa en la solicitud."""
    s = leer(con, "solicitudes", id_)
    bien = leer(con, "bienes", s["bienId"]) if s else None
    if not s or not bien:
        raise Fallo(404, "Esa solicitud no existe.")
    entrega, recibe = bien["entidad"] == entidad, s["solicitante"] == entidad
    if not entrega and not recibe:
        raise Fallo(403, "Su entidad no participa en esa solicitud.")
    return s, bien, entrega, recibe


def registrar_paso(con, entidad, id_, cuerpo):
    s, bien, entrega, recibe = partes(con, entidad, id_)
    paso = texto(cuerpo, "paso", 20, True)
    nota, inv = texto(cuerpo, "nota", 160), texto(cuerpo, "inv", 120)
    if s["rechazada"]:
        raise Fallo(409, "La solicitud fue rechazada; ya no admite pasos.")
    fuera = Fallo(409, "Ese paso no corresponde a su entidad o la solicitud ya cambió de estado. Actualice la página.")

    if paso == "recibida" and s["estado"] == 0 and entrega:
        s["estado"] = 1
        anotar(s, entidad, "Solicitud recibida", nota)
    elif paso == "rechazar" and s["estado"] == 0 and entrega:
        if not nota:
            raise Fallo(400, "Indique el motivo del rechazo.")
        s["rechazada"], s["cierre"], s["motivoCierre"], s["cerro"] = True, "rechazada", nota, entidad
        anotar(s, entidad, "Solicitud rechazada", nota)
    elif paso == "cancelar" and s["estado"] <= 2:
        # Cualquiera de las dos entidades puede cancelar mientras el bien no se haya recibido, y debe decir por qué.
        if not nota:
            raise Fallo(400, "Indique el motivo de la cancelación.")
        s["rechazada"], s["cierre"], s["motivoCierre"], s["cerro"] = True, "cancelada", nota, entidad
        anotar(s, entidad, "Solicitud cancelada", nota)
    elif paso == "enviado" and s["estado"] == 1 and entrega:
        s["estado"], s["invOrigen"] = 2, inv
        anotar(s, entidad, "Bien enviado", nota)
    elif paso == "recibido" and s["estado"] == 2 and recibe:
        s["estado"], s["invDestino"] = 3, inv
        anotar(s, entidad, "Bien recibido", nota)
    elif paso == "visto" and s["estado"] == 3:
        campo = "vistoEntrega" if entrega else "vistoRecibe"
        if s[campo]:
            raise Fallo(409, "Su entidad ya dio el visto bueno.")
        s[campo] = True
        anotar(s, entidad, "Visto bueno", nota)
        if s["vistoEntrega"] and s["vistoRecibe"]:
            s["estado"] = 4
            anotar(s, "", "Traslado culminado")
    else:
        raise fuera
    guardar(con, "solicitudes", s)
    antes = bien.get("disponibles", 0)
    bien = actualizar_situacion(con, bien)      # libera, reserva o da por trasladadas las unidades de esta solicitud
    aviso_disponibles(con, bien, antes, entidad, salvo=s["solicitante"])
    return s


def adjuntar(con, entidad, id_, nombre, contenido):
    s, bien, entrega, _ = partes(con, entidad, id_)
    if not entrega:
        raise Fallo(403, "La resolución la adjunta la entidad que entrega el bien.")
    if s["rechazada"] or s["estado"] < 2:
        raise Fallo(409, "La resolución se adjunta cuando el bien ya fue enviado.")
    tipo = next((t for firma, t in FIRMAS if contenido.startswith(firma)), None)
    if not tipo:
        raise Fallo(400, "El archivo debe ser PDF o imagen (JPG o PNG).")
    nombre = re.sub(r"[\x00-\x1f\x7f/\\\\]", "", nombre).strip()[:120] or "resolucion"
    carpeta = DATOS / "archivos"
    carpeta.mkdir(exist_ok=True)
    previo = con.execute("select archivo from archivos where solicitud = ?", (s["id"],)).fetchone()
    archivo = f"{s['id']}-{secrets.token_hex(12)}"
    (carpeta / archivo).write_bytes(contenido)
    con.execute("insert or replace into archivos(solicitud, nombre, tipo, tamano, archivo, fecha) values(?,?,?,?,?,?)",
                (s["id"], nombre, tipo, len(contenido), archivo, hoy()))
    if previo:
        (carpeta / previo["archivo"]).unlink(missing_ok=True)
    anotar(s, entidad, "Resolución adjuntada", nombre)
    guardar(con, "solicitudes", s)
    return s


def rastrear(con, consulta):
    q = re.sub(r"[^A-Z0-9]", "", consulta.upper())[:40]
    if not q:
        return None
    for s in todos(con, "solicitudes"):
        if gestion_de(s).replace("-", "") == q or (q.isdigit() and int(q) == s["id"]):
            return s
    return None


# ---------------------------------------------------------------- servidor web

class Manejador(BaseHTTPRequestHandler):
    server_version = "SIBE"
    sys_version = ""
    timeout = 30

    def log_message(self, formato, *args):       # una línea por petición, sin datos personales ni cuerpos
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), formato % args))

    # --- utilidades de respuesta
    def responder(self, codigo, cuerpo=b"", tipo="application/json; charset=utf-8", extras=()):
        cabeceras = {"Content-Type": tipo, "Content-Length": str(len(cuerpo)), "X-Content-Type-Options": "nosniff",
                     "Referrer-Policy": "same-origin", "X-Frame-Options": "SAMEORIGIN", "Cache-Control": "no-store"}
        cabeceras.update(dict(extras))            # lo que pida la ruta reemplaza al valor general
        self.send_response(codigo)
        for nombre, valor in cabeceras.items():
            self.send_header(nombre, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(cuerpo)

    def json(self, objeto, codigo=200, extras=()):
        self.responder(codigo, json.dumps(objeto, ensure_ascii=False).encode("utf-8"), extras=extras)

    def ip(self):
        reenviada = self.headers.get("X-Forwarded-For", "")
        return reenviada.split(",")[0].strip() if reenviada and self.client_address[0] == "127.0.0.1" else self.client_address[0]

    def galleta(self, valor, segundos):
        segura = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        return ("Set-Cookie", f"{COOKIE}={valor}; Path={RUTA_COOKIE}; Max-Age={segundos}; HttpOnly; SameSite=Lax{segura}")

    def ficha(self):
        for parte in self.headers.get("Cookie", "").split(";"):
            nombre, _, valor = parte.strip().partition("=")
            if nombre == COOKIE and re.fullmatch(r"[A-Za-z0-9_-]{20,80}", valor):
                return valor
        return None

    def sesion(self, con):
        """Devuelve (usuario, entidad) de la sesión vigente, o (None, None)."""
        ficha = self.ficha()
        if not ficha:
            return None, None
        fila = con.execute(
            "select u.usuario, u.entidad from sesiones s join usuarios u on u.usuario = s.usuario where s.ficha = ? and s.vence > ?",
            (hashlib.sha256(ficha.encode()).hexdigest(), time.time())).fetchone()
        return (fila["usuario"], fila["entidad"]) if fila else (None, None)

    def exigir_sesion(self, con):
        usuario, entidad = self.sesion(con)
        if not entidad:
            raise Fallo(401, "Ingrese con el usuario de su institución.")
        return entidad

    def cuerpo(self, limite):
        try:
            largo = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise Fallo(411, "Falta el tamaño del envío.")
        if largo < 0 or largo > limite:
            raise Fallo(413, "El envío es demasiado grande.")
        return self.rfile.read(largo)

    def cuerpo_json(self):
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            raise Fallo(415, "Se esperaba JSON.")
        try:
            datos = json.loads(self.cuerpo(LIMITE_JSON))
        except (ValueError, UnicodeDecodeError):
            raise Fallo(400, "El envío no se pudo leer.")
        if not isinstance(datos, dict):
            raise Fallo(400, "El envío no se pudo leer.")
        return datos

    # --- rutas
    def do_GET(self):
        self.atender(self.rutas_get)

    do_HEAD = do_GET

    def do_POST(self):
        self.atender(self.rutas_post)

    def atender(self, rutas):
        try:
            url = urlparse(self.path)
            con = conectar()
            try:
                rutas(con, url.path, parse_qs(url.query))
            finally:
                con.close()
        except Fallo as f:
            self.json({"error": f.mensaje}, f.codigo)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except Exception as e:                    # no se filtran detalles internos a quien visita
            sys.stderr.write(f"ERROR {type(e).__name__}: {e}\n")
            try:
                self.json({"error": "Ocurrió un error en el servidor."}, 500)
            except Exception:
                pass

    def rutas_get(self, con, ruta, consulta):
        if ruta in ("/", "/index.html"):
            return self.responder(200, (ESTATICO / "index.html").read_bytes(), "text/html; charset=utf-8")
        if ruta == "/MINFIN.png":
            return self.responder(200, (ESTATICO / "MINFIN.png").read_bytes(), "image/png",
                                  extras=(("Cache-Control", "max-age=3600"),))
        if ruta == "/api/estado":
            usuario, entidad = self.sesion(con)
            bienes, solicitudes = [bien_publico(b) for b in todos(con, "bienes")], todos(con, "solicitudes")
            ids = {b["id"]: b for b in bienes}
            mias = [con_extras(con, s, entidad, usuario == ADMIN) for s in solicitudes if entidad and s["bienId"] in ids and
                    (usuario == ADMIN or s["solicitante"] == entidad or ids[s["bienId"]]["entidad"] == entidad)]
            return self.json({"usuario": usuario, "entidad": entidad, "admin": usuario == ADMIN, "entidades": list(ENTIDADES.values()),
                              "bienes": bienes, "solicitudes": mias, "cifras": cifras(bienes, solicitudes),
                              "consultas": consultas_de(con, entidad, ids) if entidad and usuario != ADMIN else []})
        if ruta == "/api/rastreo":
            s = rastrear(con, (consulta.get("gestion") or [""])[0])
            if not s:
                raise Fallo(404, "No hay ninguna gestión con ese número.")
            return self.json({"solicitud": con_extras(con, s), "bien": bien_publico(leer(con, "bienes", s["bienId"]))})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/fotos?(?:/([0-9a-f]{16}))?", ruta)
        if m:                                     # las fotos de un bien publicado son públicas, como el bien
            bien = leer(con, "bienes", int(m.group(1)))
            fotos = fotos_de(bien) if bien else []
            foto = next((f for f in fotos if f["f"] == m.group(2)), None) if m.group(2) else (fotos[0] if fotos else None)
            archivo = DATOS / "fotos" / f"{bien['id']}-{foto['f']}" if foto else None
            if not archivo or not archivo.is_file():
                raise Fallo(404, "Esa foto no existe.")
            return self.responder(200, archivo.read_bytes(), foto["t"], extras=(
                ("Cache-Control", "public, max-age=86400"), ("Content-Security-Policy", "sandbox"),))
        m = re.fullmatch(r"/api/solicitudes/(\d{1,9})/resolucion", ruta)
        if m:
            usuario, entidad = self.sesion(con)
            if not entidad:
                raise Fallo(401, "Ingrese con el usuario de su institución.")
            if usuario != ADMIN:                  # el administrador puede ver cualquier resolución
                partes(con, entidad, int(m.group(1)))
            a = con.execute("select * from archivos where solicitud = ?", (int(m.group(1)),)).fetchone()
            archivo = DATOS / "archivos" / a["archivo"] if a else None
            if not archivo or not archivo.is_file():
                raise Fallo(404, "Esa solicitud no tiene resolución adjunta.")
            return self.responder(200, archivo.read_bytes(), a["tipo"], extras=(
                ("Content-Disposition", "inline; filename*=UTF-8''" + quote(a["nombre"])),
                ("Content-Security-Policy", "sandbox"),))
        raise Fallo(404, "No existe.")

    def rutas_post(self, con, ruta, consulta):
        # Encabezado propio: un formulario de otro sitio no puede enviarlo, así que no puede actuar con la sesión ajena.
        if self.headers.get("X-SIBE") != "1":
            raise Fallo(403, "Petición no permitida.")

        if ruta == "/api/ingresar":
            ip, ahora = self.ip(), time.time()
            recientes = [t for t in intentos.get(ip, []) if ahora - t < 600]
            if len(recientes) >= 8:
                raise Fallo(429, "Demasiados intentos. Espere unos minutos.")
            cuerpo = self.cuerpo_json()
            usuario = texto(cuerpo, "usuario", 40).lower()
            clave = cuerpo.get("clave") if isinstance(cuerpo.get("clave"), str) else ""
            fila = con.execute("select * from usuarios where usuario = ?", (usuario,)).fetchone()
            sal = fila["sal"] if fila else b"0" * 16
            bien = hmac.compare_digest(resumen_clave(clave[:200], sal), fila["clave"] if fila else b"0" * 32)
            if not (fila and bien):
                intentos[ip] = recientes + [ahora]
                raise Fallo(401, "Usuario o contraseña incorrectos.")
            ficha = secrets.token_urlsafe(32)
            with candado, con:
                con.execute("delete from sesiones where vence < ?", (ahora,))
                con.execute("insert into sesiones(ficha, usuario, vence) values(?,?,?)",
                            (hashlib.sha256(ficha.encode()).hexdigest(), usuario, ahora + HORAS_SESION * 3600))
            return self.json({"entidad": fila["entidad"]}, extras=(self.galleta(ficha, HORAS_SESION * 3600),))

        if ruta == "/api/salir":
            ficha = self.ficha()
            if ficha:
                with candado, con:
                    con.execute("delete from sesiones where ficha = ?", (hashlib.sha256(ficha.encode()).hexdigest(),))
            return self.json({"ok": True}, extras=(self.galleta("", 0),))

        usuario, entidad = self.sesion(con)
        if not entidad:
            raise Fallo(401, "Ingrese con el usuario de su institución.")
        if usuario == ADMIN:
            raise Fallo(403, "El administrador solo consulta: no publica, solicita ni registra pasos.")

        if ruta == "/api/bienes":
            cuerpo = self.cuerpo_json()
            with candado, con:
                bien = publicar_bien(con, entidad, cuerpo)
            return self.json({"bien": bien_publico(bien)})

        if ruta == "/api/codigos/leer":           # lee un Excel o CSV y devuelve sus códigos, para llenar la cuadrícula
            return self.json({"codigos": leer_codigos(self.cuerpo(LIMITE_LISTA))[:MAX_ARTICULOS]})

        m = re.fullmatch(r"/api/bienes/(\d{1,9})/fotos?", ruta)
        if m:
            contenido = self.cuerpo(LIMITE_FOTO)
            with candado, con:
                bien = agregar_foto(con, entidad, int(m.group(1)), contenido)
            return self.json({"bien": bien})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/fotos/([0-9a-f]{16})/quitar", ruta)
        if m:
            with candado, con:
                bien = quitar_foto(con, entidad, int(m.group(1)), m.group(2))
            return self.json({"bien": bien})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/editar", ruta)
        if m:
            cuerpo = self.cuerpo_json()
            with candado, con:
                bien = editar_bien(con, entidad, int(m.group(1)), cuerpo)
            return self.json({"bien": bien})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/modalidad", ruta)
        if m:
            cuerpo = self.cuerpo_json()
            with candado, con:
                bien = cambiar_modalidad(con, entidad, int(m.group(1)), cuerpo)
            return self.json({"bien": bien})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/codigos", ruta)
        if m:
            contenido = self.cuerpo(LIMITE_LISTA)
            with candado, con:
                bien = poner_codigos(con, entidad, int(m.group(1)), (consulta.get("nombre") or [""])[0], contenido)
            return self.json({"bien": bien})
        m = re.fullmatch(r"/api/bienes/(\d{1,9})/consultas(/leido)?", ruta)
        if m:
            cuerpo = self.cuerpo_json()
            with candado, con:
                (consulta_leida if m.group(2) else escribir_consulta)(con, entidad, int(m.group(1)), cuerpo)
            return self.json({"ok": True})

        if ruta == "/api/solicitudes":
            cuerpo = self.cuerpo_json()
            with candado, con:
                s = solicitar(con, entidad, cuerpo)
            return self.json({"solicitud": con_extras(con, s)})

        m = re.fullmatch(r"/api/solicitudes/(\d{1,9})/(paso|resolucion|mensajes|leido)", ruta)
        if m and m.group(2) == "mensajes":
            cuerpo = self.cuerpo_json()
            with candado, con:
                escribir_mensaje(con, entidad, int(m.group(1)), cuerpo)
            return self.json({"ok": True})
        if m and m.group(2) == "leido":
            with candado, con:
                marcar_leido(con, entidad, int(m.group(1)))
            return self.json({"ok": True})
        if m and m.group(2) == "paso":
            cuerpo = self.cuerpo_json()
            with candado, con:
                s = registrar_paso(con, entidad, int(m.group(1)), cuerpo)
            return self.json({"solicitud": con_extras(con, s)})
        if m:
            contenido = self.cuerpo(LIMITE_ARCHIVO)
            nombre = (consulta.get("nombre") or [""])[0]
            with candado, con:
                s = adjuntar(con, entidad, int(m.group(1)), nombre, contenido)
            return self.json({"solicitud": con_extras(con, s)})
        raise Fallo(404, "No existe.")


def principal():
    orden = sys.argv[1] if len(sys.argv) > 1 else "servir"
    DATOS.mkdir(parents=True, exist_ok=True)
    os.chmod(DATOS, 0o700)
    (DATOS / "archivos").mkdir(exist_ok=True)
    (DATOS / "fotos").mkdir(exist_ok=True)
    con = conectar()
    crear_tablas(con)
    try:
        if orden == "iniciar-datos":
            if con.execute("select count(*) from usuarios").fetchone()[0]:
                sys.exit("La base ya tiene usuarios. Use reiniciar-datos o claves-nuevas.")
            with con:
                ruta = poner_claves(con)
                cargar_semillas(con)
            print(f"Base creada en {DATOS}. Usuarios y contraseñas en {ruta}")
        elif orden == "reiniciar-datos":
            with con:
                cargar_semillas(con)
            print("Datos de ejemplo restaurados. Los usuarios y sus contraseñas no cambiaron.")
        elif orden == "claves-nuevas":
            with con:
                ruta = poner_claves(con)
            print(f"Contraseñas nuevas en {ruta}. Las sesiones abiertas se cerraron.")
        elif orden == "crear-admin":
            with con:
                ruta = poner_clave_admin(con)
            print(f"Administrador listo. Su contraseña está en {ruta}. Las demás no cambiaron.")
        elif orden == "servir":
            if not con.execute("select count(*) from usuarios").fetchone()[0]:
                sys.exit("La base está vacía. Ejecute primero: python3 -I servidor.py iniciar-datos")
            with con:
                poner_al_dia(con)
            con.close()
            servidor = ThreadingHTTPServer((HOST, PUERTO), Manejador)
            servidor.daemon_threads = True
            print(f"SIBE en http://{HOST}:{PUERTO}/  (datos en {DATOS})", flush=True)
            servidor.serve_forever()
        else:
            sys.exit(__doc__)
    finally:
        con.close()


if __name__ == "__main__":
    principal()
