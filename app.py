"""
FinAI - interfaz web (Streamlit).
Ejecutar con:  streamlit run app.py
"""
import html
import os
import re
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from finai import datos, metas, motor, nlp, reportes
from finai.estilos import CSS, ESTADO_COLOR, ESTADOS, LINEAS, REGLA_COLOR

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
st.set_page_config(page_title="FinAI", page_icon=os.path.join(ASSETS, "favicon.png"), layout="wide",
                   initial_sidebar_state="auto")
st.markdown(CSS, unsafe_allow_html=True)

CATEGORIAS = motor.CATEGORIAS
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Logo: la "i" de FinAI es una estacion de transbordo sobre una linea (ver assets/LOGO.md)
with open(os.path.join(ASSETS, "logo-horizontal-oscuro.svg"), encoding="utf-8") as _f:
    LOGO_SVG = " ".join(_f.read().split())

ICONO_AVISO = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" '
               'd="M8 1.5 15 14H1L8 1.5Zm-.8 4.5v4h1.6V6H7.2Zm0 5.2v1.6h1.6v-1.6H7.2Z"/></svg>')


def ruta(nombres, actual, color_actual, etiqueta):
    """Linea con estaciones: las anteriores quedan recorridas y la actual se marca grande."""
    n = len(nombres)
    hecho = 80 * actual / (n - 1) if n > 1 else 0
    items = []
    for i, nom in enumerate(nombres):
        clase = "actual" if i == actual else ("pasada" if i < actual else "")
        extra = f' aria-current="step"' if i == actual else ""
        estilo = f' style="background:{color_actual}"' if i == actual else ""
        items.append(f'<li class="{clase}"{extra}><span class="pt"{estilo}></span><span class="nom">{nom}</span></li>')
    return (f'<div class="ruta-caja"><ol class="ruta" aria-label="{etiqueta}">' + "".join(items) + "</ol>"
            f'<span class="ruta-hecha" style="width:{hecho:.1f}%;background:{color_actual}" aria-hidden="true"></span></div>')


def h(texto):
    """Quita la sangria de cada linea para que Markdown no lo tome como bloque de codigo."""
    return "\n".join(linea.strip() for linea in texto.strip().splitlines())


def pinta(texto):
    st.markdown(h(texto), unsafe_allow_html=True)


NOMBRE_CAT = {"Deseos": "Gustos", "Gastos Hormiga": "Gastos hormiga", "Ahorro/Deudas": "Ahorro o deudas"}
ORIGEN_TXT = {"gemini": "IA (Gemini)", "cache": "IA (Gemini)", "diccionario": "Diccionario",
              "sin_coincidencia": "Revisar", "manual": "Tú"}


def dinero(x):
    signo = "−" if x < 0 else ""
    return f"{signo}${abs(x):,.2f}"


def fecha_larga(iso):
    d = motor.a_fecha(iso)
    return f"{d.day} de {MESES[d.month - 1]}"


def rango(inicio, fin):
    a, b = motor.a_fecha(inicio), motor.a_fecha(fin)
    if a.month == b.month:
        return f"{a.day} al {b.day} de {MESES[b.month - 1]} de {b.year}"
    return f"{fecha_larga(inicio)} al {fecha_larga(fin)} de {b.year}"


def guardar():
    datos.guardar(st.session_state.estado)


def cargar_ejemplo():
    """Carga una semana de ejemplo para conocer la app."""
    hoy = date.today()
    lunes = hoy - timedelta(days=hoy.weekday())
    ej = [(120, "Pasaje del metro", 0), (350, "Compra de la despensa", 1), (45, "Café en la cafetería", 1),
          (180, "Boletos del cine", 3), (60, "Papitas y refresco", 2), (200, "Aparté para mi alcancía", 2)]
    est_ = st.session_state.estado
    est_["ingreso"] = {"monto": 1500.0, "frecuencia": "semanal"}
    est_["gastos"] = []
    with st.spinner("Clasificando la semana de ejemplo…"):
        cl = nlp.clasificar_lote([d for _, d, _ in ej], st.session_state.get("usar_gemini", True))
    for m, d, off in ej:
        r = cl[d]
        est_["gastos"].append({"monto": m, "descripcion": d, "fecha": (lunes + timedelta(days=off)).isoformat(),
                               "categoria": r["categoria"], "subtipo": r["subtipo"], "origen": r["origen"]})
    st.session_state.pop("respaldo", None)
    st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
    guardar()
    st.rerun()


# ------------------------------------------------------------ estado persistente
if "estado" not in st.session_state:
    st.session_state.estado = datos.cargar()
estado = st.session_state.estado
estado.setdefault("metas", [])

