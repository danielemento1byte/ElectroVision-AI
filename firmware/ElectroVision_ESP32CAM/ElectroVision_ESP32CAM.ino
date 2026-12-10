/*
  ============================================================================
   ElectroVision AI - Firmware ESP32-CAM (AI-Thinker)  (v4.0)
   UNI - FIIS | Electricidad y Electronica Industrial TE501V | 2026-2
  ============================================================================
   Funciones (dos IA en la misma camara, sin cables extra):
     1. Captura a COLOR 160x120 (OV2640, RGB565).
     2. IA 1 - CNN int8 (motor propio cnn_int8.h): sobre el centro del cuadro en
        gris 96x96 reconoce QUE pieza es (RES, CAP, DIO, TRA, NADA) y su Pmax.
     3. IA 2 - Lector de bandas (bandas.h + modelo_colores.h, k-NN de colores
        aprendidos): lee el codigo de colores de la resistencia -> valor
        NOMINAL y tolerancia, para compararlo con el valor REAL que mide el
        circuito del Arduino.
     4. Envia al Arduino Uno por UART1 (GPIO14 TX, 9600 baud)
        "CLASE,PMAX,MS,CONOCIDAS[,NOMINAL,TOL]\n"
        (ej. "RES,0.93,412,RES|DIO|TRA|NADA,4700,1"; NOMINAL solo si leyo las bandas):
          - MODO_CONTINUO: lo envia solo, cada 300 ms -> basta el cable GPIO14 -> D2.
          - Si ademas se conecta D3 -> divisor -> GPIO15, responde a "INS" y "PING".
     5. Por USB (115200 baud) atiende al PC:
          'c' -> envia la imagen 96x96 en gris que ve la CNN (dataset de la CNN)
          'k' -> envia la imagen a color 160x120 (dataset de bandas)
          'b' -> lee las bandas e imprime el resultado
          'p' -> clasifica e imprime todas las probabilidades
          't' -> autoprueba del modelo (compara con el resultado de Python)
          'h' -> ayuda

   Placa en el IDE: "AI Thinker ESP32-CAM"  |  Partition: "Huge APP (3MB No OTA)"
   No necesita librerias adicionales (solo el paquete de placas esp32).
   El modelo se genera con python/entrenar_modelo.py -> modelo_cnn.h
   Retire la tarjeta microSD: GPIO14 y GPIO15 se usan para la UART.
  ============================================================================
*/
#include "esp_camera.h"
#include "modelo_cnn.h"
#include "modelo_colores.h"     // lector de bandas (por defecto: sin entrenar)

// ----------------------------- CONFIGURACION --------------------------------
const int  CUADROS_POR_INSPECCION = 3;   // promedia la prediccion de N cuadros
const int  BRILLO_FLASH = 0;             // LED flash GPIO4: 0 = apagado .. 255
const long BAUD_ARDUINO = 9600;
const int  PIN_UART_TX = 14;             // -> Arduino D2 (el unico cable de datos necesario)
const int  PIN_UART_RX = 15;             // <- Arduino D3 con divisor 1k/2k (OPCIONAL en modo continuo)
// true: envia su clasificacion cada PERIODO_CONTINUO_MS sin que el Arduino la
// pida -> conexion de 3 cables (5V, GND, GPIO14->D2). false: solo responde a "INS".
const bool MODO_CONTINUO = true;
const unsigned long PERIODO_CONTINUO_MS = 300;
const int  PIN_FLASH = 4;
const float CONF_BANDAS = 0.66f;          // 2 de 3 vecinos de acuerdo en TODAS las bandas
const int  ANCHO_COLOR = 160, ALTO_COLOR = 120;

// Pines de camara del modulo AI-Thinker
#define PWDN_GPIO_NUM  32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM   0
#define SIOD_GPIO_NUM  26
#define SIOC_GPIO_NUM  27
#define Y9_GPIO_NUM    35
#define Y8_GPIO_NUM    34
#define Y7_GPIO_NUM    39
#define Y6_GPIO_NUM    36
#define Y5_GPIO_NUM    21
#define Y4_GPIO_NUM    19
#define Y3_GPIO_NUM    18
#define Y2_GPIO_NUM     5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM  23
#define PCLK_GPIO_NUM  22

