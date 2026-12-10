# Guía de instalación paso a paso (desde cero)

Esta guía es para quien **nunca usó Arduino, ESP32-CAM ni Python**. Siga las etapas en orden, sin saltarse ninguna. Cada etapa termina con una prueba: no pase a la siguiente hasta que esa prueba salga bien.

**Tiempo estimado:** 2 a 3 horas la primera vez, sin contar la toma de fotos.

| Etapa | Qué se hace | ¿Necesita el hardware? |
|---|---|---|
| 0 | Conocer las piezas | Sí (para mirarlas) |
| 1 | Descargar el proyecto | No |
| 2 | Instalar Python | No |
| 3 | Instalar el Arduino IDE | No |
| 4 | Probar el panel en modo demo | No |
| 5 | Primera prueba del Arduino (LED que parpadea) | Arduino |
| 6 | Armar el circuito del Arduino | Arduino + componentes |
| 7 | Cargar el programa del Arduino | Arduino |
| 8 | Cargar el programa de la ESP32-CAM | ESP32-CAM |
| 9 | Conectar la ESP32-CAM con el Arduino | Todo |
| 10 | Usar el panel con el hardware real | Todo |

---

## Etapa 0: conocer las piezas

- **Arduino Uno:** placa azul con un conector USB grande (tipo B, el de las impresoras) y filas de agujeros negros a los lados llamadas **pines**. Cada pin tiene un nombre impreso al lado: `A0`, `D4` (a veces solo `4`), `5V`, `GND`, etc. Es el "cerebro" que mide los componentes y mueve el servo.
- **ESP32-CAM:** placa pequeña con una cámara diminuta conectada por un cable plano. Es la que "ve" el componente.
- **Base ESP32-CAM-MB:** placa con un conector micro-USB sobre la que se encaja la ESP32-CAM. Sirve para conectarla a la PC. Si su kit no la trae, vea la Etapa 8, opción B.
- **Protoboard:** tablero blanco con agujeros. Los agujeros de una misma **columna corta de 5** están conectados entre sí por dentro; las dos filas largas de los bordes (marcadas `+` y `−`) también están conectadas a lo largo.
- **Cables jumper:** cables con puntas para enchufar en los pines y en la protoboard.
- **OLED:** pantallita con 4 pines: `GND`, `VCC`, `SCL`, `SDA`.
- **Servo SG90:** motorcito azul con 3 cables: marrón (GND), rojo (5V), naranja (señal).
- **Buzzer:** pieza redonda negra que pita. Tiene una pata más larga (`+`).

> **Regla de oro:** haga las conexiones **con todo desenchufado** del USB. Enchufe solo cuando termine y haya revisado.

---

## Etapa 1: descargar el proyecto

1. Abra en el navegador: **https://github.com/danielemento1byte/ElectroVision-AI**
2. Pulse el botón verde **`<> Code`** y luego **Download ZIP**.
3. Vaya a su carpeta **Descargas**, haga clic derecho sobre `ElectroVision-AI-main.zip` → **Extraer todo…** → **Extraer**.
4. Mueva la carpeta extraída al **Escritorio** (así será fácil encontrarla). Debe ver dentro: `firmware`, `python`, `pruebas`, `INICIAR_PANEL.bat` y `README.md`.

**Prueba:** abra la carpeta y compruebe que están esos archivos.

---

## Etapa 2: instalar Python

Python es el lenguaje con el que funciona el panel de control y el entrenamiento.

1. Entre a **https://www.python.org/downloads/** y pulse **Download Python 3.x** (cualquier versión 3.9 o más nueva).
2. Abra el instalador descargado.
3. **MUY IMPORTANTE:** en la primera pantalla, marque abajo la casilla **"Add python.exe to PATH"**. Si no la marca, nada de lo que sigue funcionará.
4. Pulse **Install Now** y espere. Al final pulse **Close**.

**Prueba:**
1. Pulse la tecla **Windows**, escriba `powershell` y abra **Windows PowerShell**.
2. Escriba lo siguiente y pulse **Enter**:
   ```powershell
   python --version
   ```
3. Debe responder algo como `Python 3.12.4`.
   - Si dice *"no se reconoce como nombre de un cmdlet"* o abre la Microsoft Store: desinstale Python y vuelva a instalarlo **marcando la casilla del PATH**.

