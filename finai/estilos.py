"""Hoja de estilos de la interfaz (direccion visual organica: tonos tierra, Fraunces + Epilogue, grano)."""

_GRANO = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'>"
    "<filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/>"
    "<feColorMatrix values='0 0 0 0 .18 0 0 0 0 .16 0 0 0 0 .1 0 0 0 .55 0'/></filter>"
    "<rect width='100%' height='100%' filter='url(%23g)'/></svg>\")"
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT@9..144,300..700,50..100&family=Epilogue:wght@400;500;600&display=swap');

:root{
  --arena:#E8DCC7; --arena-2:#DDCDB2; --avena:#D4B895;
  --tinta:#2F2A1E; --tinta-2:#5A5140; --tenue:#7D705A;
  --musgo:#606C38; --salvia:#8B9D83; --arcilla:#B08B6E; --terracota:#C66B3D; --ocre:#C08E3A;
  --linea:rgba(47,42,30,.14);
  --suave:cubic-bezier(.33,.0,.2,1);
}

/* ---------- base ---------- */
html, body, .stApp, .stMarkdown, p, label, button, input, textarea, select, li, td, th{
  font-family:'Epilogue', system-ui, sans-serif;
}
[data-testid="stIconMaterial"], .material-symbols-rounded{ font-family:'Material Symbols Rounded' !important; }
.stApp{ background-color:var(--arena); color:var(--tinta); }
.stApp::before{
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image:GRANO; opacity:.05; mix-blend-mode:multiply;
}
.block-container{ padding-top:2.2rem; max-width:1240px; }
[data-testid="stHeader"]{ background:transparent; }
[data-testid="stDecoration"]{ display:none; }
[data-testid="stHeaderActionElements"], .stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a, .stMarkdown h4 a{ display:none !important; }
h1,h2,h3,h4{ font-family:'Fraunces', Georgia, serif !important; color:var(--tinta); letter-spacing:-.01em; }
.hero-estado, .hero-estado *{ font-family:'Fraunces', Georgia, serif !important; }

