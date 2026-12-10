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
from finai.estilos import CSS

st.set_page_config(page_title="FinAI", page_icon="🌱", layout="wide", initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

CATEGORIAS = motor.CATEGORIAS
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Color de cada estado (tonos tierra: de musgo a terracota profundo)
ESTADO_COLOR = {
    "Saludable": "#606C38",
    "Atención": "#C08E3A",
    "Riesgo moderado": "#B08B6E",
    "Riesgo alto": "#C66B3D",
    "Crítico": "#8C3B22",
}
COLOR_CAT = {"Necesidades": "#606C38", "Deseos": "#C66B3D", "Gastos Hormiga": "#C08E3A",
             "Ahorro/Deudas": "#8B9D83"}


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


# ------------------------------------------------------------ estado persistente
if "estado" not in st.session_state:
    st.session_state.estado = datos.cargar()
estado = st.session_state.estado
estado.setdefault("metas", [])

# ------------------------------------------------------------ barra lateral (RF01)
with st.sidebar:
    pinta("""
    <div class="marca">
      <span class="marca-nombre">FinAI</span>
      <span class="marca-sub">Asistente de gastos personales</span>
    </div>""")

    st.markdown('<p class="lateral-titulo">Tu ingreso</p>', unsafe_allow_html=True)
    ing = estado["ingreso"] or {"monto": 1500.0, "frecuencia": "semanal"}
    frecuencias = list(motor.DIAS_FRECUENCIA)
    monto = st.number_input("Monto (MXN)", min_value=0.0, value=float(ing["monto"]), step=100.0)
    frecuencia = st.selectbox("Frecuencia", frecuencias, index=frecuencias.index(ing["frecuencia"]),
                              format_func=str.capitalize)
    if st.button("Guardar ingreso", width="stretch", type="primary"):
        estado["ingreso"] = {"monto": monto, "frecuencia": frecuencia}
        guardar()
        st.toast("Ingreso guardado")

    st.markdown('<p class="lateral-titulo">Periodo a evaluar</p>', unsafe_allow_html=True)
    periodo = st.radio("Periodo", ["semanal", "mensual"], horizontal=True, format_func=str.capitalize,
                       label_visibility="collapsed")
    fecha_ref = st.date_input("Fecha de referencia", value=date.today(), format="DD/MM/YYYY")
    usar_gemini = st.toggle("Clasificar con IA (Gemini)", value=True,
                            help="Encendido: se envía a Google Gemini solo el texto del gasto (y el de las "
                                 "recomendaciones para redactarlas). Todas las cuentas las hace FinAI. "
                                 "Apagado, o sin llave/internet: se usa el diccionario local.")

    st.markdown('<p class="lateral-titulo">Datos</p>', unsafe_allow_html=True)
    c_a = c_b = st
    if c_a.button("Cargar ejemplo", width="stretch"):
        hoy = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())
        ej = [(120, "Pasaje del metro", 0), (350, "Compra de la despensa", 1), (45, "Café en la cafetería", 1),
              (180, "Boletos del cine", 3), (60, "Papitas y refresco", 2), (200, "Aparté para mi alcancía", 2)]
        estado["ingreso"] = {"monto": 1500.0, "frecuencia": "semanal"}
        estado["gastos"] = []
        cl = nlp.clasificar_lote([d for _, d, _ in ej], usar_gemini)
        for m, d, off in ej:
            r = cl[d]
            estado["gastos"].append({"monto": m, "descripcion": d, "fecha": (lunes + timedelta(days=off)).isoformat(),
                                     "categoria": r["categoria"], "subtipo": r["subtipo"]})
        guardar()
        st.rerun()
    with st.popover("Borrar todos los gastos", width="stretch"):
        st.write("Se eliminarán todos tus gastos registrados. No se puede deshacer.")
        if st.button("Sí, borrar todo", type="primary", width="stretch"):
            estado["gastos"] = []
            guardar()
            st.rerun()

