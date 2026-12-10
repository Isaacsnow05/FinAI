"""Pruebas simples (sin pytest) de reportes, metas y persistencia."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from finai import metas, motor, reportes  # noqa: E402

ING = {"monto": 10000, "frecuencia": "mensual"}


def g(fecha, desc, monto, cat, sub=None):
    return {"fecha": fecha, "descripcion": desc, "monto": monto, "categoria": cat, "subtipo": sub}


GASTOS = [
    g("2026-12-08", "cafe", 45, "Gastos Hormiga"),
    g("2026-11-20", "renta", 4000, "Necesidades"),
    g("2026-11-25", "ahorro", 500, "Ahorro/Deudas", "ahorro"),
    g("2026-12-02", "ahorro", 300, "Ahorro/Deudas", "ahorro"),
    g("2026-12-03", "tarjeta", 800, "Ahorro/Deudas", "deuda"),
    g("2026-12-05", "cine", 250, "Deseos"),
]


def probar_hechos():
    h = motor.construir_hechos(ING, GASTOS, "mensual", "2026-12-10")
    assert h["g_pequenos"] == 45 and abs(h["pct_pequenos"] - 0.45) < 1e-9


def probar_csv():
    b = reportes.exportar_csv(GASTOS)
    assert b.startswith(b"\xef\xbb\xbf")
    lineas = b.decode("utf-8-sig").splitlines()
    assert lineas[0] == "fecha,descripcion,monto,categoria,subtipo"
    assert len(lineas) == len(GASTOS) + 1 and lineas[1].startswith("2026-11-20")


def probar_resumen():
    r = reportes.resumen_mensual(ING, GASTOS)
    assert [m["mes"] for m in r] == ["2026-11", "2026-12"]
    dic = r[1]
    assert dic["gasto_total"] == 45 + 300 + 800 + 250 and dic["hormiga"] == 45
    assert dic["deseos"] == 250 and dic["deuda"] == 800 and dic["ahorro"] == 300
    assert dic["saldo"] == 10000 - dic["gasto_total"] and dic["estado"]
    assert reportes.resumen_mensual(ING, []) == []


def probar_pdf():
    pdf = reportes.reporte_pdf(ING, GASTOS, "mensual", "2026-12-10")
    assert isinstance(pdf, bytes) and pdf.startswith(b"%PDF") and len(pdf) > 1000
    assert reportes.reporte_pdf(ING, [], "semanal", "2026-12-10").startswith(b"%PDF")


def probar_metas():
    m = metas.nueva_meta("Viaje", 1000, "2027-01-10", hoy="2026-11-01")
    assert len(m["id"]) == 8 and m["creada"] == "2026-11-01"
    assert metas.ahorro_acumulado(GASTOS, "2026-11-01") == 800
    assert metas.ahorro_acumulado(GASTOS, "2026-12-01") == 300
    p = metas.progreso(m, GASTOS, hoy="2026-12-10")
    assert p["ahorrado"] == 800 and p["pct"] == 80 and p["falta"] == 200
    assert p["nivel"] == 5 and p["nivel_nombre"] == "Árbol" and not p["completada"]
    assert p["racha_semanas"] == 2  # semanas del 30-nov y 23-nov (la actual aun no tiene)
    ins = {i["id"]: i["obtenida"] for i in p["insignias"]}
    assert ins["primer_ahorro"] and ins["mitad"] and not ins["meta_cumplida"] and not ins["constancia"]
    assert not ins["sin_hormiga"]  # hay cafe el 08-dic
    assert abs(p["ahorro_sugerido_semanal"] - 200 / 5) < 1e-9  # 31 dias -> 5 semanas
    vacia = metas.progreso(metas.nueva_meta("X", 100, hoy="2026-12-01"), [], hoy="2026-12-10")
    assert vacia["pct"] == 0 and vacia["nivel"] == 1 and vacia["ahorro_sugerido_semanal"] is None
    ok = metas.progreso(metas.nueva_meta("Y", 100, hoy="2026-11-01"), GASTOS, hoy="2026-12-10")
    assert ok["pct"] == 100 and ok["completada"] and ok["nivel"] == 5


if __name__ == "__main__":
    for f in (probar_hechos, probar_csv, probar_resumen, probar_pdf, probar_metas):
        f()
    print("OK")