# ------------------------------------------------------------ barra lateral (RF01)
with st.sidebar:
    pinta("""
    <div class="marca">
      <span class="marca-logo" translate="no">""" + LOGO_SVG + """</span>
      <span class="marca-sub">Asistente de gastos personales</span>
    </div>""")

    st.markdown('<p class="lateral-titulo">Tu ingreso</p>', unsafe_allow_html=True)
    ing = estado["ingreso"] or {"monto": 1500.0, "frecuencia": "semanal"}
    frecuencias = list(motor.DIAS_FRECUENCIA)
    monto = st.number_input("Monto (MXN)", min_value=0.0, max_value=10_000_000.0, value=float(ing["monto"]), step=100.0)
    frecuencia = st.selectbox("Frecuencia", frecuencias, index=frecuencias.index(ing["frecuencia"]),
                              format_func=str.capitalize)
    if st.button("Guardar ingreso", width="stretch", type="secondary" if estado["ingreso"] else "primary"):
        estado["ingreso"] = {"monto": monto, "frecuencia": frecuencia}
        guardar()
        st.toast("Ingreso guardado")

    st.markdown('<p class="lateral-titulo">Periodo a evaluar</p>', unsafe_allow_html=True)
    periodo = st.radio("Periodo", ["semanal", "mensual"], horizontal=True, format_func=str.capitalize,
                       label_visibility="collapsed")
    fecha_ref = st.date_input("Fecha de referencia", value=date.today(), format="DD/MM/YYYY")
    usar_gemini = st.toggle("Usar IA para entender mis gastos", value=True, key="usar_gemini",
                            help="Encendido: se envía a Google Gemini solo el texto del gasto (y el de las "
                                 "recomendaciones para redactarlas). Todas las cuentas las hace FinAI. "
                                 "Apagado, o sin llave/internet: se usa el diccionario local.")

    st.markdown('<p class="lateral-titulo">Datos</p>', unsafe_allow_html=True)
    if datos.solo_sesion():
        st.caption("Versión en línea: tus datos solo se guardan mientras tengas abierta esta página. "
                   "Descarga tu CSV en Historial si quieres conservarlos.")
    c_a = c_b = st
    if c_a.button("Cargar ejemplo", width="stretch", help="Reemplaza tus datos por una semana de muestra."):
        cargar_ejemplo()
    with st.popover("Borrar todos los gastos", width="stretch"):
        n_g = len(estado["gastos"])
        st.write(f"Se eliminarán tus {n_g} gasto(s) registrados. Esto no se puede deshacer.")
        st.download_button("Descargar respaldo (CSV) antes", reportes.exportar_csv(estado["gastos"]),
                           file_name=f"finai_respaldo_{date.today().isoformat()}.csv", mime="text/csv",
                           width="stretch", disabled=not n_g)
        if st.button("Sí, borrar todo", width="stretch", disabled=not n_g):
            estado["gastos"] = []
            st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
            guardar()
            st.rerun()

if not estado["ingreso"]:
    pinta("""
    <section class="vacio">
      <h1>Empieza por tu ingreso</h1>
      <p>Dime cuánto recibes y cada cuándo. Con eso FinAI compara tus gastos contra la regla 50/30/20.</p>
    </section>""")
    with st.form("ingreso_inicial", border=False):
        v1, v2, v3 = st.columns([1.2, 1.2, 1], vertical_alignment="bottom")
        m0 = v1.number_input("Monto (MXN)", min_value=0.0, value=1500.0, step=100.0)
        f0 = v2.selectbox("Frecuencia", list(motor.DIAS_FRECUENCIA), index=1, format_func=str.capitalize)
        if v3.form_submit_button("Guardar ingreso", type="primary", width="stretch") and m0 > 0:
            estado["ingreso"] = {"monto": m0, "frecuencia": f0}
            guardar()
            st.rerun()
    if st.button("Prefiero ver un ejemplo primero", type="tertiary"):
        cargar_ejemplo()
    st.stop()

# ------------------------------------------------------------ inferencia (RF04, RF05)
res = motor.analizar(estado["ingreso"], estado["gastos"], periodo, fecha_ref)
hch = res["resumen"]
est = res["estado"]
color = ESTADO_COLOR.get(est, "#009A44")
traza_estado = next((t for t in res["traza"] if t["regla"].startswith("E")), None)

# Frase corta de "vas bien / vas mal" para cada estado del motor
VEREDICTO = {"Saludable": "Vas bien", "Atención": "Vas bien, pero con cuidado",
             "Riesgo moderado": "Cuidado: estás gastando de más", "Riesgo alto": "Peligro: así no te va a alcanzar",
             "Crítico": "Ya gastaste más de lo que ganas"}
