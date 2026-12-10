# ElectroVision AI: guía de construcción y uso

Inspector autónomo de componentes electrónicos: **ESP32-CAM** (visión con CNN int8) y **Arduino Uno** (ensayo eléctrico de baja tensión, OLED, servo y buzzer).
UNI, FIIS. Electricidad y Electrónica Industrial TE501V, 2026-2.

```
ElectroVision_AI/
├── firmware/
│   ├── ElectroVision_ArduinoUno/ElectroVision_ArduinoUno.ino   ← probador de 3 terminales + fusión + OLED/servo/buzzer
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
- El firmware del Arduino compila (60 % de flash) y el `.hex` real pasó **43/43 pruebas** en un emulador del ATmega328P con el circuito del zócalo simulado: resistencias de 47 Ω a 4.7 MΩ, capacitores de 2.2 nF a 1000 µF, diodos/LED, NPN/PNP en todas las posiciones, las reglas de fusión, cámara caída, respuesta `ERR` o «no veo pieza» (`NADA`), detección automática y diagnóstico. Pasa igual con R_H = 470 kΩ y con R_H = 1 MΩ.
- El firmware de la ESP32-CAM compila con y sin modelo entrenado.
- El motor `cnn_int8.h` compilado en C da **exactamente** los mismos números (int32) que la simulación entera de Python (50/50 imágenes, modelo de 5 clases con confianza calibrada).
- El panel funciona de punta a punta en modo `--demo` (conexión, fotos, entrenamiento con curva en vivo, inspecciones y matrices).
- Consumo medido: panel ≈ 30 MB de RAM; entrenamiento con 1250 fotos ≈ 190 MB de RAM y ~1.2 núcleos, con prioridad baja. Apto para una PC de 2 GB.
- Windows Defender: **sin amenazas** en la carpeta del proyecto. El código no se conecta a Internet: el panel solo escucha en `127.0.0.1`.

**Lo que solo usted puede hacer:** armar el circuito, tomar las fotos de **sus** componentes con **su** ESP32-CAM y entrenar (un comando). Ninguna red entrenada con fotos ajenas reconocerá bien las piezas bajo su cámara y su iluminación.

---

## Manual de instalación y uso

> **¿Nunca usó Arduino, ESP32-CAM ni Python?** Siga la **[Guía de instalación paso a paso desde cero](INSTALACION.md)**: explica cómo instalar cada programa, cómo cargar el primer programa, cómo armar el circuito pin por pin y qué hacer si algo falla.

Este manual reúne, en orden, lo necesario para poner ElectroVision AI en marcha. Cada conexión con detalle está en las secciones 1 a 7 de esta guía.

### A. Requisitos

- PC con Windows 10 u 11 y 2 GB de RAM (el entrenamiento usa unos 190 MB).
- **Python 3.9 o superior**. Al instalarlo, marque la casilla **«Add python.exe to PATH»**. Si `python` no responde en la terminal, pruebe con `py`.
- **Arduino IDE 2**, con las placas *Arduino AVR Boards* y *esp32 by Espressif*.
- **Git** (opcional): solo si quiere descargar el proyecto con `git clone`.
- El kit de la sección 1: Arduino Uno, ESP32-CAM con su base ESP32-CAM-MB, OLED, servo, buzzer, pulsador y resistencias.

### B. Instalación

**1. Descargar el proyecto**

Con Git:
```powershell
git clone https://github.com/danielemento1byte/ElectroVision-AI.git
cd ElectroVision-AI
```
O bien, en GitHub, botón **Code → Download ZIP**, y descomprima el archivo.

**2. Instalar las dependencias de Python** (solo la primera vez)
```powershell
python -m pip install -r python\requirements.txt
```
Se instalan pyserial, pillow, numpy y matplotlib. No hace falta TensorFlow ni ningún servicio en la nube.

**3. Preparar el Arduino IDE**
- *Herramientas → Gestionar librerías*: instale **SSD1306Ascii** (de Bill Greiman).
- Placa del Arduino: **Arduino Uno**.
- Placa de la cámara: **AI Thinker ESP32-CAM**, con *Partition Scheme* **«Huge APP (3MB No OTA)»**.

**4. Comprobar la instalación**
```powershell
python -c "import serial, PIL, numpy; print('Listo')"
```
Debe imprimir `Listo`.

### C. Cargar el firmware

**Arduino Uno**
1. Abra `firmware\ElectroVision_ArduinoUno\ElectroVision_ArduinoUno.ino`.
2. Ajuste según su kit:
   - `OLED_SH1106`: `1` si su OLED es de 1.3".
   - `R_ALTA`: `1000000.0` si usa resistencias de 1 MΩ.
   - `USAR_CAMARA`: `0` si todavía no conectó la ESP32-CAM.
3. Cargue el programa y abra el Monitor Serie a **115200** baudios. Debe aparecer el diagnóstico de arranque. Escriba `d` para repetirlo.

**ESP32-CAM**
1. Abra `firmware\ElectroVision_ESP32CAM\ElectroVision_ESP32CAM.ino`. Los archivos `cnn_int8.h` y `modelo_cnn.h` deben estar en la misma carpeta.
2. Cargue el programa. Si no tiene la base ESP32-CAM-MB, use el Arduino como puente (sección 2).
3. En el Monitor Serie (115200) debe aparecer `[OK] ... lista`. Si aparece `MODO PRUEBA DE CONEXION`, es normal: todavía no hay modelo entrenado.

### D. Uso del panel de control

1. Haga doble clic en **`INICIAR_PANEL.bat`**. Se abre el navegador en `http://127.0.0.1:8765`. Para salir, cierre la ventana negra.
2. En la pestaña **4 · Diagnóstico**, elija el puerto COM del Arduino y el de la ESP32-CAM, y pulse **Conectar** en cada uno. Los indicadores de la barra superior se ponen verdes al conectarse.
   - Cierre antes el Monitor Serie del Arduino IDE: un puerto COM solo lo puede usar un programa a la vez.