**Instalar las librerías del proyecto** (solo una vez):
1. Abra la carpeta del proyecto en el Explorador de archivos.
2. Haga clic en la **barra de direcciones** de arriba, escriba `powershell` y pulse **Enter**. Se abre una ventana de PowerShell ya ubicada en esa carpeta.
3. Escriba:
   ```powershell
   python -m pip install -r python\requirements.txt
   ```
4. Espere a que termine (descarga unos 50 MB). Al final debe decir `Successfully installed ...`.

---

## Etapa 3: instalar el Arduino IDE

El Arduino IDE es el programa que usa para enviar ("cargar") programas al Arduino y a la ESP32-CAM.

1. Entre a **https://www.arduino.cc/en/software** y descargue **Arduino IDE 2.x** para **Windows** (opción *Win 10 and newer, 64 bits*). Si le pide donar, pulse **Just Download**.
2. Instálelo con las opciones por defecto. Si Windows pregunta si desea instalar **controladores (drivers)**, responda **Instalar** a todos.
3. Ábralo. La primera vez tarda un poco y puede pedir permiso al Firewall: pulse **Permitir**.

### 3.1 Añadir las placas ESP32
1. Menú **Archivo → Preferencias**.
2. En **"URLs adicionales del Gestor de placas"** pegue:
   ```
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```
3. Pulse **OK**.
4. En la barra de la izquierda pulse el ícono de la **placa** (Gestor de placas). Busque `esp32`.
5. En **"esp32 by Espressif Systems"** pulse **INSTALAR**. Descarga varios cientos de MB; espere hasta que diga **INSTALLED**.

### 3.2 Instalar la librería de la pantalla
1. En la barra de la izquierda pulse el ícono de los **libros** (Gestor de librerías).
2. Busque `SSD1306Ascii`.
3. Instale la de **Bill Greiman**.

> Las librerías `Servo`, `Wire` y `SoftwareSerial` ya vienen incluidas. La ESP32-CAM no necesita ninguna librería extra.

### 3.3 Cambiar el idioma (opcional)
**File → Preferences → Language → Español**, y reinicie el IDE.

---

## Etapa 4: probar el panel sin hardware (modo demo)

Así comprueba que la parte de la PC funciona antes de conectar nada.

1. En la carpeta del proyecto, en la barra de direcciones escriba `cmd` y pulse **Enter**.
2. Escriba:
   ```
   INICIAR_PANEL.bat --demo
   ```
3. Se abre el navegador en `http://127.0.0.1:8765` con el panel. Arriba dirá que está en **modo demo**: todo es **simulado**.
4. Recorra las 4 pestañas, pulse los botones y vea cómo funciona.
5. Para cerrar: cierre la ventana negra de comandos.

> Si Windows muestra **"Windows protegió su PC"**: pulse **Más información → Ejecutar de todas formas**. El archivo `.bat` solo abre el panel; puede abrirlo con el Bloc de notas para comprobarlo.

---

## Etapa 5: primera prueba del Arduino

1. Conecte el Arduino Uno a la PC con su cable USB. Se encenderá un LED verde (`ON`).
2. En el Arduino IDE, arriba, abra la lista desplegable de placas (dice *"Seleccionar placa"*) y elija la que diga **Arduino Uno** con un puerto `COMx` (por ejemplo `COM3`).
   - Si aparece un puerto pero sin nombre, elíjalo y en la ventana que se abre busque y seleccione **Arduino Uno**.
   - **Si no aparece ningún puerto COM:** su Arduino es un clon con chip **CH340**. Busque en Google *"driver CH340 Windows"*, descárguelo de la página del fabricante **WCH** (wch-ic.com), instálelo y desenchufe/enchufe el Arduino. Pruebe también otro cable: muchos cables USB solo cargan y no transmiten datos.
3. Menú **Archivo → Ejemplos → 01.Basics → Blink**.
4. Pulse el botón **→** (flecha, *Subir*) arriba a la izquierda.
5. Abajo debe decir **"Subida completada"** (o *Done uploading*).

**Prueba:** el LED marcado `L` en el Arduino parpadea una vez por segundo. ¡Ya sabe cargar programas!

> **Cómo saber el número de puerto COM de cada placa:** clic derecho en el botón Inicio → **Administrador de dispositivos** → **Puertos (COM y LPT)**. Desenchufe y enchufe la placa: el puerto que desaparece y reaparece es el suyo.

---

## Etapa 6: armar el circuito del Arduino

