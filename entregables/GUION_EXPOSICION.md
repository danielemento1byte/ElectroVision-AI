# Guion de la exposición · ElectroVision AI

Exposición de **10 a 15 minutos**, con 21 diapositivas y una demostración en vivo al final. Cada diapositiva indica cuánto tiempo hablar y qué decir. No hace falta leerlo palabra por palabra: lo importante son las ideas en **negrita**.

**Reparto sugerido entre cinco expositores** (cámbienlo como prefieran):

| Expositor | Diapositivas | Tema | Tiempo |
|---|---|---|---|
| 1 | 1 a 5 | Presentación, problema, solución y objetivos | ≈ 2.5 min |
| 2 | 6 a 9 | Principios del curso, bloques, montaje y circuito eléctrico | ≈ 3 min |
| 3 | 10 a 13 | Cómo funciona y análisis con Ohm, Kirchhoff y Thévenin | ≈ 3.5 min |
| 4 | 14 a 17 | Identificación, optimización, verificación y resultados | ≈ 2.5 min |
| 5 | 18 a 21 + demo | Aplicaciones, conclusiones y demostración en vivo | ≈ 2.5 min + demo |

Antes de exponer, reemplacen los `[__]` de la diapositiva 17 con sus mediciones reales. Si todavía no tienen esos datos, díganlo así: «las pruebas con piezas reales están en curso».

---

## Bloque 1 · Problema y solución (Expositor 1)

### Diapositiva 1 · Portada (20 s)
> Buenos días. Somos el grupo de ElectroVision AI, del curso de Electricidad y Electrónica Industrial. Nuestro proyecto es **un inspector que te dice si un componente electrónico sacado de un aparato desechado todavía sirve para reutilizarlo**. Le pones la pieza y el circuito te responde.

### Diapositiva 2 · Agenda (15 s)
> Vamos a ver cinco partes: el problema y nuestra solución, los principios del curso que usamos, cómo es el circuito, el análisis eléctrico de cómo funciona y, al final, los resultados y una demostración en vivo.

### Diapositiva 3 · Problema (40 s)
> En el Perú se generaron **unas 205 mil toneladas de basura electrónica en 2023**, y solo unas 14.7 mil tuvieron un tratamiento formal. Dentro de esos aparatos hay tarjetas con resistencias, capacitores, diodos y transistores que **siguen funcionando**. La norma peruana dice que primero hay que reutilizar y después reciclar.
>
> El problema es práctico: **comprobar cada pieza con un multímetro es lento**. Tienes que saber qué pieza es, elegir la función correcta, ubicar las patas del transistor y anotar. Depende de quién mide y no queda registro.

### Diapositiva 4 · Problema → solución (30 s)
> Nuestra solución sigue este camino: la pieza recuperada se inserta en un **zócalo de tres terminales**. Un circuito con **seis resistencias y el conversor analógico-digital del Arduino** la identifica, mide su valor y aplica un criterio de aptitud. El resultado sale en **un LED, un pitido y una pantalla**: apta, revisar o repetir. Y cada pieza queda registrada en la computadora.

### Diapositiva 5 · Objetivos (35 s)
> El objetivo general es **diseñar e implementar un inspector de bajo costo que decida si una pieza recuperada se puede reutilizar**, usando un circuito de ensayo eléctrico con Arduino.
>
> Los objetivos específicos son cinco. Primero, medir resistencias, capacitores, diodos, LEDs y transistores con menos de 5 mA. Segundo, explicar el circuito con las leyes del curso. Tercero, optimizarlo por análisis. Cuarto, definir un criterio de aptitud. Y quinto, compararlo con un multímetro.

---

## Bloque 2 · Principios y el circuito (Expositor 2)

### Diapositiva 6 · Principios de los cursos (50 s)
> Este proyecto es la **aplicación directa de lo que llevamos en los cursos**, todo en un solo circuito.
>
> - De **Circuitos Eléctricos I** usamos la ley de Ohm, las dos leyes de Kirchhoff, el divisor de tensión, el equivalente de Thévenin y la potencia. Con eso medimos resistencias y garantizamos que el ensayo sea seguro.
> - De **Circuitos Eléctricos II** usamos el **circuito RC de primer orden**. Un capacitor se mide por su respuesta transitoria: el tiempo que tarda en cargarse hasta el 63.2 %, que es la constante de tiempo.
> - De **componentes electrónicos** usamos la unión PN del diodo y del LED, el transistor bipolar con su ganancia hFE y el conversor analógico-digital del microcontrolador.

