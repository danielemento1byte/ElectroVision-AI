# ElectroVision AI: guía de construcción y uso

Inspector autónomo que decide si un componente **recuperado de aparatos desechados (RAEE)** sirve para reutilizarse. La decisión la toma un **circuito de ensayo de 3 terminales** con un Arduino Uno o Nano y seis resistencias: identifica resistencias, capacitores, diodos y transistores, mide su valor, ubica sus patas y detecta piezas abiertas, en corto o degradadas. Una **ESP32-CAM** con una red neuronal int8 es un **complemento opcional**: avisa si la pieza no es lo que aparenta.
UNI, FIIS. Electricidad y Electrónica Industrial TE501V, 2026-2.

| Nivel | Qué lleva | Consumo | Costo referencial |
|---|---|---|---|
| **Básico** | Arduino Uno/Nano, 3 × 1 kΩ, 3 × 470 kΩ, 3 LEDs + 330 Ω, buzzer | 109 mA | ≈ S/ 40–55 |
| + pantalla | OLED I2C (dibuja el símbolo del componente, su nombre, valor y patas) | 129 mA | ≈ S/ 55–70 |
| Completo | + ESP32-CAM con 3 cables (aspecto vs. función) | 289 mA | ≈ S/ 95–120 |

Funciona conectado a la laptop (panel con **voz**: dice cada resultado en voz alta) o solo con un **power bank** (OLED, LEDs, buzzer e inventario).

| Resultado | LED | Significado |
|---|---|---|
| **COINCIDE** | verde | pieza funcional: **apta** para reutilizar |
| **REVISAR** | amarillo | abierta, en corto, transistor con hFE < 30, o la cámara ve otro tipo de pieza: **no apta** |
| **NO CONCLUYENTE** | rojo | el ensayo no pudo decidir (mal contacto): **repetir** |

```
ElectroVision_AI/
├── firmware/
│   ├── ElectroVision_ArduinoUno/ElectroVision_ArduinoUno.ino   ← probador de 3 terminales + criterio de aptitud + LEDs/OLED/buzzer
│   └── ElectroVision_ESP32CAM/
│       ├── ElectroVision_ESP32CAM.ino   ← cámara + CNN + UART con el Arduino
│       ├── cnn_int8.h                   ← motor de inferencia int8 (C puro, sin librerías)
│       └── modelo_cnn.h                 ← pesos de la red: lo genera entrenar_modelo.py
├── INICIAR_PANEL.bat             ← doble clic: abre el panel de control en el navegador
└── python/
    ├── app_electrovision.py     ← PANEL: diagnóstico, fotos, entrenamiento e inspección en una sola ventana
    ├── web/                     ← interfaz del panel (HTML/CSS/JS, funciona sin Internet)
    ├── capturar_dataset.py      ← toma fotos 96×96 con la ESP32-CAM y las guarda por clase
    ├── entrenar_modelo.py       ← entrena la CNN (solo numpy), la cuantiza a int8 y genera modelo_cnn.h
    ├── registrar_pruebas.py     ← registra las pruebas reales y calcula matrices de confusión y tiempos
    └── requirements.txt
pruebas/
    └── banco_emulador.js        ← (opcional) ejecuta el .hex del Uno en un emulador con el zócalo simulado
```