**Desenchufe el Arduino del USB.** Vaya con calma: la mayoría de los fallos son un cable en el pin equivocado.

### 6.1 Rieles de alimentación
1. Cable del pin **5V** del Arduino → fila **`+`** (roja) de la protoboard.
2. Cable de un pin **GND** del Arduino → fila **`−`** (azul) de la protoboard.

### 6.2 El zócalo de prueba (3 terminales)
Elija **3 columnas** separadas de la protoboard en el centro y llámelas **T1, T2 y T3** (puede marcarlas con cinta). Ahí insertará los componentes a medir.

Para **cada** terminal haga **3 conexiones** a su columna:

| Terminal | Cable directo desde | Resistencia de **1 kΩ** desde | Resistencia de **470 kΩ o 1 MΩ** desde |
|---|---|---|---|
| **T1** | pin **A0** | pin **4** | pin **5** |
| **T2** | pin **A1** | pin **6** | pin **7** |
| **T3** | pin **A2** | pin **10** | pin **11** |

Cómo poner cada resistencia: un extremo en una columna libre de la protoboard unida con un cable al pin del Arduino, y el otro extremo en la columna del terminal.

**Cómo leer las resistencias** (bandas de color):
- 1 kΩ = **marrón, negro, rojo** (+ dorado).
- 470 kΩ = **amarillo, violeta, amarillo** (+ dorado).
- 1 MΩ = **marrón, negro, verde** (+ dorado).
- 2 kΩ = **rojo, negro, rojo** (+ dorado).
Si tiene multímetro, mídalas: es más seguro.

### 6.3 Pantalla OLED
| Pin de la OLED | Va a |
|---|---|
| GND | fila `−` |
| VCC | fila `+` |
| SCL | pin **A5** del Arduino |
| SDA | pin **A4** del Arduino |

### 6.4 Servo, buzzer y botón
| Pieza | Conexión |
|---|---|
| Servo: cable marrón | fila `−` |
| Servo: cable rojo | fila `+` |
| Servo: cable naranja | pin **9** |
| Buzzer: pata larga (`+`) | pin **8** |
| Buzzer: pata corta | fila `−` |
| Botón (pulsador): una pata | pin **12** |
| Botón: la pata del lado opuesto (en diagonal) | fila `−` |

### 6.5 Revisión antes de enchufar
- [ ] Ningún cable une directamente `+` con `−` (eso es un cortocircuito).
- [ ] Cada terminal T1, T2, T3 tiene exactamente 3 conexiones.
- [ ] La OLED tiene VCC en `+` y GND en `−`, no al revés.

---

## Etapa 7: cargar el programa del Arduino

1. En el Arduino IDE: **Archivo → Abrir** → carpeta del proyecto → `firmware` → `ElectroVision_ArduinoUno` → `ElectroVision_ArduinoUno.ino`.
2. Arriba del código busque estas líneas y ajústelas a su kit (cambie solo el número):

   | Línea | Déjela así si… | Cámbiela si… |
   |---|---|---|
   | `#define USAR_CAMARA      1` | ya tiene la ESP32-CAM lista | **ahora** ponga `0` (aún no la conectó; en la Etapa 9 la vuelve a `1`) |
   | `#define OLED_SH1106      0` | su OLED es de 0.96" | es de 1.3": ponga `1` |
   | `#define BUZZER_PASIVO    0` | su buzzer pita solo al darle 5 V | no pita o suena feo: ponga `1` |
   | `const float R_ALTA = 470000.0;` | usó 470 kΩ | usó 1 MΩ: ponga `1000000.0` |

3. Conecte el Arduino por USB, elija la placa **Arduino Uno** y su puerto COM, y pulse **→** (Subir).
4. Abra el **Monitor Serie**: ícono de la **lupa** arriba a la derecha. Abajo a la derecha elija **115200 baud**.
5. Pulse el botón **RESET** del Arduino. Debe aparecer un diagnóstico como:
   ```
   OLED: OK en 0x3C
   Zocalo: vacio
   ```
   y la pantalla OLED se enciende.

**Prueba eléctrica:**
1. Inserte una resistencia de 10 kΩ (marrón, negro, naranja) con una pata en **T1** y la otra en **T3**.
2. En la caja de texto del Monitor Serie escriba `e` y pulse **Enter**.
3. La OLED y el monitor deben mostrar algo como `RES 9.98 kohm`. Pruebe también un diodo (`DIO`), un capacitor (`CAP`) y un transistor en T1-T2-T3 (`TRA`).

