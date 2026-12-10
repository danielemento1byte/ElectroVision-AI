# Guía de instalación y armado, paso a paso (desde cero)

Esta guía es para quien **nunca usó Arduino, ESP32-CAM, protoboard ni Python**. Explica **qué cable va en qué agujero**, **cuándo enchufar y desenchufar** cada placa, y cómo comprobar que cada paso salió bien.

**Qué va a construir:** un inspector que le dice si una pieza sacada de un aparato desechado (resistencia, capacitor, diodo o transistor) **sirve para reutilizarla**: LED verde = apta, amarillo = no apta, rojo = repetir.

**Dos caminos:**
- **Versión básica (sin cámara, ≈ S/ 40–55):** haga las Partes **1, 2, 3, 5, 6 y 7**. Termina en la Parte 7 con el inspector funcionando.
- **Versión completa (con cámara):** haga todas las partes. La cámara solo agrega un aviso cuando la pieza no es lo que aparenta.

Cómo leerla:
- Haga las partes **en orden**. Cada una termina con una **✅ Prueba**: no siga hasta que salga bien.
- 🔌 **ENCHUFAR** = conectar el cable USB a la PC. ⛔ **DESENCHUFAR** = quitarlo.
- **Regla de oro:** los cables y las piezas se ponen y se quitan **siempre con todo desenchufado**.

