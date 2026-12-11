# Cumplimiento de la propuesta

Comparación entre lo comprometido en la propuesta y lo que hace el sistema entregado.
Cifras obtenidas con los scripts de `pruebas/` el 10 de diciembre de 2026.

## Requerimientos funcionales

| RF | Requerimiento | Estado | Dónde se cumple |
|---|---|---|---|
| RF01 | Registrar y actualizar monto y frecuencia del ingreso | Cumple | Barra lateral de `app.py`; frecuencias diaria, semanal, quincenal y mensual |
| RF02 | Registrar gastos con monto y descripción textual | Cumple | Formulario "Registrar un gasto"; el monto también se puede escribir dentro del texto ("café $45") |
| RF03 | Clasificar cada gasto en una categoría | Cumple | `finai/nlp.py`: caché → Gemini → diccionario local; corregible en la pestaña Movimientos |
| RF04 | Normalizar ingresos y gastos a escala semanal y mensual | Cumple | `motor.ingreso_a_periodo` y `motor.construir_hechos` |
| RF05 | Evaluar hechos contra la base de conocimiento | Cumple | `motor.inferir` (encadenamiento hacia adelante) sobre `finai/reglas.json` |
| RF06 | Recomendaciones con explicación de por qué se emitieron | Cumple | Pestaña Diagnóstico: cada consejo muestra la regla, su condición y un "¿Por qué?" con las cifras |
| RF07 | Interfaz con ingreso, gasto total, saldo y recomendaciones | Cumple | Encabezado, tira de cifras y pestaña Diagnóstico |

## Objetivos específicos

| Objetivo | Estado | Evidencia |
|---|---|---|
| 1. Base de conocimiento: 50/30/20, endeudamiento, gastos hormiga | Cumple | `reglas.json`: R1 a R6 y reglas de estado E1 a E5 |
| 2. Motor que normaliza ingresos y deduce el estado financiero | Cumple | 5 estados: Saludable, Atención, Riesgo moderado, Riesgo alto, Crítico |
| 3. Gemini para estructurar texto libre y redactar consejos | Cumple | `nlp.clasificar_gemini` y `nlp.redactar`; medido abajo |
| 4. Interfaz gráfica | Cumple | `app.py` (Streamlit) |
| 5. Validar con al menos 12 perfiles simulados | Cumple | `pruebas/casos_prueba.json`; 12/12 |

## Reglas de la propuesta frente a la implementación

| Regla en la propuesta | Implementación |
|---|---|
| R1: GastoTotal > IngresoNormalizado → Crítico | Igual (R1 + E1) |
| R2: GastoHormiga > 10 % del ingreso | Igual; la justificación también reporta las compras menores a $100 |
| R3: PorcentajeDeseos > 30 % | Igual; Deseos incluye los gastos hormiga, porque en la regla 50/30/20 ambos son gasto discrecional |
| R4: TasaAhorro < 10 % y sin déficit | Igual |
| Umbral de endeudamiento (objetivo 1) | R6: deudas > 35 % del ingreso (CONDUSEF cita 35 a 40 %) |
| (adicional) | R5: necesidades > 50 % del ingreso |

## Mitigación de riesgos

| Riesgo | Mitigación prometida | Estado |
|---|---|---|
| Límite de peticiones de Gemini | Diccionario local de respaldo y caché | Cumple: `datos/cache_clasificacion.json`; sin llave la app funciona completa |
| Alucinaciones en cálculos | 100 % de la aritmética en el motor determinista | Cumple; además `nlp.redactar` descarta el texto de Gemini si cambia alguna cifra |

## Métricas de evaluación

| Métrica | Meta | Resultado |
|---|---|---|
| Precisión de inferencia del motor | 100 % | 12/12 = 100 % (`python pruebas/ejecutar_pruebas.py`) |
| Exactitud de categorización, diccionario, conjunto de desarrollo | ≥ 90 % | 56/56 = 100 % (`python pruebas/evaluar_nlp.py`) |
| Exactitud de categorización, diccionario, conjunto de validación | ≥ 90 % | 17/30 = 56.7 % (`python pruebas/evaluar_nlp.py --validacion`) |
| Exactitud de categorización con Gemini, conjunto de desarrollo | ≥ 90 % | 56/56 = 100 % (`python pruebas/evaluar_nlp.py --gemini`) |
| Exactitud de categorización con Gemini, conjunto de validación | ≥ 90 % | 30/30 = 100 % (`python pruebas/evaluar_nlp.py --validacion --gemini`) |

El conjunto de desarrollo se usó para ajustar el diccionario, así que su 100 % no mide qué tan bien generaliza.
El conjunto de validación (`pruebas/gastos_validacion.json`) tiene 30 gastos que no se usaron para el ajuste.
El diccionario es el mecanismo de respaldo; la clasificación principal prevista en la propuesta es Gemini.
Con Gemini (modelo `gemini-3.5-flash-lite`, medido el 10 de diciembre de 2026) la meta de ≥ 90 % se cumple en ambos conjuntos.
Sin conexión o sin llave la app sigue funcionando con el diccionario, con menor exactitud.

## Mejoras opcionales

| Mejora | Estado |
|---|---|
| Exportar reportes en PDF/CSV | Hecha: pestaña Historial y reportes (`finai/reportes.py`) |
| Gráficas históricas entre meses | Hecha: barras por mes y categoría con el ingreso marcado |
| Metas de ahorro gamificadas | Hecha: niveles Semilla a Árbol, racha semanal e insignias (`finai/metas.py`) |

## Diferencias menores con la propuesta

- El cronograma menciona `motor_ia.py`; el módulo se llama `finai/motor.py`.
- La persistencia es JSON (`datos/estado.json`); la propuesta permitía JSON o SQLite.

## Pendiente

- Informe final, manual de instalación (base en `README.md`) y video de exposición.

## Retroalimentación de usuarios simulados

Se pidió a tres perfiles simulados (estudiante de 19 años, empleado de 27 y comerciante de 48) que opinaran sobre la interfaz.
Cambios aplicados a partir de los puntos en que coincidieron:

- "Gastado" ya no incluye lo apartado para ahorro; se indica por separado.
- El saldo proyectado explica su cálculo (ritmo diario por días del periodo).
- Los códigos de regla pasan a segundo plano; primero se muestra la explicación en lenguaje común.
- La tabla de movimientos se ordena por fecha, no muestra "None" y explica cómo borrar.
- El monto se puede escribir dentro de la descripción.
- Borrar todos los gastos pide confirmación.
- El interruptor de Gemini explica qué se envía.

Fuera de alcance, para trabajo futuro: ingresos variables por día, separar finanzas de un negocio y las personales, y el detalle de tarjetas de crédito (saldo y pago mínimo).