ingreso_p = hch["ingreso"]
dias_total = (motor.a_fecha(hch["fin"]) - motor.a_fecha(hch["inicio"])).days + 1
dias_rest = max(0, dias_total - hch["dias_transcurridos"])
nombre_periodo = "semana" if periodo == "semanal" else "mes"
faltan = (f"faltan {dias_rest} día{'s' if dias_rest != 1 else ''} para que acabe la {nombre_periodo}" if dias_rest
          else f"hoy termina la {nombre_periodo}")
if hch["saldo"] >= 0:
    frase = f"Te quedan <b>{dinero(hch['saldo'])}</b> de <b>{dinero(ingreso_p)}</b> · {faltan}."
else:
    frase = f"Ya gastaste <b>{dinero(-hch['saldo'])}</b> más de lo que tienes · {faltan}."

if hch["saldo"] > 0 and dias_rest:
    consejo = f"Para no pasarte, gasta máximo <b>{dinero(hch['saldo'] / dias_rest)}</b> al día lo que queda de la {nombre_periodo}."
elif hch["saldo"] <= 0:
    consejo = "Intenta no gastar más en esta " + nombre_periodo + ", salvo lo indispensable."
else:
    consejo = ""

pinta(f"""
<section class="estado">
  <div class="estado-cab">
    <h1>{VEREDICTO.get(est, est)}</h1>
    <p class="estado-periodo">{nombre_periodo.capitalize()} del {rango(hch['inicio'], hch['fin'])}</p>
  </div>
  <p class="estado-frase">{frase}</p>
  {f'<p class="estado-diag">{consejo}</p>' if consejo else ''}
  {ruta(ESTADOS, ESTADOS.index(est) if est in ESTADOS else 0, color, "Semáforo de tus finanzas")}
</section>""")

# ------------------------------------------------------------ cifras (RF07)
gastado = hch["gasto_total"] - hch["g_ahorro"]
nota_gastado = (f"y además guardaste {dinero(hch['g_ahorro'])}" if hch["g_ahorro"] > 0
                else f"{hch['n_gastos']} gasto(s) registrados")
ritmo = hch["gasto_total"] / hch["dias_transcurridos"]
proy = hch["saldo_proyectado"]
if hch["dias_transcurridos"] < 3:
    nota_proy = "cálculo inicial: aún van pocos días"
elif proy < 0:
    nota_proy = f"a este ritmo ({dinero(ritmo)} al día) te faltarían {dinero(-proy)}"
else:
    nota_proy = f"a este ritmo ({dinero(ritmo)} al día) te sobrarían {dinero(proy)}"
saldo_cls = "neg" if hch["saldo"] < 0 else ""
proy_cls = "neg" if proy < 0 else ""
pinta(f"""
<section class="cifras">
  <div class="cifra"><span class="cifra-et">Tu ingreso de la {nombre_periodo}</span><span class="cifra-val">{dinero(ingreso_p)}</span>
  <span class="cifra-nota">ganas {dinero(float(estado['ingreso']['monto']))} {estado['ingreso']['frecuencia'].replace('semanal', 'a la semana').replace('quincenal', 'a la quincena').replace('mensual', 'al mes')}</span></div>
  <div class="cifra"><span class="cifra-et">Gastado</span><span class="cifra-val">{dinero(gastado)}</span>
  <span class="cifra-nota">{nota_gastado}</span></div>
  <div class="cifra"><span class="cifra-et">Te queda</span><span class="cifra-val {saldo_cls}">{dinero(hch['saldo'])}</span>
  <span class="cifra-nota">ingreso − gastos − lo guardado</span></div>
  <div class="cifra"><span class="cifra-et">Si sigues así, al final</span><span class="cifra-val {proy_cls}">{dinero(proy)}</span>
  <span class="cifra-nota">{nota_proy}</span></div>
</section>""")


# ------------------------------------------------------------ registro rapido (RF02, RF03)
def registrar_gasto(g_monto, g_desc, g_fecha):
    with st.spinner("Entendiendo tu gasto…" if usar_gemini else "Guardando…"):
        r = nlp.clasificar(g_desc, usar_gemini)
    estado["gastos"].append({"monto": g_monto, "descripcion": g_desc.strip(), "fecha": g_fecha.isoformat(),
                             "categoria": r["categoria"], "subtipo": r["subtipo"], "origen": r["origen"]})
    st.session_state.pop("respaldo", None)
    st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
    guardar()
    st.session_state.aviso = {"monto": g_monto, "desc": g_desc.strip(), "cat": r["categoria"], "origen": r["origen"]}


