// ============================================================================
//  cnn_int8.h - Motor de inferencia CNN cuantizada (ElectroVision AI)
//  C puro, sin dependencias: lo usa la ESP32-CAM y tambien la PC para verificar
//  que el resultado es identico al de Python (entrenar_modelo.py).
//
//  Cuantizacion:  r = S * (q - Z)
//    - activaciones: uint8, Z = 0 (despues de ReLU siempre son >= 0)
//    - pesos: int8 simetricos por canal de salida (Z = 0)
//    - sesgo: int32 con escala S_entrada * S_peso
//    - acumulador int32:  acc = b + sum(q_x * q_w)
//    - re-escalado:       q_y = clamp(round(acc * M), 0, 255),  M = S_x * S_w / S_y
// ============================================================================
#pragma once
#include <stdint.h>
#include <math.h>

enum TipoCapa { CAPA_CONV3X3 = 0, CAPA_DENSA = 1 };

struct CapaCNN {
  uint8_t tipo;          // CAPA_CONV3X3 o CAPA_DENSA
  uint16_t cin, cout;    // canales (o neuronas) de entrada y salida
  uint8_t paso;          // stride de la convolucion (1 o 2)
  uint8_t pool;          // 1 = max-pooling 2x2 despues de la capa
  uint8_t relu;          // 1 = salida uint8 con ReLU | 0 = salida int32 (logits)
  const int8_t *w;       // conv: [cout][3][3][cin] | densa: [cout][cin]
  const int32_t *b;      // [cout]
  const float *m;        // [cout] multiplicador M (o escala de logits si relu = 0)
};

static inline uint8_t cnn_saturar(int32_t acc, float m) {
  long q = lrintf((float)acc * m);
  if (q < 0) return 0;
  if (q > 255) return 255;
  return (uint8_t)q;
}

// Convolucion 3x3 con relleno de 1 pixel. Entrada y salida en formato HWC.
static void cnn_conv3x3(const uint8_t *in, int H, int W, const CapaCNN *L, uint8_t *out, int *Ho, int *Wo) {
  const int cin = L->cin, cout = L->cout, s = L->paso;
  const int ho = (H - 1) / s + 1, wo = (W - 1) / s + 1;
  for (int oy = 0; oy < ho; oy++) {
    for (int ox = 0; ox < wo; ox++) {
      uint8_t *o = out + (oy * wo + ox) * cout;
      for (int co = 0; co < cout; co++) {
        int32_t acc = L->b[co];
        const int8_t *wc = L->w + co * 9 * cin;
        for (int ky = 0; ky < 3; ky++) {
          const int iy = oy * s + ky - 1;
          if (iy < 0 || iy >= H) continue;
          for (int kx = 0; kx < 3; kx++) {
            const int ix = ox * s + kx - 1;
            if (ix < 0 || ix >= W) continue;
            const uint8_t *px = in + (iy * W + ix) * cin;
            const int8_t *wk = wc + (ky * 3 + kx) * cin;
            for (int ci = 0; ci < cin; ci++) acc += (int32_t)px[ci] * wk[ci];
          }
        }
        o[co] = cnn_saturar(acc, L->m[co]);
      }
    }
  }
  *Ho = ho; *Wo = wo;
}

static void cnn_maxpool2(const uint8_t *in, int H, int W, int C, uint8_t *out) {
  const int ho = H / 2, wo = W / 2;
  for (int y = 0; y < ho; y++)
    for (int x = 0; x < wo; x++)
      for (int c = 0; c < C; c++) {
        uint8_t m = in[((2 * y) * W + 2 * x) * C + c];
        uint8_t v;
        v = in[((2 * y) * W + 2 * x + 1) * C + c];     if (v > m) m = v;
        v = in[((2 * y + 1) * W + 2 * x) * C + c];     if (v > m) m = v;
        v = in[((2 * y + 1) * W + 2 * x + 1) * C + c]; if (v > m) m = v;
        out[(y * wo + x) * C + c] = m;
      }
}

// Ejecuta la red completa. 'img' es la imagen HxW en escala de grises (uint8).
// bufA y bufB deben tener el tamano MODELO_BUFFER_BYTES. Devuelve en 'acc' los
// acumuladores int32 de la ultima capa (logits = acc * m).
static int cnn_inferir(const CapaCNN *capas, int ncapas, const uint8_t *img, int H, int W,
                       uint8_t *bufA, uint8_t *bufB, int32_t *acc) {
  const uint8_t *src = img;
  int C = 1;
  for (int l = 0; l < ncapas; l++) {
    const CapaCNN *L = &capas[l];
    uint8_t *dst = (src == bufA) ? bufB : bufA;
    if (L->tipo == CAPA_CONV3X3) {
      int ho, wo;
      cnn_conv3x3(src, H, W, L, dst, &ho, &wo);
      H = ho; W = wo; C = L->cout;
      if (L->pool) {
        uint8_t *dst2 = (dst == bufA) ? bufB : bufA;
        cnn_maxpool2(dst, H, W, C, dst2);
        H /= 2; W /= 2; dst = dst2;
      }
    } else {
      const int n = L->cin;
      for (int co = 0; co < L->cout; co++) {
        int32_t a = L->b[co];
        const int8_t *wc = L->w + co * n;
        for (int i = 0; i < n; i++) a += (int32_t)src[i] * wc[i];
        if (L->relu) dst[co] = cnn_saturar(a, L->m[co]);
        else acc[co] = a;
      }
      H = 1; W = 1; C = L->cout;
    }
    src = dst;
  }
  return C;
}

// Logits -> probabilidades (softmax)
static void cnn_softmax(const int32_t *acc, const float *m, int n, float *prob) {
  float z[16], zmax = -1e30f, s = 0;
  for (int k = 0; k < n; k++) { z[k] = acc[k] * m[k]; if (z[k] > zmax) zmax = z[k]; }
  for (int k = 0; k < n; k++) { prob[k] = expf(z[k] - zmax); s += prob[k]; }
  for (int k = 0; k < n; k++) prob[k] /= s;
}
