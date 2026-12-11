# Entregables de la PC4

| Archivo | Qué es |
|---|---|
| [PC4_MONOGRAFIA_v5.pdf](PC4_MONOGRAFIA_v5.pdf) | Monografía (54 páginas), lista para leer o imprimir |
| [PC4_MONOGRAFIA_v5.docx](PC4_MONOGRAFIA_v5.docx) | La misma monografía en Word, para editar y completar las mediciones |
| [PC4_EXPOSICION_ElectroVision.pptx](PC4_EXPOSICION_ElectroVision.pptx) | Diapositivas de la exposición (28), con notas del orador |

## Qué trae la monografía

- **Planteamiento del problema y solución propuesta** (Introducción), con un diagrama del problema a la solución.
- **3.5 Análisis del circuito: casos resueltos.** Cómo funciona el circuito (cada terminal unido a un pin directo, uno por 1 kΩ y otro por 470 kΩ; los seis pasos de una inspección) y cálculos con las leyes de Ohm y de Kirchhoff para cada pieza:
  - resistencia (divisor de tensión): 10 kΩ → 928 cuentas → 9.98 kΩ;
  - diodo (unión PN): 4.26 mA en directa;
  - capacitor (carga RC): 100 nF con 470 kΩ → τ = 47 ms;
  - transistor (hFE): IB = 9.26 µA, mide hFE hasta ≈ 519 sin saturar;
  - LED indicador: 9.1 mA y 27 mW en su resistencia.
- El prototipo presentado es **solo el Arduino** (sin ESP32-CAM ni servomotor); la cámara queda como ampliación ([AMPLIACION_CAMARA.md](../AMPLIACION_CAMARA.md)).

Las casillas `[__]` de los resultados (capítulo 4) se completan con las mediciones reales del prototipo frente al multímetro. No se inventaron datos.

Las figuras del análisis están en [docs/img/analisis](../docs/img/analisis) y se generan con [docs/analisis_circuito.py](../docs/analisis_circuito.py) (Python con matplotlib y schemdraw).

Las diapositivas del PPTX son imágenes de la presentación; para editar el texto, use la versión web de la presentación.