def sacar_monto(texto):
    """Busca el monto dentro del texto: «$45», «45 pesos» o el último número suelto (sin tomar años como 2026)."""
    m = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:pesos|mxn)\b", texto, re.I)
    if not m:
        sueltos = [s for s in re.finditer(r"(?<![\d/])(\d+(?:\.\d{1,2})?)(?![\d/])", texto)
                   if not re.fullmatch(r"(19|20)\d\d", s.group(1))]
        m = sueltos[-1] if sueltos else None
    if not m:
        return 0.0, texto
    return float(next(x for x in m.groups() if x)), (texto[:m.start()] + texto[m.end():]).strip(" ,-") or texto


@st.dialog("Registrar un gasto")
def dialogo_gasto():
    with st.form("nuevo_gasto", border=False):
        g_desc = st.text_input("¿En qué gastaste y cuánto?", placeholder="Ej. tacos con mis amigos $85…")
        st.caption("Escribe el monto dentro del texto, o ponlo abajo.")
        c1, c2 = st.columns(2)
        g_monto = c1.number_input("Monto (MXN)", min_value=0.0, max_value=1_000_000.0, step=10.0)
        g_fecha = c2.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
        if st.form_submit_button("Guardar gasto", type="primary", width="stretch"):
            desc = g_desc
            if g_monto <= 0:
                g_monto, desc = sacar_monto(g_desc)
            if g_monto > 0 and desc.strip():
                registrar_gasto(g_monto, desc, g_fecha)
                st.rerun()
            else:
                st.warning("Escribe en qué gastaste y cuánto, por ejemplo: «pasaje $12».")


r1, r2 = st.columns([1, 2.2], vertical_alignment="center")
if r1.button("Registrar un gasto", type="primary", icon=":material/add:", width="stretch"):
    dialogo_gasto()
r2.caption("Escribe como hablas: «café y pan $38». FinAI lo acomoda solo en su categoría.")

av = st.session_state.pop("aviso", None)
if isinstance(av, dict):
    revisar = (" No lo reconocí: si la categoría está mal, cámbiala en <b>Mis gastos</b>."
               if av["origen"] == "sin_coincidencia" else "")
    quien = {"gemini": "la IA", "cache": "la IA", "diccionario": "el diccionario"}.get(av["origen"], "")
    pinta(f"""
    <div class="registro-ok" role="status" aria-live="polite">
      <span class="linea-badge" style="background:{LINEAS.get(av['cat'] if av['cat'] != 'Ahorro/Deudas' else 'Ahorro', '#16161A')}" aria-hidden="true"></span>
      <span>Listo: <b class="num">{dinero(av['monto'])}</b> «{html.escape(av['desc'])}» quedó en <b>{NOMBRE_CAT.get(av['cat'], av['cat'])}</b>{f' (lo acomodó {quien})' if quien else ''}.{revisar}</span>
    </div>""")

# ------------------------------------------------------------ pestañas
t_resumen, t_mov, t_metas, t_hist = st.tabs([
    ":material/insights: Resumen", f":material/receipt_long: Mis gastos ({len(estado['gastos'])})",
    f":material/savings: Metas ({len(estado['metas'])})", ":material/bar_chart: Historial"])

