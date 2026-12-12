"""
Reportes de FinAI: exportacion a CSV, resumen mensual y reporte PDF.

Funciones principales:
  - exportar_csv: gastos en CSV (UTF-8 con BOM, abre bien en Excel).
  - resumen_mensual: cifras y estado por mes calendario, calculadas con el motor.
  - reporte_pdf: reporte financiero del periodo evaluado en PDF.
"""
import csv
import io

from fpdf import FPDF

from finai import motor

TINTA = (28, 27, 25)
ACENTO = (47, 93, 80)
GRIS = (110, 108, 102)
LINEA = (221, 218, 210)
FONDO = (244, 242, 236)

REEMPLAZOS = {"·": "-", "≤": "<=", "≥": ">=", "–": "-", "—": "-", "“": '"', "”": '"',
              "‘": "'", "’": "'", "…": "...", "→": "->", "•": "-"}


def _t(texto):
    """Deja el texto codificable en latin-1 (fuentes base del PDF)."""
    texto = str(texto)
    for k, v in REEMPLAZOS.items():
        texto = texto.replace(k, v)
    return texto.encode("latin-1", "replace").decode("latin-1")


def _mxn(x):
    return f"${x:,.2f}"


def exportar_ingresos_csv(ingresos):
    """Devuelve los ingresos como CSV en bytes (UTF-8 con BOM), ordenados por fecha."""
    salida = io.StringIO()
    w = csv.writer(salida, lineterminator="\r\n")
    w.writerow(["fecha", "descripcion", "monto"])
    for i in sorted(ingresos, key=lambda i: str(i["fecha"])):
        w.writerow([str(i["fecha"])[:10], i.get("descripcion", ""), f'{float(i["monto"]):.2f}'])
    return b"\xef\xbb\xbf" + salida.getvalue().encode("utf-8")


def exportar_csv(gastos):
    """Devuelve los gastos como CSV en bytes (UTF-8 con BOM), ordenados por fecha."""
    salida = io.StringIO()
    w = csv.writer(salida, lineterminator="\r\n")
    w.writerow(["fecha", "descripcion", "monto", "categoria", "subtipo"])
    for g in sorted(gastos, key=lambda g: str(g["fecha"])):
        w.writerow([str(g["fecha"])[:10], g.get("descripcion", ""), f'{float(g["monto"]):.2f}',
                    g.get("categoria", ""), g.get("subtipo") or ""])
    return b"\xef\xbb\xbf" + salida.getvalue().encode("utf-8")


def resumen_mensual(ingreso, gastos):
    """Un dict por mes con gastos (orden ascendente) con cifras y estado del motor."""
    fechas = [g["fecha"] for g in gastos]
    if isinstance(ingreso, list):  # ingreso variable: tambien cuentan los meses con solo ingresos
        fechas += [i["fecha"] for i in ingreso]
    meses = sorted({str(f)[:7] for f in fechas})
    filas = []
    for mes in meses:
        _, fin = motor.limites_periodo("mensual", mes + "-01")
        r = motor.analizar(ingreso, gastos, "mensual", fin)
        h = r["resumen"]
        filas.append({
            "mes": mes,
            "ingreso": h["ingreso"],
            "gasto_total": h["gasto_total"],
            "necesidades": h["g_necesidades"],
            "deseos": h["g_deseos"],
            "hormiga": h["g_hormiga"],
            "ahorro": h["g_ahorro"],
            "deuda": h["g_deuda"],
            "saldo": h["saldo"],
            "pct_consumido": h["pct_consumido"],
            "estado": r["estado"],
        })
    return filas


class _Pdf(FPDF):
    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(0, 8, _t(f"FinAI - Pagina {self.page_no()}"), align="C")


def _titulo_seccion(pdf, texto):
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*ACENTO)
    pdf.cell(0, 8, _t(texto), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*LINEA)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(2)
    pdf.set_text_color(*TINTA)


def _tabla(pdf, cabecera, filas, anchos, alineos):
    """Tabla simple con cabecera sobria y filas con linea fina."""
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*FONDO)
    pdf.set_text_color(*TINTA)
    for t, a, al in zip(cabecera, anchos, alineos):
        pdf.cell(a, 7, _t(t), fill=True, align=al)
    pdf.ln(7)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_draw_color(*LINEA)
    for fila in filas:
        if pdf.get_y() > pdf.h - 25:
            pdf.add_page()
        for t, a, al in zip(fila, anchos, alineos):
            txt = _t(t)
            while pdf.get_string_width(txt) > a - 2 and len(txt) > 1:
                txt = txt[:-2] + "."
            pdf.cell(a, 6.5, txt, align=al)
        pdf.ln(6.5)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + sum(anchos), pdf.get_y())