if not estado["ingreso"]:
    pinta("""
    <section class="vacio">
      <h1>Empecemos por tu ingreso</h1>
      <p>Escribe cuánto recibes y cada cuándo en la barra lateral y presiona <b>Guardar ingreso</b>.
      Con eso FinAI puede comparar tus gastos contra la regla 50/30/20.</p>
    </section>""")
    st.stop()

# ------------------------------------------------------------ inferencia (RF04, RF05)
res = motor.analizar(estado["ingreso"], estado["gastos"], periodo, fecha_ref)
hch = res["resumen"]
est = res["estado"]
color = ESTADO_COLOR.get(est, "#606C38")
traza_estado = next((t for t in res["traza"] if t["regla"].startswith("E")), None)
nombres_alerta = [a["nombre"] for a in res["alertas"]]

if nombres_alerta:
    diagnostico = "Puntos a revisar: " + ", ".join(n.lower() for n in nombres_alerta) + "."
else:
    diagnostico = "Tus gastos están dentro de los límites recomendados."

if hch["saldo"] >= 0:
    frase = f"Te quedan <b>{dinero(hch['saldo'])}</b> de tu ingreso de este periodo."
else:
    frase = f"Llevas <b>{dinero(-hch['saldo'])}</b> gastados de más en este periodo."

regla_estado = ""
if res["alertas"]:
    regla_estado = "Abajo, en Diagnóstico, te explico cada punto y qué hacer."

pct = hch["pct_consumido"]
pct_txt = f"{pct:.0f}"
# El organismo crece con el porcentaje consumido (tope visual 130 %)
escala = 0.72 + 0.28 * min(pct, 130) / 130

# ------------------------------------------------------------ encabezado con estado
pinta(f"""
<section class="hero">
  <div class="hero-texto">
    <p class="hero-periodo">Periodo {periodo} · {rango(hch['inicio'], hch['fin'])}</p>
    <h1 class="hero-estado" style="color:{color}">{est}</h1>
    <p class="hero-frase">{frase}</p>
    <p class="hero-diag">{html.escape(diagnostico)}</p>
    <p class="hero-regla">{regla_estado}</p>
  </div>
  <div class="hero-organismo">
    <svg viewBox="0 0 220 220" class="organismo" style="--escala:{escala:.3f}" aria-hidden="true">
      <path class="org-capa org-capa-1" fill="{color}" d="M112,18C150,16,188,42,198,82C208,122,196,168,160,190C124,212,74,206,44,178C14,150,10,104,28,70C46,36,74,20,112,18Z"/>
      <path class="org-capa org-capa-2" fill="{color}" d="M110,34C142,32,174,54,182,88C190,122,178,160,148,176C118,192,78,188,54,164C30,140,28,102,44,74C60,46,80,36,110,34Z"/>
    </svg>
    <div class="organismo-cifra">
      <span class="org-num">{pct_txt}<small>%</small></span>
      <span class="org-txt">del ingreso<br>ya usado</span>
    </div>
  </div>
</section>""")

# ------------------------------------------------------------ cifras (RF07)
gastado = hch["gasto_total"] - hch["g_ahorro"]
nota_gastado = (f"además apartaste {dinero(hch['g_ahorro'])} para ahorrar" if hch["g_ahorro"] > 0
                else f"{hch['n_gastos']} movimiento(s)")