# ---------------- Resumen: desglose 50/30/20 + recomendaciones (RF06)
with t_resumen:
    col_a, col_b = st.columns([1, 1.25], gap="large")

    filas = [
        ("Necesidades", "Necesidades", hch["g_necesidades"], hch["pct_necesidades"], 50, "max", "R5",
         "renta, comida, pasajes, escuela, medicinas"),
        ("Gustos y antojos", "Deseos", hch["g_deseos_total"], hch["pct_deseos"], 30, "max", "R3",
         "salidas, ropa, suscripciones y antojos"),
        ("de eso, gastos hormiga", "Gastos Hormiga", hch["g_hormiga"], hch["pct_hormiga"], 10, "max", "R2",
         "compritas diarias: café, dulces, refresco"),
        ("Ahorro", "Ahorro", hch["g_ahorro"], hch["tasa_ahorro"], 10, "min", "R4", "lo que guardas"),
        ("Pagos de deudas", "Deudas", hch["g_deuda"], hch["pct_deuda"], 35, "max", "R6",
         "abonos de Coppel, tarjeta o préstamos"),
    ]
    bloques = []
    for nombre, linea, monto_c, p, ref, tipo, regla, guia in filas:
        fuera = p > ref if tipo == "max" else p < ref
        col = LINEAS[linea]
        pos = min(p, 100)
        tope = ingreso_p * ref / 100
        palabra = "máximo" if tipo == "max" else "mínimo"
        if fuera and tipo == "max":
            estado_txt = f'<span class="aviso">{ICONO_AVISO}te pasaste {dinero(monto_c - tope)}</span>'
        elif fuera:
            estado_txt = f'<span class="aviso">{ICONO_AVISO}te faltan {dinero(tope - monto_c)}</span>'
        else:
            estado_txt = '<span class="aviso bien">vas bien</span>'
        bloques.append(f"""
        <div class="linea {'fuera' if fuera else ''}{' anidada' if regla == 'R2' else ''}">
          <div class="linea-cab"><span class="linea-badge" style="background:{col}" aria-hidden="true"></span>
          <span class="linea-nom">{nombre}</span><span class="linea-pct">{dinero(monto_c)}</span></div>
          <div class="linea-via" role="img" aria-label="{nombre}: {dinero(monto_c)} de {dinero(tope)} {palabra}">
            <div class="linea-relleno" style="width:{pos:.2f}%;background:{col}"></div>
            <span class="linea-limite" style="left:{ref}%"></span>
            <span class="linea-tren" style="left:{pos:.2f}%;background:{col}"></span>
          </div>
          <div class="linea-pie"><span>{estado_txt}</span><span>{palabra} {dinero(tope)} ({ref}&nbsp;%)</span></div>
          <p class="linea-guia">{guia}</p>
        </div>""")
    with col_a:
        pinta('<h3 class="sub">¿En qué se va tu dinero?</h3>')
        st.caption("Cada línea es un tipo de gasto. El círculo blanco marca hasta dónde se recomienda llegar.")
        pinta('<div class="lineas">' + "".join(bloques) + "</div>")

    with col_b:
        pinta('<h3 class="sub">Qué te recomiendo</h3>')
        if not res["recomendaciones"]:
            pinta('<p class="tenue">Todavía no hay recomendaciones para este periodo.</p>')
        reglas_kb = {r["id"]: r for r in motor.cargar_reglas()}
        medidas = {"R1": (hch["gasto_total"], hch["pct_consumido"], 100, "máximo"),
                   "R2": (hch["g_hormiga"], hch["pct_hormiga"], 10, "máximo"),
                   "R3": (hch["g_deseos_total"], hch["pct_deseos"], 30, "máximo"),
                   "R4": (hch["g_ahorro"], hch["tasa_ahorro"], 10, "mínimo"),
                   "R5": (hch["g_necesidades"], hch["pct_necesidades"], 50, "máximo"),
                   "R6": (hch["g_deuda"], hch["pct_deuda"], 35, "máximo")}
        with st.spinner("Preparando tus consejos…"):
            textos = [nlp.redactar(rec["texto"], usar_gemini) for rec in res["recomendaciones"]]
        for rec, texto in zip(res["recomendaciones"], textos):
            kb = reglas_kb.get(rec["regla"], {})
            med = medidas.get(rec["regla"])
            dato = (f'<p class="dato">Llevas <b class="num">{dinero(med[0])}</b> ({med[1]:.1f}&nbsp;%) · '
                    f'{med[3]} recomendado <b class="num">{dinero(ingreso_p * med[2] / 100)}</b> ({med[2]}&nbsp;%)</p>'
                    if med else "")
            etiqueta_ia = '<span class="tag-ia">Redactado con IA</span>' if texto != rec["texto"] else ""
            fondo, _ = REGLA_COLOR.get(rec["regla"], ("#16161A", "#FFFFFF"))
            umbral = kb.get("umbral", "ninguna regla de alerta se activa")
            pinta(f"""
            <article class="aviso-r" style="border-left-color:{fondo}">
              <h4>{html.escape(rec['nombre'])}</h4>
              {dato}
              <p class="consejo">{html.escape(texto)} {etiqueta_ia}</p>
              <p class="porque"><b>¿Por qué?</b> {html.escape(rec['justificacion'])}</p>
              <p class="cuando">Regla {rec['regla']} · se activa cuando {html.escape(umbral[0].lower() + umbral[1:])}</p>
            </article>""")

    # Trazabilidad del sistema experto: visible a un clic, sin estorbar al usuario
    with st.expander("¿Cómo llegó FinAI a esto? (reglas del sistema)", icon=":material/account_tree:"):
        cadena = "".join(
            f'<span class="cadena-r" style="background:{REGLA_COLOR.get(t["regla"], ("#16161A", "#FFFFFF"))[0]};'
            f'color:{REGLA_COLOR.get(t["regla"], ("#16161A", "#FFFFFF"))[1]}">{t["regla"]}</span>'
            f'<span class="cadena-n">{html.escape(t["nombre"])}</span><span class="cadena-f" aria-hidden="true">→</span>'
            for t in res["traza"] if t["regla"].startswith("R"))
        pinta(f"""
        <div class="cadena" aria-label="Reglas que se activaron y estado al que llevan">
          {cadena or '<span class="tenue">ninguna alerta</span><span class="cadena-f" aria-hidden="true">→</span>'}
          <span class="cadena-est" style="border-color:{color}">{traza_estado['regla'] + ' · ' if traza_estado else ''}{est}</span>
        </div>""")
        st.caption("FinAI usa un motor de reglas con encadenamiento hacia adelante. Los límites vienen de la "
                   "regla 50/30/20 y de las guías de CONDUSEF. Estas son las reglas que se activaron, en orden:")
        st.dataframe(pd.DataFrame(res["traza"]).rename(columns={"regla": "Regla", "nombre": "Nombre",
                                                                "justificacion": "Justificación"}),
                     hide_index=True, width="stretch")


