# Product

FinAI: asistente de gestión de gastos personales que diagnostica la salud financiera del periodo con un sistema basado en reglas (50/30/20, umbrales CONDUSEF) y clasifica gastos escritos en lenguaje natural.

## Platform
web

## Stack
Python 3.11+ con Streamlit (decidido en la propuesta). Estilos por CSS inyectado y HTML propio; gráficas con Altair. Despliegue previsto en Streamlit Community Cloud.

## Users
Jóvenes universitarios y personas en su primer empleo en México, sin formación financiera. Ingresos diarios, semanales, quincenales o mensuales. Registran desde laptop o celular, en ratos cortos (después de pagar algo). Poca paciencia con apps complicadas; abandonan Excel y apps tipo Fintonic porque registrar les da flojera. (Fuente: propuesta del proyecto y tres perfiles simulados.)

## Product Purpose
Responder en segundos "¿cómo voy este periodo y qué hago?": estado financiero, cuánto queda, en qué se va el dinero y recomendaciones con la razón exacta (regla y cifras) de cada una.

## Positioning
Frente a apps de registro (Mint, Fintonic, Mobills), FinAI explica por qué hay un desequilibrio y qué hacer; frente a robo-advisors, atiende la administración diaria, no la inversión.

## Operating Context
Proyecto final de Fundamentos de IA (ESCOM-IPN, 4BM2), entregado el 11 de diciembre de 2026 y presentado a un profesor. Superficie de trabajo (Operate): una sola pantalla de app con barra lateral y pestañas.

## Capabilities and Constraints
- Ingreso con frecuencia; registro de gastos en texto libre (el monto puede ir dentro del texto); clasificación automática (caché, Gemini, diccionario).
- Motor de reglas determinista: estados Saludable, Atención, Riesgo moderado, Riesgo alto, Crítico; reglas R1 a R6.
- Metas de ahorro con niveles, historial mensual, exportación CSV y PDF.
- Sin conexión bancaria; sin asesoría de inversión. Gemini nunca calcula.
- Limitado a lo que Streamlit permite personalizar con CSS.

## Brand Commitments
- Español de México, tono cercano y profesional; nada infantil ni culpabilizador.
- La trazabilidad (qué regla se activó) debe verse, pero después de la explicación en lenguaje común.
- Sin violeta, sin emojis como iconos.

## Evidence on Hand
Propuesta en PDF; 12 perfiles de prueba; retroalimentación de tres usuarios simulados (19, 27 y 48 años): querían separar ahorro de gasto, explicar la proyección, menos jerga y registrar más rápido.

## Product Principles
1. Primero la respuesta (cómo voy), luego el detalle.
2. Cada cifra con su periodo y su moneda.
3. Explicar sin jerga; la regla técnica queda como respaldo.
4. Registrar un gasto debe tomar una línea.

## Accessibility & Inclusion
Contraste AA; el estado nunca se comunica solo con color; usable en celular; usuarios no técnicos (incluye personas mayores).
