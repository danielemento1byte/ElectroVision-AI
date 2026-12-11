# Entregables de la PC4

| Archivo | Qué es |
|---|---|
| [PC4_MONOGRAFIA_v5.pdf](PC4_MONOGRAFIA_v5.pdf) | Monografía (43 páginas), lista para leer o imprimir |
| [PC4_MONOGRAFIA_v5.docx](PC4_MONOGRAFIA_v5.docx) | La misma monografía en Word, para editar y completar las mediciones |
| [PC4_EXPOSICION_ElectroVision.pptx](PC4_EXPOSICION_ElectroVision.pptx) | Diapositivas de la exposición (21, para 10 a 15 minutos), con notas del orador |
| [GUION_EXPOSICION.pdf](GUION_EXPOSICION.pdf) · [.md](GUION_EXPOSICION.md) | Guion: qué decir en cada diapositiva, reparto entre 5 expositores, demostración y preguntas probables |

## Qué trae la monografía

- **Solo Arduino:** el prototipo y los dos entregables son únicamente con el Arduino Uno (sin ESP32-CAM ni servomotor).
- **Cómo queda el circuito:** diagrama de bloques, montaje en la protoboard con el Arduino y el circuito eléctrico (esquema).
- **2.3 Principios de los cursos:** qué se usa de Circuitos Eléctricos I (Ohm, Kirchhoff, divisor de tensión, Thévenin, potencia), Circuitos Eléctricos II (transitorio RC, constante de tiempo) y componentes electrónicos (unión PN, LED, BJT, ADC), con el equivalente de Thévenin del pin (4.9 mA y 6.1 mW como máximo).
- **Planteamiento del problema y solución propuesta** (Introducción), con un diagrama del problema a la solución.
- **3.5 Análisis del circuito: casos resueltos.** Cómo funciona el circuito (cada terminal unido a un pin directo, uno por 1 kΩ y otro por 470 kΩ; los seis pasos de una inspección) y cálculos con las leyes de Ohm y de Kirchhoff para cada pieza:
  - resistencia (divisor de tensión): 10 kΩ → 928 cuentas → 9.98 kΩ;
  - diodo (unión PN): 4.26 mA en directa;
  - capacitor (carga RC): 100 nF con 470 kΩ → τ = 47 ms;
  - transistor (hFE): IB = 9.26 µA, mide hFE hasta ≈ 519 sin saturar;
  - LED indicador: 9.1 mA y 27 mW en su resistencia.

Las casillas `[__]` de los resultados (capítulo 4) se completan con las mediciones reales del prototipo frente al multímetro. No se inventaron datos.

Las figuras del análisis están en [docs/img/analisis](../docs/img/analisis) y se generan con [docs/analisis_circuito.py](../docs/analisis_circuito.py) (Python con matplotlib y schemdraw).

Las diapositivas del PPTX son imágenes de la presentación; para editar el texto, use la versión web de la presentación.