def reporte_pdf(ingreso, gastos, periodo, fecha_ref):
    """Genera el reporte financiero del periodo y lo devuelve en bytes."""
    r = motor.analizar(ingreso, gastos, periodo, fecha_ref)
    h = r["resumen"]
    pdf = _Pdf(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, 18)
    pdf.add_page()
    ancho = pdf.w - 36

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*TINTA)
    pdf.cell(0, 10, _t("FinAI · Reporte financiero"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*GRIS)
    nombre = "Semanal" if periodo == "semanal" else "Mensual"
    pdf.cell(0, 6, _t(f"Periodo evaluado ({nombre}): {h['inicio']} a {h['fin']}"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*ACENTO)
    pdf.set_line_width(0.6)
    pdf.line(pdf.l_margin, pdf.get_y() + 1, pdf.l_margin + ancho, pdf.get_y() + 1)
    pdf.set_line_width(0.2)
    pdf.ln(4)

    # Metricas
    _titulo_seccion(pdf, "Metricas del periodo")
    _tabla(pdf, ["Metrica", "Monto"], [
        ["Ingreso del periodo", _mxn(h["ingreso"])],
        ["Gasto total", _mxn(h["gasto_total"])],
        ["Saldo", _mxn(h["saldo"])],
        ["Saldo proyectado al cierre", _mxn(h["saldo_proyectado"])],
    ], [ancho * 0.6, ancho * 0.4], ["L", "R"])

    # Estado
    _titulo_seccion(pdf, "Estado")
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(*ACENTO)
    pdf.cell(0, 8, _t(r["estado"] or "Sin datos"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*TINTA)

    # Desglose
    _titulo_seccion(pdf, "Desglose por categoria")
    filas = [
        ["Necesidades", _mxn(h["g_necesidades"]), f'{h["pct_necesidades"]:.1f} %', "<= 50 %"],
        ["Deseos (incluye hormiga)", _mxn(h["g_deseos_total"]), f'{h["pct_deseos"]:.1f} %', "<= 30 %"],
        ["   de los cuales, hormiga", _mxn(h["g_hormiga"]), f'{h["pct_hormiga"]:.1f} %', "<= 10 %"],
        ["Ahorro", _mxn(h["g_ahorro"]), f'{h["tasa_ahorro"]:.1f} %', ">= 20 %"],
        ["Deuda", _mxn(h["g_deuda"]), f'{h["pct_deuda"]:.1f} %', "<= 35 %"],
    ]
    _tabla(pdf, ["Categoria", "Monto", "% del ingreso", "Referencia 50/30/20"], filas,
           [ancho * 0.38, ancho * 0.22, ancho * 0.18, ancho * 0.22], ["L", "R", "R", "R"])

    # Recomendaciones
    _titulo_seccion(pdf, "Recomendaciones")
    if not r["recomendaciones"]:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, _t("Sin recomendaciones para este periodo."), new_x="LMARGIN", new_y="NEXT")
    for rec in r["recomendaciones"]:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*ACENTO)
        pdf.multi_cell(0, 6, _t(f'{rec["regla"]} - {rec["nombre"]}'), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(*TINTA)
        pdf.multi_cell(0, 5.5, _t(rec["texto"]), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*GRIS)
        pdf.multi_cell(0, 5, _t(rec["justificacion"]), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
    pdf.set_text_color(*TINTA)

    # Gastos
    _titulo_seccion(pdf, "Gastos del periodo")
    ini, fin = motor.a_fecha(h["inicio"]), motor.a_fecha(h["fin"])
    del_periodo = sorted((g for g in gastos if ini <= motor.a_fecha(g["fecha"]) <= fin),
                         key=lambda g: str(g["fecha"]))
    if del_periodo:
        _tabla(pdf, ["Fecha", "Descripcion", "Categoria", "Monto"], [
            [str(g["fecha"])[:10], g.get("descripcion", ""), g.get("categoria", ""),
             _mxn(float(g["monto"]))] for g in del_periodo
        ], [ancho * 0.16, ancho * 0.44, ancho * 0.22, ancho * 0.18], ["L", "L", "L", "R"])
    else:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, _t("No hay gastos registrados en este periodo."), new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
