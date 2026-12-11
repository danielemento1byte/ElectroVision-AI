# Guía de instalación y armado, paso a paso (desde cero)

Esta guía es para quien **nunca usó Arduino, protoboard ni Python**. Explica **qué cable va en qué agujero**, **cuándo enchufar y desenchufar** el Arduino, y cómo comprobar que cada paso salió bien.

**Qué va a construir:** un inspector que le dice si una pieza sacada de un aparato desechado (resistencia, capacitor, diodo o transistor) **sirve para reutilizarla**. Todo lo hace un **Arduino Uno** con un circuito de 6 resistencias: identifica la pieza, mide su valor y decide. El resultado se ve en una **pantalla OLED**, **3 LEDs** (verde = apta, amarillo = no apta, rojo = repetir) y un **buzzer**.

> **Solo Arduino, sin cámara.** El programa ya viene listo así (`USAR_CAMARA 0`). La cámara ESP32-CAM con IA es una ampliación opcional que **no** se usa en la exposición: está aparte en [AMPLIACION_CAMARA.md](AMPLIACION_CAMARA.md).

Cómo leerla:
- Haga las partes **en orden**. Cada una termina con una **✅ Prueba**: no siga hasta que salga bien.
- 🔌 **ENCHUFAR** = conectar el cable USB a la PC. ⛔ **DESENCHUFAR** = quitarlo.
- **Regla de oro:** los cables y las piezas se ponen y se quitan **siempre con todo desenchufado**.