ritmo = hch["gasto_total"] / hch["dias_transcurridos"]
dias_total = (motor.a_fecha(hch["fin"]) - motor.a_fecha(hch["inicio"])).days + 1
nota_proy = f"si sigues a {dinero(ritmo)} por día los {dias_total} días"
saldo_cls = "neg" if hch["saldo"] < 0 else ""
proy_cls = "neg" if hch["saldo_proyectado"] < 0 else ""
pinta(f"""
<section class="cifras">
  <div class="cifra"><span class="cifra-et">Ingreso del periodo</span><span class="cifra-val">{dinero(hch['ingreso'])}</span>
  <span class="cifra-nota">{estado['ingreso']['frecuencia']} de {dinero(float(estado['ingreso']['monto']))}</span></div>
  <div class="cifra"><span class="cifra-et">Gastado</span><span class="cifra-val">{dinero(gastado)}</span>
  <span class="cifra-nota">{nota_gastado}</span></div>
  <div class="cifra"><span class="cifra-et">Saldo</span><span class="cifra-val {saldo_cls}">{dinero(hch['saldo'])}</span>
  <span class="cifra-nota">día {hch['dias_transcurridos']} del periodo</span></div>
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
    g_desc = c2.text_input("¿En qué gastaste?", placeholder="Ej. café y papas en la esquina $45")
    g_fecha = c3.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
    if c4.form_submit_button("Agregar", width="stretch", type="primary"):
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
        ("Necesidades", hch["g_necesidades"], hch["pct_necesidades"], 50, "max", "R5"),
        ("Deseos y hormiga", hch["g_deseos_total"], hch["pct_deseos"], 30, "max", "R3"),
        ("de ello, gastos hormiga", hch["g_hormiga"], hch["pct_hormiga"], 10, "max", "R2"),
        ("Ahorro", hch["g_ahorro"], hch["tasa_ahorro"], 10, "min", "R4"),
        ("Pago de deudas", hch["g_deuda"], hch["pct_deuda"], 35, "max", "R6"),
    ]
    bloques = []
    guias = {"R5": "renta, comida, transporte", "R3": "gustos, salidas, antojos", "R2": "compras chiquitas diarias",
             "R4": "lo que apartas", "R6": "tarjetas y préstamos"}
    for nombre, monto_c, p, ref, tipo, regla in filas:
        guia = guias[regla]
        fuera = p > ref if tipo == "max" else p < ref
        clase = "fuera" if fuera else "dentro"
        ancho = min(p, 100)
        simbolo = "máx." if tipo == "max" else "mín."
        bloques.append(f"""
        <div class="banda {clase}{' anidada' if regla == 'R2' else ''}">
          <div class="banda-cab"><span class="banda-nom">{nombre}</span>
          <span class="banda-pct">{p:.1f}<small>%</small><span class="banda-ref">{simbolo} {ref}%</span></span></div>
          <div class="banda-riel"><div class="banda-relleno" style="width:{ancho:.2f}%"></div>
          <div class="banda-marca" style="left:{ref}%"></div></div>
          <div class="banda-pie"><span>{dinero(monto_c)} · <span class="estado-txt">{"fuera de rango" if fuera else "dentro de rango"}</span></span><span>{guia}</span></div>
        </div>""")
    with col_a:
        pinta('<h3 class="sub">¿En qué se va tu ingreso?</h3>')
        st.caption("La raya negra es el límite recomendado (regla 50/30/20 y guías de CONDUSEF).")
        pinta('<div class="bandas">' + "".join(bloques) + "</div>")

    with col_b:
        pinta('<h3 class="sub">Recomendaciones</h3>')
        if not res["recomendaciones"]:
            pinta('<p class="tenue">Todavía no hay recomendaciones para este periodo.</p>')
        reglas_kb = {r["id"]: r for r in motor.cargar_reglas()}
        for rec in res["recomendaciones"]:
            texto = nlp.redactar(rec["texto"], usar_gemini)
            kb = reglas_kb.get(rec["regla"], {})
            tipo = "riesgo" if kb.get("riesgo") else ("ok" if rec["regla"].startswith("E") else "")
            umbral = html.escape(kb.get("umbral", "Estado general del periodo"))
            pinta(f"""
            <article class="consejo {tipo}">
              <div class="consejo-regla">{rec['regla']}</div>
              <div class="consejo-cuerpo">
                <h4>{html.escape(rec['nombre'])}</h4>
                <p class="consejo-umbral">Se activa cuando: {umbral.lower()} · regla {rec['regla']}</p>
                <p>{html.escape(texto)}</p>
                <p class="consejo-porque"><b>¿Por qué?</b> {html.escape(rec['justificacion'])}</p>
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
        pinta('<p class="tenue">Aún no registras gastos. Usa el formulario de arriba o carga el ejemplo desde la barra lateral.</p>')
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


# ---------------- Metas gamificadas
def planta(nivel, color_p):
    """Dibujo de la meta: crece de semilla (1) a arbol (5)."""
    tallo = [26, 44, 64, 82, 100][nivel - 1]
    hojas = ""
    pares = [(1, 0), (2, 0), (3, 0), (3, 1), (4, 2)][nivel - 1]
    for i in range(pares[0]):
        y = 150 - 22 - i * 22
        hojas += (f'<path d="M80,{y} C62,{y-4} 52,{y-18} 56,{y-26} C70,{y-22} 78,{y-12} 80,{y}Z" fill="{color_p}"/>'
                  f'<path d="M80,{y-8} C98,{y-12} 108,{y-26} 104,{y-34} C90,{y-30} 82,{y-20} 80,{y-8}Z" fill="{color_p}" opacity=".8"/>')
    copa = ""
    if pares[1]:
        r = 30 if pares[1] == 1 else 42
        cy = 150 - tallo - 6
        copa = (f'<circle cx="80" cy="{cy}" r="{r}" fill="{color_p}" opacity=".9"/>'
                f'<circle cx="{80 - r*0.6:.0f}" cy="{cy + 10}" r="{r*0.62:.0f}" fill="{color_p}" opacity=".75"/>'
                f'<circle cx="{80 + r*0.6:.0f}" cy="{cy + 8}" r="{r*0.66:.0f}" fill="{color_p}" opacity=".8"/>')
    semilla = '<ellipse cx="80" cy="146" rx="9" ry="6" fill="#8C5A3C"/>' if nivel == 1 else ""
    tallo_svg = (f'<path d="M80,150 C78,{150 - tallo*0.5} 83,{150 - tallo*0.8} 80,{150 - tallo}" '
                 f'stroke="#6E5A3A" stroke-width="{3 + nivel}" fill="none" stroke-linecap="round"/>') if tallo else ""
    return (f'<svg viewBox="0 0 160 170" class="planta" aria-hidden="true">'
            f'<ellipse cx="80" cy="154" rx="58" ry="9" fill="#B08B6E" opacity=".45"/>'
            f'<g class="crece">{tallo_svg}{copa}{hojas}{semilla}</g></svg>')


with t_metas:
    col_f, col_l = st.columns([1, 2.2], gap="large")
    with col_f:
        pinta('<h3 class="sub">Nueva meta</h3>')
        with st.form("nueva_meta", clear_on_submit=True, border=False):
            m_nombre = st.text_input("Nombre", placeholder="Ej. Laptop para la escuela")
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
                f'<span class="insignia {"si" if i["obtenida"] else "no"}" title="{html.escape(i["descripcion"])}">'
                f'{html.escape(i["nombre"])}</span>' for i in pg["insignias"])
            sugerido = (f"<span>Aparta {dinero(pg['ahorro_sugerido_semanal'])} por semana para llegar a tiempo.</span>"
                        if pg.get("ahorro_sugerido_semanal") else "")
            limite = f" · fecha límite {fecha_larga(meta['fecha_limite'])}" if meta.get("fecha_limite") else ""
            nivel_nombre = pg.get("nivel_nombre") or metas.NIVELES[pg["nivel"] - 1]
            c_planta, c_info = st.columns([1, 3], vertical_alignment="center")
            with c_planta:
                pinta(planta(pg["nivel"], "#606C38" if not pg["completada"] else "#C08E3A"))
            with c_info:
                pinta(f"""
                <div class="meta">
                  <div class="meta-cab"><h4>{html.escape(meta['nombre'])}</h4>
                  <span class="meta-nivel">Nivel {pg['nivel']} · {nivel_nombre}</span></div>
                  <div class="meta-riel"><div style="width:{pg['pct']:.1f}%"></div></div>
                  <div class="meta-datos"><span><b>{dinero(pg['ahorrado'])}</b> de {dinero(float(meta['monto']))} · ahorrado desde el {fecha_larga(meta['creada'])}{limite}</span>
                  <span>{pg['pct']:.0f}%</span></div>
                  <div class="meta-extra"><span>Racha: {pg['racha_semanas']} semana(s) seguidas ahorrando</span>{sugerido}</div>
                  <div class="insignias">{insignias}</div>
                </div>""")
                if st.button("Eliminar meta", key="del_" + meta["id"], type="tertiary"):
                    estado["metas"] = [m for m in estado["metas"] if m["id"] != meta["id"]]
                    guardar()
                    st.rerun()