Si algo falla, mire la tabla de problemas al final.

---

## Etapa 8: cargar el programa de la ESP32-CAM

1. **Quite la tarjeta microSD** de la ESP32-CAM, si tiene una.
2. Compruebe que el cable plano de la cámara esté bien encajado (la pestaña negra del conector cerrada).

### Opción A (recomendada): con la base ESP32-CAM-MB
1. Encaje la ESP32-CAM sobre la base: los nombres impresos de los pines (`5V`, `GND`, `IO0`…) de la placa deben coincidir con los de la base. Si entra al revés, no funcionará.
2. Conecte la base a la PC con un cable **micro-USB de datos**. Aparecerá un nuevo puerto COM (si no, instale el driver CH340 como en la Etapa 5).

### Opción B: sin base, usando el Arduino como adaptador
Solo si no tiene la base. Desconecte el circuito de la Etapa 6 del USB primero.
1. Cable del pin **RESET** del Arduino a **GND** (así el Arduino "se aparta").
2. Arduino pin **0 (RX)** → ESP32-CAM **U0R**. Arduino pin **1 (TX)** → ESP32-CAM **U0T**.
3. ESP32-CAM **IO0** → **GND** (modo carga).
4. ESP32-CAM **5V** → Arduino **5V**; ESP32-CAM **GND** → Arduino **GND**.
5. Después de cargar: quite el cable de IO0 a GND y pulse el botón **RST** de la ESP32-CAM.

### Cargar
1. En el Arduino IDE: **Archivo → Abrir** → `firmware` → `ElectroVision_ESP32CAM` → `ElectroVision_ESP32CAM.ino`. (Se abren también las pestañas `cnn_int8.h` y `modelo_cnn.h`: es normal.)
2. Menú **Herramientas → Placa → esp32 → AI Thinker ESP32-CAM**.
3. Menú **Herramientas → Partition Scheme → Huge APP (3MB No OTA/1MB SPIFFS)**.
4. Menú **Herramientas → Puerto** → el COM de la ESP32-CAM.
5. Pulse **→** (Subir). La primera compilación tarda varios minutos.
   - Si se queda en `Connecting.....____.....`: mantenga apretado el botón **IO0** de la base, pulse y suelte **RST**, y suelte **IO0**.
6. Abra el Monitor Serie a **115200** y pulse **RST** en la ESP32-CAM. Debe salir:
   ```
   [AVISO] modelo_cnn.h sin entrenar -> MODO PRUEBA DE CONEXION
   [OK] ElectroVision AI - ESP32-CAM lista ...
   ```
   El aviso es **normal**: la red neuronal se entrena después con sus fotos.

**Prueba:** escriba `p` en el Monitor Serie: debe responder con probabilidades (todavía falsas, porque no hay modelo).

---

## Etapa 9: conectar la ESP32-CAM con el Arduino

Las dos placas se comunican por 3 cables. **Desenchufe ambas del USB** antes de conectar.

| Desde | Hasta | Cómo |
|---|---|---|
| ESP32-CAM **GPIO14** (marcado `IO14`) | Arduino pin **2** | cable directo |
| Arduino pin **3** | ESP32-CAM **GPIO15** (`IO15`) | **a través de un divisor** (ver abajo) |
| ESP32-CAM **GND** | fila `−` de la protoboard | cable directo (**obligatorio**) |

**El divisor de tensión** (protege la ESP32-CAM, que funciona a 3.3 V, de los 5 V del Arduino):
```
Arduino pin 3 ──[1 kΩ]──●──[2 kΩ]── GND (fila −)
                        │
                        └──────── ESP32-CAM IO15
```
Si no tiene una de 2 kΩ, ponga **dos de 1 kΩ en serie** (una a continuación de la otra).

**Alimentación:** la ESP32-CAM sigue conectada por el USB de su base a la PC. **No** la alimente desde el 5V del Arduino: cuando el servo se mueve, la cámara se reinicia. Si tiene un capacitor de 470 µF, póngalo entre los pines 5V y GND de la ESP32-CAM (pata larga o sin franja en 5V).

**Activar la cámara en el Arduino:** abra otra vez `ElectroVision_ArduinoUno.ino`, ponga `#define USAR_CAMARA 1` y súbalo de nuevo (Etapa 7, pasos 3 a 5).