**Lo que ya está verificado en la PC (sin hardware):**
- El firmware del Arduino compila (25 KB, 78 % de flash, con dibujos de la OLED, cajón comercial e inventario; cabe en un Nano) y el `.hex` real pasó **59/59 pruebas** en un emulador del ATmega328P con el circuito del zócalo simulado: resistencias de 47 Ω a 4.7 MΩ (incluida 22 kΩ, el peor caso del cambio de rango), capacitores de 2.2 nF a 1000 µF, diodos/LED, NPN/PNP en todas las posiciones, un transistor degradado (hFE ≈ 12 → REVISAR), el criterio de decisión con cámara caída, `ERR`, `NADA` o poca confianza, detección automática y diagnóstico. Pasa igual con R_H = 470 kΩ y con R_H = 1 MΩ.
- El circuito está optimizado por análisis: el cambio de R_L a R_H se hace en √(R_L·R_H) ≈ 21.9 kΩ (el firmware lo calcula solo), lo que baja el peor error de cuantización de 4.4 % a 2.3 %. Ver [docs/img/an_error_resistencia.png](docs/img/an_error_resistencia.png) y [docs/img/an_corriente.png](docs/img/an_corriente.png).
- El montaje usa el mínimo de cables: cada media columna de la protoboard es el nodo de un terminal (pin A, 1 kΩ y 470 kΩ entran en la misma media columna), así que cada terminal lleva 3 cables y ningún puente. El básico pasó de 28 a 20 cables (13 en la versión mínima con solo la OLED), con el mismo circuito eléctrico. Con la cámara son 23 cables fijos (16 macho-macho + 7 hembra-macho).
- La ESP32-CAM se conecta con **3 cables** (5V, GND, GPIO14 → D2): envía su clasificación sola cada 0.3 s (`MODO_CONTINUO`), sin cable de vuelta ni divisor. Si el modelo se entrena sin fotos de una clase (por ejemplo, sin capacitores), la cámara le informa al Arduino qué clases conoce y el Arduino no la usa para juzgar las demás.
- Para cada resistencia la OLED muestra el **cajón**: el valor comercial E24 más cercano y la desviación ("Caj 22k −1.7 %"), y lleva el **inventario** de la sesión ("OK12 X3" = 12 aptas, 3 no aptas; `r` lo reinicia).
- La OLED dibuja el símbolo de circuito de la pieza detectada (resistencia, capacitor, diodo, LED, NPN, PNP, corto, abierto). Los 9 dibujos ocupan 1.4 KB de flash y **0 bytes de RAM**: se escriben directo en la memoria de la pantalla, sin buffer. Las pantallas de [docs/img/oled_pantallas.png](docs/img/oled_pantallas.png) son las que dibuja el firmware real en el emulador.
- El firmware de la ESP32-CAM compila con y sin modelo entrenado.
- El motor `cnn_int8.h` compilado en C da **exactamente** los mismos números (int32) que la simulación entera de Python (50/50 imágenes, modelo de 5 clases con confianza calibrada).
- El panel funciona de punta a punta en modo `--demo` (conexión, fotos, entrenamiento con curva en vivo, inspecciones y matrices).
- **Voz (modo Jarvis):** el panel dice cada resultado en español con la síntesis de voz de Windows, sin Internet: *"Transistor N P N, ganancia 205. Pieza apta para reutilizar."* Probado en modo demo.
- **Valor teórico vs. valor real (IA 2, lector de bandas):** la ESP32-CAM toma una foto a color (160×120) y lee las bandas de la resistencia: arma un perfil de color a lo largo de una línea calibrada, separa las bandas del color del cuerpo y clasifica cada banda con k-vecinos entrenados con **fotos del propio usuario** (`python/entrenar_colores.py`, ≈ 30 MB de RAM). Con 3 cuadros y voto de mayoría manda al Arduino el valor nominal y la tolerancia; el Arduino lo compara con lo que mide el circuito: **dentro** si la desviación ≤ tolerancia + 2.5 % (error del circuito). Si la cámara no lee las bandas, se pueden elegir a mano en el panel. Probado solo con imágenes **sintéticas** (80/80 leídas, no son datos reales); límite conocido: una banda azul sobre cuerpo azul casi no se ve, la lectura se descarta y decide el circuito.
- **Almacén de fotos** (`python/almacen_fotos.py` y tarjeta ALMACÉN del panel): importa fotos del celular o de repositorios públicos, las convierte al formato de la ESP32-CAM, registra origen y licencia en `manifiesto.csv`, evita duplicados y hace respaldos .zip. Las fotos externas solo entrenan; la exactitud se mide con fotos de la cámara.
- **3 modos con el botón** (pulsación de 1.5–4 s; 1, 2 o 3 pitidos): **COMPARACIÓN** (cámara + circuito: ¿la pieza cumple su valor?), **FÍSICO** (solo el circuito) y **VISIÓN** (solo la cámara: tipo de pieza y bandas). También desde el panel o con el comando `m`.
- **LED: ¿su voltaje corresponde?** El circuito mide la caída Vf: debajo de 1.5 V es un diodo común; entre 1.5 y 3.6 V es un LED que funciona; en el panel se elige el color esperado y dice si su Vf corresponde (rojo 1.6–2.2 V, azul/blanco 2.5–3.4 V…).
- El entrenamiento funciona aunque falte una clase (probado sin capacitores, con RES/DIO/TRA/NADA), y el firmware de la ESP32-CAM compila con ese modelo.
- Consumo medido: panel ≈ 30 MB de RAM; entrenamiento con 1250 fotos ≈ 190 MB de RAM y ~1.2 núcleos, con prioridad baja. Apto para una PC de 2 GB.
- Windows Defender: **sin amenazas** en la carpeta del proyecto. El código no se conecta a Internet: el panel solo escucha en `127.0.0.1`.

