# scripts/verificar_tablas.py
# Revisa que la base de datos indicada en DATABASE_URL (.env) tenga todas las tablas y columnas
# que usa la aplicación y crea SOLO las tablas que falten.
# No borra ni modifica tablas, columnas ni datos existentes, y no crea usuarios.
#
# Uso (desde la carpeta del proyecto, con el entorno virtual):
#     .\.venv\Scripts\python.exe scripts\verificar_tablas.py            -> solo revisa
#     .\.venv\Scripts\python.exe scripts\verificar_tablas.py --crear    -> revisa y crea las tablas faltantes
import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv

load_dotenv()

import logging

from sqlalchemy import inspect

from app.database.base_declarativa import Base
from app.database.conexion_postgres import engine
import app.models  # noqa: F401  carga todos los modelos

engine.echo = False
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

parser = argparse.ArgumentParser(description="Verifica la estructura de la base de datos del EBR.")
parser.add_argument("--crear", action="store_true", help="Crea las tablas que falten (no toca las existentes).")
opciones = parser.parse_args()

print(f"[INFO] Base de datos: {engine.url.database}")
inspector = inspect(engine)
faltantes, columnas_faltantes = [], {}
for nombre, tabla in sorted(Base.metadata.tables.items()):
    if not inspector.has_table(nombre):
        faltantes.append(nombre)
        continue
    existentes = {c["name"] for c in inspector.get_columns(nombre)}
    sin = [c.name for c in tabla.columns if c.name not in existentes]
    if sin:
        columnas_faltantes[nombre] = sin

for nombre in sorted(Base.metadata.tables):
    estado = "FALTA" if nombre in faltantes else ("COLUMNAS FALTANTES" if nombre in columnas_faltantes else "OK")
    print(f"  {estado:<19} {nombre}")

if columnas_faltantes:
    print("\n[ATENCION] Tablas que existen pero con columnas faltantes (este script no las modifica):")
    for nombre, cols in columnas_faltantes.items():
        print(f"  {nombre}: {', '.join(cols)}")

if not faltantes:
    print("\n[OK] No falta ninguna tabla.")
elif not opciones.crear:
    print(f"\n[PENDIENTE] Faltan {len(faltantes)} tabla(s). Ejecute de nuevo con --crear para crearlas.")
else:
    Base.metadata.create_all(engine, tables=[Base.metadata.tables[n] for n in faltantes], checkfirst=True)
    print(f"\n[OK] Tablas creadas: {', '.join(faltantes)}")
