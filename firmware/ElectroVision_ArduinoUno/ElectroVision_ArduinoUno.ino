/*
  ============================================================================
   ElectroVision AI - Firmware Arduino Uno  (v3.0)
   UNI - FIIS | Electricidad y Electronica Industrial TE501V | 2026-2
  ============================================================================
   Funciones:
     1. Ensayo electrico de baja tension en un zocalo de 3 terminales (T1,T2,T3)
        -> identifica RESISTENCIA, CAPACITOR, DIODO o TRANSISTOR (NPN/PNP)
           y mide su valor (ohm, nF/uF, Vf, hFE). Detecta CORTO y ABIERTO.
     2. (Opcional) pide a la ESP32-CAM la clasificacion visual (CNN int8).
     3. Decide con el ensayo electrico -> COINCIDE (apto) / REVISAR / NO
        CONCLUYENTE; la camara solo agrega la verificacion aspecto = funcion.
        Sin camara (USAR_CAMARA 0) el inspector funciona igual.
     4. Actua: pantalla OLED, servo o 3 LEDs (INDICADOR_LEDS) y buzzer.
     5. Envia cada resultado por USB (lineas "RESULTADO,...") para registrar
        las pruebas con python/registrar_pruebas.py.

   Librerias (Gestor de librerias del IDE):
     - SSD1306Ascii (Bill Greiman)  -> OLED en modo texto, usa ~1 KB menos de RAM
     - Servo y SoftwareSerial (incluidas con el IDE)

   Conexiones (ver ElectroVision_AI/README.md, tabla maestra de pines):
     T1 = A0 directo | D4 -> 1 kOhm -> T1 | D5  -> 470 kOhm -> T1
     T2 = A1 directo | D6 -> 1 kOhm -> T2 | D7  -> 470 kOhm -> T2
     T3 = A2 directo | D10-> 1 kOhm -> T3 | D11 -> 470 kOhm -> T3
     D2 = RX  <- ESP32-CAM GPIO14 (TX)
     D3 = TX  -> divisor 1k/2k -> ESP32-CAM GPIO15 (RX)
     D8 = buzzer | D9 = servo (o LED verde) | A3 = LED amarillo | D13 = LED rojo | D12 = pulsador a GND | A4/A5 = OLED I2C

   SEGURIDAD: insertar solo componentes DESCARGADOS. Nunca conectar el zocalo
   a un circuito energizado ni a capacitores cargados a mas de 5 V.
  ============================================================================
*/
#include <Wire.h>
#include <SoftwareSerial.h>
#include <Servo.h>
#include "SSD1306Ascii.h"
#include "SSD1306AsciiWire.h"
#include "iconos_oled.h"     // simbolos de circuito 40x32 para la OLED (en flash)

// ----------------------------- CONFIGURACION --------------------------------
#define USAR_CAMARA      1   // 0 = modo solo electrico (pruebas sin ESP32-CAM)
#define AUTO_DETECCION   1   // 1 = inspecciona sola al insertar un componente
#define BUZZER_PASIVO    0   // 0 = buzzer activo (digitalWrite) | 1 = pasivo (tone)
#define OLED_SH1106      0   // 0 = OLED 0.96" SSD1306 | 1 = OLED 1.3" SH1106
#define INDICADOR_LEDS   1   // 0 = servo con aguja | 1 = 3 LEDs (verde D9, amarillo A3, rojo D13): mas barato y consume menos

// La DECISION la toma el ensayo electrico. La camara es un complemento: solo
// se usa para detectar discrepancias (aspecto distinto de la funcion medida).
const float UMBRAL_NO_CONCL = 0.55;   // Pmax < 0.55: la camara no opina (se ignora)
const float UMBRAL_COINCIDE = 0.80;   // Pmax >= 0.80 y misma clase: confirmado por vision
const float HFE_MIN = 30.0;           // transistor con hFE menor: degradado -> REVISAR
const unsigned long TIMEOUT_CAMARA_MS = 8000;
const float PRECISION_PCT = 2.5;      // error del circuito al medir R (peor caso 2.3 %): se suma a la tolerancia
// Un diodo con Vf alta es un LED: Si ~0.6-0.7 V, Schottky/Ge ~0.2-0.4 V,
// LED rojo ~1.8 V, verde ~2.1 V, azul/blanco ~3 V.
const float VF_LED = 1.5;
const float VF_LED_MAX = 3.6;         // LED sano: 1.5 V <= Vf <= 3.6 V (rojo ~1.8 ... azul/blanco ~3.1)

// Valores REALES de las resistencias del probador (medirlas con multimetro)
const float R_BAJA = 1000.0;          // RL = 1 kOhm (1 %)
const float R_ALTA = 470000.0;        // RH = 470 kOhm (si su kit no la trae, use 1 MOhm y ponga 1000000.0)
const float R_PIN  = 22.0;            // resistencia interna de un pin en salida (ATmega328P)
const float C_PARASITA_nF = 0.0;      // capacidad del zocalo vacio (calibracion)

// Angulos del servomotor indicador
const uint8_t ANG_COINCIDE = 0, ANG_REVISAR = 90, ANG_NO_CONCL = 180;

// ------------------------------- PINES --------------------------------------
const uint8_t PIN_CAM_RX = 2, PIN_CAM_TX = 3;
const uint8_t PIN_BUZZER = 8, PIN_SERVO = 9, PIN_BOTON = 12, PIN_LED = 13;
const uint8_t PIN_LED_VERDE = 9, PIN_LED_AMARILLO = A3, PIN_LED_ROJO = 13;   // solo si INDICADOR_LEDS = 1
const uint8_t PIN_T[3]  = {A0, A1, A2};   // conexion directa (ADC / salida)
const uint8_t PIN_RL[3] = {4, 6, 10};     // via 1 kOhm
const uint8_t PIN_RH[3] = {5, 7, 11};     // via 470 kOhm

// ------------------------------- TIPOS --------------------------------------
enum Clase : uint8_t { C_RES, C_CAP, C_DIO, C_TRA, C_ABIERTO, C_CORTO, C_INDET, C_NINGUNA, C_NADA };
// NADA: la camara no ve ninguna pieza (zocalo vacio, pieza tapada o fuera de cuadro)
const char* const NOMBRE_CLASE[] = {"RES", "CAP", "DIO", "TRA", "ABIERTO", "CORTO", "INDET", "---", "NADA"};

enum Estado : uint8_t { COINCIDE, REVISAR, NO_CONCLUYENTE };
const char* const NOMBRE_ESTADO[] = {"COINCIDE", "REVISAR", "NO CONCLUYENTE"};

enum Modo : uint8_t { FLOTANTE, DIRECTO_GND, DIRECTO_VCC, RL_VCC, RL_GND, RH_VCC, RH_GND };