**Lo que solo usted puede hacer:** armar el circuito y validarlo con un multímetro. Si agrega la cámara, tomar las fotos de **sus** componentes con **su** ESP32-CAM y entrenar (un comando): ninguna red entrenada con fotos ajenas reconocerá bien las piezas bajo su cámara y su iluminación.

**Versión básica sin cámara (la de la exposición):** el firmware del Arduino ya viene con `#define USAR_CAMARA 0`, LEDs y buzzer, y la [guía](INSTALACION.md) cubre solo el Arduino. La cámara ESP32-CAM con IA es una ampliación opcional, documentada aparte en [AMPLIACION_CAMARA.md](AMPLIACION_CAMARA.md); en nuestras pruebas de armado no funcionó de forma confiable.

---

## Entregables (monografía y exposición)

Los últimos entregables están en la carpeta [entregables](entregables/README.md): la [monografía en PDF](entregables/PC4_MONOGRAFIA_v5.pdf) y [en Word](entregables/PC4_MONOGRAFIA_v5.docx), las [diapositivas (PPTX)](entregables/PC4_EXPOSICION_ElectroVision.pptx) y el [guion de la exposición](entregables/GUION_EXPOSICION.pdf). Incluyen el planteamiento del problema, la solución y el análisis eléctrico del circuito con casos resueltos.

![Análisis del divisor de tensión](docs/img/analisis/eq_resistencia.png)

## Manual de instalación y uso

**Siga la [Guía de instalación y armado paso a paso](INSTALACION.md)** ([PDF para imprimir](docs/INSTALACION.pdf)). Está escrita para quien usa Arduino y Python por primera vez (la cámara está aparte, en [AMPLIACION_CAMARA.md](AMPLIACION_CAMARA.md)). Indica qué cable va en qué agujero de la protoboard, con un dibujo por paso, y cuándo enchufar cada placa.

![Circuito completo: Arduino, zócalo, OLED, LEDs y buzzer](docs/img/06_leds_buzzer_boton.png)

En resumen:
1. Instale Python (marcando «Add python.exe to PATH») y el Arduino IDE con la librería *SSD1306Ascii* (las placas *esp32* solo hacen falta para la ampliación con cámara).
2. Arme el circuito en la protoboard. El zócalo de prueba son los agujeros **a8 (T1), a13 (T2) y a18 (T3)**. Cada terminal lleva solo 3 cables: el circuito completo básico usa 16 cables macho-macho y 4 hembra-macho (13 en la versión mínima sin LEDs).
3. *(Solo con la ampliación de cámara)* La ESP32-CAM queda en un soporte fijo mirando al zócalo y se comunica con la PC **a través del USB del Arduino**. Hay 3 modos de cableado:

| Modo | Cables RESET→GND, pin 0→U0R, pin 1→U0T | Puente IO0↔GND | Para qué |
|---|---|---|---|
| PROGRAMAR | puestos | puesto | cargar el programa de la ESP32-CAM |
| FOTOS | puestos | quitado | tomar fotos desde el panel |
| USO | quitados | quitado | inspeccionar y cargar el programa del Arduino |

4. Doble clic en **`INICIAR_PANEL.bat`**, conecte el Arduino e inspeccione. *(Con la cámara: tome fotos en modo FOTOS, entrene, cargue el modelo en modo PROGRAMAR e inspeccione en modo USO.)* Con `INICIAR_PANEL.bat --demo` el panel funciona sin hardware, con datos simulados.
5. Para la exposición: marque **Voz** en la pestaña 1 del panel, o desconecte la laptop y use un power bank. La guía trae un guion de demostración y una lista de revisión (Parte 8).

**Armado final recomendado (mínimo de cables):**

| Bloque | Cables |
|---|---|
| Alimentación (Arduino → rieles) | 2 macho-macho |
| Zócalo T1, T2, T3 (3 × 1 kΩ + 3 × 470 kΩ) | 9 macho-macho |
| OLED | 4 hembra-macho |
| 3 LEDs + buzzer | 5 macho-macho |
| ESP32-CAM (5V, GND, GPIO14 → D2) | 3 hembra-macho |
| Botón *(opcional)* | 2 macho-macho |

