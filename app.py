"""
FinAI - interfaz web (Streamlit).
Ejecutar con:  streamlit run app.py
"""
import html
import re
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from finai import datos, metas, motor, nlp, reportes
from finai.estilos import CSS, ESTADO_COLOR, ESTADOS, LINEAS, REGLA_COLOR

st.set_page_config(page_title="FinAI", page_icon=":material/directions_subway:", layout="wide", initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

CATEGORIAS = motor.CATEGORIAS
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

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
    cl = nlp.clasificar_lote([d for _, d, _ in ej], st.session_state.get("usar_gemini", True))
    for m, d, off in ej:
        r = cl[d]
        est_["gastos"].append({"monto": m, "descripcion": d, "fecha": (lunes + timedelta(days=off)).isoformat(),
                               "categoria": r["categoria"], "subtipo": r["subtipo"]})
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
      <span class="marca-logo" aria-hidden="true"><svg viewBox="0 0 40 40"><path d="M11 27 L20 18 L29 13" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/><circle cx="11" cy="27" r="4.5" fill="#fff"/><circle cx="29" cy="13" r="4.5" fill="#fff"/><circle cx="20" cy="18" r="2.6" fill="#B0136E"/></svg></span>
      <span class="marca-txt"><span class="marca-nombre" translate="no">FinAI</span>
      <span class="marca-sub">Asistente de gastos personales</span></span>
    </div>""")

    st.markdown('<p class="lateral-titulo">Tu ingreso</p>', unsafe_allow_html=True)
    ing = estado["ingreso"] or {"monto": 1500.0, "frecuencia": "semanal"}
    frecuencias = list(motor.DIAS_FRECUENCIA)
    monto = st.number_input("Monto (MXN)", min_value=0.0, value=float(ing["monto"]), step=100.0)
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
    usar_gemini = st.toggle("Clasificar con IA (Gemini)", value=True, key="usar_gemini",
                            help="Encendido: se envía a Google Gemini solo el texto del gasto (y el de las "
                                 "recomendaciones para redactarlas). Todas las cuentas las hace FinAI. "
                                 "Apagado, o sin llave/internet: se usa el diccionario local.")

    st.markdown('<p class="lateral-titulo">Datos</p>', unsafe_allow_html=True)
    c_a = c_b = st
    if c_a.button("Cargar ejemplo", width="stretch"):
        cargar_ejemplo()
    with st.popover("Borrar todos los gastos", width="stretch"):
        st.write("Se eliminarán todos tus gastos registrados. No se puede deshacer.")
        if st.button("Sí, borrar todo", width="stretch"):
            estado["gastos"] = []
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
nombres_alerta = [a["nombre"] for a in res["alertas"]]

if nombres_alerta:
    diagnostico = "Puntos a revisar: " + ", ".join(n.lower() for n in nombres_alerta) + "."
else:
    diagnostico = "Tus gastos están dentro de los límites recomendados."

if hch["saldo"] >= 0:
    frase = f"Te quedan <b>{dinero(hch['saldo'])}</b> de <b>{dinero(hch['ingreso'])}</b> de este periodo."
else:
    frase = f"Llevas <b>{dinero(-hch['saldo'])}</b> gastados de más en este periodo."

dias_total = (motor.a_fecha(hch["fin"]) - motor.a_fecha(hch["inicio"])).days + 1
pinta(f"""
<section class="estado">
  <div class="estado-cab">
    <h1>{est}</h1>
    <p class="estado-periodo">{"Semana" if periodo == "semanal" else "Mes"} del {rango(hch['inicio'], hch['fin'])} · día {hch['dias_transcurridos']} de {dias_total}</p>
  </div>
  <p class="estado-frase">{frase}</p>
  <p class="estado-diag">{html.escape(diagnostico)}</p>
  {ruta(ESTADOS, ESTADOS.index(est) if est in ESTADOS else 0, color, "Estado financiero del periodo")}
</section>""")

# ------------------------------------------------------------ cifras (RF07)
gastado = hch["gasto_total"] - hch["g_ahorro"]
nota_gastado = (f"además apartaste {dinero(hch['g_ahorro'])} para ahorrar" if hch["g_ahorro"] > 0
                else f"{hch['n_gastos']} movimiento(s)")
ritmo = hch["gasto_total"] / hch["dias_transcurridos"]
nota_proy = f"si sigues a {dinero(ritmo)} por día los {dias_total} días"
saldo_cls = "neg" if hch["saldo"] < 0 else ""
proy_cls = "neg" if hch["saldo_proyectado"] < 0 else ""
pinta(f"""
<section class="cifras">
  <div class="cifra"><span class="cifra-et">Ingreso del periodo</span><span class="cifra-val">{dinero(hch['ingreso'])}</span>
  <span class="cifra-nota">{estado['ingreso']['frecuencia']}: {dinero(float(estado['ingreso']['monto']))}</span></div>
  <div class="cifra"><span class="cifra-et">Gastado</span><span class="cifra-val">{dinero(gastado)}</span>
  <span class="cifra-nota">{nota_gastado}</span></div>
  <div class="cifra"><span class="cifra-et">Saldo</span><span class="cifra-val {saldo_cls}">{dinero(hch['saldo'])}</span>
  <span class="cifra-nota">{hch['pct_consumido']:.0f}&nbsp;% del ingreso ya usado</span></div>
  <div class="cifra"><span class="cifra-et">Saldo proyectado al cierre</span><span class="cifra-val {proy_cls}">{dinero(hch['saldo_proyectado'])}</span>
  <span class="cifra-nota">{nota_proy}</span></div>
</section>""")


# ------------------------------------------------------------ registro rapido (RF02, RF03)
def registrar_gasto(g_monto, g_desc, g_fecha):
    r = nlp.clasificar(g_desc, usar_gemini)
    estado["gastos"].append({"monto": g_monto, "descripcion": g_desc.strip(), "fecha": g_fecha.isoformat(),
                             "categoria": r["categoria"], "subtipo": r["subtipo"]})
    guardar()
    origen = {"gemini": "Gemini", "cache": "caché", "diccionario": "diccionario local",
              "sin_coincidencia": "sin coincidencia"}.get(r["origen"], r["origen"])
    aviso = ". No encontré una palabra conocida: revísalo en Movimientos" if r["origen"] == "sin_coincidencia" else ""
    st.session_state.aviso = f"Registrado como {r['categoria']} ({origen}){aviso}."


pinta('<h2 class="seccion">Registrar un gasto</h2>')
with st.form("nuevo_gasto", clear_on_submit=True, border=False):
    c1, c2, c3, c4 = st.columns([1.1, 3.4, 1.2, 0.9], vertical_alignment="bottom")
    g_monto = c1.number_input("Monto (MXN)", min_value=0.0, step=10.0,
                              help="Puedes dejarlo en 0 y escribir el monto en la descripción, por ejemplo: café $45")
    g_desc = c2.text_input("¿En qué gastaste?", placeholder="Ej. café y papas en la esquina $45…")
    g_fecha = c3.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
    if c4.form_submit_button("Agregar gasto", width="stretch", type="primary"):
        if g_monto <= 0:
            m = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:pesos|mxn)\b", g_desc, re.I)
            if not m:
                sueltos = list(re.finditer(r"(?<![\d/])(\d+(?:\.\d{1,2})?)(?![\d/])", g_desc))
                m = sueltos[-1] if sueltos else None
            if m:
                g_monto = float(next(x for x in m.groups() if x))
                g_desc = (g_desc[:m.start()] + g_desc[m.end():]).strip(" ,-") or g_desc
        if g_monto > 0 and g_desc.strip():
            registrar_gasto(g_monto, g_desc, g_fecha)
            st.rerun()
        else:
            st.warning("Escribe en qué gastaste y cuánto (en el campo Monto o dentro del texto, ej. $45).")
if st.session_state.get("aviso"):
    st.toast(st.session_state.pop("aviso"))

# ------------------------------------------------------------ pestañas
t_resumen, t_mov, t_metas, t_hist = st.tabs(["Diagnóstico", "Movimientos", "Metas de ahorro", "Historial y reportes"])

# ---------------- Diagnóstico: desglose 50/30/20 + recomendaciones (RF06)
with t_resumen:
    col_a, col_b = st.columns([1, 1.25], gap="large")

    filas = [
        ("Necesidades", "Necesidades", hch["g_necesidades"], hch["pct_necesidades"], 50, "max", "R5"),
        ("Deseos y hormiga", "Deseos", hch["g_deseos_total"], hch["pct_deseos"], 30, "max", "R3"),
        ("de ello, gastos hormiga", "Gastos Hormiga", hch["g_hormiga"], hch["pct_hormiga"], 10, "max", "R2"),
        ("Ahorro", "Ahorro", hch["g_ahorro"], hch["tasa_ahorro"], 10, "min", "R4"),
        ("Pago de deudas", "Deudas", hch["g_deuda"], hch["pct_deuda"], 35, "max", "R6"),
    ]
    guias = {"R5": "renta, comida, transporte", "R3": "gustos, salidas, antojos", "R2": "compras chiquitas diarias",
             "R4": "lo que apartas", "R6": "tarjetas y préstamos"}
    bloques = []
    for nombre, linea, monto_c, p, ref, tipo, regla in filas:
        fuera = p > ref if tipo == "max" else p < ref
        col = LINEAS[linea]
        pos = min(p, 100)
        simbolo = "máx." if tipo == "max" else "mín."
        estado_txt = (f'<span class="aviso">{ICONO_AVISO}fuera de rango</span>' if fuera
                      else '<span class="aviso">dentro de rango</span>')
        bloques.append(f"""
        <div class="linea {'fuera' if fuera else ''}{' anidada' if regla == 'R2' else ''}">
          <div class="linea-cab"><span class="linea-badge" style="background:{col}" aria-hidden="true"></span>
          <span class="linea-nom">{nombre}</span><span class="linea-pct">{p:.1f}&nbsp;%</span>
          <span class="linea-ref">{simbolo} {ref}&nbsp;%</span></div>
          <div class="linea-via" role="img" aria-label="{nombre}: {p:.1f} % del ingreso; {simbolo} {ref} %">
            <div class="linea-relleno" style="width:{pos:.2f}%;background:{col}"></div>
            <span class="linea-limite" style="left:{ref}%"></span>
            <span class="linea-tren" style="left:{pos:.2f}%;background:{col}"></span>
          </div>
          <div class="linea-pie"><span><span class="monto">{dinero(monto_c)}</span> · {estado_txt}</span><span>{guias[regla]}</span></div>
        </div>""")
    with col_a:
        pinta('<h3 class="sub">¿En qué se va tu ingreso?</h3>')
        st.caption("El círculo blanco es el límite recomendado (regla 50/30/20 y guías de CONDUSEF).")
        pinta('<div class="lineas">' + "".join(bloques) + "</div>")

    with col_b:
        pinta('<h3 class="sub">Recomendaciones</h3>')
        if not res["recomendaciones"]:
            pinta('<p class="tenue">Todavía no hay recomendaciones para este periodo.</p>')
        reglas_kb = {r["id"]: r for r in motor.cargar_reglas()}
        for rec in res["recomendaciones"]:
            texto = nlp.redactar(rec["texto"], usar_gemini)
            kb = reglas_kb.get(rec["regla"], {})
            fondo, texto_col = REGLA_COLOR.get(rec["regla"], ("#16161A", "#FFFFFF"))
            umbral = kb.get("umbral", "ninguna regla de alerta se activa")
            pinta(f"""
            <article class="aviso-r">
              <span class="insignia-r" style="background:{fondo};color:{texto_col}" aria-label="Regla {rec['regla']}">{rec['regla']}</span>
              <div>
                <h4>{html.escape(rec['nombre'])}</h4>
                <p class="cuando">Se activa cuando: {html.escape(umbral[0].lower() + umbral[1:])}</p>
                <p>{html.escape(texto)}</p>
                <p class="porque"><b>¿Por qué?</b> {html.escape(rec['justificacion'])}</p>
              </div>
            </article>""")
        with st.expander("Ver cómo llegó FinAI a este diagnóstico (reglas del motor)"):
            st.caption("Reglas que se dispararon, en el orden del encadenamiento hacia adelante.")
            st.dataframe(pd.DataFrame(res["traza"]).rename(columns={"regla": "Regla", "nombre": "Nombre",
                                                                    "justificacion": "Justificación"}),
                         hide_index=True, width="stretch")

# ---------------- Movimientos: tabla editable
with t_mov:
    if not estado["gastos"]:
        pinta('<p class="tenue">Aún no registras gastos. Escribe el primero en «Registrar un gasto», arriba.</p>')
        if st.button("Cargar una semana de ejemplo", key="ej_mov"):
            cargar_ejemplo()
    else:
        st.caption("¿Una categoría está mal? Cámbiala en la tabla. Para borrar un gasto, marca la casilla de su "
                   "fila (a la izquierda) y usa el ícono de basura que aparece arriba de la tabla.")
        df = pd.DataFrame(estado["gastos"])
        df["subtipo"] = df["subtipo"].map(lambda x: x if x in ("ahorro", "deuda") else "—")
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        df = df[["fecha", "descripcion", "monto", "categoria", "subtipo"]].sort_values("fecha", ascending=False).reset_index(drop=True)
        editado = st.data_editor(
            df, hide_index=True, key="tabla", num_rows="dynamic", width="stretch",
            column_config={
                "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
                "descripcion": st.column_config.TextColumn("Descripción", required=True),
                "monto": st.column_config.NumberColumn("Monto", format="dollar", min_value=0, required=True),
                "categoria": st.column_config.SelectboxColumn("Categoría", options=CATEGORIAS, required=True),
                "subtipo": st.column_config.SelectboxColumn("Subtipo", options=["—", "ahorro", "deuda"], help="Solo para Ahorro/Deudas"),
            })
        nuevos = []
        for r in editado.to_dict("records"):
            if pd.isna(r.get("monto")) or not r.get("descripcion") or pd.isna(r.get("fecha")):
                continue
            sub = r.get("subtipo") if r.get("subtipo") in ("ahorro", "deuda") else None
            nuevos.append({"monto": float(r["monto"]), "descripcion": str(r["descripcion"]),
                           "fecha": pd.Timestamp(r["fecha"]).date().isoformat(),
                           "categoria": r["categoria"] or "Deseos",
                           "subtipo": sub if r["categoria"] == "Ahorro/Deudas" else None})
        viejos = [{k: g.get(k) for k in ("monto", "descripcion", "fecha", "categoria", "subtipo")}
                  for g in estado["gastos"]]
        for g in viejos:
            g["monto"] = float(g["monto"])
        clave_orden = lambda g: (g["fecha"], g["descripcion"], g["monto"])
        if sorted(nuevos, key=clave_orden) != sorted(viejos, key=clave_orden):
            estado["gastos"] = nuevos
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
            for cat, clave in (("Necesidades", "necesidades"), ("Deseos", "deseos"),
                               ("Gastos hormiga", "hormiga"), ("Ahorro", "ahorro"), ("Deudas", "deuda")):
                largo.append({"Mes": etiqueta, "orden": m["mes"], "Categoría": cat, "Monto": m[clave]})
        dfl = pd.DataFrame(largo)
        ingresos = pd.DataFrame([{"Mes": r["Mes"], "Ingreso": m["ingreso"]}
                                 for r, m in zip(dfl.drop_duplicates("Mes").to_dict("records"), meses)])
        orden_meses = list(dict.fromkeys(dfl.sort_values("orden")["Mes"]))
        barras = alt.Chart(dfl).mark_bar(size=40, stroke="#FFFFFF", strokeWidth=1).encode(
            x=alt.X("Mes:N", sort=orden_meses, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("sum(Monto):Q", title="MXN", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("Categoría:N",
                            scale=alt.Scale(domain=["Necesidades", "Deseos", "Gastos hormiga", "Ahorro", "Deudas"],
                                            range=[LINEAS["Necesidades"], LINEAS["Deseos"], LINEAS["Gastos Hormiga"],
                                                   LINEAS["Ahorro"], LINEAS["Deudas"]]),
                            legend=alt.Legend(orient="top", title=None)),
            order=alt.Order("Categoría:N"),
            tooltip=["Mes", "Categoría", alt.Tooltip("Monto:Q", format="$,.2f")])
        linea = alt.Chart(ingresos).mark_tick(color="#16161A", thickness=3, size=56).encode(
            x=alt.X("Mes:N", sort=orden_meses), y="Ingreso:Q",
            tooltip=[alt.Tooltip("Ingreso:Q", format="$,.2f")])
        grafica = (barras + linea).properties(height=300).configure(background="transparent").configure_view(
            stroke=None).configure_axis(labelFont="Outfit", titleFont="Outfit", labelColor="#45454D",
                                        titleColor="#45454D", gridColor="#E4E4E0", domainColor="#BDBDB7",
                                        tickColor="#BDBDB7").configure_legend(labelFont="Outfit",
                                                                              labelColor="#16161A")
        st.altair_chart(grafica, width="stretch")
        st.caption("La raya negra marca el ingreso del mes.")

        tabla = pd.DataFrame([{
            "Mes": f"{MESES[int(m['mes'][5:]) - 1].capitalize()} {m['mes'][:4]}", "Ingreso": m["ingreso"],
            "Gastado": m["gasto_total"], "Saldo": m["saldo"], "% consumido": m["pct_consumido"],
            "Estado": m["estado"]} for m in meses])
        st.dataframe(tabla, hide_index=True, width="stretch", column_config={
            "Ingreso": st.column_config.NumberColumn(format="dollar"),
            "Gastado": st.column_config.NumberColumn(format="dollar"),
            "Saldo": st.column_config.NumberColumn(format="dollar"),
            "% consumido": st.column_config.NumberColumn(format="%.1f %%")})

    pinta('<h3 class="sub">Descargar reportes</h3>')
    d1, d2, _ = st.columns([1, 1, 2])
    d1.download_button("Descargar gastos (CSV)", reportes.exportar_csv(estado["gastos"]),
                       file_name="finai_gastos.csv", mime="text/csv", width="stretch",
                       disabled=not estado["gastos"])
    try:
        pdf = reportes.reporte_pdf(estado["ingreso"], estado["gastos"], periodo, fecha_ref)
        d2.download_button("Descargar reporte (PDF)", pdf, file_name=f"finai_reporte_{hch['inicio']}.pdf",
                           mime="application/pdf", width="stretch")
    except ImportError:
        d2.caption("Instala fpdf2 para exportar PDF.")