3. Para ensayar sin hardware, ejecute `INICIAR_PANEL.bat --demo`. Todos los datos son **simulados** y la interfaz lo indica.

Las cuatro pestañas son: **1 · Inspección** (etiquetar y revisar cada pieza), **2 · Dataset** (fotos por clase), **3 · Entrenamiento** (entrenar la CNN) y **4 · Diagnóstico** (puertos, comandos y consola serie).

### E. Flujo de trabajo completo

| Paso | Pestaña | Qué hacer | Resultado esperado |
|---|---|---|---|
| 1 | Diagnóstico | Conecte el Arduino y la ESP32-CAM. Envíe el comando `d`. | OLED, cámara y zócalo en OK |
| 2 | Dataset | Tome **150 a 250 fotos por clase** (RES, CAP, DIO, TRA) con la luz definitiva. Gire la pieza entre fotos. Agregue unas 80 de **NADA** (zócalo vacío). | Las barras llegan a la meta |
| 3 | Entrenamiento | Elija las épocas (60 por defecto) y pulse **Entrenar CNN**. Tarda unos 8 minutos con 1000 fotos. | Se escribe `modelo_cnn.h` y las métricas quedan en `resultados_entrenamiento\` |
| 4 | Arduino IDE | Vuelva a cargar la ESP32-CAM. | Al encender: `Autoprueba CNN: ... identica` |
| 5 | Diagnóstico | Coloque una pieza y pulse **Clasificar lo que ve la cámara**. | Una probabilidad por clase |
| 6 | Inspección | Elija la clase real y el resultado esperado, y pulse **Inspeccionar ahora**. También puede insertar la pieza: el Arduino inspecciona solo. | Cada resultado se guarda en `pruebas_AAAAMMDD.csv` y las matrices se actualizan |
| 7 | Informe | Tome las cifras de las pestañas Entrenamiento e Inspección. | Datos para la sección de pruebas |

### F. Dónde quedan los archivos

| Carpeta o archivo | Contenido | ¿Se sube a GitHub? |
|---|---|---|
| `python\dataset\` | Fotos de cada clase | No: `.gitignore` la excluye |
| `python\resultados_entrenamiento\` | Métricas, curvas y matriz de confusión | No |
| `python\pruebas_AAAAMMDD.csv` | Inspecciones registradas | No |
| `firmware\ElectroVision_ESP32CAM\modelo_cnn.h` | Pesos de la red que se cargan en la cámara | Sí |

### G. Actualizar el proyecto

```powershell
git pull
python -m pip install -r python\requirements.txt
```
La segunda línea solo hace falta si cambiaron las dependencias.

### H. Problemas frecuentes

- **El panel dice «Conecte …»**: falta conectar el dispositivo en la pestaña 4 · Diagnóstico.
- **«No se detectan puertos COM»**: revise el cable USB (algunos son solo de carga) y los controladores del CH340.
- **«Faltan fotos (minimo 10…)»**: complete el dataset antes de entrenar.
- **«Ya hay un entrenamiento en curso»**: espere a que termine o pulse **Detener**.
- Para los demás síntomas, vea la sección 7.

---

## 1. Materiales (pensado para un kit de Arduino típico)

| Cant. | Componente | Nota |
|---|---|---|
| 1 | Arduino Uno R3 (o compatible CH340) | |
| 1 | ESP32-CAM AI-Thinker (OV2640) | ideal con su base programadora **ESP32-CAM-MB** (USB) |
| 1 | OLED I2C 128×64 (0.96" SSD1306 o 1.3" SH1106) | dirección 0x3C o 0x3D: se detecta sola |
| 1 | Micro servo SG90 | aguja sobre escala COINCIDE / REVISAR / NO CONCLUYENTE |
| 1 | Buzzer **activo** 5 V | si el suyo es pasivo ponga `BUZZER_PASIVO 1` |
| 1 | Pulsador | botón INSPECCIONAR |
| 3 | Resistencia **1 kΩ** | R_L del probador (una por terminal) |
| 3 | Resistencia **470 kΩ** o **1 MΩ** | R_H del probador. Los kits suelen traer 1 MΩ: sirve, ver Paso 1 |
| 1 + 1 | Resistencias 1 kΩ y 2 kΩ (o 2 × 1 kΩ en serie) | divisor 5 V → 3.3 V (Arduino TX → ESP32 RX) |
| 1 | Protoboard + cables | los 3 terminales T1, T2, T3 son 3 columnas de la protoboard |
| 1 | Capacitor electrolítico 470 µF (o 100 µF) | entre 5 V y GND de la ESP32-CAM |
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
| UART comando | Arduino **D3** (TX) | ESP32-CAM **GPIO15** (RX) | **1 kΩ en serie + 2 kΩ a GND** (5 V → 3.3 V) |
| OLED | SDA / SCL | Arduino **A4 / A5** | VCC a 5 V (o 3.3 V), GND |
| Servo SG90 | señal (naranja) | Arduino **D9** | rojo a 5 V, marrón a GND |
| Buzzer | + | Arduino **D8** | − a GND |
| Pulsador | un lado | Arduino **D12** | otro lado a GND (pull-up interno) |
| **GND** | Arduino GND | ESP32-CAM GND | **obligatorio** (sin GND común no hay comunicación) |

**Alimentación:** Arduino por su USB. ESP32-CAM por el USB de su base ESP32-CAM-MB (o 5 V de una fuente de 2 A). No alimente la ESP32-CAM desde el pin 5V del Arduino si además mueve el servo: la cámara se reinicia (*brownout*).
> Retire la microSD de la ESP32-CAM: GPIO14 y GPIO15 son también líneas del lector SD.

## 3. Software

1. **Arduino IDE 2**, placas "Arduino AVR Boards" y "esp32 by Espressif" (probado con 3.x).
2. **Librería** (Herramientas → Gestionar librerías): `SSD1306Ascii` de Bill Greiman. `Servo` y `SoftwareSerial` ya vienen con el IDE. **La ESP32-CAM no necesita ninguna librería extra.**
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
1. Abra `ElectroVision_ArduinoUno.ino`. Si su OLED es de 1.3" (SH1106) ponga `#define OLED_SH1106 1`. Si aún no conectó la ESP32-CAM ponga `#define USAR_CAMARA 0`.
2. Mida con multímetro sus resistencias y escriba el valor real en `R_BAJA` y `R_ALTA` (por ejemplo `1000000.0` si usó 1 MΩ).
3. Cargue el programa y abra el Monitor Serie a **115200**. Al encender sale el **diagnóstico** (también con `d`):
   ```
   OLED: OK en 0x3C
   ESP32-CAM: NO responde -> GPIO14->D2, D3->divisor->GPIO15, GND comun, ESP32 encendida
   Zocalo: vacio
   ```