Para actualizar una copia descargada con Git:
```powershell
git pull
```

---

## 1. Materiales (pensado para un kit de Arduino típico)

| Cant. | Componente | Nota |
|---|---|---|
| 1 | Arduino Uno R3 o Nano (o compatible CH340) | mismo ATmega328P y mismos pines |
| 3 + 3 | LEDs verde, amarillo y rojo + 3 resistencias de 330 Ω | indicador APTA / REVISAR / REPETIR |
| 1 | OLED I2C 128×64 (0.96" SSD1306 o 1.3" SH1106) | *recomendado*; dirección 0x3C o 0x3D: se detecta sola |
| 1 | ESP32-CAM AI-Thinker (OV2640) | *opcional*; se programa a través del Arduino; la base **ESP32-CAM-MB** es opcional (tapa los pines, solo sirve para la primera carga) |
| 1 | Buzzer **activo** 5 V | si el suyo es pasivo ponga `BUZZER_PASIVO 1` |
| 1 | Pulsador *(opcional)* | pulsación corta = medir; pulsación larga (> 1.5 s) = inventario en cero. Sin él, el inspector mide al detectar la pieza |
| 3 | Resistencia **1 kΩ** | R_L del probador (una por terminal) |
| 3 | Resistencia **470 kΩ** o **1 MΩ** | R_H del probador. Los kits suelen traer 1 MΩ: sirve, ver Paso 1. Las 6 pueden salir de tarjetas desechadas: mídalas con multímetro y escriba su valor real |
| 1 | Protoboard + cables | los 3 terminales T1, T2, T3 son 3 medias columnas de la protoboard (8, 13 y 18): las resistencias entran directo, sin puentes |
| 1 | Luz blanca fija (LED o lámpara) y fondo mate | la misma luz al capturar y al usar |

## 2. Conexiones

### Probador eléctrico de 3 terminales (Arduino Uno)

Cada terminal tiene tres caminos: uno directo al ADC y dos a pines digitales, uno a través de 1 kΩ y otro a través de R_H. El firmware elige cuál activa en cada medición; la corriente queda limitada a ≤ 5 mA.

| Terminal | Directo (ADC) | vía 1 kΩ (R_L) | vía 470 kΩ / 1 MΩ (R_H) |
|---|---|---|---|
| **T1** | A0 | D4 | D5 |
| **T2** | A1 | D6 | D7 |
| **T3** | A2 | D10 | D11 |

```
   D4 ──[1 kΩ]──────┐
   D5 ──[470k/1M]───┼──── T1 ──┐
   A0 ──────────────┘          │
   D6 ──[1 kΩ]──────┐          │   componente
   D7 ──[470k/1M]───┼──── T2 ──┤   bajo prueba
   A1 ──────────────┘          │
   D10 ─[1 kΩ]──────┐          │
   D11 ─[470k/1M]───┼──── T3 ──┘
   A2 ──────────────┘
```

**Cómo insertar los componentes:** los de 2 patas van en **T1 y T3** (electrolíticos con **+ en T1**). Los transistores van en T1-T2-T3 en cualquier orden: el firmware identifica B, C y E.

### Resto del sistema

| Señal | Desde | Hacia | Acondicionamiento |
|---|---|---|---|
| UART visión | ESP32-CAM **GPIO14** (TX) | Arduino **D2** (RX) | directo (3.3 V es "1" para el ATmega) |
| UART comando *(opcional)* | Arduino **D3** (TX) | ESP32-CAM **GPIO15** (RX) | solo si se quiere que el Arduino pida la foto: **1 kΩ en serie + 2 kΩ a GND** (5 V → 3.3 V). Con `MODO_CONTINUO` (por defecto) la cámara envía sola y no hace falta |
| OLED | SDA / SCL | Arduino **A4 / A5** | VCC a 5 V (o 3.3 V), GND |
| LED verde / amarillo / rojo | ánodo (pata larga) | Arduino **D9 / A3 / D13** | cada uno con **330 Ω** en serie; cátodo a GND (≈ 9 mA) |
| Buzzer | + | Arduino **D8** | − a GND |
| Pulsador | un lado | Arduino **D12** | otro lado a GND (pull-up interno) |
| **GND** | Arduino GND | ESP32-CAM GND | **obligatorio** (sin GND común no hay comunicación) |

