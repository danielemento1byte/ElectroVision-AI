/*
  bandas.h - Lector del codigo de colores de una resistencia (C puro).
  ElectroVision AI | UNI-FIIS TE501V 2026-2

  La camara esta fija sobre el zocalo, asi que la resistencia aparece siempre
  en el mismo lugar. Se calibra una LINEA sobre el cuerpo de la resistencia
  (de la primera banda hacia la banda de tolerancia) y:
    1. se toma el perfil de color a lo largo de la linea (N puntos, cada uno
       promediado en un ancho perpendicular);
    2. el color del cuerpo es la mediana del perfil (las bandas ocupan menos
       de la mitad); las bandas son los tramos que se alejan del cuerpo;
    3. cada banda se clasifica con k vecinos mas cercanos (k-NN, k = 3) entre
       muestras de color APRENDIDAS de fotos de sus propias resistencias
       (python/entrenar_colores.py -> modelo_colores.h);
    4. se decodifica: 4 bandas = 2 digitos + multiplicador + tolerancia;
       5 bandas = 3 digitos + multiplicador + tolerancia.
  Es la tecnica clasica de los lectores con OpenCV (perfil + segmentacion),
  con un clasificador aprendido en lugar de umbrales fijos de color.

  Limite conocido: una banda del MISMO color que el cuerpo no se distingue
  (ej. banda azul = 6 en una resistencia de cuerpo azul). Entonces el numero
  de bandas no cuadra y la lectura se descarta (conf = 0): decide el circuito.

  La misma logica esta en Python (entrenar_colores.py) y se verifica que ambas
  den el mismo resultado.
*/
#ifndef BANDAS_H
#define BANDAS_H
#include <stdint.h>
#include <math.h>

#define BANDAS_N_PERFIL   48     /* puntos a lo largo de la linea */
#define BANDAS_MAX        6
#define BANDAS_K          3
#define BANDAS_UMBRAL_MIN 0.060f /* distancia minima al cuerpo para ser banda */

/* Etiquetas de color: 0..9 digitos, 10 oro, 11 plata */
enum { COL_NEGRO, COL_MARRON, COL_ROJO, COL_NARANJA, COL_AMARILLO, COL_VERDE,
       COL_AZUL, COL_VIOLETA, COL_GRIS, COL_BLANCO, COL_ORO, COL_PLATA, COL_N };

typedef struct { float f[3]; uint8_t etiqueta; } MuestraColor;
typedef struct { int16_t x0, y0, x1, y1; uint8_t ancho; } LineaBandas;

/* Rasgo de color: cromaticidad (r, g normalizados) + brillo. Separa bien
   tonos (rojo/naranja/amarillo) y tambien negro/gris/blanco por el brillo. */
static inline void bandas_rasgo(float r, float g, float b, float *f) {
  float s = r + g + b + 1.0f;
  f[0] = r / s; f[1] = g / s; f[2] = 0.7f * (r + g + b) / (3.0f * 255.0f);
}

static inline float bandas_dist2(const float *a, const float *b) {
  float d0 = a[0] - b[0], d1 = a[1] - b[1], d2 = a[2] - b[2];
  return d0 * d0 + d1 * d1 + d2 * d2;
}

/* Pixel RGB565 (bytes como los entrega la OV2640: primero el byte alto). */
static inline void bandas_pixel(const uint8_t *img, int w, int x, int y, float *r, float *g, float *b) {
  const uint8_t *p = img + 2 * (y * w + x);
  uint16_t v = (uint16_t)(p[0] << 8 | p[1]);
  *r = (float)((v >> 11) & 31) * (255.0f / 31.0f);
  *g = (float)((v >> 5) & 63) * (255.0f / 63.0f);
  *b = (float)(v & 31) * (255.0f / 31.0f);
}

/* Perfil de rasgos a lo largo de la linea. */
static void bandas_perfil(const uint8_t *img, int w, int h, const LineaBandas *L, float perfil[][3]) {
  float dx = (float)(L->x1 - L->x0), dy = (float)(L->y1 - L->y0);
  float largo = sqrtf(dx * dx + dy * dy) + 1e-6f;
  float px = -dy / largo, py = dx / largo;          /* direccion perpendicular */
  for (int i = 0; i < BANDAS_N_PERFIL; i++) {
    float t = (i + 0.5f) / BANDAS_N_PERFIL;
    float cx = L->x0 + t * dx, cy = L->y0 + t * dy;
    float sr = 0, sg = 0, sb = 0; int n = 0;
    for (int k = -(int)L->ancho; k <= (int)L->ancho; k++) {
      int x = (int)lroundf(cx + k * px), y = (int)lroundf(cy + k * py);
      if (x < 0 || y < 0 || x >= w || y >= h) continue;
      float r, g, b; bandas_pixel(img, w, x, y, &r, &g, &b);
      sr += r; sg += g; sb += b; n++;
    }
    if (n == 0) n = 1;
    bandas_rasgo(sr / n, sg / n, sb / n, perfil[i]);
  }
}

static float bandas_mediana(float *v, int n) {     /* ordena v (n pequeno) */
  for (int i = 1; i < n; i++) { float x = v[i]; int j = i - 1; while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; } v[j + 1] = x; }
  return (n & 1) ? v[n / 2] : 0.5f * (v[n / 2 - 1] + v[n / 2]);
}

