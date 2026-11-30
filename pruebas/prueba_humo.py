#!/usr/bin/env python3
"""Prueba de humo de SIBE: levanta el programa con una base nueva en una carpeta temporal,
recorre lo básico por HTTP y lo apaga. No toca ninguna base existente ni manda nada fuera.

    python3 -I pruebas/prueba_humo.py [puerto]      (por omisión 8871)

La carpeta temporal sale de TMPDIR (o la del sistema) y se borra al terminar.
"""
import http.client
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
APP = RAIZ / "app"
PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("SIBE_PRUEBA_PUERTO", "8871"))

resultados = []


def comprobar(nombre, condicion, detalle=""):
    resultados.append(bool(condicion))
    print(("  bien  " if condicion else "  FALLA ") + nombre + (f"  ({detalle})" if detalle and not condicion else ""))


def pedir(metodo, ruta, cuerpo=None, galleta=None, sibe=True):
    con = http.client.HTTPConnection("127.0.0.1", PUERTO, timeout=10)
    cabeceras = {}
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode()
        cabeceras["Content-Type"] = "application/json"
    if sibe and metodo == "POST":
        cabeceras["X-SIBE"] = "1"
    if galleta:
        cabeceras["Cookie"] = galleta
    con.request(metodo, ruta, body=datos, headers=cabeceras)
    r = con.getresponse()
    contenido = r.read()
    return r.status, dict(r.getheaders()), contenido


def principal():
    with tempfile.TemporaryDirectory(prefix="sibe-prueba-") as tmp:
        entorno = dict(os.environ, SIBE_DATOS=str(Path(tmp) / "datos"), SIBE_PUERTO=str(PUERTO),
                       SIBE_HOST="127.0.0.1", SIBE_RUTA_COOKIE="/")
        r = subprocess.run([sys.executable, "-I", "servidor.py", "iniciar-datos"], cwd=APP, env=entorno,
                           capture_output=True, text=True)
        comprobar("iniciar-datos crea la base", r.returncode == 0, r.stderr.strip())
        demo = Path(tmp) / "datos" / "usuarios_demo.txt"
        comprobar("usuarios_demo.txt solo para el dueño", demo.exists() and (demo.stat().st_mode & 0o077) == 0)
        claves = {}
        for linea in demo.read_text(encoding="utf-8").splitlines()[3:]:
            partes = linea.split()
            if len(partes) >= 2:
                claves[partes[0]] = partes[1]
        comprobar("8 usuarios (7 instituciones y admin)", len(claves) == 8, str(len(claves)))

        proceso = subprocess.Popen([sys.executable, "-I", "servidor.py"], cwd=APP, env=entorno,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            for _ in range(50):
                try:
                    pedir("GET", "/")
                    break
                except OSError:
                    time.sleep(0.1)
            s, h, c = pedir("GET", "/")
            comprobar("GET / devuelve la página", s == 200 and b"SIBE" in c, str(s))
            s, _, c = pedir("GET", "/MINFIN.png")
            comprobar("GET /MINFIN.png", s == 200 and c[:4] == b"\x89PNG", str(s))
            s, _, c = pedir("GET", "/api/estado")
            estado = json.loads(c)
            comprobar("api/estado sin sesión: bienes de ejemplo, sin solicitudes",
                      s == 200 and len(estado["bienes"]) > 0 and estado["solicitudes"] == [] and estado["entidad"] is None)
            s, _, c = pedir("GET", "/api/rastreo?gestion=SIBE-2026-00050")
            comprobar("rastreo público de una gestión de ejemplo", s == 200 and "solicitud" in json.loads(c), str(s))
            s, _, _ = pedir("GET", "/api/rastreo?gestion=SIBE-2026-99999")
            comprobar("rastreo de un número inexistente da 404", s == 404, str(s))
            s, _, _ = pedir("POST", "/api/ingresar", {"usuario": "mineduc", "clave": "x"}, sibe=False)
            comprobar("POST sin encabezado X-SIBE se rechaza (403)", s == 403, str(s))
            s, _, _ = pedir("POST", "/api/ingresar", {"usuario": "mineduc", "clave": "equivocada"})
            comprobar("contraseña equivocada da 401", s == 401, str(s))
            s, h, c = pedir("POST", "/api/ingresar", {"usuario": "mineduc", "clave": claves.get("mineduc", "")})
            galleta = (h.get("Set-Cookie") or "").split(";")[0]
            comprobar("ingreso de una institución", s == 200 and galleta.startswith("sibe_sesion="), str(s))
            s, _, c = pedir("GET", "/api/estado", galleta=galleta)
            comprobar("con sesión, api/estado trae la institución", s == 200 and "MINEDUC" in (json.loads(c)["entidad"] or ""))
            s, h, c = pedir("POST", "/api/ingresar", {"usuario": "admin", "clave": claves.get("admin", "")})
            g_admin = (h.get("Set-Cookie") or "").split(";")[0]
            s, _, _ = pedir("POST", "/api/bienes", {"nombre": "Prueba"}, galleta=g_admin)
            comprobar("el administrador no puede publicar (403)", s == 403, str(s))
            s, _, _ = pedir("POST", "/api/salir", {}, galleta=galleta)
            comprobar("salir", s == 200, str(s))
        finally:
            proceso.terminate()
            try:
                proceso.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proceso.kill()
        r = subprocess.run([sys.executable, "-I", "servidor.py", "reiniciar-datos"], cwd=APP, env=entorno,
                           capture_output=True, text=True)
        comprobar("reiniciar-datos", r.returncode == 0, r.stderr.strip())

    bien = sum(resultados)
    print(f"\n{bien} de {len(resultados)} comprobaciones bien.")
    return 0 if bien == len(resultados) else 1


if __name__ == "__main__":
    sys.exit(principal())
