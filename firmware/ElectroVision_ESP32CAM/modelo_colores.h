// Modelo de colores POR DEFECTO (sin entrenar): un color de referencia por banda.
// Con este archivo la ESP32 lee bandas con confianza baja (1/3) y el Arduino
// NO usa la lectura. Ejecute python/entrenar_colores.py con fotos de sus
// resistencias para reemplazarlo.
#pragma once
#include "bandas.h"
#define MODELO_COLORES_DISPONIBLE 0
static const LineaBandas LINEA_BANDAS = {40, 60, 120, 60, 2};
static const int N_MUESTRAS_COLOR = 12;
static const MuestraColor MUESTRAS_COLOR[12] = {
  {{0.32895f, 0.32895f, 0.06863f}, 0},
  {{0.56452f, 0.29570f, 0.16928f}, 1},
  {{0.72797f, 0.13410f, 0.23791f}, 2},
  {{0.62842f, 0.30055f, 0.33399f}, 3},
  {{0.47771f, 0.43524f, 0.43007f}, 4},
  {{0.14831f, 0.61441f, 0.21503f}, 5},
  {{0.11438f, 0.24510f, 0.27908f}, 6},
  {{0.35112f, 0.15449f, 0.32484f}, 7},
  {{0.33245f, 0.33245f, 0.34314f}, 8},
  {{0.33285f, 0.33285f, 0.63137f}, 9},
  {{0.45567f, 0.38177f, 0.37059f}, 10},
  {{0.32957f, 0.32957f, 0.48497f}, 11}
};