HardwareSerial ArduinoSerial(1);
bool camaraOK = false;

#if MODELO_DISPONIBLE
uint8_t *bufA = nullptr, *bufB = nullptr;           // activaciones (ping-pong)
#endif
const int LADO_GRIS = 96;
uint8_t imagen[LADO_GRIS * LADO_GRIS];               // entrada de la CNN (gris)

// Convierte el cuadro a color en la imagen gris 96x96 de la CNN: recorta el
// cuadrado central (120x120) y lo reduce (vecino mas cercano).
void aGris(const camera_fb_t *fb, uint8_t *dst) {
  const int lado = fb->height, x0 = (fb->width - lado) / 2;
  for (int y = 0; y < LADO_GRIS; y++) {
    int sy = y * lado / LADO_GRIS;
    for (int x = 0; x < LADO_GRIS; x++) {
      int sx = x0 + x * lado / LADO_GRIS;
      const uint8_t *p = fb->buf + 2 * (sy * fb->width + sx);
      uint16_t v = (uint16_t)(p[0] << 8 | p[1]);
      int r = ((v >> 11) & 31) * 255 / 31, g = ((v >> 5) & 63) * 255 / 63, b = (v & 31) * 255 / 31;
      dst[y * LADO_GRIS + x] = (uint8_t)((77 * r + 150 * g + 29 * b) >> 8);
    }
  }
}

// ============================================================================
//                                  CAMARA
// ============================================================================
bool inicializarCamara() {
  camera_config_t config = {};
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk  = XCLK_GPIO_NUM;  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM; config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM; config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn  = PWDN_GPIO_NUM;  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_RGB565;      // color: lo necesita el lector de bandas
  config.frame_size   = FRAMESIZE_QQVGA;       // 160x120
  config.fb_count     = 2;
  config.grab_mode    = CAMERA_GRAB_LATEST;    // siempre el cuadro mas reciente
  config.fb_location  = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  if (esp_camera_init(&config) != ESP_OK) return false;

  sensor_t *s = esp_camera_sensor_get();
  s->set_vflip(s, 0);
  s->set_hmirror(s, 0);
  s->set_whitebal(s, 1);                       // balance de blancos automatico: colores mas estables
  return true;
}

void flash(int brillo) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_FLASH, brillo);
#else
  ledcWrite(7, brillo);
#endif
}

// Toma un cuadro "fresco": descarta el que estaba en el buffer.
camera_fb_t *capturar() {
  camera_fb_t *fb = esp_camera_fb_get();
  if (fb) esp_camera_fb_return(fb);
  return esp_camera_fb_get();
}

