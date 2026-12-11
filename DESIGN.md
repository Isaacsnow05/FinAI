# Design

## World
Señalética del Metro de la Ciudad de México, aplicada a una superficie de trabajo (modo Operate): el mundo aporta tipografía, paleta, densidad y un gesto distintivo; la navegación y los controles son los estándar de Streamlit.

## Signature move
- El estado financiero es una ruta de cinco estaciones (Saludable → Crítico); la estación actual se marca grande y el tramo recorrido toma el color del estado.
- Cada categoría es una línea con su color; el límite recomendado es una estación de transbordo (círculo blanco con borde negro) y el gasto actual, el tren (círculo del color de la línea).
- Los códigos de regla (R1 a R6) son insignias de línea en el color de la categoría que vigilan.
- Cada meta de ahorro es una línea verde con cinco estaciones (los niveles).

## Palette
| Uso | Color |
|---|---|
| Suelo | #F2F2EF |
| Hoja (superficies) | #FFFFFF |
| Tinta / secundaria / tenue | #16161A / #45454D / #62626B |
| Acción y selección (rosa L1, oscurecido para AA) | #B0136E |
| Necesidades (L2) | #005EB8 |
| Deseos (L7) | #E87722 |
| Gastos hormiga (L5) | #FFD100 (texto en tinta) |
| Ahorro (L8) | #009A44 |
| Deudas (L9) | #6E4535 |
| Estados | Saludable #009A44 · Atención #E0A800 · Riesgo moderado #E87722 · Riesgo alto #DA291C · Crítico #8E1016 |
| Barra lateral | #17171B con controles #24242A |

El estado nunca se comunica solo con color: siempre lleva su nombre; lo que se pasa del límite lleva texto "fuera de rango" e ícono.

## Type
- Outfit (300–700) para toda la interfaz; títulos 600, tracking −0.03em en el h1.
- DM Mono 500 solo para montos y porcentajes (dato), con cifras tabulares.

## Shape and depth
Radio 10px en controles, 14–16px en superficies. Elevación por borde de 1px (#D9D9D4), sin sombras salvo la estación actual.

## Motion
Sin animaciones de entrada (Streamlit redibuja en cada interacción). Botones: `scale(0.97)` al presionar, 160ms con `cubic-bezier(0.23, 1, 0.32, 1)`; hover solo con puntero fino. Con movimiento reducido, sin transiciones.

## Sources
Elegido el 10 de diciembre de 2026 por el usuario entre cuatro direcciones (impeccable concept-seed, seed:60be013ccb533691; carta "pick"). Par tipográfico del generador de design-taste-frontend (Outfit + DM Mono), elegido por el usuario.

## Logo

La "i" de FinAI es una estación de transbordo sobre una línea amarilla, en un contenedor rosa #B0136E. Archivos y reglas de uso en `assets/` y `assets/LOGO.md`. El favicon (`assets/favicon.png`) se dibuja con la misma geometría que `logo-favicon.svg`.