enum TipoPar : uint8_t { P_ABIERTO, P_CORTO, P_RESISTIVO, P_DIODO_IJ, P_DIODO_JI, P_CAPACITIVO, P_OTRO };

struct InfoPar { TipoPar tipo; float valor; };   // valor = R (ohm) o Vf (V)

struct Lectura { int va; int vb; bool cargando; };  // lecturas ADC de un par

struct ResultadoElectrico {
  Clase clase;
  float valor;       // RES: ohm | CAP: nF | DIO: Vf (V) | TRA: hFE
  uint8_t t1, t2, t3; // RES: a,b | CAP: +,- | DIO: anodo,catodo | TRA: B,C,E
  bool npn;
};

// nominal/tol: valor del codigo de colores leido por la camara (0 = no leido)
struct ResultadoVision { bool ok; Clase clase; float conf; unsigned int msInferencia; float nominal; float tol; };

// Modos del sistema (se cambian con pulsacion larga del boton o con 'm'):
//   COMPARACION: circuito + camara (clase y codigo de colores)  [por defecto]
//   FISICO:      solo el circuito (no usa la camara)
//   VISION:      solo la camara (que pieza es y su codigo de colores)
enum ModoSistema : uint8_t { M_COMPARACION, M_FISICO, M_VISION };
const char* const NOMBRE_MODO[] = {"COMPARACION", "FISICO", "VISION"};
uint8_t modo = USAR_CAMARA ? M_COMPARACION : M_FISICO;

// ------------------------------ OBJETOS -------------------------------------
SoftwareSerial camSerial(PIN_CAM_RX, PIN_CAM_TX);
SSD1306AsciiWire oled;
Servo servo;
unsigned int numPrueba = 0;

// ============================================================================
//                      CAPA 1: MANEJO DE LOS TERMINALES
// ============================================================================
// Cada terminal tiene 3 pines: directo (A0..A2), via 1 kOhm y via 470 kOhm.
// Solo uno de ellos se activa a la vez; los otros quedan en alta impedancia.
void configurarTerminal(uint8_t t, Modo m) {
  pinMode(PIN_RL[t], INPUT);
  pinMode(PIN_RH[t], INPUT);
  pinMode(PIN_T[t], INPUT);
  switch (m) {
    case DIRECTO_GND: digitalWrite(PIN_T[t], LOW);   pinMode(PIN_T[t], OUTPUT);  break;
    case DIRECTO_VCC: pinMode(PIN_T[t], OUTPUT);     digitalWrite(PIN_T[t], HIGH); break;
    case RL_VCC:      pinMode(PIN_RL[t], OUTPUT);    digitalWrite(PIN_RL[t], HIGH); break;
    case RL_GND:      digitalWrite(PIN_RL[t], LOW);  pinMode(PIN_RL[t], OUTPUT); break;
    case RH_VCC:      pinMode(PIN_RH[t], OUTPUT);    digitalWrite(PIN_RH[t], HIGH); break;
    case RH_GND:      digitalWrite(PIN_RH[t], LOW);  pinMode(PIN_RH[t], OUTPUT); break;
    default: break;  // FLOTANTE
  }
}

void flotarTodo() { for (uint8_t t = 0; t < 3; t++) configurarTerminal(t, FLOTANTE); }

// Lectura ADC promediada (0..1023, relativa a Vcc -> medicion ratiometrica)
int leer(uint8_t t) {
  analogRead(PIN_T[t]);                 // descarta 1ra lectura (cambio de canal)
  long s = 0;
  for (uint8_t k = 0; k < 4; k++) s += analogRead(PIN_T[t]);
  return (int)(s / 4);
}

// Descarga cualquier capacitor del zocalo: primero a traves de 1 kOhm
// (corriente limitada) y luego en directo cuando la tension ya es baja.
void descargar() {
  for (uint8_t t = 0; t < 3; t++) configurarTerminal(t, RL_GND);
  unsigned long t0 = millis();
  while (millis() - t0 < 30000UL) {
    if (leer(0) < 40 && leer(1) < 40 && leer(2) < 40) break;   // < 0.2 V
  }
  for (uint8_t t = 0; t < 3; t++) configurarTerminal(t, DIRECTO_GND);
  delay(5);
  flotarTodo();
}

// ============================================================================
//                      CAPA 2: MEDICIONES ELEMENTALES
// ============================================================================
// Aplica +5 V a 'a' (via RL o RH) y GND directo a 'b'. Lee dos veces para
// detectar si la tension sigue subiendo (comportamiento capacitivo).
Lectura medirPar(uint8_t a, uint8_t b, bool altaR) {
  descargar();
  configurarTerminal(b, DIRECTO_GND);
  configurarTerminal(a, altaR ? RH_VCC : RL_VCC);
  delay(5);
  int v1 = leer(a);
  delay(45);
  Lectura L;
  L.va = leer(a);
  L.vb = leer(b);
  L.cargando = (L.va - v1) > (6 + v1 / 64);
  flotarTodo();
  return L;
}

// Divisor de tension: Rx = Rref * (Va - Vb) / (Vcc - Va)
float resistencia(const Lectura &L, float rRef) {
  if (L.va >= 1023) return 1e12;
  return rRef * (float)(L.va - L.vb) / (float)(1023 - L.va);
}

float aVoltios(int cuentas) { return cuentas * 5.0 / 1023.0; }

// Cambio optimo de resistencia de referencia (analisis del divisor de tension):
// el error relativo por 1 cuenta del ADC es  e(N) = 1023 / (N (1023 - N)),
// minimo cuando Rx = Rref. Con dos referencias, el peor error del rango se
// minimiza cambiando de R_BAJA a R_ALTA donde ambas curvas se cruzan:
//   Rx* = sqrt(R_BAJA' * R_ALTA)  ->  N* = 1023 * k / (1 + k),  k = sqrt(R_ALTA / R_BAJA')
// Con 1 kOhm y 470 kOhm: Rx* = 21.9 kOhm, N* = 977 cuentas (antes 1000 -> 44 kOhm,
// donde el error por cuenta llegaba a 4.4 %; ahora el maximo es 2.3 %).
int nCambio = 1000;
void calcularCambioOptimo() {
  float k = sqrt(R_ALTA / (R_BAJA + R_PIN));
  nCambio = (int)(1023.0 * k / (1.0 + k));
}