### Diapositiva 7 · Diagrama de bloques (30 s)
> El sistema es **un solo bloque**. A la izquierda está el zócalo donde va la pieza, con dos resistencias de referencia por terminal: una de 1 kΩ y otra de 470 kΩ. En el centro está el Arduino Uno, que **excita la pieza con 5 V o 0 V, mide tensiones y tiempos con su ADC y decide**. A la derecha están las salidas: tres LEDs, un buzzer y una pantalla OLED. Por el USB recibe los 5 V y envía el registro a la PC.

### Diapositiva 8 · Montaje con el Arduino (45 s)
> Así queda armado. Los agujeros **a8, a13 y a18 son el zócalo**: T1, T2 y T3. Cada terminal tiene **tres conexiones**: una resistencia de 1 kΩ a un pin digital, una de 470 kΩ a otro pin digital y un cable directo a una entrada analógica, A0, A1 o A2.
>
> A la derecha están los LEDs verde, amarillo y rojo, cada uno con su resistencia de 330 Ω, el buzzer en el pin 8 y la pantalla en A4 y A5. Todo el montaje lleva **20 cables**, y en el repositorio hay una guía paso a paso, hueco por hueco.

### Diapositiva 9 · Circuito eléctrico (45 s)
> Este es el mismo montaje **dibujado como circuito eléctrico**. A la derecha se ven las tres ramas iguales de los terminales y a la izquierda los LEDs con sus resistencias limitadoras, el buzzer y el pulsador.
>
> Abajo hay tres números que salen del análisis:
> - **4.9 mA** es la corriente máxima aunque la pieza esté en corto: 5 V entre 1 kΩ más la resistencia interna de los pines.
> - **9.1 mA** es la corriente de cada LED, por Kirchhoff de tensiones: 5 menos 2 voltios, entre 330 Ω.
> - **6.25 mW** es la potencia máxima que puede recibir la pieza. Por eso el ensayo no daña nada.

---

## Bloque 3 · Cómo funciona y análisis (Expositor 3)

### Diapositiva 10 · Cómo funciona el circuito (50 s)
> ¿Cómo mide tantas piezas distintas con solo seis resistencias? La clave es que **cada pin del Arduino puede estar en tres estados**: a 5 V, a 0 V o desconectado. Combinando esos estados, el programa **arma por software el circuito de prueba que necesita, sin mover ningún cable**.
>
> Una inspección tiene seis pasos:
> 1. Detecta que pusiste una pieza.
> 2. La descarga, por si es un capacitor cargado.
> 3. Prueba los tres pares de terminales en los dos sentidos.
> 4. Clasifica cada par como abierto, en corto, resistivo, diodo o capacitivo.
> 5. Mide el valor de la pieza.
> 6. Decide e indica el resultado.
>
> Todo tarda entre 1 y 3 segundos.

### Diapositiva 11 · Resistencia y diodo (55 s)
> Primer caso: **la resistencia es un divisor de tensión**. Con el pin en alto, la corriente pasa por 1 kΩ y luego por la resistencia desconocida. Por la ley de Kirchhoff de tensiones en esa malla, el ADC lee la tensión del punto medio y despejamos Rx. Por ejemplo, con **10 kΩ el ADC lee 928 cuentas y la fórmula da 9.98 kΩ**: un error de solo 0.2 %.
>
> Segundo caso: **el diodo**. En polarización directa la unión PN fija unos 0.65 V y circulan **4.26 mA**. En inversa no circula corriente. Como conduce en un solo sentido, sabemos que es un diodo y cuál pata es el ánodo. Si esa caída está entre 1.5 y 3.6 V, es un LED.

