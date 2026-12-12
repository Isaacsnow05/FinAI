"""
FinAI - interfaz web (Streamlit).
Ejecutar con:  streamlit run app.py
Los datos de cada persona se guardan en su propio navegador (ver finai/datos.py).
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


# ------------------------------------------------------------ datos de cada usuario (en su navegador)
# El componente corre en la pagina del usuario: lee y escribe su localStorage.
# Nada se guarda en el servidor; cada navegador tiene sus propios datos.
JS_ALMACEN = """
export default function(component) {
  const { data, setStateValue } = component;
  const K = 'finai:datos:v2';
  let leido = '';
  try {
    if (data && data.guardar != null) localStorage.setItem(K, data.guardar);
    leido = localStorage.getItem(K) || '';
  } catch (e) { leido = ''; }
  if (data && data.pedir) setStateValue('datos', leido);
}
"""
_almacen = st.components.v2.component("finai_almacen", js=JS_ALMACEN)


def guardar():
    """Vuelve a correr la app: al inicio de la siguiente corrida se escriben los datos en el navegador."""
    st.rerun()


def respaldar():
    """Copia de los datos antes de borrar algo, para poder deshacer."""
    st.session_state.respaldo = datos.desde_texto(datos.a_texto(st.session_state.estado))


cargado = "estado" in st.session_state
_res = _almacen(key="almacen", on_datos_change=lambda: None,
                data={"pedir": not cargado,
                      "guardar": datos.a_texto(st.session_state.estado) if cargado else None})
if not cargado:
    crudo = getattr(_res, "datos", None)
    if crudo is None:
        pinta('<p class="tenue">Abriendo tus datos…</p>')
        st.stop()
    inicial = datos.desde_texto(crudo)
    if not (inicial["ingresos"] or inicial["gastos"] or inicial["metas"]):
        inicial = datos.antiguos() or inicial  # gastos de la version anterior en esta compu
    st.session_state.estado = inicial
estado = st.session_state.estado


def cargar_ejemplo():
    """Carga diez dias de ejemplo con ingresos que cambian cada dia."""
    hoy = date.today()
    ing = [(380, "Propinas del día", 9), (520, "Venta de postres", 7), (290, "Propinas del día", 6),
           (610, "Pago por un trabajo de diseño", 4), (450, "Venta de postres", 3), (300, "Propinas del día", 2),
           (410, "Propinas del día", 0)]
    ej = [(24, "Pasaje del metro", 9), (350, "Compra de la despensa", 8), (45, "Café en la cafetería", 7),
          (180, "Boletos del cine", 6), (60, "Papitas y refresco", 5), (300, "Aparté para mi alcancía", 4),
          (24, "Pasaje del metro", 3), (230, "Abono de Coppel", 3), (95, "Tacos con mis amigos", 2),
          (38, "Café y pan", 1), (24, "Pasaje del metro", 0), (65, "Comida corrida", 0)]
    with st.spinner("Preparando el ejemplo…"):
        cl = nlp.clasificar_lote(list(dict.fromkeys(d for _, d, _ in ej)), st.session_state.get("usar_gemini", True))
    estado["ingresos"] = [{"monto": float(m), "descripcion": d, "fecha": (hoy - timedelta(days=off)).isoformat()}
                          for m, d, off in ing]
    estado["gastos"] = []
    for m, d, off in ej:
        r = cl[d]
        estado["gastos"].append({"monto": float(m), "descripcion": d, "fecha": (hoy - timedelta(days=off)).isoformat(),
                                 "categoria": r["categoria"], "subtipo": r["subtipo"], "origen": r["origen"]})
    st.session_state.pop("respaldo", None)
    st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
    guardar()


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


def registrar_ingreso(i_monto, i_desc, i_fecha):
    desc = i_desc.strip() or "Ingreso"
    estado["ingresos"].append({"monto": float(i_monto), "descripcion": desc, "fecha": i_fecha.isoformat()})
    st.session_state.pop("respaldo", None)
    st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
    st.session_state.aviso = {"tipo": "ingreso", "monto": i_monto, "desc": desc}
    guardar()


# ------------------------------------------------------------ barra lateral
with st.sidebar:
    pinta("""
    <div class="marca">
      <span class="marca-logo" translate="no">""" + LOGO_SVG + """</span>
      <span class="marca-sub">Asistente de gastos personales</span>
    </div>""")

    st.markdown('<p class="lateral-titulo">Qué quieres ver</p>', unsafe_allow_html=True)
    periodo = st.radio("Revisar", ["mensual", "semanal"], horizontal=True, label_visibility="collapsed",
                       format_func=lambda p: "Este mes" if p == "mensual" else "Esta semana")
    fecha_ref = st.date_input("Día", value=date.today(), format="DD/MM/YYYY",
                              help="Cambia el día para revisar cómo ibas en una fecha anterior.")
    usar_gemini = st.toggle("Usar IA para entender mis gastos", value=True, key="usar_gemini",
                            help="Encendido: se envía a Google Gemini solo el texto del gasto (y el de las "
                                 "recomendaciones para redactarlas). Todas las cuentas las hace FinAI. "
                                 "Apagado, o sin llave/internet: se usa el diccionario local.")

    st.markdown('<p class="lateral-titulo">Tus datos</p>', unsafe_allow_html=True)
    st.caption("Se guardan solo en este navegador: nadie más los ve y siguen aquí cuando vuelves. "
               "Para usarlos en otro celular o compu, descarga tu respaldo y súbelo allá.")
    hay_datos = bool(estado["ingresos"] or estado["gastos"] or estado["metas"])
    st.download_button("Descargar respaldo", datos.a_texto(estado).encode("utf-8"), icon=":material/download:",
                       file_name=f"finai_respaldo_{date.today().isoformat()}.json", mime="application/json",
                       width="stretch", disabled=not hay_datos)
    with st.popover("Subir un respaldo", icon=":material/upload:", width="stretch"):
        archivo = st.file_uploader("Archivo de respaldo (.json)", type=["json"])
        if archivo is not None:
            nuevo = datos.desde_texto(archivo.getvalue().decode("utf-8", "replace"))
            st.write(f"Trae {len(nuevo['ingresos'])} ingreso(s), {len(nuevo['gastos'])} gasto(s) y "
                     f"{len(nuevo['metas'])} meta(s). Reemplazará lo que tienes en este navegador.")
            if st.button("Usar este respaldo", type="primary", width="stretch",
                         disabled=not (nuevo["ingresos"] or nuevo["gastos"] or nuevo["metas"])):
                respaldar()
                st.session_state.estado = estado = nuevo
                st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
                guardar()
    if st.button("Cargar ejemplo", width="stretch", help="Reemplaza tus datos por diez días de muestra."):
        cargar_ejemplo()
    with st.popover("Borrar todos mis datos", width="stretch"):
        st.write(f"Se eliminarán {len(estado['ingresos'])} ingreso(s), {len(estado['gastos'])} gasto(s) y "
                 f"{len(estado['metas'])} meta(s) de este navegador. Esto no se puede deshacer.")
        st.download_button("Descargar respaldo antes", datos.a_texto(estado).encode("utf-8"),
                           file_name=f"finai_respaldo_{date.today().isoformat()}.json", mime="application/json",
                           width="stretch", disabled=not hay_datos, key="resp_borrar")
        if st.button("Sí, borrar todo", width="stretch", disabled=not hay_datos):
            st.session_state.estado = datos.vacio()
            st.session_state.pop("respaldo", None)
            st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
            guardar()

# ------------------------------------------------------------ primera vez: lo que te entro hoy
if not estado["ingresos"] and not estado["gastos"]:
    pinta("""
    <section class="vacio">
      <h1>Empieza por lo que te entró hoy</h1>
      <p>Cada día anota lo que ganas y lo que gastas. Como tu ingreso cambia, FinAI saca tu promedio
      y te dice cuánto puedes gastar al día, con la regla 50/30/20.</p>
    </section>""")
    with st.form("ingreso_inicial", border=False):
        v1, v2, v3, v4 = st.columns([1, 1.4, 1, 1], vertical_alignment="bottom")
        m0 = v1.number_input("¿Cuánto te entró? (MXN)", min_value=0.0, max_value=10_000_000.0, step=50.0)
        d0 = v2.text_input("¿De qué?", placeholder="Ej. propinas, venta, pago…")
        f0 = v3.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
        if v4.form_submit_button("Guardar ingreso", type="primary", width="stretch"):
            if m0 > 0:
                registrar_ingreso(m0, d0, f0)
            else:
                st.warning("Escribe cuánto te entró.")
    if st.button("Prefiero ver un ejemplo primero", type="tertiary"):
        cargar_ejemplo()
    st.stop()

# ------------------------------------------------------------ inferencia sobre lo que realmente entro
res = motor.analizar(estado["ingresos"], estado["gastos"], periodo, fecha_ref)
hch = res["resumen"]
est = res["estado"]
color = ESTADO_COLOR.get(est, "#009A44")
traza_estado = next((t for t in res["traza"] if t["regla"].startswith("E")), None)

VEREDICTO = {"Saludable": "Vas bien", "Atención": "Vas bien, pero con cuidado",
             "Riesgo moderado": "Cuidado: estás gastando de más", "Riesgo alto": "Peligro: así no te va a alcanzar",
             "Crítico": "Ya gastaste más de lo que te entró"}
ingreso_p = hch["ingreso"]
dias_total = (motor.a_fecha(hch["fin"]) - motor.a_fecha(hch["inicio"])).days + 1
dias_rest = max(0, dias_total - hch["dias_transcurridos"])
nombre_periodo = "semana" if periodo == "semanal" else "mes"
art = "esta" if periodo == "semanal" else "este"

# ---- el dia: lo que entro, lo que se gasto y cuanto se puede gastar
dia = fecha_ref
es_hoy = dia == date.today()
dia_txt = "Hoy" if es_hoy else f"El {fecha_larga(dia.isoformat())}"
ing_dia = sum(float(i["monto"]) for i in estado["ingresos"] if motor.a_fecha(i["fecha"]) == dia)
del_dia = [g for g in estado["gastos"] if motor.a_fecha(g["fecha"]) == dia]
es_ahorro = lambda g: g.get("categoria") == "Ahorro/Deudas" and g.get("subtipo") != "deuda"
gas_dia = sum(float(g["monto"]) for g in del_dia if not es_ahorro(g))
aho_dia = sum(float(g["monto"]) for g in del_dia if es_ahorro(g))
# Promedio diario de los ultimos 30 dias (o desde el primer ingreso, si empezaste hace menos)
ventana = [i for i in estado["ingresos"] if dia - timedelta(days=29) <= motor.a_fecha(i["fecha"]) <= dia]
if ventana:
    dias_v = (dia - min(motor.a_fecha(i["fecha"]) for i in ventana)).days + 1
    prom_dia = sum(float(i["monto"]) for i in ventana) / dias_v
else:
    dias_v, prom_dia = 0, 0.0
limite_dia = prom_dia * 0.8  # 50 % necesidades + 30 % gustos; el 20 % restante es para ahorrar
resta_dia = limite_dia - gas_dia

if hch["ingreso"] == 0 and hch["gasto_total"] == 0:
    titulo = f"Aún no registras nada {art} {nombre_periodo}"
    frase = "Anota lo que te entra y lo que gastas cada día."
else:
    titulo = VEREDICTO.get(est, est)
    if hch["saldo"] >= 0:
        frase = (f"{art.capitalize()} {nombre_periodo} te han entrado <b>{dinero(ingreso_p)}</b> y llevas "
                 f"<b>{dinero(hch['gasto_total'])}</b> entre gastos y ahorro · te quedan <b>{dinero(hch['saldo'])}</b>.")
    else:
        frase = (f"{art.capitalize()} {nombre_periodo} te han entrado <b>{dinero(ingreso_p)}</b> y ya gastaste "
                 f"<b>{dinero(-hch['saldo'])}</b> más de eso.")

if not ventana:
    consejo = "Registra lo que te entra cada día y FinAI te dirá cuánto puedes gastar al día."
elif resta_dia >= 0:
    consejo = (f"{dia_txt} puedes gastar hasta <b>{dinero(limite_dia)}</b> y llevas <b>{dinero(gas_dia)}</b>: "
               f"{'te quedan' if es_hoy else 'quedaron'} <b>{dinero(resta_dia)}</b>.")
else:
    consejo = (f"{dia_txt} {'ya te pasaste' if es_hoy else 'te pasaste'} <b>{dinero(-resta_dia)}</b> de tu límite "
               f"del día ({dinero(limite_dia)}). Mañana intenta gastar menos.")

pinta(f"""
<section class="estado">
  <div class="estado-cab">
    <h1>{titulo}</h1>
    <p class="estado-periodo">{nombre_periodo.capitalize()} del {rango(hch['inicio'], hch['fin'])}</p>
  </div>
  <p class="estado-frase">{frase}</p>
  <p class="estado-diag">{consejo}</p>
  {ruta(ESTADOS, ESTADOS.index(est) if est in ESTADOS else 0, color, "Semáforo de tus finanzas")}