# ---------------- Movimientos: tabla editable
with t_mov:
    if not estado["gastos"]:
        pinta('<p class="tenue">Aún no registras gastos. Usa el botón «Registrar un gasto», arriba.</p>')
        if st.button("Cargar una semana de ejemplo", key="ej_mov"):
            cargar_ejemplo()
    else:
        if st.session_state.get("respaldo") is not None:
            u1, u2 = st.columns([4, 1], vertical_alignment="center")
            u1.info(f"Eliminaste {st.session_state.get('n_borrados', 1)} gasto(s).")
            if u2.button("Deshacer", width="stretch"):
                estado["gastos"] = st.session_state.pop("respaldo")
                st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
                guardar()
                st.rerun()
        # Lista en tarjetas: se lee bien en celular y no se sale de la pantalla
        ordenados = sorted(estado["gastos"], key=lambda g: str(g["fecha"]), reverse=True)
        tarjetas = []
        for g in ordenados[:30]:
            cat = g.get("categoria", "")
            linea_c = ("Ahorro" if g.get("subtipo") != "deuda" else "Deudas") if cat == "Ahorro/Deudas" else cat
            quien = {"gemini": "acomodado por IA", "cache": "acomodado por IA", "manual": "corregido por ti",
                     "sin_coincidencia": "revisa la categoría"}.get(g.get("origen"), "")
            tarjetas.append(f"""
            <li class="mov"><span class="linea-badge" style="background:{LINEAS.get(linea_c, '#16161A')}" aria-hidden="true"></span>
              <span class="mov-txt"><b>{html.escape(str(g.get('descripcion', '')))}</b>
              <span>{fecha_larga(g['fecha'])} · {NOMBRE_CAT.get(cat, cat)}{' · ' + quien if quien else ''}</span></span>
              <span class="mov-monto num">{dinero(float(g['monto']))}</span></li>""")
        pinta('<ul class="movs">' + "".join(tarjetas) + "</ul>")
        if len(ordenados) > 30:
            st.caption(f"Se muestran los 30 más recientes de {len(ordenados)}. Todos están en la tabla de abajo.")

        tabla_exp = st.expander("Corregir o borrar gastos", icon=":material/edit:")
        tabla_exp.caption("¿Algo quedó en la categoría equivocada? Cámbialo aquí y la columna «Clasificó» dirá «Tú». "
                          "Para borrar, marca la casilla de la fila y toca el ícono de basura.")
        df = pd.DataFrame(estado["gastos"])
        if "origen" not in df:
            df["origen"] = None
        df["subtipo"] = df["subtipo"].map(lambda x: x if x in ("ahorro", "deuda") else "—")
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        df = df[["fecha", "descripcion", "monto", "categoria", "subtipo", "origen"]].sort_values(
            "fecha", ascending=False, kind="stable").reset_index(drop=True)
        origen_raw = list(df["origen"])
        cat_original = list(df["categoria"])
        df["origen"] = df["origen"].map(lambda o: ORIGEN_TXT.get(o, "—"))
        editado = tabla_exp.data_editor(
            df, hide_index=True, key=f"tabla_{st.session_state.get('ver_tabla', 0)}", num_rows="dynamic",
            width="stretch",
            column_config={
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
                "descripcion": st.column_config.TextColumn("Descripción", required=True),
                "monto": st.column_config.NumberColumn("Monto", format="dollar", min_value=0.01, max_value=1_000_000, required=True),
                "categoria": st.column_config.SelectboxColumn("Categoría", options=CATEGORIAS, required=True),
                "subtipo": st.column_config.SelectboxColumn("Subtipo", options=["—", "ahorro", "deuda"], help="Solo para Ahorro/Deudas"),
                "origen": st.column_config.TextColumn("Clasificó", disabled=True,
                                                      help="Quién eligió la categoría: la IA, el diccionario local o tú."),
            })
        nuevos = []
        for idx, r in editado.iterrows():
            if pd.isna(r.get("monto")) or not r.get("descripcion") or pd.isna(r.get("fecha")):
                continue
            sub = r.get("subtipo") if r.get("subtipo") in ("ahorro", "deuda") else None
            cat = r["categoria"] or "Deseos"
            if isinstance(idx, int) and 0 <= idx < len(origen_raw) and cat == cat_original[idx]:
                origen = origen_raw[idx]
            else:
                origen = "manual"
            nuevos.append({"monto": float(r["monto"]), "descripcion": str(r["descripcion"]),
                           "fecha": pd.Timestamp(r["fecha"]).date().isoformat(), "categoria": cat,
                           "subtipo": sub if cat == "Ahorro/Deudas" else None, "origen": origen})
        viejos = [{k: g.get(k) for k in ("monto", "descripcion", "fecha", "categoria", "subtipo")}
                  for g in estado["gastos"]]
        for g in viejos:
            g["monto"] = float(g["monto"])
        clave_orden = lambda g: (g["fecha"], g["descripcion"], g["monto"])
        sin_origen = lambda lista: sorted(({k: g[k] for k in g if k != "origen"} for g in lista), key=clave_orden)
        if sin_origen(nuevos) != sin_origen(viejos):
            if len(nuevos) < len(viejos):
                st.session_state.respaldo = [dict(g) for g in estado["gastos"]]
                st.session_state.n_borrados = len(viejos) - len(nuevos)
            estado["gastos"] = nuevos
            st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
            guardar()
            st.rerun()


