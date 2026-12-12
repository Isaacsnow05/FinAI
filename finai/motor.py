"""
Motor de inferencia de FinAI (sistema basado en conocimiento).

Funciones principales:
  - ingreso_a_periodo: normaliza un ingreso fijo (diario, semanal, quincenal, mensual) al periodo evaluado.
  - El ingreso tambien puede ser variable: una lista de ingresos con fecha (lo que entro cada dia).
  - limites_periodo: calcula el inicio y el fin del periodo (semana o mes calendario).
  - construir_hechos: arma la memoria de trabajo (hechos financieros) a partir del ingreso y los gastos.
  - inferir: encadenamiento hacia adelante sobre la base de reglas (reglas.json).
Todas las operaciones aritmeticas se hacen aqui, de forma determinista.
"""
import json
import os
from datetime import date, datetime, timedelta

RUTA_REGLAS = os.path.join(os.path.dirname(__file__), "reglas.json")

# Dias que cubre cada frecuencia de ingreso. El mes se toma de 30 dias como base de calculo.
DIAS_FRECUENCIA = {"diario": 1, "semanal": 7, "quincenal": 15, "mensual": 30}
DIAS_PERIODO = {"semanal": 7, "mensual": 30}

CATEGORIAS = ["Necesidades", "Deseos", "Gastos Hormiga", "Ahorro/Deudas"]

OPERADORES = {
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
}


def cargar_reglas(ruta=RUTA_REGLAS):
    """Lee la base de conocimiento desde el archivo JSON."""
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)["reglas"]