</section>""")

# ------------------------------------------------------------ cifras del dia y del periodo
nota_ing = (f"en promedio te entran {dinero(prom_dia)} al día" if ventana else "aún sin ingresos registrados")
nota_gas = (f"y guardaste {dinero(aho_dia)}" if aho_dia > 0 else
            (f"tu límite del día: {dinero(limite_dia)}" if ventana else f"{len(del_dia)} gasto(s)"))
proy = hch["saldo_proyectado"]
if hch["dias_transcurridos"] < 3:
    nota_proy = "cálculo inicial: aún van pocos días"
else:
    nota_proy = (f"si te sigue entrando lo mismo y gastas {dinero(hch['gasto_total'] / hch['dias_transcurridos'])} "
                 f"al día, como hasta ahora")
pinta(f"""
<section class="cifras">
  <div class="cifra"><span class="cifra-et">{dia_txt} te entró</span><span class="cifra-val mas">{dinero(ing_dia)}</span>
  <span class="cifra-nota">{nota_ing}</span></div>
  <div class="cifra"><span class="cifra-et">{dia_txt} gastaste</span><span class="cifra-val {'neg' if ventana and resta_dia < 0 else ''}">{dinero(gas_dia)}</span>
  <span class="cifra-nota">{nota_gas}</span></div>
  <div class="cifra"><span class="cifra-et">Te queda {art} {nombre_periodo}</span><span class="cifra-val {'neg' if hch['saldo'] < 0 else ''}">{dinero(hch['saldo'])}</span>
  <span class="cifra-nota">lo que entró − gastos − lo guardado</span></div>
  <div class="cifra"><span class="cifra-et">Si sigues así, al final del {nombre_periodo}</span><span class="cifra-val {'neg' if proy < 0 else ''}">{dinero(proy)}</span>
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
    st.session_state.aviso = {"tipo": "gasto", "monto": g_monto, "desc": g_desc.strip(), "cat": r["categoria"],
                              "origen": r["origen"]}
    guardar()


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
            else:
                st.warning("Escribe en qué gastaste y cuánto, por ejemplo: «pasaje $12».")


