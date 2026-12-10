"""Persistencia sencilla en JSON (un archivo por usuario de demostracion)."""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datos", "estado.json")
VACIO = {"ingreso": None, "gastos": [], "metas": []}


def cargar():
    try:
        with open(RUTA, encoding="utf-8") as f:
            d = json.load(f)
        return {"ingreso": d.get("ingreso"), "gastos": d.get("gastos") or [], "metas": d.get("metas") or []}
    except (OSError, ValueError):
        return {"ingreso": None, "gastos": [], "metas": []}


def guardar(estado):
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1)
