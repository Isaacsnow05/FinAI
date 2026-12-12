"""
Hoja de estilos de la interfaz.

Direccion visual: senaletica del Metro de la Ciudad de Mexico.
- Cada categoria es una linea con su color: Necesidades L2 azul, Deseos L7 naranja,
  Gastos hormiga L5 amarillo, Ahorro L8 verde, Deudas L9 cafe.
- El rosa de la Linea 1 (oscurecido para contraste AA) se reserva para acciones y seleccion.
- El estado financiero es una ruta de cinco estaciones; el limite de cada categoria es una
  estacion de transbordo; los codigos de regla se muestran como insignias de linea.
Tipografia: Outfit para la interfaz, DM Mono solo para montos.
"""

LINEAS = {
    "Necesidades": "#005EB8",
    "Deseos": "#E87722",
    "Gastos Hormiga": "#FFD100",
    "Ahorro": "#009A44",
    "Deudas": "#6E4535",
}
ESTADOS = ["Saludable", "Atención", "Riesgo moderado", "Riesgo alto", "Crítico"]
ESTADO_COLOR = {
    "Saludable": "#009A44",
    "Atención": "#E0A800",
    "Riesgo moderado": "#E87722",
    "Riesgo alto": "#DA291C",
    "Crítico": "#8E1016",
}
# Color de la insignia de cada regla: la linea de la categoria que vigila
REGLA_COLOR = {
    "R1": ("#DA291C", "#FFFFFF"), "R2": ("#FFD100", "#16161A"), "R3": ("#E87722", "#16161A"),
    "R4": ("#009A44", "#16161A"), "R5": ("#005EB8", "#FFFFFF"), "R6": ("#6E4535", "#FFFFFF"),
    "E5": ("#009A44", "#16161A"),
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300..700&family=DM+Mono:wght@400;500&display=swap');

:root{
  --suelo:#F2F2EF; --hoja:#FFFFFF; --tinta:#16161A; --tinta-2:#38383F; --tenue:#4F4F57;
  --borde:#D9D9D4; --via:#CFCFCA;
  --rosa:#B0136E; --rosa-hover:#8F0F59; --rosa-suave:#F8E0EE;
  --rojo:#C4211A;
  --ease-out:cubic-bezier(0.23, 1, 0.32, 1);
  --t:160ms;
}

/* ---------- base ---------- */
html, body, .stApp, .stMarkdown, p, label, button, input, textarea, select, li, td, th{
  font-family:'Outfit', system-ui, sans-serif;
}
[data-testid="stIconMaterial"]{ font-family:'Material Symbols Rounded' !important; }
.stApp{ background:var(--suelo); color:var(--tinta); }
.block-container{ padding-top:2rem; max-width:1200px; }
[data-testid="stHeader"]{ background:transparent; }
[data-testid="stDecoration"]{ display:none; }
[data-testid="stHeaderActionElements"], .stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a{ display:none !important; }
h1, h2, h3, h4{ font-family:'Outfit', system-ui, sans-serif !important; color:var(--tinta); text-wrap:balance; }
p{ text-wrap:pretty; }
::selection{ background:var(--rosa-suave); color:var(--tinta); }
input, textarea{ caret-color:var(--rosa); }
.mono, .num{ font-family:'DM Mono', ui-monospace, monospace; font-variant-numeric:tabular-nums; }
*{ scrollbar-color:#BDBDB7 transparent; }

/* foco visible y consistente */
button:focus-visible, a:focus-visible, [role="tab"]:focus-visible, input:focus-visible, textarea:focus-visible,
select:focus-visible, summary:focus-visible, [role="combobox"]:focus-visible{
  outline:2px solid var(--rosa) !important; outline-offset:2px;
}
[data-testid="stSidebar"] *:focus-visible{ outline-color:#FFFFFF !important; }
.sr-only{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; }

/* ---------- barra lateral (tema oscuro desde config.toml) ---------- */
[data-testid="stSidebarUserContent"]{ padding-top:.25rem; }
.marca{ display:flex; flex-direction:column; gap:.35rem; padding-bottom:1.1rem; margin-bottom:.3rem;
  border-bottom:1px solid #34343B; }
.marca-logo{ display:block; line-height:0; }
.marca-logo svg{ width:172px; height:auto; display:block; }
.marca-txt{ display:flex; flex-direction:column; line-height:1.15; }
.marca-nombre{ font-size:1.35rem; font-weight:600; color:#FFFFFF; letter-spacing:-.02em; }
.marca-sub{ font-size:.8rem; color:#A9A9B0; }
.lateral-titulo{ font-size:.95rem; font-weight:600; margin:1.3rem 0 .3rem; color:#FFFFFF; }

/* ---------- botones ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button,
[data-testid="stPopover"] button{
  min-height:44px; border-radius:10px; font-weight:500;
  transition:transform var(--t) var(--ease-out), background-color var(--t) ease, border-color var(--t) ease, color var(--t) ease;
}
.stButton > button:active, .stDownloadButton > button:active, [data-testid="stFormSubmitButton"] > button:active{
  transform:scale(0.97);
}
@media (hover:hover) and (pointer:fine){
  .stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover{
    background:var(--rosa-hover); border-color:var(--rosa-hover);
  }
}
.stButton > button[kind="tertiary"]{ min-height:44px; padding:0; color:var(--tenue); font-size:.85rem;
  text-decoration:underline; text-underline-offset:3px; }

/* pestañas */
[data-baseweb="tab-list"]{ gap:1.75rem; border-bottom:1px solid var(--borde); }
[data-baseweb="tab"]{ padding:.7rem 0 !important; background:transparent !important; min-height:44px; }
[data-baseweb="tab"] p{ font-size:1rem; font-weight:500; color:var(--tenue); white-space:nowrap; }
[data-baseweb="tab-list"]{ overflow-x:auto; scrollbar-width:none; flex-wrap:nowrap; }
[role="tablist"]{ overflow-x:auto; scrollbar-width:none; flex-wrap:nowrap; }
[role="tab"]{ flex:0 0 auto !important; min-height:44px; }
[role="tab"] p{ white-space:nowrap !important; font-size:1rem; font-weight:500; }
[data-baseweb="tab"][aria-selected="true"] p{ color:var(--tinta); }
[data-baseweb="tab-highlight"]{ background:var(--rosa) !important; height:3px !important; border-radius:3px; }
[data-baseweb="tab-border"]{ display:none; }
[data-testid="stTabs"] [role="tabpanel"]{ padding-top:1.5rem; }
[data-testid="stExpander"] details{ border-radius:16px; background:var(--hoja); }
[data-testid="stCaptionContainer"]{ max-width:75ch; }
[data-testid="InputInstructions"]{ display:none; }  /* pista en inglés "Press Enter to submit form" */
[data-testid="stCaptionContainer"] p{ font-size:.9375rem; color:var(--tenue); }
[data-testid="stSidebarHeader"]{ height:2.5rem; padding-top:.5rem; }

/* ---------- encabezado: estado como ruta ---------- */
.estado{ background:var(--hoja); border:1px solid var(--borde); border-radius:16px; padding:1.25rem 1.75rem 1.2rem; }
.estado-cab{ display:flex; justify-content:space-between; align-items:baseline; gap:1rem; flex-wrap:wrap; }
.estado h1{ font-size:2.25rem; font-weight:600; letter-spacing:-.03em; line-height:1.05; margin:0; padding:0; }
.estado-periodo{ font-size:.95rem; color:var(--tinta-2); margin:0; }
.estado-frase{ font-size:1.2rem; margin:.55rem 0 0; color:var(--tinta); }
.estado-frase b{ font-family:'DM Mono', monospace; font-weight:500; font-variant-numeric:tabular-nums; }
.estado-diag{ font-size:.95rem; color:var(--tinta-2); margin:.3rem 0 0; max-width:70ch; }

.ruta-caja{ position:relative; margin-top:1.6rem; }
.ruta{ list-style:none; position:relative; display:flex; margin:0; padding:0; }
.ruta::before{ content:""; position:absolute; left:10%; right:10%; top:15px; height:8px; border-radius:8px; background:var(--via); }
.ruta-hecha{ position:absolute; left:10%; top:15px; height:8px; border-radius:8px; }
.ruta li{ flex:1; position:relative; display:flex; flex-direction:column; align-items:center; gap:.55rem; margin:0; padding:0; }
.ruta li::marker{ content:none; }
.ruta .pt{ width:22px; height:22px; margin-top:8px; border-radius:50%; background:var(--hoja);
  border:4px solid var(--tinta); position:relative; z-index:1; }
.ruta li.pasada .pt{ border-color:var(--tinta-2); }
.ruta li.actual .pt{ width:38px; height:38px; margin-top:0; border:5px solid var(--hoja);
  box-shadow:0 0 0 3px var(--tinta), 0 2px 6px rgba(22,22,26,.25); }
.ruta .nom{ font-size:.85rem; color:var(--tenue); text-align:center; line-height:1.2; }
.ruta li.actual .nom{ color:var(--tinta); font-weight:600; font-size:.95rem; }

/* ---------- cifras ---------- */
.cifras{ display:grid; grid-template-columns:repeat(4, 1fr); margin:1rem 0 2rem; background:var(--hoja);
  border:1px solid var(--borde); border-radius:16px; }
.cifra{ display:flex; flex-direction:column; gap:.2rem; padding:1.1rem 1.4rem; border-left:1px solid var(--borde); min-width:0; }
.cifra:first-child{ border-left:none; }
.cifra-et{ font-size:.85rem; color:var(--tinta-2); font-weight:500; }
.cifra-val{ font-family:'DM Mono', monospace; font-size:clamp(1.3rem, 2.2vw, 1.75rem); font-weight:500; letter-spacing:-.01em;
  font-variant-numeric:tabular-nums; color:var(--tinta); white-space:nowrap; }
.cifra-val.neg{ color:var(--rojo); }
.cifra-nota{ font-size:.85rem; color:var(--tenue); }

h2.seccion{ font-size:1.35rem; font-weight:600; letter-spacing:-.01em; margin:0 0 .75rem; padding:0; }
h3.sub{ font-size:1.15rem; font-weight:600; margin:0 0 .35rem; padding:0; }
.tenue{ color:var(--tenue); font-size:.95rem; }
.vacio{ background:var(--hoja); border:1px solid var(--borde); border-radius:16px; padding:2.5rem; max-width:640px; }
.vacio h1{ font-size:2rem; font-weight:600; margin:0 0 .5rem; padding:0; }
.vacio p{ font-size:1.05rem; color:var(--tinta-2); margin:0; }

/* ---------- lineas por categoria ---------- */
.lineas{ display:flex; flex-direction:column; gap:1.35rem; margin-top:1rem; }
.linea-cab{ display:flex; align-items:center; gap:.6rem; flex-wrap:wrap; }
.linea-badge{ width:14px; height:14px; border-radius:4px; flex:none; box-shadow:inset 0 0 0 1px rgba(22,22,26,.35); }
.linea-nom{ font-weight:500; font-size:1rem; }
.linea-pct{ margin-left:auto; font-family:'DM Mono', monospace; font-size:1.05rem; font-weight:500;
  font-variant-numeric:tabular-nums; }
.linea.fuera .linea-pct{ color:var(--rojo); }
.linea-via{ position:relative; height:10px; margin:.95rem 0 .5rem; border-radius:10px; background:var(--via); }
.linea-via::after{ content:""; position:absolute; inset:0; border-radius:10px; opacity:.55;
  background:repeating-linear-gradient(to right, transparent 0 calc(10% - 1px), var(--hoja) calc(10% - 1px) 10%); }
.linea-relleno{ position:absolute; left:0; top:0; bottom:0; border-radius:10px; box-shadow:inset 0 0 0 1px rgba(22,22,26,.35); }
.linea-tren{ position:absolute; top:50%; width:18px; height:18px; border-radius:50%; transform:translate(-50%,-50%);
  border:4px solid var(--hoja); box-shadow:0 0 0 1px rgba(22,22,26,.35); z-index:2; }
.linea-limite{ position:absolute; top:50%; width:24px; height:24px; border-radius:50%; transform:translate(-50%,-50%);
  background:transparent; border:4px solid var(--tinta); box-shadow:0 0 0 2px var(--hoja); z-index:3; }
.linea-ref{ font-size:.8rem; color:var(--tenue); min-width:5.2rem; text-align:right; }
.linea-pie{ display:flex; justify-content:space-between; gap:1rem; font-size:.875rem; color:var(--tenue); }
.linea-pie .monto{ font-family:'DM Mono', monospace; font-variant-numeric:tabular-nums; color:var(--tinta-2); }
.linea.fuera .linea-pie .aviso{ color:var(--rojo); font-weight:500; }
.linea-pie .aviso.bien{ color:#00703A; font-weight:500; }
.linea-guia{ font-size:.8125rem !important; color:var(--tenue); margin:.15rem 0 0 !important; }
.linea-pie .aviso svg{ width:13px; height:13px; vertical-align:-2px; margin-right:.2rem; }
.linea.anidada{ margin-left:1.6rem; }

/* ---------- confirmacion de registro ---------- */
.registro-ok{ display:flex; align-items:center; gap:.7rem; margin:.25rem 0 1.5rem; padding:.8rem 1.1rem;
  background:var(--hoja); border:1px solid var(--borde); border-left:5px solid #009A44; border-radius:10px; font-size:.95rem; }

/* ---------- cadena de reglas ---------- */
.cadena{ display:flex; flex-wrap:wrap; align-items:center; gap:.45rem; margin:0 0 1.5rem; padding:.75rem 1rem;
  background:var(--hoja); border:1px solid var(--borde); border-radius:10px; }
.cadena-et{ font-size:.8125rem; font-weight:500; color:var(--tinta-2); margin-right:.35rem; }
.cadena-r{ font-family:'DM Mono', monospace; font-weight:500; font-size:.875rem; padding:.2rem .55rem; border-radius:6px;
  box-shadow:inset 0 0 0 1px rgba(22,22,26,.25); }
.cadena-f{ color:var(--tenue); }
.cadena-est{ font-weight:600; font-size:.95rem; padding:.15rem .7rem; border:3px solid; border-radius:999px; }
.aviso-r .dato{ font-size:.875rem; color:var(--tinta-2); margin:0 0 .5rem; }
.tag-ia{ display:inline-block; font-size:.75rem; font-weight:500; color:var(--rosa); border:1px solid currentColor;
  border-radius:999px; padding:0 .5rem; margin-left:.25rem; vertical-align:1px; white-space:nowrap; }

/* ---------- avisos (recomendaciones) ---------- */
.aviso-r{ padding:1.15rem 1.25rem; margin-bottom:.75rem; background:var(--hoja); border:1px solid var(--borde);
  border-left:6px solid var(--tinta); border-radius:16px; }
.aviso-r .consejo{ font-size:1.05rem; color:var(--tinta); }
.cadena-n{ font-size:.875rem; color:var(--tinta-2); }

/* ---------- mis gastos en tarjetas ---------- */
.movs{ list-style:none; margin:0 0 1rem !important; padding:0 !important; background:var(--hoja); border:1px solid var(--borde); border-radius:16px; }
.mov{ display:flex; align-items:center; gap:.8rem; padding:.85rem 1.1rem !important; margin:0 !important; border-top:1px solid #ECECE8; }
.mov:first-child{ border-top:none; }
.mov::marker{ content:none; }
.mov-txt{ display:flex; flex-direction:column; min-width:0; flex:1; }
.mov-txt b{ font-weight:500; font-size:1rem; overflow-wrap:anywhere; }
.mov-txt span{ font-size:.875rem; color:var(--tenue); }
.mov-monto{ font-size:1.1rem; font-weight:500; white-space:nowrap; flex:none; }
.meta-falta{ font-size:1.15rem; margin:.4rem 0 0; }
.insignia-r{ width:44px; height:44px; border-radius:11px; display:grid; place-items:center;
  font-weight:700; font-size:1rem; letter-spacing:-.01em; }
.aviso-r h4{ font-size:1.05rem; font-weight:600; margin:0; padding:0; }
.aviso-r .cuando{ font-size:.8125rem; color:var(--tenue); margin:.5rem 0 0; }
.aviso-r p{ margin:0 0 .45rem; line-height:1.5; font-size:.95rem; }
.aviso-r .porque{ font-size:.88rem; color:var(--tinta-2); padding-top:.5rem; margin-top:.4rem; border-top:1px solid #ECECE8; }

/* ---------- metas: la meta es una linea con cinco estaciones ---------- */
.meta{ background:var(--hoja); border:1px solid var(--borde); border-radius:16px; padding:1.25rem 1.4rem 1.1rem; margin-bottom:.9rem; }
.meta-cab{ display:flex; align-items:baseline; justify-content:space-between; gap:1rem; flex-wrap:wrap; }
.meta-cab h4{ font-size:1.2rem; font-weight:600; margin:0; padding:0; }
.meta-cab .num{ font-size:1rem; color:var(--tinta-2); }
.meta-cab .num b{ color:var(--tinta); font-weight:500; }
.meta .ruta-caja{ margin-top:1.1rem; }
.meta .ruta .nom{ font-size:.8125rem; }
.meta .ruta li.actual .nom{ font-size:.85rem; }
.meta-datos{ display:flex; flex-wrap:wrap; gap:.3rem 1.4rem; font-size:.85rem; color:var(--tinta-2); margin-top:.9rem; }
.insignias{ display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.8rem; }
.insignia{ font-size:.8125rem; padding:.3rem .7rem; border-radius:6px; border:1px solid var(--borde); color:var(--tenue); }
.insignia.si{ background:var(--tinta); border-color:var(--tinta); color:#FFFFFF; font-weight:500; }

@media (max-width: 900px){
  .estado{ padding:1.4rem 1.2rem; }
  .estado h1{ font-size:2rem; }
  .cifras{ grid-template-columns:repeat(2, 1fr); }
  .cifra:nth-child(3){ border-left:none; }
  .cifra:nth-child(n+3){ border-top:1px solid var(--borde); }
  .ruta .nom{ font-size:.8125rem; }
}
@media (max-width: 560px){
  .block-container{ padding-left:1rem; padding-right:1rem; }
  .estado{ padding:1.1rem 1rem; }
  .estado h1{ font-size:1.75rem; }
  .estado-frase{ font-size:1.05rem; }
  .cifras{ grid-template-columns:1fr; }
  .cifra{ border-left:none; border-top:1px solid var(--borde); padding:.85rem 1.1rem; }
  .cifra:first-child{ border-top:none; }
  /* en pantallas angostas solo se lee la estacion actual; las demas quedan para lectores de pantalla */
  .ruta li:not(.actual) .nom{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }
  .linea.anidada{ margin-left:.9rem; }
  .linea-ref{ min-width:0; }
  [data-baseweb="tab-list"]{ gap:1.25rem; }
  .cadena-est{ margin-left:0; }
}
@media (prefers-reduced-motion: reduce){
  *{ transition-duration:0ms !important; }
}
/* ---------- uso diario ---------- */
.st-key-almacen{ display:none !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{ color:#C9C9CF !important; }
.cifra-val.mas, .mov-monto.mas, .dia-cab b.mas{ color:#00703A; }
.dia-cab{ display:flex; justify-content:space-between; align-items:baseline; gap:.75rem; flex-wrap:wrap;
  margin:1.25rem 0 .5rem !important; padding:0 !important; font-size:1rem !important; font-weight:600 !important; }
.dia-cab .num{ font-size:.875rem; font-weight:400; color:var(--tenue); }
.dia-cab .num b{ font-weight:600; color:var(--tinta-2); }
</style>
"""