**Prueba:** en el Monitor Serie del Arduino escriba `d`. Debe decir:
```
ESP32-CAM: OK (responde PONG)
```
Si dice `NO responde`: revise que GPIO14 vaya al pin 2 y el pin 3 al divisor (es fácil cruzarlos), y que el GND esté unido.

---

## Etapa 10: usar el panel con el hardware real

1. **Cierre el Monitor Serie del Arduino IDE** (o el IDE completo): un puerto COM solo puede estar abierto en un programa a la vez.
2. Deje conectados a la PC por USB **el Arduino y la base de la ESP32-CAM**.
3. Haga doble clic en **`INICIAR_PANEL.bat`**. Se abre el panel en el navegador.
4. Pestaña **4 · Diagnóstico**: elija el puerto del Arduino y pulse **Conectar**; elija el de la ESP32-CAM y pulse **Conectar**. Los indicadores de arriba se ponen en verde.
5. Pulse el comando **`d`** (diagnóstico) y compruebe que todo esté en OK.

A partir de aquí el trabajo es:

1. **Pestaña 2 · Dataset — tomar fotos.**
   - Fije la ESP32-CAM apuntando al zócalo, a unos 10-15 cm, con una **luz blanca fija** y un fondo mate. No los cambie después.
   - Elija la clase (RES, CAP, DIO o TRA), coloque una pieza y tome fotos. Gire o mueva la pieza entre foto y foto.
   - Meta: **150 a 250 fotos por clase**, con varias piezas distintas de cada tipo. Para la clase **NADA**: unas 80 fotos del zócalo vacío o con la pieza tapada.
   - Guarde aparte algunas piezas **sin fotografiarlas**: serán las de las pruebas finales.
2. **Pestaña 3 · Entrenamiento:** pulse **Entrenar CNN**. Unos 8 minutos con 1000 fotos. Al terminar se escribe solo el archivo `modelo_cnn.h`.
3. **Vuelva a cargar la ESP32-CAM** (Etapa 8, pasos de *Cargar*). Ahora al encender debe decir `Autoprueba CNN: salida identica a la de Python`.
4. **Pestaña 1 · Inspección:** elija la clase real de la pieza y el resultado esperado, y pulse **Inspeccionar ahora** (o simplemente inserte la pieza: el Arduino inspecciona solo). Cada resultado queda en el archivo `python\pruebas_FECHA.csv`, y el panel calcula la exactitud y las matrices de confusión para el informe.

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `python` no se reconoce | Reinstale Python marcando **Add python.exe to PATH** y abra una ventana de PowerShell nueva |
| No aparece ningún puerto COM | Pruebe otro cable USB (de datos) e instale el driver **CH340** |
| `Access is denied` / puerto ocupado al subir | Cierre el panel y el Monitor Serie; un puerto solo puede usarlo un programa |
| `avrdude: stk500_recv(): programmer is not responding` | Placa o puerto equivocado en el IDE; quite cualquier cable de los pines 0 y 1 del Arduino |
| ESP32-CAM: `Failed to connect ... Timed out` | Use el truco IO0 + RST de la Etapa 8, o pruebe otro cable |
| ESP32-CAM: `Camera init failed` | Cable plano de la cámara flojo: ábralo y vuelva a encajarlo |
| ESP32-CAM se reinicia sola (`Brownout detector`) | Aliméntela por su base USB (no desde el Arduino) y ponga el capacitor de 470 µF |
| `OLED: NO encontrada` | SDA y SCL invertidos (SDA = A4, SCL = A5) o falta VCC/GND |
| La OLED muestra basura o está corrida | Es SH1106: ponga `OLED_SH1106 1` |
| `ESP32-CAM: NO responde` | GPIO14→pin 2, pin 3→divisor→GPIO15, GND común, ESP32 encendida, `USAR_CAMARA 1` |
| Lecturas de resistencia que saltan | Contactos flojos de la protoboard: empuje bien las patas |
| Siempre da NO CONCLUYENTE | Falta entrenar y recargar el modelo, o la luz o el encuadre cambiaron desde las fotos |
| El panel dice «Conecte …» | Falta conectar ese dispositivo en la pestaña 4 · Diagnóstico |

> **Seguridad:** el zócalo trabaja a 5 V y menos de 5 mA. **Nunca** inserte capacitores cargados ni conecte el zócalo a un circuito encendido.

Para la explicación técnica (cómo mide, por qué se eligió cada cosa), vea el [README](README.md).