// Caracteriza el par de terminales (i, j) midiendo en ambos sentidos.
InfoPar caracterizarPar(uint8_t i, uint8_t j) {
  InfoPar r = {P_OTRO, 0};
  Lectura ij = medirPar(i, j, false), ji = medirPar(j, i, false);
  if (ij.cargando || ji.cargando) { r.tipo = P_CAPACITIVO; return r; }

  bool cIJ = ij.va < nCambio, cJI = ji.va < nCambio;    // conduce bien con 1 kOhm
  int dIJ = ij.va - ij.vb, dJI = ji.va - ji.vb;

  if (cIJ && cJI) {
    if (dIJ < 5 && dJI < 5) { r.tipo = P_CORTO; return r; }
    float rIJ = resistencia(ij, R_BAJA + R_PIN), rJI = resistencia(ji, R_BAJA + R_PIN);
    if (fabs(rIJ - rJI) <= 0.10 * max(rIJ, rJI) + 3.0) {
      r.tipo = P_RESISTIVO; r.valor = (rIJ + rJI) / 2.0;
    }
    return r;                                            // asimetrico -> OTRO
  }
  if (cIJ != cJI) {                                      // conduce en un solo sentido
    float vf = aVoltios(cIJ ? dIJ : dJI);
    if (vf >= 0.10 && vf <= 3.6) { r.tipo = cIJ ? P_DIODO_IJ : P_DIODO_JI; r.valor = vf; }
    return r;
  }
  // No conduce con 1 kOhm: probar con 470 kOhm (resistencias altas)
  Lectura hij = medirPar(i, j, true), hji = medirPar(j, i, true);
  if (hij.cargando || hji.cargando) { r.tipo = P_CAPACITIVO; return r; }
  bool hIJ = hij.va < 1010, hJI = hji.va < 1010;
  if (hIJ && hJI) {
    float rIJ = resistencia(hij, R_ALTA), rJI = resistencia(hji, R_ALTA);
    if (fabs(rIJ - rJI) <= 0.15 * max(rIJ, rJI)) { r.tipo = P_RESISTIVO; r.valor = (rIJ + rJI) / 2.0; }
    return r;
  }
  if (!hIJ && !hJI) r.tipo = P_ABIERTO;
  return r;
}

// Constante de tiempo RC: tiempo hasta 63.2 % de Vcc (647 cuentas) -> C = t / R
//
// Correcciones de tiempo (cada analogRead tarda ~112 us):
//  - el cruce de 647 cuentas se interpola entre las dos ultimas muestras, en
//    lugar de tomar la muestra que ya lo supero (error de hasta 1 muestra);
//  - el ADC retiene la tension al INICIO de la conversion, ~LAT_ADC_US antes
//    de que analogRead() devuelva el valor y se lea micros().
// Sin ellas los capacitores pequenos (con 470 kOhm) se leen ~0.3 nF de mas.
const float LAT_ADC_US = 100.0;

bool tiempoCarga(uint8_t pos, uint8_t neg, Modo modo, unsigned long limiteUs, float &tUs) {
  descargar();
  configurarTerminal(neg, DIRECTO_GND);
  configurarTerminal(pos, modo);
  unsigned long t0 = micros(), tPrev = 0;
  int vPrev = 0;                         // descargado: 0 V al instante t0
  bool ok = false;
  while (true) {
    int v = analogRead(PIN_T[pos]);
    unsigned long t = micros() - t0;
    if (v >= 647) {
      float f = (v > vPrev) ? (float)(647 - vPrev) / (float)(v - vPrev) : 1.0;
      tUs = tPrev + f * (float)(t - tPrev) - LAT_ADC_US;
      ok = true;
      break;
    }
    if (t > limiteUs) break;
    vPrev = v; tPrev = t;
  }
  flotarTodo();
  return ok;
}

// Devuelve la capacidad en nF, o -1 si no hay capacitor medible.
float medirCapacidad_nF(uint8_t pos, uint8_t neg) {
  float t;
  // 1) Con 1 kOhm (capacitores grandes, 2 uF .. ~4700 uF)
  if (tiempoCarga(pos, neg, RL_VCC, 6000000UL, t) && t > 2000.0) {
    descargar();
    return t / ((R_BAJA + R_PIN) / 1000.0) - C_PARASITA_nF;
  }
  // 2) Con R_ALTA (capacitores pequenos, ~0.5 nF .. 2 uF)
  bool ok = tiempoCarga(pos, neg, RH_VCC, 3000000UL, t);
  descargar();
  if (!ok) return -1;
  float c = t / (R_ALTA / 1000.0) - C_PARASITA_nF;
  return (c >= 0.5) ? c : -1;      // por debajo de 0.5 nF se confunde con el zocalo
}

// Ganancia de corriente hFE = Ic / Ib. Base alimentada por 470 kOhm (Ib ~ 9 uA)
// y colector por 1 kOhm.
float medirHFE(bool npn, uint8_t b, uint8_t c, uint8_t e) {
  descargar();
  float ic, ib;
  if (npn) {
    configurarTerminal(e, DIRECTO_GND);
    configurarTerminal(c, RL_VCC);
    configurarTerminal(b, RH_VCC);
    delay(5);
    int vc = leer(c), vb = leer(b);
    ic = (1023 - vc) / R_BAJA;
    ib = (1023 - vb) / R_ALTA;
  } else {
    configurarTerminal(e, DIRECTO_VCC);
    configurarTerminal(c, RL_GND);
    configurarTerminal(b, RH_GND);
    delay(5);
    int vc = leer(c), vb = leer(b);
    ic = vc / R_BAJA;
    ib = vb / R_ALTA;
  }
  flotarTodo();
  return (ib > 0) ? ic / ib : 0;
}

