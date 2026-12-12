"""
Metas de ahorro gamificadas: progreso, niveles, racha semanal e insignias.

Una meta es {"id", "nombre", "monto", "fecha_limite" (AAAA-MM-DD o None), "creada" (AAAA-MM-DD)}.
El ahorro de una meta es el ahorro registrado (Ahorro/Deudas que no es deuda) desde su creacion.
"""
import uuid
from datetime import date, timedelta

from finai.motor import a_fecha

NIVELES = ["Semilla", "Brote", "Raíz", "Tronco", "Árbol"]


def nueva_meta(nombre, monto, fecha_limite=None, hoy=None):
    """Crea una meta de ahorro nueva."""
    hoy = a_fecha(hoy) if hoy else date.today()
    return {
        "id": uuid.uuid4().hex[:8],
        "nombre": str(nombre).strip(),
        "monto": float(monto),
        "fecha_limite": a_fecha(fecha_limite).isoformat() if fecha_limite else None,
        "creada": hoy.isoformat(),
    }


def _ahorros(gastos, desde):
    """Gastos de ahorro (no deuda) con fecha >= desde."""
    desde = a_fecha(desde)
    return [g for g in gastos
            if g.get("categoria") == "Ahorro/Deudas" and g.get("subtipo") != "deuda"
            and a_fecha(g["fecha"]) >= desde]


def ahorro_acumulado(gastos, desde):
    """Suma del ahorro registrado desde la fecha indicada."""
    return sum(float(g["monto"]) for g in _ahorros(gastos, desde))


def _inicio_semana(fecha):
    return fecha - timedelta(days=fecha.weekday())


def _racha_semanas(ahorros, hoy):
    """Semanas consecutivas con ahorro, hacia atras desde la semana de hoy (o la anterior)."""
    semanas = {_inicio_semana(a_fecha(g["fecha"])) for g in ahorros}
    semana = _inicio_semana(hoy)
    if semana not in semanas:
        semana -= timedelta(days=7)
    racha = 0
    while semana in semanas:
        racha += 1
        semana -= timedelta(days=7)
    return racha


def progreso(meta, gastos, hoy=None):
    """Calcula avance, nivel, racha, insignias y ahorro semanal sugerido de una meta."""
    hoy = a_fecha(hoy) if hoy else date.today()
    ahorros = _ahorros(gastos, meta["creada"])
    ahorrado = sum(float(g["monto"]) for g in ahorros)
    objetivo = float(meta["monto"])
    pct = min(100.0, 100.0 * ahorrado / objetivo) if objetivo > 0 else 100.0
    falta = max(0.0, objetivo - ahorrado)
    indice = min(len(NIVELES) - 1, int(pct // 20))
    racha = _racha_semanas(ahorros, hoy)

    desde = hoy - timedelta(days=6)
    recientes = [g for g in gastos if desde <= a_fecha(g["fecha"]) <= hoy]
    sin_hormiga = bool(recientes) and not any(g.get("categoria") == "Gastos Hormiga" for g in recientes)

    sugerido = sugerido_dia = None
    if meta.get("fecha_limite"):
        limite = a_fecha(meta["fecha_limite"])
        if limite > hoy:
            semanas = max(1, -(-(limite - hoy).days // 7))
            sugerido = falta / semanas
            sugerido_dia = falta / (limite - hoy).days

    definicion = [
        ("primer_ahorro", "Primer ahorro", "Registraste tu primer ahorro para esta meta.", bool(ahorros)),
        ("constancia", "Constancia", "Ahorraste al menos 3 semanas seguidas.", racha >= 3),
        ("mitad", "A la mitad", "Llegaste al 50 % de tu meta.", pct >= 50),
        ("meta_cumplida", "Meta cumplida", "Alcanzaste el 100 % de tu meta.", pct >= 100),
        ("sin_hormiga", "Semana sin hormiga", "Ninguna compra hormiga en los últimos 7 días.", sin_hormiga),
    ]
    return {
        "ahorrado": ahorrado,
        "pct": pct,
        "falta": falta,
        "nivel": indice + 1,
        "nivel_nombre": NIVELES[indice],
        "racha_semanas": racha,
        "insignias": [{"id": i, "nombre": n, "descripcion": d, "obtenida": o} for i, n, d, o in definicion],
        "ahorro_sugerido_semanal": sugerido,
        "ahorro_sugerido_diario": sugerido_dia,
        "completada": pct >= 100,
    }
