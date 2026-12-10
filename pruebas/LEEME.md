# Banco de pruebas por emulación (opcional)

Ejecuta el **mismo archivo .hex** que se carga en el Arduino Uno dentro de un emulador del ATmega328P (avr8js), conectado a un modelo eléctrico del zócalo (resistencias, diodos, capacitores, transistores), a una ESP32-CAM simulada en D2/D3 y a una OLED simulada en I2C. Es el banco que produjo la Tabla 8 del informe.

Requisitos: Node.js 18+ y arduino-cli (o el Arduino IDE con "Exportar binario compilado").

```powershell
cd pruebas
npm install
arduino-cli compile -b arduino:avr:uno --output-dir build ..\firmware\ElectroVision_ArduinoUno
node banco_emulador.js build\ElectroVision_ArduinoUno.ino.hex 470000
```
El segundo argumento es el valor de R_H que usó en el firmware (470000 o 1000000). Al final imprime `RESULTADO: 42/42 pruebas correctas`.

Los valores son simulados: no reemplazan la validación con multímetro del prototipo real.