// ============================================================================
//                CAPA 3: IDENTIFICACION ELECTRICA DEL COMPONENTE
// ============================================================================
ResultadoElectrico ensayoElectrico() {
  const uint8_t PI_[3] = {0, 0, 1}, PJ_[3] = {1, 2, 2};
  InfoPar par[3];
  uint8_t nAb = 0, nRes = 0, nDio = 0, nCap = 0, nCorto = 0, nOtro = 0;
  for (uint8_t k = 0; k < 3; k++) {
    par[k] = caracterizarPar(PI_[k], PJ_[k]);
    switch (par[k].tipo) {
      case P_ABIERTO: nAb++; break;
      case P_CORTO: nCorto++; break;
      case P_RESISTIVO: nRes++; break;
      case P_DIODO_IJ: case P_DIODO_JI: nDio++; break;
      case P_CAPACITIVO: nCap++; break;
      case P_OTRO: nOtro++; break;
      default: break;
    }
  }
  ResultadoElectrico r = {C_INDET, 0, 0, 0, 0, false};

  if (nCorto > 0) {
    for (uint8_t k = 0; k < 3; k++) if (par[k].tipo == P_CORTO) { r.t1 = PI_[k]; r.t2 = PJ_[k]; }
    r.clase = C_CORTO;
  }
  else if (nRes == 1 && nAb == 2) {                         // RESISTENCIA
    for (uint8_t k = 0; k < 3; k++) if (par[k].tipo == P_RESISTIVO) {
      r.clase = C_RES; r.valor = par[k].valor; r.t1 = PI_[k]; r.t2 = PJ_[k];
    }
  }
  else if (nDio == 1 && nAb == 2) {                         // DIODO
    for (uint8_t k = 0; k < 3; k++) {
      if (par[k].tipo == P_DIODO_IJ) { r.t1 = PI_[k]; r.t2 = PJ_[k]; r.valor = par[k].valor; }
      if (par[k].tipo == P_DIODO_JI) { r.t1 = PJ_[k]; r.t2 = PI_[k]; r.valor = par[k].valor; }
    }
    r.clase = C_DIO;
  }
  // TRANSISTOR BJT: 2 uniones PN; el par C-E puede quedar abierto o con una
  // conduccion debil (fuga que enciende levemente el transistor con base al aire)
  else if (nDio == 2 && (nAb + nOtro) == 1) {
    // Dos uniones PN que comparten la base: NPN si la base es anodo de ambas.
    uint8_t anodo[2], catodo[2], n = 0;
    for (uint8_t k = 0; k < 3; k++) {
      if (par[k].tipo == P_DIODO_IJ) { anodo[n] = PI_[k]; catodo[n] = PJ_[k]; n++; }
      if (par[k].tipo == P_DIODO_JI) { anodo[n] = PJ_[k]; catodo[n] = PI_[k]; n++; }
    }
    bool npn = (anodo[0] == anodo[1]), pnp = (catodo[0] == catodo[1]);
    if (npn || pnp) {
      uint8_t b = npn ? anodo[0] : catodo[0];
      uint8_t x = npn ? catodo[0] : anodo[0];
      uint8_t y = npn ? catodo[1] : anodo[1];
      // El sentido correcto (C/E) es el de mayor ganancia (modo activo directo)
      float h1 = medirHFE(npn, b, x, y), h2 = medirHFE(npn, b, y, x);
      r.clase = C_TRA; r.npn = npn; r.t1 = b;
      if (h1 >= h2) { r.t2 = x; r.t3 = y; r.valor = h1; }
      else          { r.t2 = y; r.t3 = x; r.valor = h2; }
    }
  }
  else if (nRes == 0 && nDio == 0 && (nCap + nAb) == 3) {   // CAPACITOR o vacio
    // T1 es el terminal positivo preferido para electroliticos.
    const uint8_t orden[3] = {1, 0, 2};                     // pares (T1,T3),(T1,T2),(T2,T3)
    r.clase = C_ABIERTO;
    for (uint8_t q = 0; q < 3; q++) {
      uint8_t k = orden[q];
      if (nCap > 0 && par[k].tipo != P_CAPACITIVO) continue;
      float c = medirCapacidad_nF(PI_[k], PJ_[k]);
      if (c > 0) { r.clase = C_CAP; r.valor = c; r.t1 = PI_[k]; r.t2 = PJ_[k]; break; }
    }
  }
  descargar();
  return r;
}

// Deteccion rapida de un componente insertado (para el modo automatico).
// Usa solo la resistencia de 470 kOhm: corrientes de microamperios.
bool hayComponente() {
  const uint8_t PI_[3] = {0, 0, 1}, PJ_[3] = {1, 2, 2};
  for (uint8_t k = 0; k < 3; k++) {
    for (uint8_t s = 0; s < 2; s++) {
      uint8_t a = s ? PJ_[k] : PI_[k], b = s ? PI_[k] : PJ_[k];
      configurarTerminal(b, DIRECTO_GND);
      configurarTerminal(a, RH_VCC);
      delay(2);
      int v = leer(a);
      flotarTodo();
      if (v < 1000) { descargar(); return true; }
    }
  }
  return false;
}

// ============================================================================
//                    CAPA 4: COMUNICACION CON LA ESP32-CAM
// ============================================================================
Clase claseDesdeTexto(const char *s) {
  for (uint8_t c = C_RES; c <= C_TRA; c++) if (strcmp(s, NOMBRE_CLASE[c]) == 0) return (Clase)c;
  if (strcmp(s, "NADA") == 0) return C_NADA;
  return C_NINGUNA;
}

// Clases que conoce el modelo de la camara (bit = Clase). Por defecto todas;
// la ESP32-CAM lo informa en cada respuesta (si se entreno sin capacitores,
// la vision no opina sobre un CAP).
uint8_t clasesVision = 0xFF;

// Protocolo: Arduino -> "INS\n" ; ESP32-CAM -> "CLASE,CONFIANZA,MS[,CONOCIDAS]\n"
// (ej. "RES,0.93,412,RES|DIO|TRA|NADA"; el 4o campo es opcional)
ResultadoVision leerCamara() {
  ResultadoVision v = {false, C_NINGUNA, 0, 0};
#if USAR_CAMARA
  camSerial.listen();
  while (camSerial.available()) camSerial.read();
  camSerial.print(F("\nINS\n"));   // el \n inicial descarta basura previa en la linea
  char buf[56];
  uint8_t n = 0;
  unsigned long t0 = millis();
  while (millis() - t0 < TIMEOUT_CAMARA_MS) {
    if (!camSerial.available()) continue;
    char ch = camSerial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (n < sizeof(buf) - 1) buf[n++] = ch; continue; }
    buf[n] = 0; n = 0;
    char *tok = strtok(buf, ",");
    if (!tok) continue;
    if (strcmp(tok, "ERR") == 0) return v;            // la camara no pudo capturar
    Clase c = claseDesdeTexto(tok);
    char *sConf = strtok(NULL, ",");
    if (c == C_NINGUNA || !sConf) continue;          // linea ajena (ej. log de arranque)
    char *sMs = strtok(NULL, ",");
    char *sConocidas = strtok(NULL, ",");
    char *sNom = strtok(NULL, ",");                    // codigo de colores (opcional)
    char *sTol = strtok(NULL, ",");
    v.ok = true; v.clase = c; v.conf = atof(sConf);
    v.msInferencia = sMs ? atoi(sMs) : 0;
    if (sNom && sTol) { v.nominal = atof(sNom); v.tol = atof(sTol); }
    if (sConocidas) {
      clasesVision = 0;
      for (char *t = strtok(sConocidas, "|"); t; t = strtok(NULL, "|")) {
        Clase k = claseDesdeTexto(t);
        if (k != C_NINGUNA) clasesVision |= 1 << k;
      }
    } else clasesVision = 0xFF;
    return v;
  }
#endif
  return v;
}

