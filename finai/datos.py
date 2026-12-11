"""
Persistencia sencilla en JSON.

En la computadora del usuario los datos se guardan en datos/estado.json.
En un servidor compartido (Streamlit Community Cloud) se define FINAI_SOLO_SESION=1:
asi cada visitante tiene sus propios datos mientras dure su visita y nadie ve los de otros.
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datos", "estado.json")


def solo_sesion():
    return os.getenv("FINAI_SOLO_SESION", "").strip() in ("1", "true", "si", "sí")


def _vacio():
    return {"ingreso": None, "gastos": [], "metas": []}


def cargar():
    if solo_sesion():
        return _vacio()
    try:
        with open(RUTA, encoding="utf-8") as f:
            d = json.load(f)
        return {"ingreso": d.get("ingreso"), "gastos": d.get("gastos") or [], "metas": d.get("metas") or []}
    except (OSError, ValueError):
        return _vacio()


def guardar(estado):
    if solo_sesion():
        return  # el estado vive en st.session_state de cada visitante
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1)