**Alimentación:** todo se alimenta por el USB del Arduino (límite 500 mA). Presupuesto por la ley de corrientes de Kirchhoff (valores típicos): básica con LEDs y buzzer 109 mA, completa con LEDs, buzzer y cámara 289 mA: 58 % del límite, así que la ESP32-CAM funciona con sus 3 cables, sin capacitor. (Un servo habría llevado el total a 530 mA, por encima del USB: por eso el indicador son LEDs.)

**Comunicación con la PC:** la ESP32-CAM no tiene USB propio; usa el del Arduino con los modos PROGRAMAR / FOTOS / USO descritos en [AMPLIACION_CAMARA.md](AMPLIACION_CAMARA.md#parte-9-los-3-modos-de-cableado).
> Retire la microSD de la ESP32-CAM: GPIO14 y GPIO15 son también líneas del lector SD.

## 3. Software

1. **Arduino IDE 2**, placas "Arduino AVR Boards" y "esp32 by Espressif" (probado con 3.x).
2. **Librería** (Herramientas → Gestionar librerías): `SSD1306Ascii` de Bill Greiman. `SoftwareSerial` ya viene con el IDE. **La ESP32-CAM no necesita ninguna librería extra.**
3. **Python 3.9+** en la PC:
```powershell
pip install -r python/requirements.txt
```
No hace falta TensorFlow ni Google Colab: el entrenamiento usa solo numpy y corre en cualquier PC con Windows.

### El panel de control (recomendado)
Doble clic en **`INICIAR_PANEL.bat`** (la primera vez instala las dependencias). Se abre `http://127.0.0.1:8765` con cuatro pestañas:

| Pestaña | Para qué |
|---|---|
| 1 · Inspección | etiqueta la pieza (clase real y resultado esperado), muestra cada resultado con su motivo, y calcula en vivo la exactitud y las matrices de confusión; todo se guarda en `pruebas_FECHA.csv` |
| 2 · Dataset | toma fotos (una o en ráfaga) con la ESP32-CAM, cuenta cuántas lleva por clase y permite descartar las malas |
| 3 · Entrenamiento | entrena la CNN en segundo plano con curva de aprendizaje en vivo y muestra exactitud, calibración y matriz de confusión |
| 4 · Diagnóstico | conecta los puertos COM, envía comandos al Arduino, muestra la consola serie y prueba la CNN de la cámara |

Para ensayar la exposición sin hardware: `INICIAR_PANEL.bat --demo` (todo es **simulado** y la interfaz lo indica; en este modo el modelo **no** se escribe en el firmware). Los scripts de consola de los pasos 3 a 5 siguen funcionando igual, por si prefiere la terminal.

## 4. Puesta en marcha paso a paso

### Paso 1: Arduino y probador eléctrico
1. Abra `ElectroVision_ArduinoUno.ino`. Si su OLED es de 1.3" (SH1106) ponga `#define OLED_SH1106 1`. Viene con `#define USAR_CAMARA 0` (sin cámara); póngalo en `1` solo si conecta la ESP32-CAM.
2. Mida con multímetro sus resistencias y escriba el valor real en `R_BAJA` y `R_ALTA` (por ejemplo `1000000.0` si usó 1 MΩ).
3. Cargue el programa y abra el Monitor Serie a **115200**. Al encender sale el **diagnóstico** (también con `d`):
   ```
   OLED: OK en 0x3C
   ESP32-CAM: NO responde -> GPIO14->D2, GND comun, ESP32 encendida
   Zocalo: vacio
   ```
4. Escriba `e` (ensayo solo eléctrico) con una resistencia de 10 kΩ, un 1N4007, un capacitor de 100 nF y un 2N2222. El OLED dibuja el símbolo del componente y muestra algo como `RESISTENCIA 9.98 kohm`, `DIODO Vf=0.62 V A:T1 K:T3`, `CAPACITOR 101.3 nF` o `TRANSISTOR NPN hFE=180 B:T2 C:T1 E:T3`.

   ![Pantallas de la OLED](docs/img/oled_pantallas.png)
5. Calibración opcional: si con el zócalo vacío aparece una capacidad residual, escríbala en `C_PARASITA_nF`.

| Magnitud | Rango verificado | Método |
|---|---|---|
| Resistencia | 47 Ω a 4.7 MΩ | divisor de tensión ratiométrico con R_L o R_H |
| Capacidad | 2.2 nF a 1000 µF | constante de tiempo RC (63.2 %) |
| Diodo / LED | Vf 0.2 a 3.0 V | conducción unidireccional |
| Transistor BJT | NPN/PNP, hFE, B-C-E en cualquier orden | dos uniones con base común |

### Paso 2: ESP32-CAM
1. Placa **"AI Thinker ESP32-CAM"**, *Partition Scheme* **"Huge APP (3MB No OTA)"**.
2. Programación:
   - **Modo PROGRAMAR** (Arduino como puente USB): cable de RESET del Uno a GND; Uno pin 0 (RX) → ESP32 U0R; Uno pin 1 (TX) → ESP32 U0T; puente IO0 → GND. En el IDE elija el **COM del Arduino**. Pulse RST en la ESP32-CAM, cargue, quite el puente IO0 y pulse RST.
   - **Con base ESP32-CAM-MB** (solo la primera vez, antes de montarla): conéctela por USB y cargue. La base tapa los pines, así que después hay que sacarla para cablearla.
3. Cargue `ElectroVision_ESP32CAM.ino`. En el Monitor Serie (115200) debe salir `MODO PRUEBA DE CONEXION` (aún no hay modelo) y `[OK] ... lista`.
4. Conecte GPIO14 → D2 y el GND común (tabla de arriba) y escriba `d` en el Monitor del Arduino: debe decir `ESP32-CAM: OK (responde)`. Con `i` verá la clase simulada con confianza 0.50; como es menor que 0.55 se ignora y decide solo el ensayo eléctrico (correcto: aún no hay modelo).

### Paso 3: capturar el dataset
ESP32-CAM en **modo FOTOS** (se usa el COM del Arduino), fija en su soporte sobre el zócalo, con la iluminación definitiva. Lo más fácil es la pestaña **2 · Dataset** del panel; por consola:
```powershell
cd python
python capturar_dataset.py --puerto COM3 --clase RES
```
- `Enter` = 1 foto; `r 20` = ráfaga de 20 (gire o mueva el componente entre fotos); `clase CAP` cambia de clase; `q` sale.
- **Mínimo recomendado: 150 a 250 imágenes por clase**, con varios modelos de cada tipo (distintas bandas de color, cerámicos y electrolíticos, 1N4007/1N4148/LED, TO-92 de varias marcas).
- **Separe aparte** las piezas que usará en las pruebas finales y no las fotografíe para entrenar.
- **Clase `NADA` (opcional, recomendada):** unas 80 fotos del zócalo vacío, con la pieza tapada con la mano o fuera de cuadro. Así la cámara puede decir «no veo pieza» (y se ignora) en lugar de adivinar una clase con confianza alta y provocar un REVISAR falso.

### Paso 4: entrenar (en su PC, un comando)
```powershell
python entrenar_modelo.py
```
- Divide 70/15/15, entrena con aumento de datos (rotación, brillo, ruido), cuantiza a int8 y evalúa **el modelo entero tal como lo ejecuta la ESP32-CAM**.
- Escribe directamente `firmware/ElectroVision_ESP32CAM/modelo_cnn.h` y deja en `resultados_entrenamiento/` las métricas (`metricas.json`), la matriz de confusión y las curvas de entrenamiento (van al informe).
- **Calibra la confianza** (temperature scaling): ajusta un solo número T sobre el conjunto de validación para que Pmax = 0.80 signifique de verdad «acierta ~80 % de las veces». Sin esto los umbrales 0.55/0.80 del Arduino no tienen sentido. No cambia la clase elegida ni cuesta tiempo en la ESP32 (T se incluye en la última escala).
- Tiempo típico: ~1.5 s por época cada 200 imágenes (1000 imágenes y 60 épocas ≈ 8 min), usando 2 núcleos y ~190 MB de RAM.
- Vuelva a cargar la ESP32-CAM. Al encender debe decir `[OK] Autoprueba CNN: salida identica a la de Python | inferencia ... ms`. Con `p` imprime las 4 probabilidades del objeto que tiene delante.

### Paso 5: pruebas experimentales (datos reales para el informe)
Arduino por USB a la PC:
```powershell
python registrar_pruebas.py --puerto COM3
```
Indique el escenario esperado (COINCIDE / REVISAR / NO CONCLUYENTE) y la clase real, e inserte las piezas una por una (la inspección arranca sola al insertar). Al salir (`q`) imprime y grafica:
- la matriz de confusión de la **decisión** (3×3) y la de la **visión** (4×4),
- el acierto del ensayo eléctrico, la exactitud global y el **tiempo de respuesta** medido.

Cómo provocar cada escenario (lo ideal: piezas desoldadas de aparatos desechados, comparando con lo que dice un multímetro):
- **COINCIDE (apta)**: pieza sana.
- **REVISAR (no apta)**: resistencia abierta (cortada), diodo en corto, LED quemado, transistor con la base desoldada, o (con cámara) pieza cuyo aspecto no corresponde a su función.
- **NO CONCLUYENTE (repetir)**: pieza mal insertada o con una pata sin contacto.

## 5. Lógica de decisión (firmware v3: decide el circuito)

| Condición (en este orden) | Estado | LED | Buzzer | Motivo en el OLED |
|---|---|---|---|---|
| Ensayo eléctrico indeterminado | NO CONCLUYENTE | rojo (180°) | 1 tono largo | repetir |
| Eléctrico ABIERTO o CORTO | REVISAR | amarillo (90°) | 2 pitidos | Abierto / Cortocircuito |
| Transistor con hFE < 30 (`HFE_MIN`) | REVISAR | amarillo (90°) | 2 pitidos | hFE bajo: degradado |
| Cámara ve **otra** clase con Pmax ≥ 0.55 | REVISAR | amarillo (90°) | 2 pitidos | Vision != electrico |
| En otro caso | **COINCIDE** | verde (0°) | 1 pitido corto | Funcional + vision (si la cámara confirma con Pmax ≥ 0.80) o Funcional (electrico) |

Sin cámara, con la cámara caída, con `ERR`, con `NADA` o con Pmax < 0.55, la visión se ignora: **la cámara solo puede rebajar el resultado, nunca convertir una pieza mala en apta.**

## 6. Comandos

| Arduino (Monitor 115200) | | ESP32-CAM (Monitor 115200) | |
|---|---|---|---|
| `i` | inspección completa | `c` | envía una imagen cruda (la usa capturar_dataset.py) |
| `e` | solo ensayo eléctrico | `p` | clasifica e imprime las 4 probabilidades |
| `v` | solo visión | `t` | autoprueba del modelo |
| `d` | diagnóstico de conexiones | `h` | ayuda |
| `r` | inventario en cero (también: botón, pulsación larga) | | |
| `h` | ayuda | | |

## 7. Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| `OLED: NO encontrada` | SDA/SCL invertidos (A4 = SDA, A5 = SCL) o falta VCC/GND |
| OLED con basura o desplazada 2 píxeles | es SH1106: ponga `OLED_SH1106 1` |
| `ESP32-CAM: NO responde` | GPIO14 no va a D2, falta el GND común o la ESP32 está apagada o todavía arrancando |
| ESP32-CAM se reinicia al capturar | fuente débil: pruebe otro puerto USB de la PC o un hub con alimentación. Si sigue, agregue un capacitor electrolítico de 100 a 470 µF entre el riel rojo (+) y el azul (−), pata larga al (+) |
| `Camara OV2640 no iniciada` | cable plano de la cámara mal insertado |
| `Autoprueba CNN: ... DISTINTA` | `modelo_cnn.h` y `cnn_int8.h` no corresponden: vuelva a entrenar y copie ambos |
| Siempre NO CONCLUYENTE | patas sucias u oxidadas, o pieza que no toca bien el zócalo |
| Muchas piezas sanas salen REVISAR «Vision != electrico» | la cámara está mal entrenada o con otra luz: vuelva a entrenar, o use `USAR_CAMARA 0` |
| Lecturas de R inestables | contactos flojos de la protoboard; limpie las patas |
| Un LED no enciende | LED al revés (la pata larga va hacia el pin) o falta la resistencia a GND |
| Capacitor grande tarda | es normal: 1000 µF tarda unos 7 s entre medición y descarga |

## 8. Por qué cada decisión (y de dónde salió)

| Decisión | Por qué | Alternativa descartada |
|---|---|---|
| Probador de 3 terminales con R_L = 1 kΩ y R_H = 470 kΩ por terminal | Es la técnica del probador AVR de código abierto de K.-H. Kübbeler (mikrocontroller.net): con 6 resistencias y 3 ADC identifica R, C, diodos y BJT en cualquier orientación | Multímetro externo: no automatiza la decisión |
| Medición ratiométrica (Rx = Rref·ΔN/(1023−Na)) | La tensión de 5 V del USB varía ±5 %; al ser una razón de cuentas, el error se cancela | Referencia interna de 1.1 V: necesitaría calibrar cada placa |
| Cambio de R_L a R_H en √(R_L·R_H) ≈ 21.9 kΩ (N ≈ 977) | El error por cuenta del divisor es 1023/[N(1023−N)]; la media geométrica iguala el error de los dos rangos. Peor error 2.3 % en vez de 4.4 % | Cambiar en N = 1000 (44 kΩ), como la versión anterior |
| R_H = 470 kΩ | Comparando 100 k, 220 k, 470 k, 1 M y 2.2 M: mejor equilibrio entre error en MΩ (2.3 %), capacidad mínima medible (0.48 nF) y corriente de base para hFE (9.3 µA) | 1 MΩ sirve (3.3 %), 2.2 MΩ da I_B muy baja |
| 3 LEDs como indicador (sin servo) | Un servo SG90 exige ~250 mA al moverse: con la cámara el total llega a 530 mA y supera los 500 mA del USB. 3 LEDs con 330 Ω suman 9 mA | Servo SG90 con aguja (descartado por consumo) |
| La decisión la toma el ensayo eléctrico | Así funciona sin cámara (versión barata) y un error de la IA nunca da un falso «apto» | Exigir que visión y electricidad coincidan con Pmax ≥ 0.80 (versión anterior: sin cámara todo era NO CONCLUYENTE) |
| Resistencia interna del pin (22 Ω) sumada a R_L | Sin ella las resistencias < 100 Ω y los capacitores > 100 µF salían 2 % bajos (lo mostró el emulador) | — |
| Tiempo de carga interpolado y corregido por la latencia del ADC | Cada `analogRead` tarda ~112 µs; con 470 kΩ y 2.2 nF eso es un 10 % de error | Contar solo muestras enteras |
| CNN propia en C (`cnn_int8.h`) | TensorFlow está bloqueado en esta PC (Control inteligente de aplicaciones) y TFLite Micro ocupa más flash; el motor propio son ~120 líneas y se verifica bit a bit contra Python | Edge Impulse / TFLite: dependen de servicios o librerías externas |
| int8 por canal, activaciones uint8 | 4× menos memoria que float32 y acumuladores enteros exactos; es el esquema estándar de cuantización (Jacob et al., 2018) | float32: 208 KB y más lento |
| Clase `NADA` | Práctica habitual en clasificadores embebidos (clase «fondo/desconocido»): sin ella la red siempre elige una de las 4 clases, aunque no haya pieza | Solo umbral de Pmax: una red no calibrada puede dar Pmax alto sin pieza |
| Temperature scaling | Las redes modernas suelen estar mal calibradas (Guo et al., 2017); un parámetro sobre validación lo corrige sin cambiar la exactitud | Umbrales «a ojo» |
| Fotos tomadas con la MISMA ESP32-CAM, 96×96, sin redimensionar | El error más citado en los foros de ESP32-CAM es que las imágenes de entrenamiento y las de uso pasan por canales distintos (otra cámara, otro recorte, otra luz) | Fotos de internet o del celular |
| Panel con biblioteca estándar de Python + HTML sin frameworks | Nada que instalar, ~30 MB de RAM, sin paquetes de terceros que auditar, funciona sin Internet | Flask/FastAPI + React: cientos de MB de dependencias para el mismo resultado |
| Panel solo en 127.0.0.1, solo JSON, Host local | Ninguna otra PC de la red ni otra página web puede mandar comandos al Arduino | Escuchar en 0.0.0.0 |
| Entrenamiento con 2 hilos, prioridad baja y por lotes | La PC sigue usable; la RAM bajó de 940 MB a 190 MB al cuantizar y evaluar por lotes | Usar todos los núcleos |

**Seguridad:** el zócalo trabaja a 5 V y ≤ 5 mA. **Nunca** inserte capacitores cargados ni conecte el zócalo a un circuito energizado.