// La ESP32-CAM puede transmitir sin parar (modo continuo, 1 solo cable).
// SoftwareSerial interrumpe al CPU ~1 ms por byte recibido: se deja de
// escuchar fuera de la lectura para no alterar los tiempos del ensayo RC.
ResultadoVision consultarCamara() {
  ResultadoVision v = leerCamara();
#if USAR_CAMARA
  camSerial.stopListening();
#endif
  return v;
}

// ============================================================================
//                       CAPA 5: FUSION DE DECISION
// ============================================================================
// 1) Manda el ensayo electrico: indeterminado, abierto, corto o transistor
//    degradado deciden sin mirar la camara (funciona igual SIN camara).
// 2) La camara solo agrega una verificacion: si ve con confianza una clase
//    distinta de la medida, la pieza no es lo que parece -> REVISAR.
Estado fusionar(const ResultadoVision &v, const ResultadoElectrico &e, const __FlashStringHelper* &motivo) {
  if (e.clase == C_INDET)       { motivo = F("Ensayo indetermin."); return NO_CONCLUYENTE; }
  if (e.clase == C_ABIERTO)     { motivo = F("Abierto/mal puesto"); return REVISAR; }
  if (e.clase == C_CORTO)       { motivo = F("Cortocircuito");      return REVISAR; }
  if (e.clase == C_TRA && e.valor < HFE_MIN) { motivo = F("hFE bajo: degradado"); return REVISAR; }
  // La vision solo opina sobre piezas que el modelo aprendio (ej. sin fotos de
  // capacitores, no puede juzgar un capacitor).
  bool visionOpina = v.ok && v.clase != C_NADA && v.conf >= UMBRAL_NO_CONCL && (clasesVision >> e.clase & 1);
  if (visionOpina && v.clase != e.clase) { motivo = F("Vision != electrico"); return REVISAR; }
  if (e.clase == C_DIO && e.valor >= VF_LED && e.valor > VF_LED_MAX) { motivo = F("LED: Vf fuera rango"); return REVISAR; }
  // Codigo de colores (camara) vs valor real (circuito): la pieza cumple su
  // valor si la desviacion no supera su tolerancia + el error del circuito.
  if (e.clase == C_RES && v.nominal > 0) {
    float desv = fabs(e.valor - v.nominal) / v.nominal * 100;
    if (desv > v.tol + PRECISION_PCT) { motivo = F("Fuera de tolerancia"); return REVISAR; }
    motivo = F("Cumple su codigo"); return COINCIDE;
  }
  if (visionOpina && v.conf >= UMBRAL_COINCIDE) motivo = F("Funcional + vision");
  else motivo = F("Funcional (electrico)");
  return COINCIDE;
}

// ============================================================================
//                          CAPA 6: INTERFAZ (HMI)
// ============================================================================
// Imprime el valor medido con su unidad en cualquier salida (OLED o Serial).
void imprimirValor(Print &p, const ResultadoElectrico &e) {
  switch (e.clase) {
    case C_RES:
      if (e.valor >= 1e6)      { p.print(e.valor / 1e6, 2); p.print(F(" Mohm")); }
      else if (e.valor >= 1e3) { p.print(e.valor / 1e3, 2); p.print(F(" kohm")); }
      else                     { p.print(e.valor, 1);       p.print(F(" ohm")); }
      break;
    case C_CAP:
      if (e.valor >= 1000)     { p.print(e.valor / 1000, 2); p.print(F(" uF")); }
      else                     { p.print(e.valor, 1);        p.print(F(" nF")); }
      break;
    case C_DIO: p.print(F("Vf=")); p.print(e.valor, 2); p.print(F(" V")); break;
    case C_TRA: p.print(e.npn ? F("NPN hFE=") : F("PNP hFE=")); p.print(e.valor, 0); break;
    default: p.print(F("-")); break;
  }
}

void imprimirTerminales(Print &p, const ResultadoElectrico &e) {
  switch (e.clase) {
    case C_RES: case C_CORTO: p.print('T'); p.print(e.t1 + 1); p.print(F("-T")); p.print(e.t2 + 1); break;
    case C_CAP: p.print(F("+T")); p.print(e.t1 + 1); p.print(F(" -T")); p.print(e.t2 + 1); break;
    case C_DIO: p.print(F("A:T")); p.print(e.t1 + 1); p.print(F(" K:T")); p.print(e.t2 + 1); break;
    case C_TRA:
      p.print(F("B:T")); p.print(e.t1 + 1); p.print(F(" C:T")); p.print(e.t2 + 1);
      p.print(F(" E:T")); p.print(e.t3 + 1); break;
    default: p.print(F("-")); break;
  }
}

void pitar(uint8_t veces, uint16_t dur, uint16_t pausa) {
  for (uint8_t k = 0; k < veces; k++) {
#if BUZZER_PASIVO
    tone(PIN_BUZZER, 2000, dur); delay(dur);
#else
    digitalWrite(PIN_BUZZER, HIGH); delay(dur); digitalWrite(PIN_BUZZER, LOW);
#endif
    delay(pausa);
  }
}

// El servo se conecta solo al moverse: evita vibraciones causadas por las
// interrupciones de SoftwareSerial.
void moverServo(uint8_t ang) {
  servo.attach(PIN_SERVO);
  servo.write(ang);
  delay(450);
  servo.detach();
}

// Indicador del resultado: servo (aguja) o 3 LEDs, segun INDICADOR_LEDS.
// LED: I = (5 V - Vf) / R = (5 - 2) / 330 = 9 mA, dentro de los 20 mA por pin.
void indicar(Estado est) {
#if INDICADOR_LEDS
  digitalWrite(PIN_LED_VERDE, est == COINCIDE);
  digitalWrite(PIN_LED_AMARILLO, est == REVISAR);
  digitalWrite(PIN_LED_ROJO, est == NO_CONCLUYENTE);
#else
  moverServo(est == COINCIDE ? ANG_COINCIDE : est == REVISAR ? ANG_REVISAR : ANG_NO_CONCL);
#endif
}

void pantallaInicio() {
  oled.clear();
  oled.set2X(); oled.println(F("Electro"));
  oled.println(F("Vision AI"));
  oled.set1X();
  oled.println();
#if AUTO_DETECCION
  oled.println(F("Inserte componente"));
  oled.println(F("o pulse el boton"));
#else
  oled.println(F("Pulse el boton para"));
  oled.println(F("inspeccionar"));
#endif
}

void pantallaMidiendo() {
  oled.clear();
  oled.set2X(); oled.println(F("Midiendo"));
  oled.set1X(); oled.println(F("No retire la pieza"));
}