# ---------------- Historial y reportes
with t_hist:
    meses = reportes.resumen_mensual(estado["ingreso"], estado["gastos"])
    if not meses:
        pinta('<p class="tenue">El historial aparece cuando registras gastos.</p>')
    else:
        pinta('<h3 class="sub">Gasto por mes y categoría</h3>')
        largo = []
        for m in meses:
            a, mm = m["mes"].split("-")
            etiqueta = f"{MESES_CORTOS[int(mm) - 1]} {a[2:]}"
            for cat, clave in (("Necesidades", "necesidades"), ("Deseos", "deseos"),
                               ("Gastos Hormiga", "hormiga"), ("Ahorro", "ahorro"), ("Deudas", "deuda")):
                largo.append({"Mes": etiqueta, "orden": m["mes"], "Categoría": cat, "Monto": m[clave]})
        dfl = pd.DataFrame(largo)
        ingresos = pd.DataFrame([{"Mes": r["Mes"], "Ingreso": m["ingreso"]}
                                 for r, m in zip(dfl.drop_duplicates("Mes").to_dict("records"), meses)])
        orden_meses = list(dict.fromkeys(dfl.sort_values("orden")["Mes"]))
        barras = alt.Chart(dfl).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=38).encode(
            x=alt.X("Mes:N", sort=orden_meses, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("sum(Monto):Q", title="MXN", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("Categoría:N",
                            scale=alt.Scale(domain=["Necesidades", "Deseos", "Gastos Hormiga", "Ahorro", "Deudas"],
                                            range=["#606C38", "#C66B3D", "#C08E3A", "#8B9D83", "#6E5A3A"]),
                            legend=alt.Legend(orient="top", title=None)),
            order=alt.Order("Categoría:N"),
            tooltip=["Mes", "Categoría", alt.Tooltip("Monto:Q", format="$,.2f")])
        linea = alt.Chart(ingresos).mark_tick(color="#2F2A1E", thickness=2, size=54).encode(
            x=alt.X("Mes:N", sort=orden_meses), y="Ingreso:Q",
            tooltip=[alt.Tooltip("Ingreso:Q", format="$,.2f")])
        grafica = (barras + linea).properties(height=300).configure(background="transparent").configure_view(
            stroke=None).configure_axis(labelFont="Epilogue", titleFont="Epilogue", labelColor="#5A5140",
                                        titleColor="#5A5140", gridColor="#D4C4A8", domainColor="#B9A88B",
                                        tickColor="#B9A88B").configure_legend(labelFont="Epilogue",
                                                                              labelColor="#2F2A1E")
        st.altair_chart(grafica, width="stretch")
        st.caption("La raya oscura marca el ingreso mensual normalizado.")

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
    d1.download_button("Gastos en CSV", reportes.exportar_csv(estado["gastos"]),
                       file_name="finai_gastos.csv", mime="text/csv", width="stretch",
                       disabled=not estado["gastos"])
    try:
        pdf = reportes.reporte_pdf(estado["ingreso"], estado["gastos"], periodo, fecha_ref)
        d2.download_button("Reporte del periodo en PDF", pdf, file_name=f"finai_reporte_{hch['inicio']}.pdf",
                           mime="application/pdf", width="stretch")
    except ImportError:
        d2.caption("Instala fpdf2 para exportar PDF.")
