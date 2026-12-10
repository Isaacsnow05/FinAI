"""
Evalua la exactitud de la categorizacion sobre pruebas/gastos_etiquetados.json.
  python pruebas/evaluar_nlp.py            -> solo diccionario local (respaldo)
  python pruebas/evaluar_nlp.py --gemini   -> Gemini (requiere .env con GEMINI_API_KEY) y diccionario
  python pruebas/evaluar_nlp.py --validacion [--gemini] -> conjunto de 30 gastos nunca vistos al ajustar el diccionario
Muestra exactitud, matriz de confusion y los errores. Guarda un CSV en resultados/.
"""
import csv
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from finai import nlp  # noqa: E402

CATS = nlp.CATEGORIAS_VALIDAS


def evaluar(clasificador, etiquetados):
    matriz = {r: {c: 0 for c in CATS} for r in CATS}
    errores, aciertos = [], 0
    for e in etiquetados:
        r = clasificador(e["descripcion"])
        pred = r["categoria"]
        matriz[e["categoria"]][pred] += 1
        if pred == e["categoria"]:
            aciertos += 1
        else:
            errores.append((e["descripcion"], e["categoria"], pred))
    return aciertos, matriz, errores


def imprimir(nombre, aciertos, total, matriz, errores):
    print(f"\n== {nombre} ==")
    print(f"Exactitud: {aciertos}/{total} = {100*aciertos/total:.1f} %")
    print("Matriz de confusión (filas = real, columnas = predicho)")
    print(" " * 16 + "".join(f"{c[:11]:>13}" for c in CATS))
    for r in CATS:
        print(f"{r:16}" + "".join(f"{matriz[r][c]:>13}" for c in CATS))
    for d, real, pred in errores:
        print(f"  ERROR: '{d}' real={real} predicho={pred}")


def main():
    # --validacion usa gastos que NO se usaron para ajustar el diccionario (prueba honesta de generalizacion)
    validacion = "--validacion" in sys.argv
    archivo = "gastos_validacion.json" if validacion else "gastos_etiquetados.json"
    print(f"Conjunto: {archivo}")
    with open(os.path.join(RAIZ, "pruebas", archivo), encoding="utf-8") as f:
        datos = json.load(f)
    pruebas = [("Diccionario local", lambda d: nlp.clasificar_local(d))]
    if "--gemini" in sys.argv:
        descs = [e["descripcion"] for e in datos]
        res = nlp.clasificar_gemini(descs)
        if not res:
            print("Gemini no respondió (revisa GEMINI_API_KEY, GEMINI_MODEL y tu conexión).")
        else:
            print(f"Gemini clasificó {len(res)} de {len(descs)} descripciones")
            pruebas.append(("Gemini (con respaldo local si falla alguna)",
                            lambda d: res.get(d) or nlp.clasificar_local(d)))
    os.makedirs(os.path.join(RAIZ, "resultados"), exist_ok=True)
    for nombre, fn in pruebas:
        a, m, e = evaluar(fn, datos)
        imprimir(nombre, a, len(datos), m, e)
        arch = ("nlp_gemini" if "Gemini" in nombre else "nlp_diccionario") + ("_validacion" if validacion else "") + ".csv"
        with open(os.path.join(RAIZ, "resultados", arch), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["real\\predicho"] + CATS)
            for r in CATS:
                w.writerow([r] + [m[r][c] for c in CATS])


if __name__ == "__main__":
    main()