// Dibuja un icono 40x32 escribiendo sus bytes directo en la RAM de la OLED,
// pagina por pagina: no necesita un buffer de pantalla (ahorra 1 KB de RAM).
void dibujarIcono(uint8_t ico) {
  for (uint8_t p = 0; p < ICONO_PAGINAS; p++) {
    oled.setCursor(0, p);
    for (uint8_t x = 0; x < ICONO_ANCHO; x++)
      oled.ssd1306WriteRam(pgm_read_byte(&ICONOS[ico][p * ICONO_ANCHO + x]));
  }
}

uint8_t iconoDe(const ResultadoElectrico &e) {
  switch (e.clase) {
    case C_RES: return ICO_RES;
    case C_CAP: return ICO_CAP;
    case C_DIO: return e.valor >= VF_LED ? ICO_LED : ICO_DIO;
    case C_TRA: return e.npn ? ICO_NPN : ICO_PNP;
    case C_ABIERTO: return ICO_ABIERTO;
    case C_CORTO: return ICO_CORTO;
    default: return ICO_INDET;
  }
}

const __FlashStringHelper *nombreLargo(const ResultadoElectrico &e) {
  switch (e.clase) {
    case C_RES: return F("RESISTENCIA");
    case C_CAP: return F("CAPACITOR");
    case C_DIO: return e.valor >= VF_LED ? F("LED") : F("DIODO");
    case C_TRA: return F("TRANSISTOR");
    case C_ABIERTO: return F("ABIERTO");
    case C_CORTO: return F("CORTO");
    default: return F("NO IDENTIF.");
  }
}

// ---------------- Valor comercial (cajon) de una resistencia ----------------
// Las resistencias se fabrican en valores normalizados (serie E24, IEC 60063).
// Se redondea el valor medido al E24 mas cercano en escala logaritmica: ese es
// el "cajon" donde guardar la pieza recuperada. Ojo: si la pieza se derivo mas
// de medio paso (~5 %), el redondeo puede caer en el cajon vecino.
const uint8_t E24[] PROGMEM = {10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30,
                               33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91};

float valorComercial(float r) {
  if (r <= 0) return 0;
  float dec = 1;                                   // r = m * dec con 10 <= m < 100
  while (r / dec >= 100) dec *= 10;
  while (r / dec < 10) dec /= 10;
  float m = r / dec, mejor = 10, dmin = 1e9;
  for (uint8_t k = 0; k <= 24; k++) {
    float e = k < 24 ? pgm_read_byte(&E24[k]) : 100;
    float d = fabs(log(m / e));
    if (d < dmin) { dmin = d; mejor = e; }
  }
  return mejor * dec;
}

// "4.7k", "22k", "220", "1M"
void imprimirCorto(Print &p, float x) {
  char suf = 0;
  if (x >= 1e6) { x /= 1e6; suf = 'M'; } else if (x >= 1e3) { x /= 1e3; suf = 'k'; }
  if (fabs(x - round(x)) < 0.05) p.print((long)round(x)); else p.print(x, 1);
  if (suf) p.print(suf);
}

// Inventario de la sesion: piezas aptas y no aptas (se reinicia con 'r')
unsigned int nAptas = 0, nNoAptas = 0;

// Pantalla de resultado (128x64):
//   [icono 40x32] nombre / NPN-PNP o valor / valor o cajon / camara
//   terminales + inventario | ESTADO (doble tamano) | motivo
void mostrarResultado(const ResultadoVision &v, const ResultadoElectrico &e, Estado est,
                      const __FlashStringHelper *motivo, unsigned long ms) {
  oled.clear();
  oled.set1X();
  dibujarIcono(iconoDe(e));
  const uint8_t X = ICONO_ANCHO + 4;               // 14 caracteres hasta el borde
  oled.setCursor(X, 0); oled.print(nombreLargo(e));
  switch (e.clase) {
    case C_RES: {
      oled.setCursor(X, 1); imprimirValor(oled, e);
      // con codigo de colores leido: "Cod 4.7k -1.2%"; si no: cajon E24 "Caj 4.7k -1.2%"
      float nom = v.nominal > 0 ? v.nominal : valorComercial(e.valor);
      float desv = (e.valor - nom) / nom * 100;
      oled.setCursor(X, 2); oled.print(v.nominal > 0 ? F("Cod ") : F("Caj ")); imprimirCorto(oled, nom);
      oled.print(' '); if (desv >= 0) oled.print('+'); oled.print(desv, 1); oled.print('%');
      break;
    }
    case C_CAP: oled.setCursor(X, 2); imprimirValor(oled, e); break;
    case C_DIO:
      // LED: color probable segun su Vf (rojo/amarillo ~1.8-2.2 V; azul/blanco/verde InGaN ~2.6-3.3 V)
      if (e.valor >= VF_LED) { oled.setCursor(X, 1); oled.print(e.valor < 2.4 ? F("rojo/amarillo") : F("azul/bl/verde")); }
      oled.setCursor(X, 2); oled.print(F("Vf=")); oled.print(e.valor, 2); oled.print(F(" V")); break;
    case C_TRA:
      oled.setCursor(X, 1); oled.print(e.npn ? F("NPN") : F("PNP"));
      oled.setCursor(X, 2); oled.print(F("hFE=")); oled.print(e.valor, 0); break;
    default: break;
  }
  oled.setCursor(X, 3); oled.print(F("Cam: "));
  if (modo == M_FISICO) oled.print(F("modo fis."));
  else if (v.ok) { oled.print(NOMBRE_CLASE[v.clase]); oled.print(' '); oled.print(v.conf, 2); }
  else oled.print(F("--"));
  oled.setCursor(0, 4);
  if (e.clase <= C_TRA || e.clase == C_CORTO) imprimirTerminales(oled, e);
  // inventario alineado a la derecha: "OK12 X3"
  uint8_t ancho = 6 + (nAptas >= 10) + (nAptas >= 100) + (nNoAptas >= 10) + (nNoAptas >= 100);
  oled.setCursor(128 - 6 * ancho, 4);
  oled.print(F("OK")); oled.print(nAptas); oled.print(F(" X")); oled.print(nNoAptas);
  oled.setCursor(0, 5);
  oled.set2X();
  oled.print(est == NO_CONCLUYENTE ? "NO CONCL." : NOMBRE_ESTADO[est]);
  oled.set1X();
  oled.setCursor(0, 7); oled.print(motivo);
  (void)ms;                          // el tiempo va por Serial (linea RESULTADO)
}