### Diapositiva 12 · Capacitor y transistor (55 s)
> **El capacitor se mide con Circuitos II**: se carga a través de una resistencia conocida y su tensión sube como 5 por (1 − e^(−t/RC)). Cuando llega al **63.2 %**, ha pasado exactamente una constante de tiempo, τ = RC. Medimos ese tiempo y despejamos C. Por ejemplo, **100 nF con 470 kΩ tarda 47 ms**.
>
> **El transistor**: la base recibe corriente por 470 kΩ, unos **9.26 µA**, y el colector por 1 kΩ. Si β vale 200, el colector lleva 1.85 mA. Medimos las dos corrientes y la ganancia es **hFE = IC/IB**. Con estos valores el circuito mide ganancias de hasta 519 sin que el transistor se sature.

### Diapositiva 13 · Seguridad y consumo: Thévenin y Kirchhoff (50 s)
> Dos garantías salen de la teoría.
>
> Primera, **con Thévenin**: visto desde el zócalo, cada pin con su resistencia equivale a **una fuente de 5 V con 1022 Ω**. La corriente máxima es la de cortocircuito, **4.9 mA**, y la potencia máxima con carga adaptada es **6.1 mW**. Ninguna pieza puede dañarse, aunque esté en corto.
>
> Segunda, **con Kirchhoff de corrientes** en el nodo de 5 V: el Arduino, la pantalla, el buzzer y un LED suman **109 mA**, apenas el 22 % de lo que da un puerto USB. Se puede alimentar con cualquier cargador de celular.

---

## Bloque 4 · Algoritmo y resultados (Expositor 4)

### Diapositiva 14 · Cómo identifica la pieza (40 s)
> Con las mediciones de los tres pares, el Arduino **reconoce la pieza por su patrón**:
> - un par que conduce igual en los dos sentidos es una **resistencia**;
> - un par que conduce en un solo sentido es un **diodo**;
> - dos uniones que comparten una pata son un **transistor**, y esa pata común es la base;
> - si la tensión sigue subiendo entre 5 y 50 ms, es un **capacitor**.
>
> Por ejemplo, en un 2N2222, si la base es el ánodo de las dos uniones, es NPN.

### Diapositiva 15 · Optimización (40 s)
> Aquí **optimizamos el circuito sin agregar ninguna pieza**. El error de medición depende de qué resistencia de referencia usemos, y es mínimo cuando la resistencia medida se parece a la de referencia. Igualando el error de los dos rangos, el punto óptimo de cambio es la **media geométrica: √(1 k · 470 k) ≈ 21.9 kΩ**. Con eso el peor error bajó **de 4.4 % a 2.3 %** en todo el rango de 1 kΩ a 4.7 MΩ.

### Diapositiva 16 · Verificación en emulador (35 s)
> Antes de armar, probamos **el mismo programa que se carga en el Arduino** en un emulador del microcontrolador, con un modelo eléctrico del zócalo. Pasó **todos los ensayos eléctricos**: resistencias de 47 Ω a 4.7 MΩ, capacitores de 2.2 nF a 1000 µF, diodos, LEDs y transistores NPN y PNP en cualquier posición. El emulador también nos ayudó a corregir errores antes de montar. Ojo: **son valores simulados**; la prueba real es la siguiente.

### Diapositiva 17 · Resultados con piezas reales (40 s)
> La prueba real fue con **piezas desoldadas de aparatos desechados**, más fallas provocadas a propósito: una resistencia cortada, un diodo en corto y un transistor con la base desoldada. Cada pieza se clasificó con multímetro y con nuestro inspector.
>
> *(Leer los valores medidos)* Con [N] piezas, el inspector acertó en el [__] % de las decisiones, con un error medio de [__] % y [__] segundos por pieza. Y a diferencia del multímetro, **no hace falta saber qué pieza es** y **queda registro automático**.

---

## Bloque 5 · Cierre (Expositor 5)

### Diapositiva 18 · Aplicaciones y límites (35 s)
> **¿Dónde sirve?** En talleres de reparación y recicladores, para clasificar piezas recuperadas con registro; en laboratorios de enseñanza, para reutilizar componentes y comprobarlos antes de energizar; y para verificar si una resistencia cumple el valor de sus bandas.
>
> **¿Qué no puede hacer todavía?** Trabaja a 5 V y menos de 5 mA, así que no mide la tensión de ruptura ni la resistencia interna de los electrolíticos (ESR), y no identifica MOSFET ni circuitos integrados. Esas son nuestras mejoras futuras.

