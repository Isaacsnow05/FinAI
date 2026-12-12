# FinAI

Asistente de gestión de gastos personales basado en conocimiento (reglas de producción) y lenguaje natural.
Proyecto final de Fundamentos de Inteligencia Artificial, ESCOM-IPN, grupo 4BM2.

## Instalación (macOS / Linux)
```
cd FinAI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
En Windows: `.venv\Scripts\activate` en lugar de `source .venv/bin/activate`.

## Llave de Gemini (opcional)
Copia `.env.example` como `.env` y pega tu llave de https://aistudio.google.com/ . Sin llave, FinAI funciona con el diccionario local.
No compartas el archivo `.env`.

## Ejecutar la aplicación
```
streamlit run app.py
```
Se abre en http://localhost:8501

## Pruebas
```
python pruebas/ejecutar_pruebas.py        # 12 perfiles contra el motor de reglas
python pruebas/evaluar_nlp.py             # clasificación con diccionario local
python pruebas/evaluar_nlp.py --gemini    # clasificación con Gemini (necesita .env)
python pruebas/evaluar_nlp.py --validacion  # 30 gastos no usados para ajustar el diccionario
python pruebas/probar_extras.py           # reportes (CSV, PDF, resumen mensual) y metas de ahorro
```
Los resultados se guardan en `resultados/`.

## Estructura
- `app.py`: interfaz Streamlit.
- `finai/motor.py`: normalización, hechos y encadenamiento hacia adelante.
- `finai/reglas.json`: base de conocimiento (R1 a R6 y reglas de estado).
- `finai/nlp.py`: clasificación (caché, Gemini, diccionario) y redacción con candado numérico.
- `finai/palabras_clave.json`: diccionario de respaldo.
- `finai/datos.py`: guardado en `datos/estado.json` (ingreso, gastos y metas).
- `finai/reportes.py`: exportación a CSV, resumen mensual y reporte PDF (fpdf2).
- `finai/metas.py`: metas de ahorro con progreso, niveles, racha semanal e insignias.
- `pruebas/`: casos de prueba, gastos etiquetados y `probar_extras.py`.

## Publicar en Streamlit Community Cloud
1. En https://share.streamlit.io inicia sesión con GitHub y elige **Create app**.
2. Repositorio `FinAI`, rama `main`, archivo `app.py`.
3. En **Advanced settings → Secrets** pega:
```
GEMINI_API_KEY = "tu_llave"
GEMINI_MODEL = "gemini-3.5-flash-lite"
FINAI_SOLO_SESION = "1"
```
4. **Deploy**. Cada persona guarda sus datos en **su propio navegador** (localStorage): solo ella los ve, siguen ahí cada vez que vuelve a abrir la página y nada se guarda en el servidor. Para pasarlos a otro dispositivo se usa **Descargar respaldo / Subir un respaldo** en la barra lateral. (`FINAI_SOLO_SESION = "1"` solo evita leer el `datos/estado.json` de la versión anterior.)

Ver `CUMPLIMIENTO.md` para la comparación contra la propuesta.