4. Escriba `e` (ensayo solo eléctrico) con una resistencia de 10 kΩ, un 1N4007, un capacitor de 100 nF y un 2N2222. El OLED debe mostrar algo como `RES 9.98 kohm`, `DIO Vf=0.62 V A:T1 K:T3`, `CAP 101.3 nF` o `TRA NPN hFE=180 B:T2 C:T1 E:T3`.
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
   - **Con base ESP32-CAM-MB:** conéctela por USB y cargue. Si no entra en modo carga, mantenga IO0 (botón de la base) al pulsar RST.
   - **Sin base, usando el Arduino Uno como puente USB:** cable de RESET del Uno a GND; Uno pin 0 (RX) → ESP32 U0R; Uno pin 1 (TX) → ESP32 U0T; IO0 → GND; 5 V y GND. Cargue, quite IO0 de GND y pulse RST.
3. Cargue `ElectroVision_ESP32CAM.ino`. En el Monitor Serie (115200) debe salir `MODO PRUEBA DE CONEXION` (aún no hay modelo) y `[OK] ... lista`.
4. Conecte la UART al Arduino (tabla de arriba) y escriba `d` en el Monitor del Arduino: debe decir `ESP32-CAM: OK (responde PONG)`. Con `i` verá la clase simulada con confianza 0.50 y el estado **NO CONCLUYENTE** (correcto: aún no hay modelo).