/* Segmenta las bandas: devuelve cuantas hay y su rasgo medio. */
static int bandas_segmentar(float perfil[][3], float bandas[][3], float *cuerpo) {
  float tmp[BANDAS_N_PERFIL], d[BANDAS_N_PERFIL];
  for (int c = 0; c < 3; c++) {
    for (int i = 0; i < BANDAS_N_PERFIL; i++) tmp[i] = perfil[i][c];
    cuerpo[c] = bandas_mediana(tmp, BANDAS_N_PERFIL);
  }
  for (int i = 0; i < BANDAS_N_PERFIL; i++) { d[i] = sqrtf(bandas_dist2(perfil[i], cuerpo)); tmp[i] = d[i]; }
  float umbral = 3.0f * bandas_mediana(tmp, BANDAS_N_PERFIL);
  if (umbral < BANDAS_UMBRAL_MIN) umbral = BANDAS_UMBRAL_MIN;
  int n = 0, i = 0;
  while (i < BANDAS_N_PERFIL) {
    if (d[i] <= umbral) { i++; continue; }
    int ini = i;
    while (i < BANDAS_N_PERFIL && d[i] > umbral) i++;
    int fin = i;                                     /* [ini, fin) */
    if (n >= BANDAS_MAX) return -1;                  /* demasiados tramos: ruido */
    /* rasgo medio del tramo, sin los bordes si es ancho (mezcla con el cuerpo) */
    int a = ini, b = fin;
    if (b - a >= 4) { a++; b--; }
    float s[3] = {0, 0, 0};
    for (int k = a; k < b; k++) for (int c = 0; c < 3; c++) s[c] += perfil[k][c];
    for (int c = 0; c < 3; c++) bandas[n][c] = s[c] / (b - a);
    n++;
  }
  return n;
}

/* k-NN: etiqueta mas votada entre los K vecinos; conf = fraccion de votos. */
static int bandas_knn(const float *f, const MuestraColor *m, int nm, float *conf) {
  int idx[BANDAS_K]; float dist[BANDAS_K];
  for (int k = 0; k < BANDAS_K; k++) { idx[k] = -1; dist[k] = 1e9f; }
  for (int j = 0; j < nm; j++) {
    float dj = bandas_dist2(f, m[j].f);
    for (int k = 0; k < BANDAS_K; k++) {
      if (dj < dist[k]) {
        for (int q = BANDAS_K - 1; q > k; q--) { dist[q] = dist[q - 1]; idx[q] = idx[q - 1]; }
        dist[k] = dj; idx[k] = j; break;
      }
    }
  }
  int votos[COL_N] = {0}, mejor = -1, total = 0;
  for (int k = 0; k < BANDAS_K; k++) if (idx[k] >= 0) { votos[m[idx[k]].etiqueta]++; total++; }
  for (int c = 0; c < COL_N; c++) if (mejor < 0 || votos[c] > votos[mejor]) mejor = c;
  /* empate: gana el vecino mas cercano */
  if (total && idx[0] >= 0 && votos[m[idx[0]].etiqueta] == votos[mejor]) mejor = m[idx[0]].etiqueta;
  *conf = total ? (float)votos[mejor] / total : 0.0f;
  return mejor;
}

static float bandas_tolerancia(int col) {
  switch (col) {
    case COL_MARRON: return 1.0f;   case COL_ROJO: return 2.0f;
    case COL_VERDE: return 0.5f;    case COL_AZUL: return 0.25f;
    case COL_VIOLETA: return 0.1f;  case COL_ORO: return 5.0f;
    case COL_PLATA: return 10.0f;   default: return -1.0f;
  }
}

/* Decodifica la lista de colores. Devuelve 1 si es un codigo valido. */
static int bandas_decodificar(const int *col, int n, float *nominal, float *tol) {
  int nd = (n == 5) ? 3 : 2;
  if (n < 3 || n > 5) return 0;
  float v = 0;
  for (int i = 0; i < nd; i++) { if (col[i] > COL_BLANCO) return 0; v = v * 10 + col[i]; }
  if (col[0] == COL_NEGRO) return 0;                 /* el primer digito no es 0 */
  int cm = col[nd];
  float mult = (cm == COL_ORO) ? 0.1f : (cm == COL_PLATA) ? 0.01f : (cm <= COL_BLANCO ? powf(10.0f, (float)cm) : -1);
  if (mult < 0) return 0;
  *nominal = v * mult;
  if (n == 3) { *tol = 20.0f; return 1; }
  *tol = bandas_tolerancia(col[nd + 1]);
  return *tol > 0;
}

/* Lectura completa de un cuadro RGB565. Devuelve 1 si leyo un codigo valido. */
static int bandas_leer(const uint8_t *img, int w, int h, const LineaBandas *L,
                       const MuestraColor *m, int nm, float *nominal, float *tol, float *conf,
                       int *colores, int *nBandas) {
  static float perfil[BANDAS_N_PERFIL][3];
  float bandas[BANDAS_MAX][3], cuerpo[3];
  bandas_perfil(img, w, h, L, perfil);
  int n = bandas_segmentar(perfil, bandas, cuerpo);
  *nBandas = n; *conf = 0;
  if (n < 3 || n > 5) return 0;
  float cmin = 1.0f;
  for (int i = 0; i < n; i++) {
    float c; colores[i] = bandas_knn(bandas[i], m, nm, &c);
    if (c < cmin) cmin = c;
  }
  if (!bandas_decodificar(colores, n, nominal, tol)) return 0;
  *conf = cmin;
  return 1;
}

#endif