# ---------------- Metas gamificadas: cada meta es una linea de cinco estaciones
with t_metas:
    col_f, col_l = st.columns([1, 2.2], gap="large")
    with col_f:
        pinta('<h3 class="sub">Nueva meta</h3>')
        with st.form("nueva_meta", clear_on_submit=True, border=False):
            m_nombre = st.text_input("Nombre", placeholder="Ej. Laptop para la escuela…")
            m_monto = st.number_input("Monto objetivo (MXN)", min_value=0.0, step=100.0)
            m_limite = st.date_input("Fecha límite (opcional)", value=None, format="DD/MM/YYYY")
            if st.form_submit_button("Crear meta", type="primary", width="stretch"):
                if m_nombre.strip() and m_monto > 0:
                    estado["metas"].append(metas.nueva_meta(
                        m_nombre.strip(), m_monto, m_limite.isoformat() if m_limite else None))
                    guardar()
                    st.rerun()
                else:
                    st.warning("Ponle nombre y un monto mayor a cero.")
        st.caption("El avance cuenta los gastos registrados como Ahorro (no deudas) desde que creas la meta.")

    with col_l:
        if not estado["metas"]:
            pinta('<p class="tenue">Todavía no tienes metas. Crea una y cada ahorro que registres la hará crecer.</p>')
        for meta in list(estado["metas"]):
            pg = metas.progreso(meta, estado["gastos"])
            insignias = "".join(
                f'<span class="insignia {"si" if i["obtenida"] else ""}" title="{html.escape(i["descripcion"])}">'
                f'{"Obtenida: " if i["obtenida"] else ""}{html.escape(i["nombre"])}</span>' for i in pg["insignias"])
            sugerido = (f"<span>Aparta {dinero(pg['ahorro_sugerido_semanal'])} por semana para llegar a tiempo.</span>"
                        if pg.get("ahorro_sugerido_semanal") else "")
            limite = f" · fecha límite {fecha_larga(meta['fecha_limite'])}" if meta.get("fecha_limite") else ""
            nivel_color = LINEAS["Ahorro"]
            pinta(f"""
            <div class="meta">
              <div class="meta-cab"><h4>{html.escape(meta['nombre'])}</h4>
              <span class="num"><b>{dinero(pg['ahorrado'])}</b> de {dinero(float(meta['monto']))} · {pg['pct']:.0f}&nbsp;%</span></div>
              <p class="meta-falta">{'¡Meta cumplida!' if pg['completada'] else f"Te faltan <b class='num'>{dinero(pg['falta'])}</b>"}</p>
              {ruta(list(metas.NIVELES), pg['nivel'] - 1, nivel_color, "Avance de la meta")}
              <div class="meta-datos"><span>Ahorrado desde el {fecha_larga(meta['creada'])}{limite}</span>
              <span>Racha: {pg['racha_semanas']} semana(s) seguidas ahorrando</span>{sugerido}</div>
              <div class="insignias">{insignias}</div>
            </div>""")
            with st.popover(f"Eliminar meta «{meta['nombre']}»"):
                st.write("Se eliminará la meta; tus gastos y ahorros registrados no cambian.")
                if st.button("Sí, eliminar", key="del_" + meta["id"]):
                    estado["metas"] = [m for m in estado["metas"] if m["id"] != meta["id"]]
                    guardar()
                    st.rerun()