// Linea CSV para el registro de pruebas en PC:
// RESULTADO,n,vision,conf,ms_vision,electrico,valor,terminales,estado,motivo,ms_total,nominal,tol,modo
void registrarSerial(const ResultadoVision &v, const ResultadoElectrico &e, Estado est,
                     const __FlashStringHelper *motivo, unsigned long ms) {
  Serial.print(F("RESULTADO,")); Serial.print(numPrueba); Serial.print(',');
  Serial.print(v.ok ? NOMBRE_CLASE[v.clase] : "---"); Serial.print(',');
  Serial.print(v.conf, 2); Serial.print(','); Serial.print(v.msInferencia); Serial.print(',');
  Serial.print(NOMBRE_CLASE[e.clase]); Serial.print(',');
  imprimirValor(Serial, e); Serial.print(',');
  imprimirTerminales(Serial, e); Serial.print(',');
  Serial.print(NOMBRE_ESTADO[est]); Serial.print(',');
  Serial.print(motivo); Serial.print(',');
  Serial.print(ms); Serial.print(',');
  Serial.print(v.nominal, 1); Serial.print(','); Serial.print(v.tol, 2); Serial.print(',');
  Serial.println(NOMBRE_MODO[modo]);
}

// ============================================================================
//                            CICLO DE INSPECCION
// ============================================================================
void inspeccionar(bool conVision) {
  numPrueba++;
#if INDICADOR_LEDS
  digitalWrite(PIN_LED_VERDE, LOW); digitalWrite(PIN_LED_AMARILLO, LOW); digitalWrite(PIN_LED_ROJO, LOW);
#else
  digitalWrite(PIN_LED, HIGH);
#endif
  pantallaMidiendo();
  unsigned long t0 = millis();

  ResultadoVision v = {false, C_NINGUNA, 0, 0};
  if (conVision) v = consultarCamara();          // 1-2) captura + inferencia CNN
  ResultadoElectrico e = ensayoElectrico();      // 3)   ensayo de baja tension
  const __FlashStringHelper *motivo;
  Estado est = fusionar(v, e, motivo);           // 4)   fusion de decision
  unsigned long ms = millis() - t0;
  if (est == COINCIDE) nAptas++; else if (est == REVISAR) nNoAptas++;

  mostrarResultado(v, e, est, motivo, ms);       //      actuacion
  registrarSerial(v, e, est, motivo, ms);
  indicar(est);
  if (est == COINCIDE)      pitar(1, 150, 50);
  else if (est == REVISAR)  pitar(2, 150, 150);
  else                      pitar(1, 700, 50);
#if !INDICADOR_LEDS
  digitalWrite(PIN_LED, LOW);
#endif
}

// ---------------------------- MODO VISION ------------------------------------
// Solo la camara: que pieza es (CNN) y, si es resistencia, su codigo de colores.
// LED verde = la camara esta segura (Pmax >= 0.80), amarillo = duda, rojo = no ve.
void inspeccionarVision() {
  numPrueba++;
  pantallaMidiendo();
  unsigned long t0 = millis();
  ResultadoVision v = {false, C_NINGUNA, 0, 0, 0, 0};
#if USAR_CAMARA
  v = consultarCamara();
#endif
  Estado est = (v.ok && v.clase != C_NADA && v.conf >= UMBRAL_COINCIDE) ? COINCIDE
             : (v.ok && v.clase != C_NADA && v.conf >= UMBRAL_NO_CONCL) ? REVISAR : NO_CONCLUYENTE;
  oled.clear(); oled.set1X();
  uint8_t ico = !v.ok ? ICO_INDET : v.clase == C_RES ? ICO_RES : v.clase == C_CAP ? ICO_CAP
              : v.clase == C_DIO ? ICO_DIO : v.clase == C_TRA ? ICO_NPN : ICO_INDET;
  dibujarIcono(ico);
  const uint8_t X = ICONO_ANCHO + 4;
  oled.setCursor(X, 0); oled.print(F("CAMARA VE:"));
  oled.setCursor(X, 1); oled.print(v.ok ? NOMBRE_CLASE[v.clase] : "---");
  oled.setCursor(X, 2); oled.print(F("Pmax ")); oled.print(v.conf, 2);
  if (v.nominal > 0) {
    oled.setCursor(X, 3); oled.print(F("Cod ")); imprimirCorto(oled, v.nominal);
    oled.print(F(" ")); oled.print(v.tol, v.tol < 1 ? 2 : 0); oled.print('%');
  }
  oled.setCursor(0, 5); oled.set2X(); oled.print(F("VISION")); oled.set1X();
  oled.setCursor(0, 7);
#if USAR_CAMARA
  oled.print(est == COINCIDE ? F("Segura") : est == REVISAR ? F("Con dudas") : F("No ve la pieza"));
#else
  oled.print(F("Sin camara"));
#endif
  Serial.print(F("VISION,")); Serial.print(v.ok ? NOMBRE_CLASE[v.clase] : "---"); Serial.print(',');
  Serial.print(v.conf, 2); Serial.print(','); Serial.print(v.msInferencia); Serial.print(',');
  Serial.print(v.nominal, 1); Serial.print(','); Serial.print(v.tol, 2); Serial.print(',');
  Serial.println(millis() - t0);
  indicar(est);
  pitar(1, 80, 0);
}

// Inspecciona segun el modo actual.
void inspeccionarModo() {
  if (modo == M_VISION) inspeccionarVision();
  else inspeccionar(modo == M_COMPARACION && USAR_CAMARA);
}

void mostrarModo() {
  oled.clear(); oled.set1X();
  oled.setCursor(0, 0); oled.print(F("Modo:"));
  oled.setCursor(0, 2); oled.set2X(); oled.print(NOMBRE_MODO[modo]); oled.set1X();
  oled.setCursor(0, 5);
  oled.print(modo == M_COMPARACION ? F("circuito + camara") : modo == M_FISICO ? F("solo circuito") : F("solo camara"));
  oled.setCursor(0, 7); oled.print(F("Inserte una pieza"));
  Serial.print(F("MODO,")); Serial.println(NOMBRE_MODO[modo]);
}

void cambiarModo() {
#if USAR_CAMARA
  modo = (modo + 1) % 3;
#else
  modo = M_FISICO;                  // sin camara solo existe el modo fisico
#endif
  mostrarModo();
  pitar(modo + 1, 60, 80);          // 1, 2 o 3 pitidos = modo 1, 2 o 3
}

void ayuda() {
  Serial.println(F("Comandos: i=inspeccionar (modo actual) | e=solo electrico | v=solo vision | m=cambiar modo | d=diagnostico | r=reiniciar inventario | h=ayuda"));
  Serial.println(F("Boton: corto=medir | 1.5 s=cambiar modo | 4 s=inventario a cero"));
}

// ============================================================================
//                    DIAGNOSTICO DE CONEXIONES (comando 'd')
// ============================================================================
uint8_t direccionOLED = 0;                 // 0 = no encontrada

