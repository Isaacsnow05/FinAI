"""Ejecuta los 12 perfiles de prueba contra el motor y guarda la matriz de resultados."""
import csv
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from finai.motor import analizar  # noqa: E402


def main():
    with open(os.path.join(RAIZ, "pruebas", "casos_prueba.json"), encoding="utf-8") as f:
        casos = json.load(f)
    filas, ok = [], 0
    print(f"{'#':>2} {'Perfil':38} {'Esperado':26} {'Obtenido':26} Resultado")
    for c in casos:
        r = analizar(c["ingreso"], c["gastos"], c["periodo"], c["fecha_ref"])
        obt_al = [a["regla"] for a in r["alertas"]]
        esp = c["esperado"]
        paso = r["estado"] == esp["estado"] and sorted(obt_al) == sorted(esp["alertas"])
        ok += paso
        e_txt = f'{esp["estado"]} {esp["alertas"]}'
        o_txt = f'{r["estado"]} {obt_al}'
        print(f'{c["id"]:>2} {c["nombre"][:38]:38} {e_txt:26} {o_txt:26} {"OK" if paso else "FALLA"}')
        filas.append([c["id"], c["nombre"], round(r["resumen"]["ingreso"], 2), round(r["resumen"]["gasto_total"], 2),
                      e_txt, o_txt, "OK" if paso else "FALLA"])
    print(f"\nPrecisión de inferencia: {ok}/{len(casos)} = {100*ok/len(casos):.0f} %")
    os.makedirs(os.path.join(RAIZ, "resultados"), exist_ok=True)
    with open(os.path.join(RAIZ, "resultados", "resultados_inferencia.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "perfil", "ingreso_periodo", "gasto_total", "esperado", "obtenido", "resultado"])
        w.writerows(filas)
    return 0 if ok == len(casos) else 1


if __name__ == "__main__":
    sys.exit(main())