/* ---------- barra lateral ---------- */
[data-testid="stSidebar"]{ background:#DCCBAE; border-right:1px solid var(--linea); }
[data-testid="stSidebar"] > div{ padding-top:1.2rem; }
.marca{ display:flex; flex-direction:column; gap:.15rem; padding:.2rem 0 1.1rem; margin-bottom:.4rem;
  border-bottom:1px solid var(--linea); }
.marca-nombre{ font-family:'Fraunces',serif; font-size:2rem; font-weight:600; line-height:1;
  font-variation-settings:'SOFT' 100, 'opsz' 144; color:var(--musgo); }
.marca-sub{ font-size:.82rem; color:var(--tinta-2); }
.lateral-titulo{ font-family:'Fraunces',serif; font-size:1.02rem; font-weight:600; margin:1.2rem 0 .35rem;
  color:var(--tinta); }

/* ---------- controles ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button{
  border-radius:999px; border:1px solid rgba(47,42,30,.28); background:transparent; color:var(--tinta);
  font-weight:500; padding:.5rem 1.1rem; transition:all .35s var(--suave);
}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover{
  border-color:var(--terracota); color:var(--terracota); background:rgba(198,107,61,.06);
}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"]{
  background:var(--musgo); border-color:var(--musgo); color:#F4ECDD;
}
.stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"]:hover{
  background:#4F5A2D; border-color:#4F5A2D; color:#F4ECDD;
}
.stButton > button[kind="tertiary"], .stButton > button[data-testid="stBaseButton-tertiary"]{
  border:none; padding:0; color:var(--tenue); font-size:.82rem; text-decoration:underline;
  text-underline-offset:3px; background:transparent;
}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"], .stDateInput > div > div{
  border-radius:14px !important; background:#F1E7D6 !important; border-color:rgba(47,42,30,.18) !important;
}
[data-baseweb="input"] input, [data-baseweb="base-input"] input{ background:transparent !important; }
[data-testid="stWidgetLabel"] p{ font-size:.84rem; color:var(--tinta-2); font-weight:500; }

/* pestañas */
[data-baseweb="tab-list"]{ gap:1.6rem; border-bottom:1px solid var(--linea); }
[data-baseweb="tab"]{ padding:.6rem 0 !important; background:transparent !important; }
[data-baseweb="tab"] p{ font-family:'Fraunces',serif; font-size:1.08rem; color:var(--tenue); }
[data-baseweb="tab"][aria-selected="true"] p{ color:var(--tinta); }
[data-baseweb="tab-highlight"]{ background:var(--terracota) !important; height:2px !important; border-radius:2px; }
[data-baseweb="tab-border"]{ display:none; }
[data-testid="stTabs"] [role="tabpanel"]{ padding-top:1.4rem; }

[data-testid="stExpander"]{ border:1px solid var(--linea); border-radius:18px; background:rgba(241,231,214,.5); }
[data-testid="stExpander"] summary p{ font-size:.9rem; color:var(--tinta-2); }
[data-testid="stDataFrame"], [data-testid="stDataEditor"]{ border-radius:16px; overflow:hidden;
  border:1px solid var(--linea); }
[data-testid="stForm"]{ border:none; padding:0; }
[data-testid="stCaptionContainer"]{ color:var(--tenue); }

/* ---------- encabezado con estado ---------- */
.hero{ position:relative; display:grid; grid-template-columns:1.5fr 1fr; align-items:center; gap:2rem;
  background:#EFE4D0; border-radius:32px; padding:2.4rem 2.8rem; overflow:hidden;
  border:1px solid rgba(47,42,30,.08); animation:surge .6s var(--suave) both; }
.hero-periodo{ font-size:.88rem; color:var(--tinta-2); margin:0 0 .7rem; }
.hero-estado{ font-family:'Fraunces',serif !important; font-weight:500; font-size:clamp(2.8rem,6vw,4.8rem);
  line-height:.95; margin:0 0 1rem; padding:0 !important; letter-spacing:-.035em;
  font-variation-settings:'SOFT' 100, 'opsz' 144; }
.hero-frase{ font-family:'Fraunces',serif; font-size:1.35rem; line-height:1.35; margin:0 0 .6rem; color:var(--tinta);
  max-width:42ch; font-weight:400; }
.hero-frase b{ font-weight:600; }
.hero-diag{ font-size:.95rem; color:var(--tinta-2); margin:0 0 .2rem; max-width:52ch; }
.hero-regla{ font-size:.8rem; color:var(--tenue); margin:.5rem 0 0; }
.hero-organismo{ position:relative; display:grid; place-items:center; min-height:240px; }
.organismo{ width:min(270px,100%); transform:scale(var(--escala)); transform-origin:center; }
.org-capa-1{ opacity:.22; transform-origin:110px 110px; animation:respira 7s ease-in-out infinite; }
.org-capa-2{ opacity:.9; transform-origin:110px 110px; animation:respira 7s ease-in-out infinite reverse; }
.organismo-cifra{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center;
  justify-content:center; color:#F6EEDF; text-align:center; pointer-events:none; }
.org-num{ font-family:'Fraunces',serif; font-size:3.1rem; font-weight:500; line-height:1;
  font-variant-numeric:tabular-nums; }
.org-num small{ font-size:1.3rem; margin-left:.1rem; }
.org-txt{ font-size:.78rem; line-height:1.25; margin-top:.35rem; opacity:.92; }

@keyframes respira{ 0%,100%{ transform:scale(1) rotate(0deg); } 50%{ transform:scale(1.045) rotate(4deg); } }
@keyframes surge{ from{ opacity:0; transform:translateY(10px); } to{ opacity:1; transform:none; } }

/* ---------- cifras ---------- */
.cifras{ display:grid; grid-template-columns:repeat(4,1fr); margin:1.4rem 0 2.2rem; animation:surge .6s .08s var(--suave) both; }
.cifra{ display:flex; flex-direction:column; gap:.2rem; padding:.3rem 1.6rem; border-left:1px solid var(--linea); }
.cifra:first-child{ border-left:none; padding-left:.4rem; }
.cifra-et{ font-size:.8rem; color:var(--tinta-2); font-weight:500; }
.cifra-val{ font-family:'Fraunces',serif; font-size:1.9rem; font-weight:500; letter-spacing:-.02em;
  font-variant-numeric:tabular-nums lining-nums; color:var(--tinta); }
.cifra-val.neg{ color:#8C3B22; }
.cifra-nota{ font-size:.78rem; color:var(--tenue); }

h2.seccion{ font-size:1.55rem; font-weight:500; margin:.2rem 0 .3rem; padding:0; }
h3.sub{ font-size:1.25rem; font-weight:500; margin:0 0 1rem; padding:0; }
.tenue{ color:var(--tenue); font-size:.95rem; }

/* ---------- bandas 50/30/20 ---------- */
.bandas{ display:flex; flex-direction:column; gap:1.25rem; }
.banda.anidada{ margin-left:1.4rem; padding-left:.9rem; border-left:2px solid rgba(47,42,30,.15); margin-top:-.4rem; }
.banda-cab{ display:flex; justify-content:space-between; align-items:baseline; margin-bottom:.45rem; }
.banda-nom{ font-weight:500; font-size:.95rem; }
.banda-pct{ font-family:'Fraunces',serif; font-size:1.35rem; font-weight:500; font-variant-numeric:tabular-nums; }
.banda-pct small{ font-size:.8rem; margin-left:.08rem; }
.banda-riel{ position:relative; height:14px; border-radius:999px; background:rgba(176,139,110,.22); }
.banda-relleno{ height:100%; border-radius:999px; background:var(--musgo); transition:width .5s var(--suave); }
.banda.fuera .banda-relleno{ background:var(--terracota); }
.banda.fuera .banda-pct{ color:#A4522B; }
.banda-marca{ position:absolute; top:-5px; bottom:-5px; width:2px; background:var(--tinta); border-radius:2px; }
.banda-ref{ font-family:'Epilogue',sans-serif; font-size:.74rem; color:var(--tenue); margin-left:.35rem; font-weight:400; }
.banda-pie{ display:flex; justify-content:space-between; font-size:.78rem; color:var(--tenue); margin-top:.4rem; }
.banda-pie .estado-txt{ font-weight:500; }
.banda.fuera .banda-pie .estado-txt{ color:#A4522B; }

/* ---------- recomendaciones ---------- */
.consejo{ display:grid; grid-template-columns:auto 1fr; gap:1.1rem; padding:1.25rem 1.4rem; margin-bottom:.9rem;
  background:#F1E7D6; border-radius:22px; border:1px solid rgba(47,42,30,.08);
  animation:surge .5s var(--suave) both; }
.consejo-regla{ font-family:'Fraunces',serif; font-weight:600; font-size:1rem; width:2.8rem; height:2.8rem;
  display:grid; place-items:center; border-radius:50%; background:var(--arena-2); color:var(--tinta); }
.consejo.riesgo .consejo-regla{ background:var(--terracota); color:#F6EEDF; }
.consejo.ok .consejo-regla{ background:var(--musgo); color:#F6EEDF; }
.consejo h4{ font-size:1.1rem; font-weight:600; margin:0 0 .15rem; padding:0; }
.consejo-umbral{ font-size:.76rem; color:var(--tenue); margin:0 0 .55rem; }
.consejo p{ margin:0 0 .5rem; line-height:1.5; }
.consejo-porque{ font-size:.86rem; color:var(--tinta-2); border-top:1px dashed rgba(47,42,30,.2);
  padding-top:.55rem; margin-top:.4rem !important; }

/* ---------- metas ---------- */
.planta{ width:100%; max-width:150px; display:block; margin:auto; }
.planta *{ transform-origin:80px 150px; }
.planta g.crece{ animation:crece .7s var(--suave) both; }
@keyframes crece{ from{ transform:scaleY(.6); opacity:0; } to{ transform:none; opacity:1; } }
.meta{ padding:.3rem 0 .2rem; }
.meta-cab{ display:flex; align-items:baseline; justify-content:space-between; gap:1rem; margin-bottom:.6rem; }
.meta-cab h4{ font-size:1.3rem; font-weight:500; margin:0; padding:0; }
.meta-nivel{ font-size:.8rem; color:var(--musgo); font-weight:600; white-space:nowrap; }
.meta-riel{ height:10px; border-radius:999px; background:rgba(176,139,110,.25); overflow:hidden; }
.meta-riel > div{ height:100%; border-radius:999px; background:linear-gradient(90deg,var(--salvia),var(--musgo));
  transition:width .5s var(--suave); }
.meta-datos{ display:flex; justify-content:space-between; font-size:.86rem; margin-top:.45rem; color:var(--tinta-2); }
.meta-datos b{ color:var(--tinta); font-weight:600; }
.meta-extra{ display:flex; flex-wrap:wrap; gap:.3rem 1.2rem; font-size:.8rem; color:var(--tenue); margin-top:.35rem; }
.insignias{ display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.7rem; }
.insignia{ font-size:.74rem; padding:.28rem .75rem; border-radius:999px; border:1px solid rgba(47,42,30,.2); }
.insignia.si{ background:var(--ocre); border-color:var(--ocre); color:#F6EEDF; font-weight:500; }
.insignia.no{ color:var(--tenue); border-style:dashed; }
.separador{ height:1px; background:var(--linea); margin:1.2rem 0; }

/* ---------- vacio ---------- */
.vacio{ background:#EFE4D0; border-radius:32px; padding:3rem; max-width:720px; }
.vacio h1{ font-size:2.6rem; font-weight:500; margin:0 0 .6rem; padding:0; }
.vacio p{ font-size:1.05rem; line-height:1.55; color:var(--tinta-2); }

@media (max-width: 900px){
  .hero{ grid-template-columns:1fr; padding:1.8rem; }
  .cifras{ grid-template-columns:repeat(2,1fr); row-gap:1.2rem; }
  .cifra:nth-child(3){ border-left:none; padding-left:.4rem; }
}
@media (prefers-reduced-motion: reduce){
  *{ animation:none !important; transition:none !important; }
}
</style>
""".replace("GRANO", _GRANO)