### Paso 3: capturar el dataset
ESP32-CAM conectada por USB a la PC, fija sobre la zona de prueba, con la iluminación definitiva:
```powershell
cd python
python capturar_dataset.py --puerto COM5 --clase RES
```
- `Enter` = 1 foto; `r 20` = ráfaga de 20 (gire o mueva el componente entre fotos); `clase CAP` cambia de clase; `q` sale.
- **Mínimo recomendado: 150 a 250 imágenes por clase**, con varios modelos de cada tipo (distintas bandas de color, cerámicos y electrolíticos, 1N4007/1N4148/LED, TO-92 de varias marcas).
- **Separe aparte** las piezas que usará en las pruebas finales y no las fotografíe para entrenar.
- **Clase `NADA` (opcional, recomendada):** unas 80 fotos del zócalo vacío, con la pieza tapada con la mano o fuera de cuadro. Así la cámara puede decir «no veo pieza» y el sistema responde NO CONCLUYENTE, en lugar de adivinar una clase con confianza alta.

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

Cómo provocar cada escenario:
- **COINCIDE**: pieza sana y bien centrada.
- **REVISAR**: resistencia abierta (cortada), diodo en corto, LED quemado, o pieza cuyo aspecto no corresponde a su función.
- **NO CONCLUYENTE**: pieza fuera de cuadro, tapada o con la luz apagada.

## 5. Lógica de decisión

| Condición (en este orden) | Estado | Servo | Buzzer |
|---|---|---|---|
| Sin respuesta de la cámara (o `ERR`), o Pmax < 0.55 | NO CONCLUYENTE | 180° | 1 tono largo |
| La cámara no ve pieza (clase `NADA`) | NO CONCLUYENTE | 180° | 1 tono largo |
| Ensayo eléctrico indeterminado | NO CONCLUYENTE | 180° | 1 tono largo |
| Eléctrico ABIERTO o CORTO | REVISAR | 90° | 2 pitidos |
| Clase visual ≠ clase eléctrica | REVISAR | 90° | 2 pitidos |
| Clases iguales, pero 0.55 ≤ Pmax < 0.80 | REVISAR | 90° | 2 pitidos |
| Clases iguales y Pmax ≥ 0.80 | **COINCIDE** | 0° | 1 pitido corto |

## 6. Comandos

| Arduino (Monitor 115200) | | ESP32-CAM (Monitor 115200) | |
|---|---|---|---|
| `i` | inspección completa | `c` | envía una imagen cruda (la usa capturar_dataset.py) |
| `e` | solo ensayo eléctrico | `p` | clasifica e imprime las 4 probabilidades |
| `v` | solo visión | `t` | autoprueba del modelo |
| `d` | diagnóstico de conexiones | `h` | ayuda |
| `h` | ayuda | | |

## 7. Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| `OLED: NO encontrada` | SDA/SCL invertidos (A4 = SDA, A5 = SCL) o falta VCC/GND |
| OLED con basura o desplazada 2 píxeles | es SH1106: ponga `OLED_SH1106 1` |
| `ESP32-CAM: NO responde` | TX/RX cruzados, falta el GND común, falta el divisor en GPIO15 o la ESP32 está apagada |
| ESP32-CAM se reinicia al capturar | fuente débil: aliméntela por su base USB o una fuente de 2 A y ponga el capacitor de 470 µF |
| `Camara OV2640 no iniciada` | cable plano de la cámara mal insertado |
| `Autoprueba CNN: ... DISTINTA` | `modelo_cnn.h` y `cnn_int8.h` no corresponden: vuelva a entrenar y copie ambos |
| Siempre NO CONCLUYENTE | modelo sin entrenar, o luz/encuadre distintos a los del dataset |
| Lecturas de R inestables | contactos flojos de la protoboard; limpie las patas |
| Servo vibra | normal con SoftwareSerial; el firmware lo desconecta tras moverlo |
| Capacitor grande tarda | es normal: 1000 µF tarda unos 7 s entre medición y descarga |

## 8. Por qué cada decisión (y de dónde salió)

| Decisión | Por qué | Alternativa descartada |
|---|---|---|
| Probador de 3 terminales con R_L = 1 kΩ y R_H = 470 kΩ por terminal | Es la técnica del probador AVR de código abierto de K.-H. Kübbeler (mikrocontroller.net): con 6 resistencias y 3 ADC identifica R, C, diodos y BJT en cualquier orientación | Multímetro externo: no automatiza la decisión |
| Medición ratiométrica (Rx = Rref·ΔN/(1023−Na)) | La tensión de 5 V del USB varía ±5 %; al ser una razón de cuentas, el error se cancela | Referencia interna de 1.1 V: necesitaría calibrar cada placa |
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
