// ============================================================================
//  modelo_cnn.h - MARCADOR (todavia no hay modelo entrenado)
//  Este archivo se REEMPLAZA automaticamente al ejecutar:
//      python python/entrenar_modelo.py
//  Mientras tanto la ESP32-CAM funciona en "modo prueba de conexion":
//  responde al Arduino con confianza 0.50 (el sistema muestra NO CONCLUYENTE).
// ============================================================================
#pragma once
#include "cnn_int8.h"

#define MODELO_DISPONIBLE 0

const int MODELO_NUM_CLASES = 4;
const char* const MODELO_ETIQUETAS[MODELO_NUM_CLASES] = {"RES", "CAP", "DIO", "TRA"};
const int MODELO_ANCHO = 96;
const int MODELO_ALTO  = 96;