// ============================================================================
//                         INFERENCIA (CNN int8)
// ============================================================================
#if MODELO_DISPONIBLE
static uint8_t *reservar(size_t n) {
  // Primero RAM interna (mas rapida); si no alcanza, PSRAM.
  uint8_t *p = (uint8_t *)heap_caps_malloc(n, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  if (!p && psramFound()) p = (uint8_t *)ps_malloc(n);
  return p;
}

// Ejecuta la red sobre 'img' y devuelve las probabilidades.
void ejecutarCNN(const uint8_t *img, float *prob, int32_t *acc) {
  cnn_inferir(MODELO_CAPAS, MODELO_NUM_CAPAS, img, MODELO_ALTO, MODELO_ANCHO, bufA, bufB, acc);
  cnn_softmax(acc, MODELO_ESCALA_LOGITS, MODELO_NUM_CLASES, prob);
}

// Compara la salida del motor con la que calculo Python para la misma imagen.
bool autoprueba(bool imprimir) {
  int32_t acc[MODELO_NUM_CLASES];
  float prob[MODELO_NUM_CLASES];
  unsigned long t0 = micros();
  ejecutarCNN(MODELO_TEST_IMG, prob, acc);
  unsigned long us = micros() - t0;
  bool ok = true;
  for (int k = 0; k < MODELO_NUM_CLASES; k++) ok &= (acc[k] == MODELO_TEST_ACC[k]);
  if (imprimir)
    Serial.printf("[%s] Autoprueba CNN: salida %s a la de Python | inferencia %.1f ms\n",
                  ok ? "OK" : "ERROR", ok ? "identica" : "DISTINTA", us / 1000.0);
  return ok;
}
#endif

bool inicializarModelo() {
#if MODELO_DISPONIBLE
  bufA = reservar(MODELO_BUFFER_BYTES);
  bufB = reservar(MODELO_BUFFER_BYTES);
  if (!bufA || !bufB) { Serial.println("[ERROR] Sin memoria para la CNN"); return false; }
  Serial.printf("[OK] CNN int8: %d capas, %d clases, buffers 2 x %d bytes\n",
                MODELO_NUM_CAPAS, MODELO_NUM_CLASES, MODELO_BUFFER_BYTES);
  return autoprueba(true);
#else
  Serial.println("[AVISO] modelo_cnn.h sin entrenar -> MODO PRUEBA DE CONEXION");
  Serial.println("        (responde con Pmax = 0.50: el Arduino mostrara NO CONCLUYENTE)");
  return true;
#endif
}

// Clasifica un cuadro. Devuelve las probabilidades en 'prob'.
bool clasificarCuadro(const camera_fb_t *fb, float *prob) {
#if MODELO_DISPONIBLE
  aGris(fb, imagen);                            // 96x96 gris = MODELO_ALTO x MODELO_ANCHO
  int32_t acc[MODELO_NUM_CLASES];
  ejecutarCNN(imagen, prob, acc);
  return true;
#else
  // MODO PRUEBA DE CONEXION: rota clases con confianza 0.50 (nunca "COINCIDE")
  (void)fb;
  static int idx = 0;
  for (int k = 0; k < MODELO_NUM_CLASES; k++) prob[k] = 0.5f / (MODELO_NUM_CLASES - 1);
  prob[idx % MODELO_NUM_CLASES] = 0.50f;
  idx++;
  return true;
#endif
}

// Lectura de bandas acumulada en los cuadros de una inspeccion: se acepta el
// valor que se repite en la mayoria de cuadros (como los lectores con OpenCV,
// que exigen varias lecturas iguales).
struct Bandas { bool ok; float nominal, tol, conf; };
Bandas bandasInspeccion;

void leerBandasCuadro(const camera_fb_t *fb, float *nom, float *tol, float *conf, bool &ok) {
  int col[BANDAS_MAX], nb;
  ok = bandas_leer(fb->buf, fb->width, fb->height, &LINEA_BANDAS, MUESTRAS_COLOR, N_MUESTRAS_COLOR,
                   nom, tol, conf, col, &nb);
}

// Inspeccion completa: N cuadros, promedio de probabilidades, clase de Pmax.
bool inspeccionar(int &clase, float &pmax, unsigned long &ms, float *prom) {
  if (!camaraOK) return false;
  unsigned long t0 = millis();
  float prob[MODELO_NUM_CLASES];
  for (int k = 0; k < MODELO_NUM_CLASES; k++) prom[k] = 0;
  if (BRILLO_FLASH > 0) { flash(BRILLO_FLASH); delay(80); }
  int validos = 0;
  float noms[CUADROS_POR_INSPECCION], tols[CUADROS_POR_INSPECCION], confs[CUADROS_POR_INSPECCION];
  int nb = 0;
  for (int n = 0; n < CUADROS_POR_INSPECCION; n++) {
    camera_fb_t *fb = capturar();
    if (!fb) continue;
    bool ok = clasificarCuadro(fb, prob);
    bool okB; float nom, tol, cf;
    leerBandasCuadro(fb, &nom, &tol, &cf, okB);
    if (okB) { noms[nb] = nom; tols[nb] = tol; confs[nb] = cf; nb++; }
    esp_camera_fb_return(fb);
    if (!ok) continue;
    for (int k = 0; k < MODELO_NUM_CLASES; k++) prom[k] += prob[k];
    validos++;
  }
  flash(0);
  // bandas: el valor repetido en la mayoria de cuadros
  bandasInspeccion = {false, 0, 0, 0};
  for (int i = 0; i < nb; i++) {
    int iguales = 0;
    for (int j = 0; j < nb; j++) iguales += fabsf(noms[j] - noms[i]) <= 1e-3f * noms[i] && tols[j] == tols[i];
    if (2 * iguales > CUADROS_POR_INSPECCION && confs[i] >= CONF_BANDAS) {
      bandasInspeccion = {true, noms[i], tols[i], confs[i]}; break;
    }
  }
  if (validos == 0) return false;
  clase = 0;
  for (int k = 0; k < MODELO_NUM_CLASES; k++) {
    prom[k] /= validos;
    if (prom[k] > prom[clase]) clase = k;
  }
  pmax = prom[clase];
  ms = millis() - t0;
  return true;
}

// ============================================================================
//                              COMUNICACION
// ============================================================================
// Inspecciona y envia "CLASE,PMAX,MS,CONOCIDAS" al Arduino. El 4o campo son
// las clases que conoce el modelo (ej. "RES|DIO|TRA|NADA"): asi el Arduino no
// usa la vision para piezas que el modelo nunca vio (por ejemplo CAP).
void enviarResultadoArduino(bool eco) {
  int clase; float pmax, prom[MODELO_NUM_CLASES]; unsigned long ms;
  if (inspeccionar(clase, pmax, ms, prom)) {
    String conocidas;
    for (int k = 0; k < MODELO_NUM_CLASES; k++) { if (k) conocidas += '|'; conocidas += MODELO_ETIQUETAS[k]; }
    char extra[24] = "";
    if (bandasInspeccion.ok) snprintf(extra, sizeof extra, ",%.4g,%g", bandasInspeccion.nominal, bandasInspeccion.tol);
    ArduinoSerial.printf("%s,%.2f,%lu,%s%s\n", MODELO_ETIQUETAS[clase], pmax, ms, conocidas.c_str(), extra);
    if (eco) Serial.printf("Arduino <- %s,%.2f,%lu%s\n", MODELO_ETIQUETAS[clase], pmax, ms, extra);
  } else {
    ArduinoSerial.print("ERR,0.00,0\n");
    if (eco) Serial.println("[ADVERTENCIA] Fallo de captura -> ERR");
  }
}

void atenderArduino() {
  static char linea[24];
  static uint8_t n = 0;
  while (ArduinoSerial.available()) {
    char ch = ArduinoSerial.read();
    if (ch == '\r') continue;
    if (ch != '\n') { if (n < sizeof(linea) - 1) linea[n++] = ch; continue; }
    linea[n] = 0; n = 0;
    if (strcmp(linea, "INS") == 0) {
      enviarResultadoArduino(true);
    } else if (strcmp(linea, "PING") == 0) {
      ArduinoSerial.print("PONG\n");
      Serial.println("Arduino: PING -> PONG");
    }
  }
}

// Envia al PC la imagen que ve la CNN: "IMG 96 96\n" + 9216 bytes (gris)
void enviarImagenPC() {
  camera_fb_t *fb = camaraOK ? capturar() : nullptr;
  if (!fb) { Serial.println("ERR captura"); return; }
  aGris(fb, imagen);
  esp_camera_fb_return(fb);
  Serial.printf("IMG %d %d\n", LADO_GRIS, LADO_GRIS);
  Serial.write(imagen, sizeof imagen);
  Serial.println();
}

// Envia la imagen a color: "IMGC 160 120\n" + 160*120*2 bytes (RGB565, byte alto primero)
void enviarImagenColorPC() {
  camera_fb_t *fb = camaraOK ? capturar() : nullptr;
  if (!fb) { Serial.println("ERR captura"); return; }
  Serial.printf("IMGC %u %u\n", fb->width, fb->height);
  Serial.write(fb->buf, fb->len);
  Serial.println();
  esp_camera_fb_return(fb);
}

void imprimirBandas() {
  camera_fb_t *fb = camaraOK ? capturar() : nullptr;
  if (!fb) { Serial.println("ERR captura"); return; }
  int col[BANDAS_MAX], nb; float nom, tol, conf;
  bool ok = bandas_leer(fb->buf, fb->width, fb->height, &LINEA_BANDAS, MUESTRAS_COLOR, N_MUESTRAS_COLOR,
                        &nom, &tol, &conf, col, &nb);
  esp_camera_fb_return(fb);
  static const char *nombres[] = {"negro", "marron", "rojo", "naranja", "amarillo", "verde", "azul",
                                  "violeta", "gris", "blanco", "oro", "plata"};
  Serial.printf("BANDAS %d bandas:", nb);
  for (int i = 0; ok && i < nb; i++) Serial.printf(" %s", nombres[col[i]]);
  if (ok) Serial.printf(" -> %.4g ohm +-%g%% (conf %.2f)%s\n", nom, tol, conf,
                        MODELO_COLORES_DISPONIBLE ? "" : " [modelo de colores SIN entrenar]");
  else Serial.println(" -> no se pudo leer");
}

void atenderPC() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'c') enviarImagenPC();
  else if (c == 'k') enviarImagenColorPC();
  else if (c == 'b') imprimirBandas();
  else if (c == 'p') {
    int clase; float pmax, prom[MODELO_NUM_CLASES]; unsigned long ms;
    if (inspeccionar(clase, pmax, ms, prom)) {
      Serial.print("PRED");
      for (int k = 0; k < MODELO_NUM_CLASES; k++) Serial.printf(" %s=%.3f", MODELO_ETIQUETAS[k], prom[k]);
      Serial.printf(" -> %s (%lu ms)\n", MODELO_ETIQUETAS[clase], ms);
    } else Serial.println("ERR captura");
  } else if (c == 't') {
#if MODELO_DISPONIBLE
    autoprueba(true);
#else
    Serial.println("Sin modelo entrenado (ejecute python/entrenar_modelo.py)");
#endif
  } else if (c == 'h') {
    Serial.println("Comandos: c=imagen gris (CNN) | k=imagen color | b=leer bandas | p=clasificar | t=autoprueba CNN | h=ayuda");
  }
}

