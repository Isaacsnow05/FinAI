"""
Clasificacion de gastos escritos en lenguaje natural.

Orden de intentos:
  1. Cache local (data/cache_clasificacion.json): si la descripcion ya se clasifico, no se vuelve a consultar.
  2. Gemini (si hay API key y el paquete google-genai): devuelve JSON con la categoria.
  3. Diccionario local de palabras clave (respaldo, funciona sin internet).
Gemini NUNCA hace calculos: solo etiqueta texto y, opcionalmente, reescribe recomendaciones.
"""
import json
import os
import re
import unicodedata

BASE = os.path.dirname(__file__)
RUTA_PALABRAS = os.path.join(BASE, "palabras_clave.json")
RUTA_CACHE = os.path.join(os.path.dirname(BASE), "datos", "cache_clasificacion.json")

CATEGORIAS_VALIDAS = ["Necesidades", "Deseos", "Gastos Hormiga", "Ahorro/Deudas"]
SUBTIPOS_VALIDOS = ["ahorro", "deuda", None]


def normalizar(texto):
    """Minusculas, sin acentos ni signos."""
    t = unicodedata.normalize("NFD", str(texto).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


def _cargar_palabras():
    with open(RUTA_PALABRAS, encoding="utf-8") as f:
        return json.load(f)


def clasificar_local(descripcion, palabras=None):
    """
    Respaldo por diccionario. Devuelve {"categoria", "subtipo", "origen"}.
    Si ninguna palabra coincide, se asigna 'Deseos' con origen 'sin_coincidencia'
    para que el usuario pueda corregirlo en la interfaz.
    """
    palabras = palabras or _cargar_palabras()
    texto = " " + normalizar(descripcion) + " "
    for clave, lista in palabras.items():
        categoria, _, subtipo = clave.partition("|")
        for p in lista:
            # coincidencia por palabra completa (o por prefijo del plural simple)
            if re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(s|es)?(?![a-z0-9])", texto):
                return {"categoria": categoria, "subtipo": subtipo or None, "origen": "diccionario"}
    return {"categoria": "Deseos", "subtipo": None, "origen": "sin_coincidencia"}


# ---------------------------------------------------------------- cache
def _leer_cache():
    try:
        with open(RUTA_CACHE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _guardar_cache(cache):
    os.makedirs(os.path.dirname(RUTA_CACHE), exist_ok=True)
    with open(RUTA_CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- Gemini
_CLIENTE = {}


def _cliente_gemini():
    """Devuelve el cliente de Gemini o None si no se puede usar (sin llave o sin paquete).
    Se crea una sola vez y espera como maximo 10 s: si Gemini no responde, entra el diccionario."""
    if "c" in _CLIENTE:
        return _CLIENTE["c"]
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    llave = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not llave:
        return None
    try:
        from google import genai
        from google.genai import types
        _CLIENTE["c"] = genai.Client(api_key=llave.strip(), http_options=types.HttpOptions(timeout=10000))
        return _CLIENTE["c"]
    except Exception:
        return None


def _modelo():
    """El nombre del modelo se configura en .env (cambia con el tiempo en la documentacion de Google)."""
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def _json_de_texto(texto):
    """Extrae el primer arreglo/objeto JSON de la respuesta (por si viene con ```json)."""
    m = re.search(r"(\[.*\]|\{.*\})", texto, re.S)
    return json.loads(m.group(1)) if m else None


def clasificar_gemini(descripciones, cliente=None):
    """
    Clasifica una lista de descripciones con una sola llamada a Gemini.
    Devuelve dict {descripcion: {"categoria","subtipo","origen"}} solo con las que se pudieron validar.
    Cualquier error (red, cuota, JSON invalido) devuelve {} y el sistema usa el diccionario.
    """
    cliente = cliente or _cliente_gemini()
    if cliente is None or not descripciones:
        return {}
    lista = [{"i": i, "descripcion": d} for i, d in enumerate(descripciones)]
    prompt = (
        "Clasifica cada gasto personal (México) en UNA categoria: "
        "Necesidades (renta, comida basica, transporte publico, salud, servicios, escuela), "
        "Deseos (ocio, restaurantes, ropa, suscripciones, apps de transporte), "
        "Gastos Hormiga (compras pequeñas y frecuentes: cafe, botana, refresco, antojos), "
        "Ahorro/Deudas (ahorro, inversion, pago de tarjeta o prestamo). "
        "Si es Ahorro/Deudas indica subtipo 'ahorro' o 'deuda'; en otro caso subtipo null. "
        "Responde SOLO con un arreglo JSON de objetos "
        '{"i": numero, "categoria": "...", "subtipo": "ahorro"|"deuda"|null}. '
        "Gastos: " + json.dumps(lista, ensure_ascii=False)
    )
    try:
        resp = cliente.models.generate_content(model=_modelo(), contents=prompt)
        datos = _json_de_texto(resp.text)
    except Exception:
        return {}
    salida = {}
    for d in datos or []:
        try:
            cat, sub, i = d["categoria"], d.get("subtipo"), int(d["i"])
        except (KeyError, TypeError, ValueError):
            continue
        if cat in CATEGORIAS_VALIDAS and sub in SUBTIPOS_VALIDOS and 0 <= i < len(descripciones):
            salida[descripciones[i]] = {"categoria": cat, "subtipo": sub if cat == "Ahorro/Deudas" else None,
                                        "origen": "gemini"}
    return salida


def clasificar_lote(descripciones, usar_gemini=True):
    """Clasifica varias descripciones: cache -> Gemini -> diccionario."""
    cache = _leer_cache()
    resultado, pendientes = {}, []
    for d in descripciones:
        clave = normalizar(d)
        if clave in cache:
            resultado[d] = dict(cache[clave], origen="cache")
        else:
            pendientes.append(d)
    if pendientes and usar_gemini:
        for d, r in clasificar_gemini(pendientes).items():
            resultado[d] = r
            cache[normalizar(d)] = {"categoria": r["categoria"], "subtipo": r["subtipo"]}
        _guardar_cache(cache)
    for d in pendientes:
        if d not in resultado:
            resultado[d] = clasificar_local(d)
    return resultado


def clasificar(descripcion, usar_gemini=True):
    return clasificar_lote([descripcion], usar_gemini)[descripcion]


# ---------------------------------------------------- redaccion opcional
def _numeros(texto):
    return sorted(re.findall(r"\d+(?:[.,]\d+)?", texto.replace(",", "")))


def redactar(texto_original, usar_gemini=True):
    """
    Pide a Gemini que reescriba la recomendacion con un tono amable.
    Candado anti-alucinacion: si los numeros del texto nuevo no son exactamente los del original,
    se descarta y se muestra el texto original de la regla.
    El resultado se guarda en cache para no llamar a la API en cada recarga de la pantalla.
    """
    if not usar_gemini:
        return texto_original
    cache = _leer_cache()
    clave = "redaccion|" + normalizar(texto_original)
    if clave in cache:
        return cache[clave]["texto"]
    cliente = _cliente_gemini()
    if cliente is None:
        return texto_original
    try:
        resp = cliente.models.generate_content(
            model=_modelo(),
            contents="Reescribe con tono amable y claro en maximo 2 frases, sin cambiar ninguna cifra "
                     "ni agregar datos nuevos: " + texto_original)
        nuevo = (resp.text or "").strip()
    except Exception:
        return texto_original
    final = nuevo if nuevo and _numeros(nuevo) == _numeros(texto_original) else texto_original
    cache[clave] = {"texto": final}
    _guardar_cache(cache)
    return final