# ---------------- Historial y reportes
with t_hist:
    meses = reportes.resumen_mensual(estado["ingreso"], estado["gastos"])
    if not meses:
        pinta('<p class="tenue">El historial aparece cuando registras gastos.</p>')
        if st.button("Cargar una semana de ejemplo", key="ej_hist"):
            cargar_ejemplo()
    else:
        pinta('<h3 class="sub">Gasto por mes y categoría</h3>')
        largo = []
        for m in meses:
            a, mm = m["mes"].split("-")
            etiqueta = f"{MESES_CORTOS[int(mm) - 1]} {a[2:]}"
            for cat, clave in (("Necesidades", "necesidades"), ("Gustos", "deseos"),
                               ("Gastos hormiga", "hormiga"), ("Ahorro", "ahorro"), ("Deudas", "deuda")):
                largo.append({"Mes": etiqueta, "orden": m["mes"], "Categoría": cat, "Monto": m[clave]})
        dfl = pd.DataFrame(largo)
        ingresos = pd.DataFrame([{"Mes": r["Mes"], "Ingreso": m["ingreso"]}
                                 for r, m in zip(dfl.drop_duplicates("Mes").to_dict("records"), meses)])
        orden_meses = list(dict.fromkeys(dfl.sort_values("orden")["Mes"]))
        barras = alt.Chart(dfl).mark_bar(size=34, stroke="#16161A", strokeWidth=0.6).encode(
            x=alt.X("Mes:N", sort=orden_meses, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("sum(Monto):Q", title="MXN", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("Categoría:N",
                            scale=alt.Scale(domain=["Necesidades", "Gustos", "Gastos hormiga", "Ahorro", "Deudas"],
                                            range=[LINEAS["Necesidades"], LINEAS["Deseos"], LINEAS["Gastos Hormiga"],
                                                   LINEAS["Ahorro"], LINEAS["Deudas"]]),
                            legend=alt.Legend(orient="bottom", title=None, columns=3, labelLimit=0)),
            order=alt.Order("Categoría:N"),
            tooltip=["Mes", "Categoría", alt.Tooltip("Monto:Q", format="$,.2f")])
        linea = alt.Chart(ingresos).mark_point(shape="circle", filled=True, fill="#FFFFFF", stroke="#16161A",
                                               strokeWidth=4, size=240, opacity=1).encode(
            x=alt.X("Mes:N", sort=orden_meses), y="Ingreso:Q",
            tooltip=[alt.Tooltip("Ingreso:Q", format="$,.2f")])
        grafica = (barras + linea).properties(height=300).configure(background="transparent").configure_view(
            stroke=None).configure_axis(labelFont="DM Mono", labelFontSize=12, titleFont="Outfit", labelColor="#45454D",
                                        titleColor="#45454D", gridColor="#E4E4E0", domainColor="#BDBDB7",
                                        tickColor="#BDBDB7").configure_legend(labelFont="Outfit", labelFontSize=13,
                                                                              symbolType="square", symbolSize=140,
                                                                              labelColor="#16161A")
        st.altair_chart(grafica, width="stretch")
        conv = {"semanal": "semanal × 30 ÷ 7", "quincenal": "quincenal × 2", "mensual": "mensual"}.get(
            estado["ingreso"]["frecuencia"], "")
        st.caption(f"El círculo blanco es tu ingreso del mes (tu ingreso {conv}). Si la barra lo pasa, gastaste de más. "
                   "El mes en curso todavía no está completo.")

        tabla = pd.DataFrame([{
            "Mes": f"{MESES[int(m['mes'][5:]) - 1].capitalize()} {m['mes'][:4]}", "Ingreso del mes": m["ingreso"],
            "Gastado": m["gasto_total"], "Saldo": m["saldo"], "% consumido": m["pct_consumido"],
            "Estado": m["estado"]} for m in meses])
        st.dataframe(tabla, hide_index=True, width="stretch", column_config={
            "Ingreso del mes": st.column_config.NumberColumn(format="dollar", help="Tu ingreso convertido a un mes completo."),
            "Gastado": st.column_config.NumberColumn(format="dollar"),
            "Saldo": st.column_config.NumberColumn(format="dollar"),
            "% consumido": st.column_config.NumberColumn(format="%.1f %%")})

    pinta('<h3 class="sub">Descargar reportes</h3>')
    d1, d2, _ = st.columns([1, 1, 2])
    d1.download_button("Descargar gastos (CSV)", reportes.exportar_csv(estado["gastos"]),
                       file_name=f"finai_gastos_{date.today().isoformat()}.csv", mime="text/csv", width="stretch",
                       disabled=not estado["gastos"])
    try:
        pdf = reportes.reporte_pdf(estado["ingreso"], estado["gastos"], periodo, fecha_ref)
        d2.download_button("Descargar reporte (PDF)", pdf, file_name=f"finai_reporte_{hch['inicio']}.pdf",
                           mime="application/pdf", width="stretch")
    except ImportError:
        d2.caption("Instala fpdf2 para exportar PDF.")