### Diapositiva 19 · Conclusiones (50 s)
> Concluimos cinco cosas:
> 1. **Un circuito de seis resistencias y el ADC del Arduino basta** para decidir si una pieza recuperada es apta.
> 2. **La ley de Ohm, el divisor de tensión, la carga RC y las uniones PN** permiten medir resistencias, capacitores, diodos y la ganancia de los transistores, y detectar piezas abiertas, en corto o degradadas.
> 3. **El análisis de error optimizó el circuito sin agregar piezas**: el peor error bajó de 4.4 % a 2.3 %.
> 4. **Thévenin y Kirchhoff garantizan un ensayo seguro y barato**: como máximo 4.9 mA en la pieza y 109 mA en total.
> 5. **Todo se arma con un Arduino Uno y unos 50 soles**.

### Diapositiva 20 · Bibliografía (5 s)
> Estas son nuestras fuentes principales; la lista completa está en la monografía.

*(Pasar rápido a la siguiente.)*

### Diapositiva 21 · Gracias y demostración (10 s + demo)
> Muchas gracias. Ahora les mostramos el inspector funcionando.

---

## Demostración en vivo (2 a 3 minutos)

Tengan las piezas listas y separadas antes de empezar. Conecten el Arduino al USB y esperen el mensaje de la pantalla.

1. **Resistencia buena** (por ejemplo, 10 kΩ, en T1 y T3).
   > Insertamos una resistencia de 10 kΩ. *(Esperar.)* Se enciende el **LED verde**, suena un pitido y la pantalla muestra el valor medido. Está apta.
2. **LED**.
   > Ahora un LED. El circuito ve que conduce en un solo sentido, mide su caída de tensión y nos dice cuál pata es el ánodo.
3. **Transistor** (por ejemplo, un 2N2222, en cualquier orden).
   > Un transistor, puesto en cualquier orden. Nos dice si es NPN o PNP, cuál pata es la base, el colector y el emisor, y su ganancia.
4. **Pieza mala** (resistencia cortada o diodo en corto).
   > Por último, una pieza dañada. Se enciende el **LED amarillo** con dos pitidos: **revisar, no es apta**.
5. *(Opcional)* **Sacar la pieza a medio ensayo.**
   > Si la pieza está mal puesta, sale el **LED rojo con un tono largo**: hay que repetir la medición.

Si algo falla en la demostración, digan con calma: «es un mal contacto en la protoboard; por eso existe el estado repetir», y vuelvan a insertar la pieza.

---

## Preguntas probables y cómo responderlas

**¿En qué se diferencia de un multímetro o de un probador LCR-T4?**
> El multímetro exige saber qué pieza es y elegir la función. El LCR-T4 identifica piezas, pero no decide si sirven para reutilizarse. Nosotros agregamos un criterio de aptitud, el registro de cada pieza y un circuito analizado y optimizado que se arma con piezas mínimas.

**¿Por qué 1 kΩ y 470 kΩ?**
> Con 1 kΩ se miden bien las resistencias bajas y los capacitores grandes. Con 470 kΩ, las resistencias altas y los capacitores pequeños, y la corriente de base del transistor queda en unos 9 µA. Comparamos cinco valores en el informe y 470 kΩ dio el mejor equilibrio. El cambio de rango está en la media geométrica, 21.9 kΩ.

**¿Puede dañar la pieza que mide?**
> No. Por Thévenin, cada pin con su resistencia es una fuente de 5 V con 1022 Ω: como máximo 4.9 mA y 6.1 mW, incluso en cortocircuito. Un LED puesto al revés tampoco se daña, porque su tensión inversa máxima es de unos 5 V.

**¿Por qué el Arduino no se afecta si la fuente USB varía?**
> Porque la medición es ratiométrica: el ADC usa como referencia los mismos 5 V que alimentan el circuito, así que la variación se cancela en el cociente.

**¿Qué precisión tiene?**
> En la teoría, el peor error de cuantización es 2.3 %. En las pruebas reales frente al multímetro medimos [__] %. *(Usar su dato.)*

**¿Por qué no usaron cámara?**
> Desarrollamos una versión con cámara, pero en el armado no funcionó de forma confiable. Decidimos que la decisión la tome solo el circuito, y así el inspector es más barato y más simple. La cámara queda como mejora futura.