def a_fecha(valor):
    """Convierte texto AAAA-MM-DD (o un objeto date) en date."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return datetime.strptime(str(valor)[:10], "%Y-%m-%d").date()


def ingreso_a_periodo(ingreso, periodo):
    """
    Normaliza un ingreso a la escala del periodo evaluado.
    Ejemplo: 1500 semanal -> mensual = 1500 / 7 * 30.
    """
    dias_ingreso = DIAS_FRECUENCIA[ingreso["frecuencia"]]
    por_dia = float(ingreso["monto"]) / dias_ingreso
    return por_dia * DIAS_PERIODO[periodo]


def limites_periodo(periodo, fecha_ref):
    """
    Devuelve (inicio, fin) del periodo que contiene la fecha de referencia.
    Semanal: de lunes a domingo. Mensual: mes calendario.
    """
    fecha_ref = a_fecha(fecha_ref)
    if periodo == "semanal":
        inicio = fecha_ref - timedelta(days=fecha_ref.weekday())
        return inicio, inicio + timedelta(days=6)
    inicio = fecha_ref.replace(day=1)
    siguiente = (inicio.replace(day=28) + timedelta(days=4)).replace(day=1)
    return inicio, siguiente - timedelta(days=1)


def construir_hechos(ingreso, gastos, periodo, fecha_ref):
    """
    Construye la memoria de trabajo: ingreso normalizado, gastos por categoria y porcentajes.
    Solo se consideran los gastos cuya fecha cae dentro del periodo.
    """
    inicio, fin = limites_periodo(periodo, fecha_ref)
    fecha_ref = a_fecha(fecha_ref)
    del_periodo = [g for g in gastos if inicio <= a_fecha(g["fecha"]) <= fin]

    variable = isinstance(ingreso, list)
    if variable:
        # Ingreso variable: se suma lo que realmente entro dentro del periodo
        ing = sum(float(i["monto"]) for i in ingreso if inicio <= a_fecha(i["fecha"]) <= fin)
    else:
        ing = ingreso_a_periodo(ingreso, periodo)
    suma = {c: 0.0 for c in CATEGORIAS}
    g_ahorro = 0.0
    g_deuda = 0.0
    for g in del_periodo:
        monto = float(g["monto"])
        suma[g["categoria"]] += monto
        if g["categoria"] == "Ahorro/Deudas":
            if g.get("subtipo") == "deuda":
                g_deuda += monto
            else:
                g_ahorro += monto

    g_pequenos = sum(float(g["monto"]) for g in del_periodo
                     if float(g["monto"]) < 100 and g["categoria"] in ("Gastos Hormiga", "Deseos"))
    gasto_total = sum(suma.values())
    dias_periodo = DIAS_PERIODO[periodo]
    dias_transcurridos = max(1, min((fecha_ref - inicio).days + 1, (fin - inicio).days + 1))
    ritmo_diario = gasto_total / dias_transcurridos
    dias_totales = (fin - inicio).days + 1
    gasto_proyectado = ritmo_diario * dias_totales
    # Con ingreso variable, el ingreso al cierre tambien se proyecta con el promedio diario
    ingreso_diario = ing / dias_transcurridos if variable else ing / dias_totales
    ingreso_proyectado = ingreso_diario * dias_totales if variable else ing

    def pct(x):
        return 100.0 * x / ing if ing > 0 else 0.0

    return {
        "periodo": periodo,
        "inicio": inicio.isoformat(),
        "fin": fin.isoformat(),
        "n_gastos": len(del_periodo),
        "ingreso": ing,
        "gasto_total": gasto_total,
        "deficit": max(0.0, gasto_total - ing),
        "saldo": ing - gasto_total,
        "saldo_proyectado": ingreso_proyectado - gasto_proyectado,
        "ingreso_variable": variable,
        "ingreso_diario": ingreso_diario,
        "ingreso_proyectado": ingreso_proyectado,
        "dias_transcurridos": dias_transcurridos,
        "dias_periodo": dias_periodo,
        "g_necesidades": suma["Necesidades"],
        "g_deseos": suma["Deseos"],
        "g_hormiga": suma["Gastos Hormiga"],
        "g_deseos_total": suma["Deseos"] + suma["Gastos Hormiga"],
        "g_pequenos": g_pequenos,
        "pct_pequenos": pct(g_pequenos),
        "g_ahorro": g_ahorro,
        "g_deuda": g_deuda,
        "pct_consumido": pct(gasto_total),
        "pct_necesidades": pct(suma["Necesidades"]),
        "pct_deseos": pct(suma["Deseos"] + suma["Gastos Hormiga"]),
        "pct_hormiga": pct(suma["Gastos Hormiga"]),
        "tasa_ahorro": pct(g_ahorro),
        "pct_deuda": pct(g_deuda),
        "n_riesgo": 0,
    }


def _cumple(regla, hechos):
    """Evalua todas las condiciones de una regla contra la memoria de trabajo."""
    for c in regla["condiciones"]:
        izq = hechos.get(c["hecho"], False)
        der = hechos[c["ref"]] if "ref" in c else c["valor"]
        if not OPERADORES[c["op"]](izq, der):
            return False
    return True


def inferir(hechos, reglas=None):
    """
    Encadenamiento hacia adelante.
    Fase 1: reglas de alerta sobre los hechos medidos.
    Fase 2: reglas que deducen el estado a partir de las alertas ya activadas.
    Cada regla se dispara una sola vez. Se repite cada fase hasta que ninguna regla nueva se active.
    """
    reglas = reglas if reglas is not None else cargar_reglas()
    memoria = dict(hechos)
    disparadas = set()
    traza = []
    recomendaciones = []
    alertas = []
    estado = None

    for fase in (1, 2):
        hubo_cambio = True
        while hubo_cambio:
            hubo_cambio = False
            for r in reglas:
                if r["fase"] != fase or r["id"] in disparadas or not _cumple(r, memoria):
                    continue
                disparadas.add(r["id"])
                hubo_cambio = True
                memoria["alerta_" + r["id"]] = True
                if r.get("riesgo"):
                    memoria["n_riesgo"] += 1
                texto = r["recomendacion"]
                justificacion = r["justificacion"].format_map(memoria)
                traza.append({"regla": r["id"], "nombre": r["nombre"], "justificacion": justificacion})
                if "estado" in r:
                    estado = r["estado"]
                    memoria["estado"] = estado
                else:
                    alertas.append({"regla": r["id"], "nombre": r["nombre"]})
                if texto:
                    recomendaciones.append({
                        "regla": r["id"], "nombre": r["nombre"],
                        "texto": texto, "justificacion": justificacion,
                    })
    return {"estado": estado, "alertas": alertas, "recomendaciones": recomendaciones,
            "resumen": hechos, "traza": traza}


def analizar(ingreso, gastos, periodo, fecha_ref):
    """Atajo: construye los hechos y ejecuta la inferencia."""
    return inferir(construir_hechos(ingreso, gastos, periodo, fecha_ref))
