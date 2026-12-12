"""
Datos de cada usuario.

Los datos viven en el navegador de cada persona (localStorage), no en el servidor:
- solo esa persona los ve, y siguen ahi cada vez que vuelve a abrir la pagina;
- el servidor solo los tiene en memoria mientras la pagina esta abierta (st.session_state).
Este modulo normaliza el formato y lo convierte a texto JSON y de regreso.

Formato (version 2):
  {"v": 2, "ingresos": [{"monto", "descripcion", "fecha"}],
   "gastos": [{"monto", "descripcion", "fecha", "categoria", "subtipo", "origen"}],
   "metas": [...]}
"""
import json
import os

VERSION = 2
RUTA_ANTIGUA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "datos", "estado.json")


def vacio():
    return {"v": VERSION, "ingresos": [], "gastos": [], "metas": []}


def normalizar(d):
    """Acepta datos de cualquier version y devuelve el formato actual."""
    if not isinstance(d, dict):
        return vacio()
    lista = lambda k: [x for x in (d.get(k) or []) if isinstance(x, dict)]
    return {"v": VERSION, "ingresos": lista("ingresos"), "gastos": lista("gastos"), "metas": lista("metas")}


def desde_texto(texto):
    """Convierte el texto guardado en el navegador en datos. Texto vacio o roto: datos vacios."""
    try:
        return normalizar(json.loads(texto)) if texto else vacio()
    except (TypeError, ValueError):
        return vacio()


def a_texto(estado):
    return json.dumps(normalizar(estado), ensure_ascii=False, separators=(",", ":"))


def antiguos():
    """Gastos y metas de la version anterior (datos/estado.json en la compu), si existen."""
    if os.getenv("FINAI_SOLO_SESION", "").strip() in ("1", "true", "si", "sí"):
        return None
    try:
        with open(RUTA_ANTIGUA, encoding="utf-8") as f:
            d = normalizar(json.load(f))
        return d if d["gastos"] or d["metas"] else None
    except (OSError, ValueError):
        return None