| Parte | Qué se hace | ¿Hardware? | Tiempo |
|---|---|---|---|
| [1](#parte-1-lo-que-necesita) | Revisar los materiales | sí | 10 min |
| [2](#parte-2-conceptos-básicos-lea-esto-primero) | Aprender a leer la protoboard, los pines y las resistencias | no | 15 min |
| [3](#parte-3-instalar-los-programas-en-la-pc) | Instalar Python y el Arduino IDE | no | 20 min |
| [4](#parte-4-probar-el-panel-sin-hardware) | Probar el panel en modo demo | no | 5 min |
| [5](#parte-5-primer-contacto-con-el-arduino) | Cargar el primer programa al Arduino | Arduino solo | 10 min |
| [6](#parte-6-armar-el-circuito-del-arduino) | Armar el circuito (6 pasos con dibujos) | sí | 60 min |
| [7](#parte-7-cargar-el-programa-del-arduino-y-probarlo) | Cargar el programa y medir piezas | sí | 15 min |
| [8](#parte-8-la-demostración) | La demostración: con laptop (voz) y con power bank | sí | 10 min |

> Esta guía también está en PDF para imprimir: [INSTALACION.pdf](docs/INSTALACION.pdf).

### Ruta rápida: armado final

| Bloque | Qué lleva | Cables | Dónde está |
|---|---|---|---|
| Alimentación | 2 cables del Arduino a los rieles | 2 macho-macho | Paso 1 |
| Zócalo de 3 terminales (T1, T2, T3) | 3 resistencias 1 kΩ + 3 resistencias 470 kΩ | 9 macho-macho | Pasos 2-4 |
| Pantalla OLED | — | 4 hembra-macho | Paso 5 |
| LEDs + buzzer | 3 LEDs, 3 resistencias 330 Ω, buzzer | 5 macho-macho | Paso 6 |
| Botón *(opcional)* | pulsador | 2 macho-macho | Paso 6 |
| **Total** | | **16 macho-macho + 4 hembra-macho** (18 macho-macho con botón) | |

**¿Hace falta el botón?** No: el inspector mide solo cuando detecta una pieza en el zócalo. Si lo pone:
- **pulsación corta:** mide la pieza que está en el zócalo;
- **mantener más de 4 s:** pone el inventario en cero.

**Orden de trabajo (≈ 2 h):** instalar los programas (Parte 3), armar el circuito (Parte 6), cargar el programa y probar con piezas (Parte 7) y ensayar la demostración (Parte 8).

---

## Parte 1: lo que necesita

| Cant. | Pieza | Cómo reconocerla |
|---|---|---|
| 1 | **Arduino Uno** + su cable USB (USB-A a USB-B, el de impresora) | placa azul con conector USB grande. Un **Arduino Nano** también sirve (mismos pines) |
| 1 | **Protoboard grande** (830 agujeros, 63 columnas) | tablero blanco con agujeros, números 1-63 y letras a-j |
| 3 | **LEDs**: uno verde, uno amarillo y uno rojo | tienen una pata más larga: es el **+ (ánodo)** |
| 3 | Resistencia **330 Ω** (para los LEDs) | naranja-naranja-marrón |
| 1 | **Pantalla OLED** I2C 128×64 *(recomendada)* | pantallita con 4 pines: GND, VCC, SCL, SDA |
| 1 | **Buzzer activo** | cilindro negro con una pata más larga |
| 1 | **Pulsador** (botón de 4 patas) *(opcional: repetir la medición o, con pulsación larga, poner el inventario en cero)* | cuadradito con un botón redondo |
| 3 | Resistencia **1 kΩ** | ver colores en la Parte 2 |
| 3 | Resistencia **470 kΩ** (o **1 MΩ** si su kit no trae 470 kΩ) | ver colores en la Parte 2 |
| 16 | Cables **macho-macho** (18 con botón) | puntas de metal en ambos extremos |
| 4 | Cables **hembra-macho** (para la OLED) | un extremo con hueco (se enchufa en un pin), otro con punta |
| — | Piezas para probar: resistencias, diodos (1N4007), LED, capacitores, transistores (2N2222 o BC548/BC558) | |
| 1 | *(opcional)* **Power bank** con cable USB del Arduino | para usarlo sin PC (Parte 8) |

**¿Tiene pocos cables?** El circuito está pensado para usar los mínimos:

| Versión | Cables macho-macho | Cables hembra-macho | Qué muestra |
|---|---|---|---|
| **Mínima**: zócalo + OLED (sin LEDs ni buzzer) | 9 | 4 | dibujo, nombre, valor y veredicto en la pantalla |
| **Recomendada (la de la exposición)**: + LEDs y buzzer | 16 | 4 | lo anterior + LED de color y pitido |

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

### 2.3 Cómo saber el valor de una resistencia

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
**Instalar la librería de la pantalla:**
1. En la barra izquierda, pulse el **tercer ícono** (unos libros): **Gestor de librerías**.
2. Escriba `SSD1306Ascii` e instale la de **Bill Greiman**.

✅ **Prueba:** en **Herramientas → Placa** aparece *Arduino AVR Boards*.

---

## Parte 4: probar el panel sin hardware

1. En la carpeta del proyecto, en la barra de direcciones escriba `cmd` y pulse **Enter**.
2. Escriba `INICIAR_PANEL.bat --demo` y pulse **Enter**.
3. Se abre el navegador con el panel. Arriba dice **modo demo**: todos los datos son **simulados**.
4. Explore las 4 pestañas. Para cerrar, cierre la ventana negra.

> Si aparece **"Windows protegió su PC"**: **Más información → Ejecutar de todas formas**.

✅ **Prueba:** el panel se abre y la pestaña Diagnóstico muestra el Arduino conectado (simulado).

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
> | larga (más de 4 s) | pone el inventario en cero (OK0 X0) |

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
   | `#define USAR_CAMARA      0` | `0` | **no lo cambie**: el inspector trabaja solo con el Arduino |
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
   y la pantalla OLED se enciende. Se prende el LED amarillo.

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
| 4 | `Cam: --` | sin cámara siempre dice `--` (es normal) |
| 5 | `T1-T3   OK5 X2` | patas usadas · **inventario**: 5 aptas, 2 no aptas en esta sesión |
| 6 | `COINCIDE` | veredicto |
| 7 | `Funcional (electrico)` | motivo |

El inventario se pone en cero con `r` en el Monitor Serie o con una pulsación larga del botón.

**Inspeccionar piezas recuperadas:** simplemente inserte la pieza en el zócalo; en unos segundos el Arduino la mide solo (o pulse el botón, si lo puso). Mire el LED:

| LED | Buzzer | Resultado | Qué hacer con la pieza |
|---|---|---|---|
| 🟢 verde | 1 pitido | **COINCIDE**: funcional | apta: guárdela por tipo y valor (la OLED muestra el valor) |
| 🟡 amarillo | 2 pitidos | **REVISAR**: abierta, en corto o transistor degradado (hFE < 30) | no apta: descártela |
| 🔴 rojo | tono largo | **NO CONCLUYENTE**: el ensayo no pudo decidir | limpie las patas, vuelva a insertarla |

Para guardar un registro de cada pieza, use el panel (**`INICIAR_PANEL.bat`**, pestaña 4 para conectar el Arduino y pestaña 1 para inspeccionar).

✅ **Listo:** el inspector está terminado. Solo falta ensayar la demostración (Parte 8).

---

## Parte 8: la demostración

### 8.1 Con laptop: panel y voz
1. Arduino por USB a la laptop, `INICIAR_PANEL.bat`, conecte **Arduino Uno** en la pestaña 4.
2. Pestaña 1: marque **Voz (modo Jarvis)**, pulse **Probar voz** y suba el volumen.
3. Inserte piezas una a una. Para cada una: la OLED dibuja la pieza, el LED da el veredicto, el buzzer pita y la laptop lo dice en voz alta.

### 8.2 Sin PC: power bank
1. Desenchufe el USB de la laptop y enchufe el Arduino al **power bank**.
2. Funciona igual, sin panel ni voz: OLED, LEDs, buzzer e inventario.
3. Con el botón (mantener más de 4 s) ponga el inventario en cero antes de empezar.

> Algunos power banks se apagan solos si el consumo es bajo (el inspector usa ~110 mA). Si el suyo se apaga a los pocos segundos, use otro o la laptop.

### 8.3 Guion sugerido (3 minutos)
1. **El problema:** los aparatos desechados (RAEE) tienen piezas que todavía sirven, pero nadie sabe cuáles; probarlas una a una con multímetro es lento y exige saber electrónica.
2. **Resistencia:** el circuito la reconoce, mide su valor real, dice en qué cajón comercial va (por ejemplo 22k) y si es apta. Compárelo con el valor de sus bandas.
3. **Transistor:** reconoce si es NPN o PNP (aunque se vean iguales), cuáles son sus patas y su ganancia.
4. **Diodo y LED:** distingue un diodo común de un LED por su caída de tensión y ubica el ánodo y el cátodo.
5. **Pieza mala o en corto:** LED amarillo y 2 pitidos: no apta.
6. **Inventario:** al final la pantalla muestra cuántas piezas se recuperaron.

### 8.4 Revisión antes de salir de casa
- ☐ El programa del Arduino cargado (viene con `USAR_CAMARA 0`, sin cámara).
- ☐ Probadas al menos una resistencia, un diodo y un transistor.
- ☐ Laptop con el panel funcionando y la voz probada; power bank cargado.
- ☐ Piezas de demostración separadas: resistencias de varios valores, los 2 transistores, un diodo, un LED y una pieza mala (por ejemplo, una resistencia partida o un LED quemado).
- ☐ Cinta adhesiva para asegurar los cables durante el transporte.

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `python` no se reconoce | Reinstale Python marcando **Add python.exe to PATH** y abra una ventana nueva |
| No aparece ningún COM | Otro cable USB (de datos) e instale el driver **CH340** |
| `Access is denied` / puerto ocupado | Cierre el panel o el Monitor Serie: un puerto solo lo usa un programa |
| `OLED: NO encontrada` | SDA y SCL invertidos (SDA = A4, SCL = A5) o falta VCC/GND |
| La OLED muestra basura | Es de 1.3": ponga `OLED_SH1106 1` |
| Las resistencias medidas saltan | Contactos flojos: empuje bien las patas en la protoboard |
| Siempre da NO CONCLUYENTE | Patas sucias u oxidadas, o la pieza no toca bien los agujeros a8/a18 |
| Un LED nunca enciende | Está al revés (la pata larga va hacia el cable del pin) o falta su resistencia al riel − |
| El panel dice «Conecte …» | Falta conectar ese dispositivo en la pestaña 4 · Diagnóstico |

> **Seguridad:** el zócalo trabaja a 5 V y menos de 5 mA. **Nunca** inserte capacitores cargados ni conecte el zócalo a un circuito encendido.

Para la explicación técnica (cómo mide y por qué se eligió cada cosa), vea el [README](README.md). Los dibujos se generan con [`docs/diagramas.py`](docs/diagramas.py).