| Parte | Qué se hace | ¿Hardware? | Tiempo |
|---|---|---|---|
| [1](#parte-1-lo-que-necesita) | Revisar los materiales | sí | 10 min |
| [2](#parte-2-conceptos-básicos-lea-esto-primero) | Aprender a leer la protoboard, los pines y las resistencias | no | 15 min |
| [3](#parte-3-instalar-los-programas-en-la-pc) | Instalar Python y el Arduino IDE | no | 30 min |
| [4](#parte-4-probar-el-panel-sin-hardware) | Probar el panel en modo demo | no | 5 min |
| [5](#parte-5-primer-contacto-con-el-arduino) | Cargar el primer programa al Arduino | Arduino solo | 10 min |
| [6](#parte-6-armar-el-circuito-del-arduino) | Armar el circuito del Arduino (6 pasos con dibujos) | sí | 60 min |
| [7](#parte-7-cargar-el-programa-del-arduino-y-probarlo) | Cargar el programa del Arduino y medir piezas (**fin de la versión básica**) | sí | 15 min |
| [8](#parte-8-montar-y-conectar-la-esp32-cam) | *(opcional)* Montar y cablear la ESP32-CAM | sí | 30 min |
| [9](#parte-9-los-3-modos-de-cableado) | Entender los 3 modos (PROGRAMAR, FOTOS, USO) | — | 5 min |
| [10](#parte-10-cargar-el-programa-de-la-esp32-cam) | Cargar el programa de la ESP32-CAM | sí | 20 min |
| [11](#parte-11-unir-todo-y-comprobar) | Unir todo y comprobar | sí | 10 min |
| [12](#parte-12-entrenar-las-dos-ias-e-inspeccionar) | Fotos y entrenamiento de las **dos IAs**, modos e inspección | sí | 2-3 h |
| [13](#parte-13-la-demostración) | La demostración: con laptop (voz) y con power bank | sí | 10 min |

> Esta guía también está en PDF para imprimir: [INSTALACION.pdf](docs/INSTALACION.pdf).

### Ruta rápida: armado final con el mínimo de cables

Si tiene poco tiempo, arme **esta** configuración. Es la recomendada para la exposición:

| Bloque | Qué lleva | Cables | Dónde está |
|---|---|---|---|
| Alimentación | 2 cables del Arduino a los rieles | 2 macho-macho | Paso 1 |
| Zócalo de 3 terminales (T1, T2, T3) | 3 resistencias 1 kΩ + 3 resistencias 470 kΩ | 9 macho-macho | Pasos 2-4 |
| Pantalla OLED | — | 4 hembra-macho | Paso 5 |
| LEDs + buzzer | 3 LEDs, 3 resistencias 330 Ω, buzzer | 5 macho-macho | Paso 6 |
| Botón *(opcional)* | pulsador | 2 macho-macho | Paso 6 |
| Cámara ESP32-CAM | capacitor 470 µF | **3** hembra-macho | Paso 7 |
| **Total que queda siempre** | | **16 macho-macho + 7 hembra-macho** (18 con botón) | |

Solo para cargar el programa de la cámara y tomar sus fotos se ponen **temporalmente** 3 cables más y un puente (Parte 9); después se quitan.

**¿Hace falta el botón?** No: el inspector mide solo cuando detecta una pieza, y los modos también se cambian desde el panel. Con el botón (útil con **power bank**, sin PC):
- **pulsación corta:** mide en el modo actual;
- **mantener 1.5 a 4 s:** cambia de modo. Mientras lo mantiene, la OLED dice qué pasará al soltar. Al soltar suena 1, 2 o 3 pitidos:

| Pitidos | Modo | Qué hace |
|---|---|---|
| 1 | **COMPARACIÓN** (el de inicio) | la cámara dice qué pieza es y lee sus bandas; el circuito mide el valor real; compara ambos |
| 2 | **FÍSICO** | solo el circuito (sirve sin cámara) |
| 3 | **VISIÓN** | solo la cámara: tipo de pieza y valor de las bandas |

- **mantener más de 4 s:** pone el inventario en cero.

> **Para no tener fallas en la exposición:** las funciones nuevas (modos, bandas, LED) **no agregan ningún cable**. Lo mínimo que debe quedar es: 16 macho-macho + 7 hembra-macho (cámara con solo **3** cables). El botón es opcional (2 cables más). Asegure con cinta los 3 cables de la cámara.

**Orden de trabajo (≈ 3 h en total):**
1. Instalar los programas (Parte 3) y cargar el programa del Arduino con la cámara desactivada, `USAR_CAMARA 0` (Parte 7). **Pruebe el zócalo con piezas antes de seguir.**
2. Conectar la cámara con sus 3 cables (Parte 8) y cargar su programa (Parte 10).
3. Tomar fotos de sus piezas y entrenar las dos IAs (Parte 12): tipo de pieza (RES, TRA, DIO, NADA) y bandas de sus resistencias azules.
4. Cargar los modelos, volver al modo USO y poner `USAR_CAMARA 1` (Partes 11 y 12.6).
5. Ensayar la demostración (Parte 13).

> **Plan B:** si la cámara no queda lista a tiempo, deje `USAR_CAMARA 0`. El inspector funciona completo con el circuito; la OLED muestra «Cam: --».

---

## Parte 1: lo que necesita

| Cant. | Pieza | Cómo reconocerla |
|---|---|---|
| 1 | **Arduino Uno** + su cable USB (USB-A a USB-B, el de impresora) | placa azul con conector USB grande. Un **Arduino Nano** también sirve (mismos pines) |
| 1 | **Protoboard grande** (830 agujeros, 63 columnas) | tablero blanco con agujeros, números 1-63 y letras a-j |
| 3 | **LEDs**: uno verde, uno amarillo y uno rojo | tienen una pata más larga: es el **+ (ánodo)** |
| 3 | Resistencia **330 Ω** (para los LEDs) | naranja-naranja-marrón |
| 1 | **Pantalla OLED** I2C 128×64 *(recomendada)* | pantallita con 4 pines: GND, VCC, SCL, SDA |
| 1 | **ESP32-CAM** (AI-Thinker) *(solo versión completa)* | placa pequeña negra con una cámara unida por un cable plano |
| 1 | **Servo SG90** *(opcional, en lugar de los LEDs)* | motorcito azul con cable de 3 colores |
| 1 | **Buzzer activo** | cilindro negro con una pata más larga |
| 1 | **Pulsador** (botón de 4 patas) *(opcional: repetir la medición o, con pulsación larga, poner el inventario en cero)* | cuadradito con un botón redondo |
| 3 | Resistencia **1 kΩ** | ver colores en la Parte 2 |
| 3 | Resistencia **470 kΩ** (o **1 MΩ** si su kit no trae 470 kΩ) | ver colores en la Parte 2 |
| 1 | Capacitor electrolítico **470 µF** (o 100 µF) *(solo con cámara)* | cilindro con una franja blanca (−) |
| 16 | Cables **macho-macho** (17 con cámara) | puntas de metal en ambos extremos |
| 4 | Cables **hembra-macho** (9 con cámara, más 1 hembra-hembra) | un extremo con hueco (se enchufa en un pin), otro con punta |
| — | Para el soporte de la cámara: cartón grueso o una regla, cinta adhesiva | |
| — | Piezas para probar: resistencias, diodos (1N4007), LED, capacitores, transistores (2N2222 o BC548/BC558) | |
| 1 | *(opcional)* **Power bank** con cable USB del Arduino | para usarlo sin PC (Parte 13) |

**No necesita** la base ESP32-CAM-MB (si la tiene, sirve como atajo; vea la Parte 10).

**¿Tiene pocos cables?** El circuito está pensado para usar los mínimos:

| Versión | Cables macho-macho | Cables hembra-macho | Qué muestra |
|---|---|---|---|
| **Mínima**: zócalo + OLED (sin LEDs ni buzzer) | 9 | 4 | dibujo, nombre, valor y veredicto en la pantalla |
| **Básica recomendada**: + LEDs y buzzer | 16 | 4 | lo anterior + LED de color y pitido |
| **Completa**: + cámara | 17 | 9 (+1 hembra-hembra) | lo anterior + comparación con la cámara |

En la versión mínima no use los rieles: salte el Paso 1 y conecte la OLED directo al Arduino (vea la nota del Paso 5).

---

## Parte 2: conceptos básicos (lea esto primero)

### 2.1 La protoboard

![Protoboard](docs/img/00_protoboard.png)

- Cada agujero tiene un nombre: **letra de la fila + número de la columna**. Por ejemplo, **e24** es la fila *e*, columna *24*. Los números están impresos en la protoboard.
- Los 5 agujeros de una columna de la mitad de arriba (**a, b, c, d, e**) están unidos por dentro. Lo mismo los 5 de abajo (**f, g, h, i, j**). Las dos mitades están separadas por el **canal** del centro.
- Las filas largas de los bordes (**rieles**) están unidas a lo largo. En esta guía se usan **solo los rieles de abajo**: el **rojo (+)** llevará 5 V y el **azul (−)** será GND (tierra).
- Si en su protoboard la línea roja o azul está **cortada a la mitad**, los rieles están divididos: una las dos mitades con un cable corto (rojo con rojo, azul con azul).

### 2.2 Los pines del Arduino Uno

![Pines del Arduino](docs/img/00_arduino_pines.png)

- **Conector de arriba** (DIGITAL): pines **0 a 13**. En la placa a veces dice `~3`, `~5`… (el `~` no importa).
- **Conector de abajo**: **5V**, **GND**, **RESET** y los analógicos **A0 a A5**.
- Un cable macho-macho entra en el agujero negro del conector, al lado del nombre impreso.

### 2.3 Los pines de la ESP32-CAM

![Pines de la ESP32-CAM](docs/img/00_esp32_pines.png)

Los nombres están impresos en la placa, al lado de cada pin. A estos pines se conectan cables **hembra-macho**: el lado hembra en el pin de la ESP32-CAM.

### 2.4 Cómo saber el valor de una resistencia

Los kits traen resistencias de **4 bandas** o de **5 bandas**. Léalas con la banda dorada o marrón separada a la **derecha**:

| Valor | 4 bandas | 5 bandas |
|---|---|---|
| **1 kΩ** | marrón · negro · rojo · dorado | marrón · negro · negro · marrón · marrón |
| **2 kΩ** | rojo · negro · rojo · dorado | rojo · negro · negro · marrón · marrón |
| **10 kΩ** (para probar) | marrón · negro · naranja · dorado | marrón · negro · negro · rojo · marrón |
| **470 kΩ** | amarillo · violeta · amarillo · dorado | amarillo · violeta · negro · naranja · marrón |
| **1 MΩ** | marrón · negro · verde · dorado | marrón · negro · negro · amarillo · marrón |

Si duda, mídala con un multímetro (perilla en Ω) o busque la tira de papel del kit, que suele traer el valor escrito.

---

## Parte 3: instalar los programas en la PC

### 3.1 Descargar el proyecto
1. Abra **https://github.com/danielemento1byte/ElectroVision-AI**
2. Pulse el botón verde **`<> Code`** → **Download ZIP**.
3. En **Descargas**, clic derecho en `ElectroVision-AI-main.zip` → **Extraer todo…** → **Extraer**.
4. Mueva la carpeta extraída al **Escritorio**.

✅ **Prueba:** dentro de la carpeta ve `firmware`, `python`, `docs`, `INICIAR_PANEL.bat` y `README.md`.

### 3.2 Instalar Python
1. Abra **https://www.python.org/downloads/** → **Download Python 3.x**.
2. Ejecute el instalador. **En la primera pantalla marque la casilla "Add python.exe to PATH"** (abajo). Es el error más común: sin esa casilla nada funcionará.
3. **Install Now** → espere → **Close**.
4. Abra la carpeta del proyecto. Haga clic en la **barra de direcciones** (arriba, donde dice la ruta), escriba `powershell` y pulse **Enter**. Se abre una ventana azul ya ubicada en la carpeta.
5. Escriba esto y pulse **Enter**:
   ```powershell
   python -m pip install -r python\requirements.txt
   ```
   Espere a que diga `Successfully installed …` (o `Requirement already satisfied`).

✅ **Prueba:** en la misma ventana escriba `python --version` → debe responder `Python 3.…`.

### 3.3 Instalar el Arduino IDE
1. Abra **https://www.arduino.cc/en/software** → **Windows Win 10 and newer, 64 bits** → **Just Download**.
2. Instálelo con las opciones por defecto. Cuando pregunte si instalar **controladores (drivers)**, pulse **Instalar** siempre.
3. Ábralo. Si el Firewall pregunta, pulse **Permitir**.
4. *(Opcional)* Español: **File → Preferences → Language: Español** → **OK** y reinicie el IDE.

**Añadir las placas ESP32:**
1. **Archivo → Preferencias**. En **"URLs adicionales del Gestor de placas"** pegue:
   ```
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```
   y pulse **OK**.
2. En la barra izquierda, pulse el **segundo ícono** (una placa): es el **Gestor de placas**. Escriba `esp32`.
3. En **"esp32 by Espressif Systems"** pulse **INSTALAR**. Tarda varios minutos.

**Instalar la librería de la pantalla:**
1. En la barra izquierda, pulse el **tercer ícono** (unos libros): **Gestor de librerías**.
2. Escriba `SSD1306Ascii` e instale la de **Bill Greiman**.

✅ **Prueba:** en **Herramientas → Placa** aparecen *Arduino AVR Boards* y *esp32*.

---

## Parte 4: probar el panel sin hardware

1. En la carpeta del proyecto, en la barra de direcciones escriba `cmd` y pulse **Enter**.
2. Escriba `INICIAR_PANEL.bat --demo` y pulse **Enter**.
3. Se abre el navegador con el panel. Arriba dice **modo demo**: todos los datos son **simulados**.
4. Explore las 4 pestañas. Para cerrar, cierre la ventana negra.

> Si aparece **"Windows protegió su PC"**: **Más información → Ejecutar de todas formas**.

✅ **Prueba:** el panel se abre y la pestaña Diagnóstico muestra «Arduino» y «ESP32-CAM» conectados (simulados).

---

## Parte 5: primer contacto con el Arduino

Por ahora el Arduino va **solo, sin ningún cable** en sus pines.

1. 🔌 **ENCHUFE** el Arduino a la PC con su cable USB. Se enciende la luz verde **ON**.
2. En el Arduino IDE, arriba, abra la lista **"Seleccionar placa"** y elija **Arduino Uno** en el puerto `COM…` que aparece (por ejemplo `COM3`).
   - Si el puerto aparece sin nombre: elíjalo y, en la ventana que se abre, busque **Arduino Uno**.
   - **Si no aparece ningún COM:** su Arduino usa el chip **CH340**. Busque *"CH340 driver"* en el sitio del fabricante **WCH** (wch-ic.com), instálelo y vuelva a enchufar. Pruebe también **otro cable USB**: algunos solo cargan.
3. **Archivo → Ejemplos → 01.Basics → Blink**.
4. Pulse la **flecha →** (Subir), arriba a la izquierda. Abajo debe decir **"Subida completada"**.

✅ **Prueba:** la lucecita **L** del Arduino parpadea cada segundo.

> **Anote el número de COM del Arduino** (por ejemplo `COM3`). Lo usará muchas veces.

⛔ **DESENCHUFE** el Arduino antes de seguir.

---

## Parte 6: armar el circuito del Arduino

⛔ El Arduino debe estar **desenchufado** durante toda esta parte.

Coloque el Arduino **debajo** de la protoboard, con el conector USB a la izquierda, como en los dibujos. En cada dibujo, **lo que está en color es lo nuevo** de ese paso; lo gris ya estaba de los pasos anteriores. Al terminar cada paso, marque las casillas.

### Paso 1: alimentación

![Paso 1](docs/img/01_alimentacion.png)

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | cable macho-macho **rojo** | pin **5V** del Arduino (conector de abajo) | cualquier agujero del **riel rojo (+)** de abajo |
| ☐ | cable macho-macho **negro** | pin **GND** del Arduino (conector de abajo) | cualquier agujero del **riel azul (−)** de abajo |

### Paso 2: terminal T1

![Paso 2](docs/img/02_terminal_T1.png)

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | resistencia **1 kΩ** (marrón-negro-rojo) | agujero **c4** | agujero **c8** |
| ☐ | resistencia **470 kΩ** (amarillo-violeta-amarillo) o 1 MΩ | agujero **d8** | agujero **g8** (cruza el canal) |
| ☐ | cable | pin **4** del Arduino | **a4** |
| ☐ | cable | pin **5** del Arduino | **j8** |
| ☐ | cable | pin **A0** del Arduino | **b8** |

**La media columna de arriba de la 8 (a8 a e8) es el terminal T1.** Sus 5 agujeros están unidos por dentro, así que las dos resistencias y el cable de A0 ya quedan conectados sin ningún puente. **a8** es el agujero del zócalo donde luego pondrá las piezas.

> Las patas de las resistencias se doblan en ángulo recto, pegadas al cuerpo, y entran en los agujeros indicados. No importa hacia qué lado miren las bandas de color. La de 470 kΩ queda "parada" sobre el canal del centro.

### Paso 3: terminal T2

![Paso 3](docs/img/03_terminal_T2.png)

Igual que el Paso 2, pero **5 columnas más a la derecha**:

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | resistencia **1 kΩ** | **c9** | **c13** |
| ☐ | resistencia **470 kΩ** (o 1 MΩ) | **d13** | **g13** |
| ☐ | cable | pin **6** | **a9** |
| ☐ | cable | pin **7** | **j13** |
| ☐ | cable | pin **A1** | **b13** |

**La columna 13 (a13 a e13) es el terminal T2.**

### Paso 4: terminal T3

![Paso 4](docs/img/04_terminal_T3.png)

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | resistencia **1 kΩ** | **c14** | **c18** |
| ☐ | resistencia **470 kΩ** (o 1 MΩ) | **d18** | **g18** |
| ☐ | cable | pin **10** | **a14** |
| ☐ | cable | pin **11** | **j18** |
| ☐ | cable | pin **A2** | **b18** |

**La columna 18 (a18 a e18) es el terminal T3.** El zócalo de prueba son los agujeros **a8 (T1), a13 (T2) y a18 (T3)**. Si la pieza no alcanza, también sirven e8, e13 y e18 (misma media columna).

> **Por qué así:** cada terminal usa 3 cables y ningún puente (antes eran 5). El circuito eléctrico es exactamente el mismo: lo que cambió es que se aprovecha que la protoboard ya une por dentro los 5 agujeros de cada media columna.

### Paso 5: pantalla OLED

![Paso 5](docs/img/05_oled.png)

Use cables **hembra-macho**: el lado hembra en el pin de la pantalla.

| ☐ | Pin de la OLED | Hasta |
|---|---|---|
| ☐ | **GND** | riel azul (−) |
| ☐ | **VCC** | riel rojo (+) |
| ☐ | **SCL** | pin **A5** del Arduino |
| ☐ | **SDA** | pin **A4** del Arduino |

> **Lea las letras impresas en SU pantalla.** En algunas el orden es VCC-GND-SCL-SDA. Invertir VCC y GND puede dañarla.

> **Versión mínima (sin LEDs ni buzzer):** no hacen falta los rieles. Conecte **VCC → pin 5V** y **GND → pin GND** del Arduino directamente (conector de abajo), y no haga el Paso 1 ni el Paso 6.

### Paso 6: LEDs y buzzer

![Paso 6](docs/img/06_leds_buzzer_boton.png)

Cada LED tiene su resistencia de 330 Ω para limitar la corriente: (5 V − 2 V) / 330 Ω ≈ 9 mA. **Sin la resistencia el LED se quema.** La pata **larga** del LED es el **+**.

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | LED **rojo**: pata larga / pata corta | **f20** / **f21** | — |
| ☐ | resistencia 330 Ω | **j21** | riel azul (−) |
| ☐ | cable | pin **13** del Arduino | **g20** |
| ☐ | LED **verde**: pata larga / pata corta | **f30** / **f31** | — |
| ☐ | resistencia 330 Ω | **j31** | riel azul (−) |
| ☐ | cable | pin **9** del Arduino | **g30** |
| ☐ | LED **amarillo**: pata larga / pata corta | **f39** / **f40** | — |
| ☐ | resistencia 330 Ω | **j40** | riel azul (−) |
| ☐ | cable | pin **A3** del Arduino (conector de abajo) | **g39** |
| ☐ | buzzer: pata **larga (+)** | — | **h33** |
| ☐ | buzzer: pata corta | — | **h36** |
| ☐ | cable | pin **8** del Arduino | **j33** |
| ☐ | cable | **j36** | riel azul (−) |
> **El botón es opcional** y no está en el dibujo: el inspector mide solo cuando detecta una pieza en el zócalo. Si igual lo quiere: póngalo **sobre el canal del centro** con patas en **e43, e45, f43, f45**, un cable del pin **12** a **a43** y otro de **j45** al riel azul (−). No lleva resistencia: el Arduino usa la suya interna.
>
> | Pulsación | Qué hace |
> |---|---|
> | corta | mide la pieza que está en el zócalo |
> | larga (más de 1.5 s) | pone el inventario en cero (OK0 X0) |

> **¿Prefiere el servo (aguja) en lugar de los LEDs?** No arme los 3 LEDs; conecte el servo como en el dibujo de abajo y en la Parte 7 ponga `INDICADOR_LEDS 0`. Ojo: el servo consume ~250 mA al moverse y, con la cámara conectada, el total pasa los 500 mA del USB (la cámara se reinicia).
>
> ![Alternativa con servo](docs/img/06b_servo_opcional.png)

### Revisión antes de enchufar

- ☐ Ningún cable une directamente el riel rojo (+) con el riel azul (−).
- ☐ En las columnas 8, 13 y 18 (mitad de arriba) hay: el cable del pin A en la fila b, una pata de la 1 kΩ en la fila c y una pata de la 470 kΩ en la fila d. La fila a queda libre para la pieza.
- ☐ Ninguna resistencia de 1 kΩ toca la columna de otro terminal.
- ☐ La OLED tiene VCC en (+) y GND en (−).
- ☐ No hay ningún cable en los pines **0** y **1** del Arduino.

---

## Parte 7: cargar el programa del Arduino y probarlo

1. En el Arduino IDE: **Archivo → Abrir** → carpeta del proyecto → `firmware` → `ElectroVision_ArduinoUno` → **`ElectroVision_ArduinoUno.ino`**.
2. Arriba en el código, cambie **solo el número** de estas líneas según su kit:

   | Línea | Valor ahora | Cuándo cambiarlo |
   |---|---|---|
   | `#define USAR_CAMARA      1` | **cámbielo a `0`** | la cámara aún no está conectada (en la versión básica se queda en `0`; con cámara, en la Parte 11 vuelve a `1`) |
   | `#define INDICADOR_LEDS   1` | `1` | usa los 3 LEDs; ponga `0` solo si armó el servo |
   | `#define OLED_SH1106      0` | `0` | ponga `1` si su OLED es de 1.3 pulgadas |
   | `#define BUZZER_PASIVO    0` | `0` | ponga `1` si el buzzer no pita o suena raro |
   | `const float R_ALTA = 470000.0;` | `470000.0` | ponga `1000000.0` si usó resistencias de 1 MΩ |

3. 🔌 **ENCHUFE** el Arduino. Elija **Arduino Uno** y su **COM**, y pulse la **flecha →** (Subir).
4. Abra el **Monitor Serie**: ícono de la **lupa**, arriba a la derecha. Abajo a la derecha elija **115200 baud**.
5. Pulse el botón **RESET** del Arduino. Debe ver:
   ```
   OLED: OK en 0x3C
   Zocalo: vacio
   ```
   y la pantalla OLED se enciende. Se prende el LED amarillo (o el servo se mueve a 90°).

**Medir una pieza:**
1. Las **piezas a medir** sí se pueden poner y quitar con el Arduino enchufado: el zócalo trabaja a 5 V y menos de 5 mA. (Los **cables** no.)
2. Ponga una resistencia de **10 kΩ** con una pata en **a8 (T1)** y la otra en **a18 (T3)**.
3. En la caja de texto del Monitor Serie escriba `e` y pulse **Enter**.

✅ **Prueba:** aparece `RES 9.9… kohm` (o parecido) en el monitor. En la OLED se ve el **dibujo de una resistencia**, su nombre y su valor.

Pruebe también:
- un **diodo** 1N4007 en T1 y T3 → `DIO Vf=0.6… V` y el dibujo del diodo. Un **LED** sale con su propio dibujo (Vf mayor que 1.5 V);
- un **capacitor** de 100 nF en T1 y T3 → `CAP …nF`. Los electrolíticos van con la **pata larga (+) en T1**, y descargados;
- un **transistor** 2N2222 con sus 3 patas en **a8, a13, a18** (abra un poco las patas) → `TRA NPN hFE=…`. La pantalla dibuja el símbolo NPN o PNP y dice qué pata es B, C y E.

![Lo que muestra la OLED para cada pieza](docs/img/oled_pantallas.png)

*Pantallas reales del programa, generadas por el banco de pruebas del emulador: el dibujo del componente, su nombre, el valor medido, sus patas y el veredicto.*

Cómo leer la pantalla:

| Fila | Ejemplo | Qué es |
|---|---|---|
| 1 | `RESISTENCIA` | tipo de pieza, junto a su dibujo |
| 2 | `21.63 kohm` | valor medido (en transistores: NPN o PNP) |
| 3 | `Caj 22k -1.7%` | **cajón**: el valor comercial más cercano (serie E24) y cuánto se aleja de él. Guarde la pieza en ese cajón |
| 4 | `Cam: RES 0.93` | lo que ve la cámara y su confianza (`--` si no hay cámara) |
| 5 | `T1-T3   OK5 X2` | patas usadas · **inventario**: 5 aptas, 2 no aptas en esta sesión |
| 6 | `COINCIDE` | veredicto |
| 7 | `Funcional (electrico)` | motivo |

El inventario se pone en cero con `r` en el Monitor Serie o con una pulsación larga del botón.

**Inspeccionar piezas recuperadas (versión básica):** simplemente inserte la pieza en el zócalo; en unos segundos el Arduino la mide solo (o pulse el botón, si lo puso). Mire el LED:

| LED | Buzzer | Resultado | Qué hacer con la pieza |
|---|---|---|---|
| 🟢 verde | 1 pitido | **COINCIDE**: funcional | apta: guárdela por tipo y valor (la OLED muestra el valor) |
| 🟡 amarillo | 2 pitidos | **REVISAR**: abierta, en corto o transistor degradado (hFE < 30) | no apta: descártela |
| 🔴 rojo | tono largo | **NO CONCLUYENTE**: el ensayo no pudo decidir | limpie las patas, vuelva a insertarla |

Para guardar un registro de cada pieza, use el panel (**`INICIAR_PANEL.bat`**, pestaña 4 para conectar el Arduino y pestaña 1 para inspeccionar).

✅ **Fin de la versión básica.** Si no va a usar cámara, ya terminó.

⛔ **DESENCHUFE** el Arduino antes de seguir.

---

## Parte 8: montar y conectar la ESP32-CAM

### 8.1 Preparar la cámara
1. Si la ESP32-CAM tiene una **tarjeta microSD**, quítela.
2. Revise que el cable plano de la cámara esté bien encajado y que la pestañita negra del conector esté cerrada.
3. Si la lente tiene un **plástico protector**, quítelo.

### 8.2 El soporte
La cámara debe quedar **fija, mirando hacia abajo al zócalo**, a 10-15 cm de altura. Desde que toma la primera foto para entrenar, **no se mueve nunca más**: si se mueve, el modelo deja de reconocer bien.

![Soporte de la cámara](docs/img/09_soporte_camara.png)

Puede hacerlo con cartón grueso doblado en forma de «L» invertida, una regla pegada a una pila de libros o un soporte de celular. Sujete la ESP32-CAM con cinta, dejando **libres los pines**. Ponga una **luz blanca fija** (lámpara o LED) que no cambie.

### Paso 7: cables de la ESP32-CAM (se quedan siempre)

⛔ Todo **desenchufado**.

![Paso 7](docs/img/07_esp32cam.png)

Use cables **hembra-macho** (lado hembra en la ESP32-CAM):

| ☐ | Qué | Desde | Hasta |
|---|---|---|---|
| ☐ | cable | ESP32-CAM **5V** | riel rojo (+) |
| ☐ | cable | ESP32-CAM **GND** (el que está junto a 5V) | riel azul (−) |
| ☐ | cable | ESP32-CAM **IO14** | pin **2** del Arduino |
| ☐ | capacitor **470 µF** | pata **larga** en el riel rojo (+), pata de la **franja** en el riel azul (−), por la columna 60 | |

**Solo 3 cables.** La cámara envía sola su resultado al Arduino cada 0.3 s (`MODO_CONTINUO`), por un único cable de datos: **IO14 → pin 2**. El Arduino no necesita pedírselo, así que no hace falta el cable de vuelta (pin 3 → IO15) ni el divisor de tensión que lo protegía. La señal va de 3.3 V (ESP32) a 5 V (Arduino): el Arduino lee 3.3 V como "1" lógico, sin riesgo.

> **El capacitor tiene polaridad:** la pata larga va al (+). Al revés puede dañarse. Sirve para que la cámara no se reinicie cuando su consumo sube de golpe.
>
> *(Opcional, solo si quiere que el Arduino también le hable a la cámara: pin 3 → resistencia 1 kΩ → IO15, con 2 kΩ de IO15 a GND. Baja 5 V a 3.3 V, que es lo máximo que aguanta la ESP32-CAM. No hace falta para este proyecto.)*

---

## Parte 9: los 3 modos de cableado

La ESP32-CAM no tiene USB propio, así que **usa el USB del Arduino** para hablar con la PC. Para eso se agregan unos cables que **se ponen y se quitan** según lo que quiera hacer:

![Paso 8](docs/img/08_modo_programar_fotos.png)

| Modo | Cable **RESET → riel (−)** | Cable **pin 0 → U0R** | Cable **pin 1 → U0T** | Puente **IO0 ↔ GND** (en la ESP32-CAM) | Para qué |
|---|---|---|---|---|---|
| **PROGRAMAR** la ESP32-CAM | ✅ puesto | ✅ puesto | ✅ puesto | ✅ puesto | cargar el programa en la ESP32-CAM |
| **FOTOS** | ✅ puesto | ✅ puesto | ✅ puesto | ❌ quitado | tomar fotos desde el panel (pestaña Dataset) |
| **USO** (normal) | ❌ quitado | ❌ quitado | ❌ quitado | ❌ quitado | inspeccionar piezas y cargar el programa del Arduino |

- El cable **RESET → riel (−)** deja al Arduino "dormido": su USB solo **pasa** los datos de la PC a la ESP32-CAM.
- **pin 0** y **pin 1** son del conector de arriba del Arduino (al extremo derecho). **U0R** y **U0T** son pines de la ESP32-CAM.
- El **puente IO0 ↔ GND** es un cable hembra-hembra entre dos pines vecinos de la ESP32-CAM: **IO0** y el **GND** que está justo debajo.
- En todos los modos solo se enchufa a la PC **el USB del Arduino**.

> ⛔ Cambie de modo **siempre con el Arduino desenchufado**.

---

## Parte 10: cargar el programa de la ESP32-CAM

1. ⛔ Con el Arduino desenchufado, ponga el **modo PROGRAMAR**: los 3 cables magenta y el puente IO0 ↔ GND.
2. 🔌 **ENCHUFE** el Arduino.
3. En el Arduino IDE: **Archivo → Abrir** → `firmware` → `ElectroVision_ESP32CAM` → **`ElectroVision_ESP32CAM.ino`**. Se abren también las pestañas `cnn_int8.h` y `modelo_cnn.h`; es normal.
4. **Herramientas → Placa → esp32 → AI Thinker ESP32-CAM**.
5. **Herramientas → Partition Scheme → Huge APP (3MB No OTA/1MB SPIFFS)**.
6. **Herramientas → Puerto** → el **COM del Arduino** (el mismo de siempre).
7. Reinicie la ESP32-CAM en modo carga: pulse su botón **RST** (pequeño, en la parte de abajo de la placa). Si no lo alcanza, quite y vuelva a poner el cable de su pin **5V**.
8. Pulse la **flecha →** (Subir). La primera vez compila varios minutos. Al final debe decir **"Hard resetting via RTS pin…"** o **"Subida completada"**.
   - Si se queda en `Connecting.....____` y falla: repita el paso 7 justo cuando aparezca `Connecting`.
9. ⛔ **DESENCHUFE**, **quite el puente IO0 ↔ GND** (así queda en modo FOTOS) y 🔌 **ENCHUFE** otra vez.
10. Abra el **Monitor Serie** a **115200** y pulse **RST** de la ESP32-CAM. Debe ver:
    ```
    [AVISO] modelo_cnn.h sin entrenar -> MODO PRUEBA DE CONEXION
    [OK] ElectroVision AI - ESP32-CAM lista ...
    ```
    El aviso es **normal**: el modelo se entrena después con sus fotos.

✅ **Prueba:** escriba `p` en el Monitor Serie → responde con probabilidades (falsas por ahora).

> **Atajo si tiene la base ESP32-CAM-MB:** puede cargar el programa la primera vez con la ESP32-CAM puesta en la base (USB directo a la PC, sin los cables de modo). La base **tapa todos los pines**, así que luego debe sacar la cámara de la base y cablearla como en el Paso 7. Para las siguientes cargas, ya montada en el soporte, use el modo PROGRAMAR.

---

## Parte 11: unir todo y comprobar

1. ⛔ **DESENCHUFE** y ponga el **modo USO**: quite los 3 cables magenta (RESET, pin 0, pin 1). Deje los del Paso 7.
2. 🔌 **ENCHUFE** el Arduino.
3. Abra `ElectroVision_ArduinoUno.ino`, ponga **`#define USAR_CAMARA 1`**, elija **Arduino Uno** y su COM en el IDE, y **Suba** el programa.
4. Abra el Monitor Serie (115200), escriba `d` y pulse **Enter**.

✅ **Prueba:** aparecen `OLED: OK` y **`ESP32-CAM: OK`**.

Si dice `ESP32-CAM: NO responde`:
- revise que **IO14 vaya al pin 2** (no al 3);
- revise que la ESP32-CAM tenga **5V y GND**, y que el GND sea el mismo riel del Arduino;
- espere unos segundos después de enchufar (la cámara tarda en arrancar) y vuelva a escribir `d`.

---

## Parte 12: entrenar las dos IAs e inspeccionar

La ESP32-CAM lleva **dos inteligencias artificiales** que se entrenan con **fotos de sus propias piezas**, tomadas con **su** cámara y **su** luz. Así funcionan con sus componentes de verdad (las fotos de Internet no sirven: otra cámara, otra luz, otro fondo).

| IA | Qué aprende | Fotos | Programa que entrena | Archivo que genera |
|---|---|---|---|---|
| **IA 1** – red neuronal (CNN) | **qué pieza es**: RES, CAP, DIO, TRA o NADA | gris 96×96, 150+ por clase | `entrenar_modelo.py` (botón «Entrenar CNN») | `modelo_cnn.h` |
| **IA 2** – lector de bandas | **los colores** de las bandas de una resistencia → su valor | color 160×120, 30+ resistencias distintas | `entrenar_colores.py` (botón «Entrenar lector de bandas») | `modelo_colores.h` |

Las dos se entrenan **en su PC** (no usan Internet ni GPU) con poca memoria: la IA 1 usa unos 150 MB de RAM y la IA 2 unos 30 MB. La PC sigue usable mientras entrena.

**Antes de abrir el panel**, cierre el **Monitor Serie** o el Arduino IDE: un puerto COM solo lo puede usar un programa a la vez.

### 12.1 Preparar las fotos (modo FOTOS)
1. ⛔ Desenchufe y ponga el **modo FOTOS** (los 3 cables magenta, **sin** el puente IO0). 🔌 Enchufe.
2. Doble clic en **`INICIAR_PANEL.bat`**.
3. Pestaña **4 · Conexión** → en **ESP32-CAM** elija el **COM del Arduino** → **Conectar**. *(En este modo el Arduino está dormido; «Arduino Uno» queda sin conectar.)*
4. **Fije la luz:** una lámpara de escritorio siempre en el mismo lugar. No tome fotos con luz de ventana (cambia durante el día). La misma luz que use para las fotos es la que debe tener en la exposición.

### 12.2 IA 1: fotos de qué pieza es
Pestaña **2 · Fotos**, tarjeta **IA 1**:
1. Elija la clase (**RES**, **CAP**, **DIO** o **TRA**), ponga una pieza en el zócalo y pulse **Tomar 1 foto** o **Ráfaga** (toma 10 seguidas: mueva o gire un poco la pieza entre foto y foto).
2. Meta: **150 a 250 fotos por clase**, con varias piezas distintas de cada tipo. Los LEDs cuentan como **DIO**.
3. Clase **NADA**: unas **80 fotos** del zócalo vacío o con la mano encima.
4. **¿No tiene alguna clase?** (por ejemplo, ningún capacitor): no tome fotos de esa clase. El entrenamiento la omite y el Arduino no usa la cámara para esas piezas (las sigue midiendo el circuito).
5. Pulse una foto de la galería para **descartarla** si salió movida o tapada.
6. Guarde aparte unas piezas **sin fotografiarlas**: serán las de las pruebas finales (así la prueba es honesta).

### 12.3 IA 2: fotos de las bandas (sus resistencias azules)
Sus resistencias son de **cuerpo azul**: son de **película metálica, 1 %**, y tienen **5 bandas**: 3 cifras, multiplicador y tolerancia (marrón = 1 %). Ejemplo: marrón-negro-negro-rojo-marrón = 100 × 100 = **10 kΩ ±1 %**.

Pestaña **2 · Fotos**, tarjeta **IA 2**:
1. Ponga una resistencia cuyo valor **sepa con seguridad** (de la bolsa rotulada, o mídala antes con el modo FÍSICO) en el zócalo, **acostada y siempre igual**: la **banda de tolerancia hacia T3** (a la derecha de la foto). La banda de tolerancia es la que está más separada de las demás.
2. Escriba su valor (por ejemplo `4.7k`, `220`, `1M`), deje **5 bandas (azul, 1 %)** y pulse **Tomar foto a color**.
3. **Solo la primera vez:** haga **dos clics** sobre la foto, uno en la **primera banda** y otro en la **banda de tolerancia**. Aparece una línea verde: es por donde la cámara «lee» los colores. Si quedó torcida, pulse **Volver a marcar la línea**. Si las resistencias no quedan siempre en el mismo lugar, suba el **Ancho** a 3 o 4.
4. Cambie de resistencia y repita. Meta: **30 o más resistencias de valores distintos** (así aparecen todos los colores: negro, marrón, rojo, naranja, amarillo, verde, azul, violeta, gris y blanco). Dos o tres fotos de cada una, moviéndola un poco, ayudan.
5. Pulse una foto de la galería para descartarla si quedó mal puesta.

> **Límite honesto de la IA 2:** una banda **azul** (cifra 6) sobre un cuerpo **azul** casi no se distingue. Si la cámara cuenta menos bandas de las que deberían ser, **descarta la lectura** y decide el circuito (no inventa un valor). Lo mismo si duda: solo usa la lectura si al menos 2 de 3 cuadros dan el mismo valor.

### 12.4 Almacén: sumar fotos del celular o de repositorios
Además de las fotos de la ESP32-CAM puede sumar fotos de otras fuentes. Pestaña **2 · Fotos**, tarjeta **ALMACÉN**:
1. Ponga las fotos en una carpeta de su PC:
   - **IA 1 (tipo de pieza):** una subcarpeta por tipo, con nombres en español o inglés: `resistor`, `capacitor`, `diode`, `led`, `transistor` (así vienen también las descargas «carpetas por clase» de los repositorios). O todas juntas y elija la clase.
   - **IA 2 (bandas):** fotos de **una** resistencia **horizontal y centrada**, sobre fondo claro. El valor va en el nombre del archivo: `4k7_01.jpg`, `10k_1pct_5b.jpg`, `220R_5pct_4b.jpg`. Si no lo pone, se asume 1 % y 5 bandas (sus resistencias azules), o escriba el valor en la casilla.
2. En el Explorador de Windows: clic derecho sobre la carpeta → **Copiar como ruta**, y péguela en **Carpeta**.
3. Elija el **Origen**. Si es **repositorio**, anote la página y la **licencia** (por ejemplo CC BY 4.0): quedan guardadas en `manifiesto.csv`.
4. Pulse **Importar fotos**. El programa:
   - las recorta y convierte al formato de la ESP32-CAM (gris 96×96 para la IA 1; color 160×120 para la IA 2, con su propia línea de lectura);
   - no repite una foto que ya estaba (compara su huella);
   - las guarda con nombre `ext_...` para distinguirlas.
5. **Ver resumen** muestra cuántas fotos hay por clase y de qué origen. **Hacer respaldo .zip** guarda todo en `python\respaldo_fotos_FECHA.zip`: cópielo a su Drive o USB (también sirve para compartirlo).

**Repositorios útiles** (se descargan **a mano**, con su propia cuenta gratuita, y respetando su licencia):

| Repositorio | Qué tiene | Para |
|---|---|---|
| Roboflow Universe: *Metal Film Leaded Resistor Color Bands* | resistencias de película metálica (azules) con bandas etiquetadas | IA 2 (exporte en formato de carpetas o recorte una resistencia por foto) |
| Roboflow Universe: *Resistor Color Bands* (≈ 386 imágenes) | resistencias con bandas | IA 2 |
| ElectroCom61 (artículo 2025, código en GitHub) | 61 tipos de componentes, 2121 fotos | IA 1 |

> **Importante:** las fotos de otras cámaras ayudan a que la IA aprenda colores y formas, pero **no reemplazan** las de su ESP32-CAM. Por eso el entrenamiento usa las fotos externas **solo para aprender**, y mide la exactitud **solo con fotos de la cámara**. Si no hay fotos de la cámara de alguna clase, el programa lo avisa. En el informe, cite el repositorio y su licencia.

*(Por consola: `python almacen_fotos.py resumen`, `importar CARPETA --clase auto --origen repositorio --licencia "CC BY 4.0"`, `importar-bandas CARPETA`, `empaquetar`, `verificar`.)*

### 12.5 Entrenar
Pestaña **3 · Entrenar IA**:
1. **IA 1 → Entrenar CNN.** Tarda unos 8 minutos con 1000 fotos. Al final muestra la exactitud con fotos que **no** usó para aprender, la matriz de confusión y escribe solo `firmware\ElectroVision_ESP32CAM\modelo_cnn.h`.
2. **IA 2 → Entrenar lector de bandas.** Tarda segundos. Muestra en cuántas fotos encontró las bandas y cuántos valores acertó dejando cada foto fuera (validación honesta). Escribe `modelo_colores.h`.
3. Anote esas cifras: son los **resultados reales** para el informe.
4. En la pestaña Conexión pulse **Desconectar** y cierre el panel (la ventana negra).

*(Por consola, sin panel: `python entrenar_modelo.py` y `python entrenar_colores.py`, dentro de la carpeta `python`.)*

### 12.6 Cargar las dos IAs en la ESP32-CAM
Repita la **Parte 10** completa (modo PROGRAMAR, Subir, quitar el puente). El programa incluye solo los dos archivos que generó el entrenamiento. En el Monitor Serie debe aparecer:
```
[OK] Autoprueba CNN: salida identica a la de Python | inferencia ... ms
[OK] Lector de bandas: ... muestras de color
```
Prueba rápida, todavía en el Monitor Serie (115200): ponga una resistencia y escriba `b`. Debe responder con sus colores y su valor, por ejemplo `BANDAS 5 bandas: marron negro negro rojo marron -> 1e+04 ohm +-1% (conf 1.00)`. Si dice «no se pudo leer», revise que la resistencia esté sobre la línea verde, con la tolerancia hacia T3.

### 12.7 Inspeccionar (modo USO)
1. ⛔ Desenchufe y ponga el **modo USO** (sin cables magenta). 🔌 Enchufe.
2. Abra el panel. En **4 · Conexión** conecte **Arduino Uno** con su COM.
3. Pestaña **1 · Inspección**: elija el modo (**Comparación**, **Físico** o **Visión**) con los botones grandes, o con el botón físico.
4. Inserte la pieza (mide solo) o pulse **Inspeccionar ahora**.
5. **Valor teórico vs. valor real:** en modo Comparación, con una resistencia, la tarjeta de la derecha dibuja las bandas que **leyó la cámara**, su valor y su rango, y dice **CUMPLE SU VALOR** o **FUERA DE TOLERANCIA**. Criterio: desviación ≤ tolerancia + 2.5 % (el error del circuito). Si la cámara no leyó las bandas, ábralas en **Elegir las bandas a mano**.
6. **LED: ¿su voltaje corresponde?** Elija el color del LED que va a probar. Al medirlo dice si **funciona y corresponde** a ese color, si funciona pero su Vf es de otro color, o si no es un LED.
7. **Voz:** con la casilla **Voz** marcada, la laptop lo dice en voz alta (*"Resistencia de 10 kiloohmios. Según sus bandas debería medir 10 kiloohmios, más o menos 1 por ciento. Desviación de más 0 coma 2 por ciento. Dentro de tolerancia."*). Pulse **Probar voz** antes y suba el volumen.
8. Si quiere usar las fotos para el informe, abra **Etiquetar para el informe** y ponga la clase real y el resultado esperado: el panel calcula la exactitud y las matrices de confusión. Todo queda en `python\pruebas_FECHA.csv`.

> Con resistencias de 1 % el circuito no alcanza a verificar el 1 % exacto (mide con ±2.3 %): lo que sí detecta es una resistencia **muy** desviada, quemada o mal rotulada. Con resistencias de 5 % la verificación es completa.

Qué significa cada resultado:

| En la OLED | LED (servo) | Buzzer | Significa |
|---|---|---|---|
| **COINCIDE** | verde (0°) | 1 pitido corto | la pieza funciona: apta. Si la cámara la reconoce, el motivo dice «Funcional + vision» |
| **REVISAR** | amarillo (90°) | 2 pitidos | abierta, en corto, transistor degradado, o la cámara ve otro tipo de pieza («Vision != electrico») |
| **NO CONCLUYENTE** | rojo (180°) | 1 tono largo | el ensayo eléctrico no pudo decidir: vuelva a insertar la pieza |

La que decide es la medición eléctrica. Si la cámara no responde o no está segura, se ignora.

---

## Resumen: qué está enchufado en cada momento

| Quiero… | Modo de cables | En el IDE: placa / puerto | En el panel: conectar |
|---|---|---|---|
| Cargar el programa del **Arduino** | USO | Arduino Uno / COM del Arduino | (panel cerrado) |
| Cargar el programa de la **ESP32-CAM** | PROGRAMAR | AI Thinker ESP32-CAM / COM del Arduino | (panel cerrado) |
| **Tomar fotos** (IA 1 y 2) | FOTOS | (IDE cerrado) | «ESP32-CAM» en el COM del Arduino |
| **Entrenar** | cualquiera | — | (no necesita conexión) |
| **Inspeccionar** | USO | (IDE cerrado) | «Arduino Uno» en el COM del Arduino |

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `python` no se reconoce | Reinstale Python marcando **Add python.exe to PATH** y abra una ventana nueva |
| No aparece ningún COM | Otro cable USB (de datos) e instale el driver **CH340** |
| `Access is denied` / puerto ocupado | Cierre el panel o el Monitor Serie: un puerto solo lo usa un programa |
| Arduino: `avrdude: … not responding` | Está en modo PROGRAMAR o FOTOS: quite los cables de RESET y de los pines 0 y 1 |
| ESP32-CAM: `Failed to connect … Timed out` | Falta el puente IO0 ↔ GND, o pulse RST justo cuando aparece `Connecting` |
| ESP32-CAM: `Camera init failed` | Cable plano de la cámara flojo: ábralo y vuelva a encajarlo |
| ESP32-CAM se reinicia sola (`Brownout`) | Revise el capacitor de 470 µF; pruebe otro puerto USB de la PC o un hub con alimentación |
| `OLED: NO encontrada` | SDA y SCL invertidos (SDA = A4, SCL = A5) o falta VCC/GND |
| La OLED muestra basura | Es de 1.3": ponga `OLED_SH1106 1` |
| `ESP32-CAM: NO responde` | IO14→pin 2, GND común, `USAR_CAMARA 1`, modo USO; espere a que la cámara arranque |
| Las resistencias medidas saltan | Contactos flojos: empuje bien las patas en la protoboard |
| Siempre da NO CONCLUYENTE | Patas sucias u oxidadas, o la pieza no toca bien los agujeros a8/a18 |
| Piezas sanas salen REVISAR «Vision != electrico» | La cámara está mal entrenada o la luz cambió: vuelva a entrenar, o ponga `USAR_CAMARA 0` |
| Un LED nunca enciende | Está al revés (la pata larga va hacia el cable del pin) o falta su resistencia al riel − |
| El panel dice «Conecte …» | Falta conectar ese dispositivo en la pestaña 4 · Diagnóstico |

> **Seguridad:** el zócalo trabaja a 5 V y menos de 5 mA. **Nunca** inserte capacitores cargados ni conecte el zócalo a un circuito encendido.

Para la explicación técnica (cómo mide y por qué se eligió cada cosa), vea el [README](README.md). Los dibujos se generan con [`docs/diagramas.py`](docs/diagramas.py).

---

## Parte 13: la demostración

### 13.1 Con laptop: panel y voz
1. Modo **USO**, Arduino por USB a la laptop, `INICIAR_PANEL.bat`, conecte **Arduino Uno** en la pestaña 4.
2. Pestaña 1: marque **Voz (modo Jarvis)**, pulse **Probar voz** y suba el volumen.
3. Inserte piezas una a una. Para cada una: la OLED dibuja la pieza, el LED da el veredicto, el buzzer pita y la laptop lo dice en voz alta.

### 13.2 Sin PC: power bank
1. Desenchufe el USB de la laptop y enchufe el Arduino al **power bank**.
2. Funciona igual, sin panel ni voz: OLED, LEDs, buzzer e inventario. La cámara también funciona (el power bank da sus 500 mA o más).
3. Con el botón (pulsación larga) ponga el inventario en cero antes de empezar.

> Algunos power banks se apagan solos si el consumo es bajo. Si el suyo se apaga a los pocos segundos, use otro o deje la cámara conectada (sube el consumo).

### 13.3 Guion sugerido (3 minutos)
1. **El problema:** los aparatos desechados (RAEE) tienen piezas que todavía sirven, pero nadie sabe cuáles; probarlas una a una con multímetro es lento y exige saber electrónica.
2. **Resistencia, modo COMPARACIÓN:** la cámara reconoce que es una resistencia y lee sus bandas (valor teórico); el circuito mide su valor real; el sistema dice si **cumple su valor** y en qué cajón va.
3. **Modo VISIÓN y modo FÍSICO** (botón, 2 y 3 pitidos): muestre que cada mitad funciona sola.
4. **Transistor:** reconoce si es NPN o PNP (aunque se vean iguales), cuáles son sus patas y su ganancia.
5. **LED:** dice si funciona y si su voltaje corresponde a su color; un diodo común lo distingue por su caída.
6. **Pieza mala o en corto:** LED amarillo, no apta.
7. **Inventario:** al final la pantalla muestra cuántas piezas se recuperaron.

### 13.4 Revisión antes de salir de casa
- ☐ El programa del Arduino cargado con `USAR_CAMARA` en el valor que va a usar (1 con cámara, 0 sin cámara).
- ☐ Los cables de modo PROGRAMAR/FOTOS **quitados** y el puente IO0 ↔ GND quitado.
- ☐ Probadas al menos una resistencia, un diodo y un transistor.
- ☐ Laptop con el panel funcionando y la voz probada; power bank cargado.
- ☐ Piezas de demostración separadas: resistencias de varios valores, los 2 transistores, un diodo, un LED y una pieza mala (por ejemplo, una resistencia partida o un LED quemado).
- ☐ Cinta adhesiva para asegurar los cables de la cámara durante el transporte.