@st.dialog("Registrar un ingreso")
def dialogo_ingreso():
    with st.form("nuevo_ingreso", border=False):
        i_desc = st.text_input("¿Cuánto te entró y de qué?", placeholder="Ej. propinas del día $320…")
        st.caption("Escribe el monto dentro del texto, o ponlo abajo.")
        c1, c2 = st.columns(2)
        i_monto = c1.number_input("Monto (MXN)", min_value=0.0, max_value=10_000_000.0, step=50.0)
        i_fecha = c2.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
        if st.form_submit_button("Guardar ingreso", type="primary", width="stretch"):
            desc = i_desc
            if i_monto <= 0:
                i_monto, desc = sacar_monto(i_desc)
            if i_monto > 0:
                registrar_ingreso(i_monto, desc, i_fecha)
            else:
                st.warning("Escribe cuánto te entró, por ejemplo: «propinas $320».")


r1, r2, r3 = st.columns([1, 1, 1.6], vertical_alignment="center")
if r1.button("Registrar gasto", type="primary", icon=":material/remove:", width="stretch"):
    dialogo_gasto()
if r2.button("Registrar ingreso", icon=":material/add:", width="stretch"):
    dialogo_ingreso()
r3.caption("Escribe como hablas: «café y pan $38» o «propinas $320». FinAI acomoda cada gasto en su categoría.")