// ============================================================================
void setup() {
  Serial.begin(115200);
  ArduinoSerial.begin(BAUD_ARDUINO, SERIAL_8N1, PIN_UART_RX, PIN_UART_TX);

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_FLASH, 5000, 8);
#else
  ledcSetup(7, 5000, 8);
  ledcAttachPin(PIN_FLASH, 7);
#endif
  flash(0);

  camaraOK = inicializarCamara();
  if (!camaraOK)
    Serial.println("[ERROR] Camara OV2640 no iniciada (revise cable FPC y fuente 5 V). Respondere ERR.");
  if (!inicializarModelo())
    Serial.println("[ERROR] La CNN no paso la autoprueba: vuelva a generar modelo_cnn.h");
  Serial.printf("[%s] Lector de bandas: %d muestras de color%s\n", MODELO_COLORES_DISPONIBLE ? "OK" : "AVISO",
                N_MUESTRAS_COLOR, MODELO_COLORES_DISPONIBLE ? "" : " (SIN entrenar: no se usara)");
  Serial.println("[OK] ElectroVision AI - ESP32-CAM lista (UART1 GPIO14/15). 'h' = ayuda");
}

void loop() {
  atenderArduino();
  atenderPC();
  // Modo continuo: clasifica y envia sin esperar "INS". Asi basta UN cable de
  // datos (GPIO14 -> D2): no hace falta el cable de vuelta ni el divisor 1k/2k.
  static unsigned long ultimo = 0;
  if (MODO_CONTINUO && camaraOK && millis() - ultimo >= PERIODO_CONTINUO_MS) {
    ultimo = millis();
    enviarResultadoArduino(false);
  }
  delay(2);
}