uint8_t buscarOLED() {
  const uint8_t dirs[2] = {0x3C, 0x3D};
  for (uint8_t k = 0; k < 2; k++) {
    Wire.beginTransmission(dirs[k]);
    if (Wire.endTransmission() == 0) return dirs[k];
  }
  return 0;
}

bool pingCamaraInterno() {
#if USAR_CAMARA
  camSerial.listen();
  while (camSerial.available()) camSerial.read();
  camSerial.print(F("\nPING\n"));
  char buf[56];
  uint8_t n = 0;
  unsigned long t0 = millis();
  while (millis() - t0 < 1500) {
    if (!camSerial.available()) continue;
    char ch = camSerial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (n < sizeof(buf) - 1) buf[n++] = ch; continue; }
    buf[n] = 0; n = 0;
    if (strstr(buf, "PONG")) return true;
    if (strchr(buf, ',') && claseDesdeTexto(strtok(buf, ",")) != C_NINGUNA) return true;  // modo continuo
  }
#endif
  return false;
}

bool pingCamara() {
  bool ok = pingCamaraInterno();
#if USAR_CAMARA
  camSerial.stopListening();
#endif
  return ok;
}

void diagnostico() {
  bool cam = pingCamara();
  bool pieza = hayComponente();
  Serial.println(F("--- DIAGNOSTICO ---"));
  Serial.print(F("OLED: "));
  if (direccionOLED) { Serial.print(F("OK en 0x")); Serial.println(direccionOLED, HEX); }
  else Serial.println(F("NO encontrada -> revise SDA=A4, SCL=A5, VCC y GND"));
  Serial.print(F("ESP32-CAM: "));
#if USAR_CAMARA
  Serial.println(cam ? F("OK (responde)")
                     : F("NO responde -> GPIO14->D2, D3->divisor->GPIO15, GND comun, ESP32 encendida"));
#else
  Serial.println(F("desactivada (USAR_CAMARA = 0)"));
#endif
  Serial.print(F("Zocalo: ")); Serial.println(pieza ? F("hay un componente") : F("vacio"));
  Serial.print(F("R_BAJA = ")); Serial.print(R_BAJA, 0); Serial.print(F(" ohm | R_ALTA = "));
  Serial.print(R_ALTA, 0); Serial.println(F(" ohm"));

  oled.clear(); oled.set1X();
  oled.println(F("DIAGNOSTICO"));
  oled.println(F("OLED:      OK"));
  oled.print(F("ESP32-CAM: ")); oled.println(cam ? F("OK") : F("NO"));
  oled.print(F("Zocalo:    ")); oled.println(pieza ? F("pieza") : F("vacio"));
  oled.print(F("R_ALTA: ")); oled.print(R_ALTA / 1000.0, 0); oled.println(F(" k"));
}

// ============================================================================
void setup() {
  Serial.begin(115200);
  camSerial.begin(9600);
  camSerial.stopListening();          // solo escucha al consultar la camara
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_LED, OUTPUT);
#if INDICADOR_LEDS
  pinMode(PIN_LED_VERDE, OUTPUT); pinMode(PIN_LED_AMARILLO, OUTPUT); pinMode(PIN_LED_ROJO, OUTPUT);
#endif
  pinMode(PIN_BOTON, INPUT_PULLUP);
  calcularCambioOptimo();
  flotarTodo();

  Wire.begin();
  Wire.setClock(400000L);
  direccionOLED = buscarOLED();
#if OLED_SH1106
  oled.begin(&SH1106_128x64, direccionOLED ? direccionOLED : 0x3C);
#else
  oled.begin(&Adafruit128x64, direccionOLED ? direccionOLED : 0x3C);
#endif
  oled.setFont(System5x7);
  indicar(REVISAR);
  descargar();

  Serial.println(F("ElectroVision AI v3.0 - Arduino Uno listo"));
  diagnostico();                     // muestra en OLED y Serial el estado de las conexiones
  delay(2500);
  pantallaInicio();
  oled.setCursor(0, 7); oled.print(F("Modo ")); oled.print(NOMBRE_MODO[modo]);
  ayuda();
}

void loop() {
  static uint8_t presencias = 0;
  static bool armado = true;
  static unsigned long ultimoSondeo = 0;

  // 1) Pulsador
  if (digitalRead(PIN_BOTON) == LOW) {
    delay(30);
    if (digitalRead(PIN_BOTON) == LOW) {
      // Un solo boton (2 cables): la pantalla avisa que hara al soltarlo.
      //   corto = medir | 1.5 s = cambiar modo | 4 s = inventario a cero
      unsigned long t0 = millis(), d = 0;
      uint8_t aviso = 0;
      while (digitalRead(PIN_BOTON) == LOW) {
        d = millis() - t0;
        if (d > 1500 && aviso == 0) {
          aviso = 1; oled.clear(); oled.set1X(); oled.setCursor(0, 2); oled.print(F("Suelte: CAMBIAR MODO"));
          oled.setCursor(0, 4); oled.print(F("(4 s: inventario a 0)")); pitar(1, 40, 0);
        }
        if (d > 4000 && aviso == 1) {
          aviso = 2; oled.clear(); oled.setCursor(0, 3); oled.print(F("Suelte: INVENTARIO 0")); pitar(1, 40, 0);
        }
      }
      if (d > 4000) {
        nAptas = nNoAptas = 0;
        Serial.println(F("Inventario reiniciado"));
        oled.clear(); oled.set2X(); oled.setCursor(0, 2); oled.print(F("Inventario"));
        oled.setCursor(0, 5); oled.print(F("  en cero")); oled.set1X();
        pitar(1, 300, 0);
      } else if (d > 1500) {
        cambiarModo();
      } else {
        inspeccionarModo();
        armado = false;
      }
    }
  }

  // 2) Comandos desde el PC (Monitor Serie o registrar_pruebas.py)
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'i') { inspeccionarModo(); armado = false; }
    else if (c == 'm') cambiarModo();
    else if (c == 'e') { inspeccionar(false); armado = false; }
    else if (c == 'v') { inspeccionarVision(); armado = false; }
    else if (c == 'd') diagnostico();
    else if (c == 'r') { nAptas = nNoAptas = 0; Serial.println(F("Inventario reiniciado")); }
    else if (c == 'h') ayuda();
  }

  // 3) Deteccion automatica: inspecciona cuando el componente lleva ~0.9 s
  //    insertado y se rearma cuando el zocalo queda vacio.
#if AUTO_DETECCION
  if (millis() - ultimoSondeo > 300) {
    ultimoSondeo = millis();
    if (hayComponente()) {
      if (armado && ++presencias >= 3) { inspeccionarModo(); armado = false; presencias = 0; }
    } else {
      presencias = 0;
      armado = true;          // el resultado queda en pantalla hasta la proxima pieza
    }
  }
#endif
}
