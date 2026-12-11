# Ampliación opcional: cámara ESP32-CAM e IA

> **Esta parte NO se usa en la exposición.** El inspector de la [guía principal](INSTALACION.md) funciona completo solo con el Arduino: el circuito mide y decide. Esta ampliación agrega una ESP32-CAM con dos IAs (tipo de pieza y lectura de las bandas de color). En nuestras pruebas de armado la cámara no funcionó de forma confiable, así que queda como trabajo futuro.

**Antes de empezar:** termine la guía principal hasta la Parte 7 (inspector funcionando con el Arduino).

## A.1 Los pines de la ESP32-CAM

![Pines de la ESP32-CAM](docs/img/00_esp32_pines.png)

Los nombres están impresos en la placa, al lado de cada pin. A estos pines se conectan cables **hembra-macho**: el lado hembra en el pin de la ESP32-CAM.

## A.2 Añadir las placas ESP32 al Arduino IDE

1. **Archivo → Preferencias**. En **"URLs adicionales del Gestor de placas"** pegue:
   ```
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```
   y pulse **OK**.
2. En la barra izquierda, pulse el **segundo ícono** (una placa): es el **Gestor de placas**. Escriba `esp32`.
3. En **"esp32 by Espressif Systems"** pulse **INSTALAR**. Tarda varios minutos.

✅ **Prueba:** en **Herramientas → Placa** aparece *esp32*.

## A.3 Activar la cámara en el programa del Arduino

En `ElectroVision_ArduinoUno.ino` cambie `#define USAR_CAMARA 0` a **`1`** y vuelva a subir el programa (Parte 11). Con la cámara activada se habilitan los modos COMPARACIÓN, FÍSICO y VISIÓN (pulsación larga del botón: 1, 2 o 3 pitidos).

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

**Solo 3 cables.** La cámara envía sola su resultado al Arduino cada 0.3 s (`MODO_CONTINUO`), por un único cable de datos: **IO14 → pin 2**. El Arduino no necesita pedírselo, así que no hace falta el cable de vuelta (pin 3 → IO15) ni el divisor de tensión que lo protegía. La señal va de 3.3 V (ESP32) a 5 V (Arduino): el Arduino lee 3.3 V como "1" lógico, sin riesgo.

> **No necesita capacitor.** La cámara funciona con estos 3 cables. Si alguna vez se reinicia sola (en el Monitor Serie aparece `Brownout`), conecte el Arduino a otro puerto USB de la PC o a un hub con alimentación.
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

| En la OLED | LED | Buzzer | Significa |
|---|---|---|---|
| **COINCIDE** | verde | 1 pitido corto | la pieza funciona: apta. Si la cámara la reconoce, el motivo dice «Funcional + vision» |
| **REVISAR** | amarillo | 2 pitidos | abierta, en corto, transistor degradado, o la cámara ve otro tipo de pieza («Vision != electrico») |
| **NO CONCLUYENTE** | rojo | 1 tono largo | el ensayo eléctrico no pudo decidir: vuelva a insertar la pieza |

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

## Problemas frecuentes con la cámara

| Problema | Solución |
|---|---|
| ESP32-CAM: `Failed to connect … Timed out` | Falta el puente IO0 ↔ GND, o pulse RST justo cuando aparece `Connecting` |
| ESP32-CAM: `Camera init failed` | Cable plano de la cámara flojo: ábralo y vuelva a encajarlo |
| ESP32-CAM se reinicia sola (`Brownout`) | Pruebe otro puerto USB de la PC o un hub con alimentación. Si sigue, agregue un capacitor electrolítico de 100 a 470 µF entre el riel rojo (+) y el azul (−), pata larga al (+) |
| `ESP32-CAM: NO responde` | IO14→pin 2, GND común, `USAR_CAMARA 1`, modo USO; espere a que la cámara arranque |
| Piezas sanas salen REVISAR «Vision != electrico» | La cámara está mal entrenada o la luz cambió: vuelva a entrenar, o ponga `USAR_CAMARA 0` |