av = st.session_state.pop("aviso", None)
if isinstance(av, dict) and av.get("tipo") == "ingreso":
    pinta(f"""
    <div class="registro-ok" role="status" aria-live="polite">
      <span class="linea-badge" style="background:{LINEAS['Ahorro']}" aria-hidden="true"></span>
      <span>Listo: anoté que te entraron <b class="num">{dinero(av['monto'])}</b> «{html.escape(av['desc'])}».</span>
    </div>""")
elif isinstance(av, dict):
    revisar = (" No lo reconocí: si la categoría está mal, cámbiala en <b>Movimientos</b>."
               if av["origen"] == "sin_coincidencia" else "")
    quien = {"gemini": "la IA", "cache": "la IA", "diccionario": "el diccionario"}.get(av["origen"], "")
    pinta(f"""
    <div class="registro-ok" role="status" aria-live="polite">
      <span class="linea-badge" style="background:{LINEAS.get(av['cat'] if av['cat'] != 'Ahorro/Deudas' else 'Ahorro', '#16161A')}" aria-hidden="true"></span>
      <span>Listo: <b class="num">{dinero(av['monto'])}</b> «{html.escape(av['desc'])}» quedó en <b>{NOMBRE_CAT.get(av['cat'], av['cat'])}</b>{f' (lo acomodó {quien})' if quien else ''}.{revisar}</span>
    </div>""")

# ------------------------------------------------------------ pestañas
t_resumen, t_mov, t_metas, t_hist = st.tabs([
    ":material/insights: Resumen", f":material/receipt_long: Movimientos ({len(estado['ingresos']) + len(estado['gastos'])})",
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
        st.caption(f"Cada línea es un tipo de gasto, comparado con lo que te entró {art} {nombre_periodo} "
                   f"({dinero(ingreso_p)}). El círculo blanco marca hasta dónde se recomienda llegar.")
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


# ---------------- Movimientos: lo que entra y lo que sale, agrupado por dia
def deshacer_aviso():
    if st.session_state.get("respaldo") is not None:
        u1, u2 = st.columns([4, 1], vertical_alignment="center")
        u1.info("Borraste uno o más movimientos.")
        if u2.button("Deshacer", width="stretch"):
            st.session_state.estado = st.session_state.pop("respaldo")
            st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
            guardar()


def nombre_dia(d):
    hoy = date.today()
    if d == hoy:
        return "Hoy"
    if d == hoy - timedelta(days=1):
        return "Ayer"
    return fecha_larga(d.isoformat()).capitalize()


with t_mov:
    deshacer_aviso()
    movs = ([("ingreso", i) for i in estado["ingresos"]] + [("gasto", g) for g in estado["gastos"]])
    movs.sort(key=lambda t: str(t[1]["fecha"]), reverse=True)
    recientes = movs[:40]
    dias = list(dict.fromkeys(motor.a_fecha(m["fecha"]) for _, m in recientes))
    bloques_dia = []
    for d in dias:
        del_d = [(t, m) for t, m in movs if motor.a_fecha(m["fecha"]) == d]
        entro = sum(float(m["monto"]) for t, m in del_d if t == "ingreso")
        salio = sum(float(m["monto"]) for t, m in del_d if t == "gasto")
        items = []
        for t, m in [x for x in recientes if motor.a_fecha(x[1]["fecha"]) == d]:
            if t == "ingreso":
                items.append(f"""
                <li class="mov"><span class="linea-badge" style="background:{LINEAS['Ahorro']}" aria-hidden="true"></span>
                  <span class="mov-txt"><b>{html.escape(str(m.get('descripcion', '')))}</b><span>Ingreso</span></span>
                  <span class="mov-monto num mas">+{dinero(float(m['monto']))}</span></li>""")
                continue
            cat = m.get("categoria", "")
            linea_c = ("Ahorro" if m.get("subtipo") != "deuda" else "Deudas") if cat == "Ahorro/Deudas" else cat
            quien = {"gemini": "acomodado por IA", "cache": "acomodado por IA", "manual": "corregido por ti",
                     "sin_coincidencia": "revisa la categoría"}.get(m.get("origen"), "")
            items.append(f"""
            <li class="mov"><span class="linea-badge" style="background:{LINEAS.get(linea_c, '#16161A')}" aria-hidden="true"></span>
              <span class="mov-txt"><b>{html.escape(str(m.get('descripcion', '')))}</b>
              <span>{NOMBRE_CAT.get(cat, cat)}{' · ' + quien if quien else ''}</span></span>
              <span class="mov-monto num">−{dinero(float(m['monto']))}</span></li>""")
        bloques_dia.append(f"""
        <h4 class="dia-cab"><span>{nombre_dia(d)}</span>
        <span class="num">entró <b class="mas">{dinero(entro)}</b> · salió <b>{dinero(salio)}</b></span></h4>
        <ul class="movs">{''.join(items)}</ul>""")
    pinta("".join(bloques_dia))
    if len(movs) > 40:
        st.caption(f"Se muestran los 40 más recientes de {len(movs)}. Todos están en las tablas de abajo.")

    # ---- tabla de ingresos
    ing_exp = st.expander("Corregir o borrar ingresos", icon=":material/edit:")
    ing_exp.caption("Para borrar, marca la casilla de la fila y toca el ícono de basura.")
    dfi = pd.DataFrame(estado["ingresos"], columns=["fecha", "descripcion", "monto"])
    dfi["fecha"] = pd.to_datetime(dfi["fecha"]).dt.date
    dfi = dfi.sort_values("fecha", ascending=False, kind="stable").reset_index(drop=True)
    ed_i = ing_exp.data_editor(
        dfi, hide_index=True, key=f"tabla_ing_{st.session_state.get('ver_tabla', 0)}", num_rows="dynamic",
        width="stretch",
        column_config={
            "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
            "descripcion": st.column_config.TextColumn("De qué", required=True),
            "monto": st.column_config.NumberColumn("Monto", format="dollar", min_value=0.01, max_value=10_000_000,
                                                   required=True)})
    nuevos_i = [{"monto": float(r["monto"]), "descripcion": str(r["descripcion"]),
                 "fecha": pd.Timestamp(r["fecha"]).date().isoformat()}
                for _, r in ed_i.iterrows()
                if not pd.isna(r.get("monto")) and r.get("descripcion") and not pd.isna(r.get("fecha"))]
    clave_i = lambda i: (str(i["fecha"]), str(i["descripcion"]), float(i["monto"]))
    if sorted(map(clave_i, nuevos_i)) != sorted(map(clave_i, estado["ingresos"])):
        if len(nuevos_i) < len(estado["ingresos"]):
            respaldar()
        estado["ingresos"] = nuevos_i
        st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
        guardar()

    # ---- tabla de gastos
    tabla_exp = st.expander("Corregir o borrar gastos", icon=":material/edit:")
    tabla_exp.caption("¿Algo quedó en la categoría equivocada? Cámbialo aquí y la columna «Clasificó» dirá «Tú». "
                      "Para borrar, marca la casilla de la fila y toca el ícono de basura.")
    df = pd.DataFrame(estado["gastos"], columns=["fecha", "descripcion", "monto", "categoria", "subtipo", "origen"])
    df["subtipo"] = df["subtipo"].map(lambda x: x if x in ("ahorro", "deuda") else "—")
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    df = df.sort_values("fecha", ascending=False, kind="stable").reset_index(drop=True)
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
            respaldar()
        estado["gastos"] = nuevos
        st.session_state.ver_tabla = st.session_state.get("ver_tabla", 0) + 1
        guardar()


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
            sugerido = (f"<span>Aparta {dinero(pg['ahorro_sugerido_diario'])} al día "
                        f"({dinero(pg['ahorro_sugerido_semanal'])} por semana) para llegar a tiempo.</span>"
                        if pg.get("ahorro_sugerido_diario") else "")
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

# ---------------- Historial y reportes
EJES = dict(labelFont="DM Mono", labelFontSize=12, titleFont="Outfit", labelColor="#45454D", titleColor="#45454D",
            gridColor="#E4E4E0", domainColor="#BDBDB7", tickColor="#BDBDB7")
LEYENDA = dict(labelFont="Outfit", labelFontSize=13, symbolType="square", symbolSize=140, labelColor="#16161A")
CATS_G = ["Necesidades", "Gustos", "Gastos hormiga", "Ahorro", "Deudas"]
COLOR_CATS = alt.Scale(domain=CATS_G, range=[LINEAS["Necesidades"], LINEAS["Deseos"], LINEAS["Gastos Hormiga"],
                                             LINEAS["Ahorro"], LINEAS["Deudas"]])


def cat_grafica(g):
    c = g.get("categoria")
    if c == "Ahorro/Deudas":
        return "Deudas" if g.get("subtipo") == "deuda" else "Ahorro"
    return {"Deseos": "Gustos", "Gastos Hormiga": "Gastos hormiga"}.get(c, c)


def grafica_barras(barras_df, puntos_df, eje, orden, ancho_barra):
    barras = alt.Chart(barras_df).mark_bar(size=ancho_barra, stroke="#16161A", strokeWidth=0.6).encode(
        x=alt.X(f"{eje}:N", sort=orden, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("sum(Monto):Q", title="MXN", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("Categoría:N", scale=COLOR_CATS,
                        legend=alt.Legend(orient="bottom", title=None, columns=3, labelLimit=0)),
        order=alt.Order("Categoría:N"),
        tooltip=[eje, "Categoría", alt.Tooltip("Monto:Q", format="$,.2f")])
    puntos = alt.Chart(puntos_df).mark_point(shape="circle", filled=True, fill="#FFFFFF", stroke="#16161A",
                                             strokeWidth=4, size=200 if ancho_barra < 30 else 240, opacity=1).encode(
        x=alt.X(f"{eje}:N", sort=orden), y="Te entró:Q",
        tooltip=[eje, alt.Tooltip("Te entró:Q", format="$,.2f")])
    return (barras + puntos).properties(height=300).configure(background="transparent").configure_view(
        stroke=None).configure_axis(**EJES).configure_legend(**LEYENDA)


with t_hist:
    # ---- dia por dia: ultimas dos semanas hasta el dia elegido
    pinta('<h3 class="sub">Día por día</h3>')
    dias_g = [dia - timedelta(days=k) for k in range(13, -1, -1)]
    et = lambda d: f"{d.day} {MESES_CORTOS[d.month - 1]}"
    filas_d = [{"Día": et(motor.a_fecha(g["fecha"])), "Categoría": cat_grafica(g), "Monto": float(g["monto"])}
               for g in estado["gastos"] if dias_g[0] <= motor.a_fecha(g["fecha"]) <= dia]
    entro_d = [{"Día": et(d), "Te entró": sum(float(i["monto"]) for i in estado["ingresos"]
                                              if motor.a_fecha(i["fecha"]) == d)} for d in dias_g]
    if not filas_d and not any(e["Te entró"] for e in entro_d):
        pinta('<p class="tenue">En estas dos semanas aún no hay movimientos.</p>')
    else:
        dfd = pd.DataFrame(filas_d or [{"Día": et(dia), "Categoría": "Necesidades", "Monto": 0.0}])
        st.altair_chart(grafica_barras(dfd, pd.DataFrame([e for e in entro_d if e["Te entró"] > 0] or entro_d[-1:]), "Día", [et(d) for d in dias_g], 18),
                        width="stretch")
        st.caption("Cada barra es lo que gastaste ese día, por tipo de gasto. El círculo blanco es lo que te entró. "
                   "Si la barra pasa el círculo, ese día gastaste más de lo que ganaste.")

    # ---- mes por mes
    meses = reportes.resumen_mensual(estado["ingresos"], estado["gastos"])
    if meses:
        pinta('<h3 class="sub">Mes por mes</h3>')
        largo = []
        for m in meses:
            a_, mm = m["mes"].split("-")
            etiqueta = f"{MESES_CORTOS[int(mm) - 1]} {a_[2:]}"
            for cat, clave in (("Necesidades", "necesidades"), ("Gustos", "deseos"),
                               ("Gastos hormiga", "hormiga"), ("Ahorro", "ahorro"), ("Deudas", "deuda")):
                largo.append({"Mes": etiqueta, "orden": m["mes"], "Categoría": cat, "Monto": m[clave]})
        dfl = pd.DataFrame(largo)
        ingresos_m = pd.DataFrame([{"Mes": r["Mes"], "Te entró": m["ingreso"]}
                                   for r, m in zip(dfl.drop_duplicates("Mes").to_dict("records"), meses)])
        orden_meses = list(dict.fromkeys(dfl.sort_values("orden")["Mes"]))
        st.altair_chart(grafica_barras(dfl, ingresos_m, "Mes", orden_meses, 34), width="stretch")
        st.caption("El círculo blanco es todo lo que te entró ese mes. El mes en curso todavía no está completo.")
        tabla = pd.DataFrame([{
            "Mes": f"{MESES[int(m['mes'][5:]) - 1].capitalize()} {m['mes'][:4]}", "Te entró": m["ingreso"],
            "Gastado": m["gasto_total"], "Saldo": m["saldo"], "% consumido": m["pct_consumido"],
            "Estado": m["estado"]} for m in meses])
        st.dataframe(tabla, hide_index=True, width="stretch", column_config={
            "Te entró": st.column_config.NumberColumn(format="dollar", help="La suma de tus ingresos de ese mes."),
            "Gastado": st.column_config.NumberColumn(format="dollar"),
            "Saldo": st.column_config.NumberColumn(format="dollar"),
            "% consumido": st.column_config.NumberColumn(format="%.1f %%")})

    pinta('<h3 class="sub">Descargar reportes</h3>')
    d1, d2, d3 = st.columns(3)
    d1.download_button("Gastos (CSV)", reportes.exportar_csv(estado["gastos"]),
                       file_name=f"finai_gastos_{date.today().isoformat()}.csv", mime="text/csv", width="stretch",
                       disabled=not estado["gastos"])
    d2.download_button("Ingresos (CSV)", reportes.exportar_ingresos_csv(estado["ingresos"]),
                       file_name=f"finai_ingresos_{date.today().isoformat()}.csv", mime="text/csv", width="stretch",
                       disabled=not estado["ingresos"])
    try:
        pdf = reportes.reporte_pdf(estado["ingresos"], estado["gastos"], periodo, fecha_ref)
        d3.download_button("Reporte del periodo (PDF)", pdf, file_name=f"finai_reporte_{hch['inicio']}.pdf",
                           mime="application/pdf", width="stretch")
    except ImportError:
        d3.caption("Instala fpdf2 para exportar PDF.")
