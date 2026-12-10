"""
ElectroVision AI - Entrena el LECTOR DE BANDAS DE COLOR de la ESP32-CAM.

Entrada:  python/dataset_bandas/
            linea.json        linea sobre el cuerpo de la resistencia (la marca el panel)
            etiquetas.json    {"R_0001.png": {"valor": 4700, "tol": 1, "bandas": 5}, ...}
            R_0001.png ...    fotos a color (160x120) tomadas con la ESP32-CAM
Salida:   firmware/ElectroVision_ESP32CAM/modelo_colores.h
          resultados_colores/metricas_colores.json

Como aprende: en cada foto se conoce el valor de la resistencia, asi que se
sabe el color de cada banda. Se segmentan las bandas (misma logica que
bandas.h en la ESP32) y cada banda aporta una muestra (rasgo de color,
etiqueta). La ESP32 clasifica luego cada banda con k vecinos (k-NN, k = 3)
entre esas muestras. Se evalua leyendo cada foto con un modelo que NO
incluye las muestras de esa misma foto (validacion "dejando una foto fuera").

Uso:
    python entrenar_colores.py                    # entrena con dataset_bandas/
    python entrenar_colores.py --sintetico 60     # crea 60 fotos sinteticas de prueba (NO reales)
"""
import argparse
import json
import math
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
DATOS = AQUI / "dataset_bandas"
SALIDA_H = RAIZ / "firmware" / "ElectroVision_ESP32CAM" / "modelo_colores.h"
RESULTADOS = AQUI / "resultados_colores"

N_PERFIL, MAX_BANDAS, K, UMBRAL_MIN = 48, 6, 3, 0.060
MAX_MUESTRAS = 360
NOMBRES = ["negro", "marron", "rojo", "naranja", "amarillo", "verde", "azul", "violeta",
           "gris", "blanco", "oro", "plata"]
ORO, PLATA, BLANCO, NEGRO = 10, 11, 9, 0
TOL_COLOR = {1.0: 1, 2.0: 2, 0.5: 5, 0.25: 6, 0.1: 7, 5.0: ORO, 10.0: PLATA}
# Colores de referencia (RGB aproximado visto por una camara): se usan solo si
# no hay muestras aprendidas, y para las fotos sinteticas de prueba.
REFERENCIA = [(25, 25, 25), (105, 55, 25), (190, 35, 35), (230, 110, 25), (225, 205, 40),
              (35, 145, 55), (35, 75, 195), (125, 55, 175), (125, 125, 125), (230, 230, 230),
              (185, 155, 65), (175, 175, 180)]


# ----------------------------------------------------- misma logica que bandas.h
def rasgo(r, g, b):
    s = r + g + b + 1.0
    return np.array([r / s, g / s, 0.7 * (r + g + b) / (3 * 255.0)], dtype=np.float32)


def perfil(img, linea):
    """img: array alto x ancho x 3 (RGB 0-255, ya cuantizado como RGB565)."""
    h, w, _ = img.shape
    x0, y0, x1, y1, ancho = (linea[k] for k in ("x0", "y0", "x1", "y1", "ancho"))
    dx, dy = float(x1 - x0), float(y1 - y0)
    largo = math.sqrt(dx * dx + dy * dy) + 1e-6
    px, py = -dy / largo, dx / largo
    out = np.zeros((N_PERFIL, 3), np.float32)
    for i in range(N_PERFIL):
        t = (i + 0.5) / N_PERFIL
        cx, cy = x0 + t * dx, y0 + t * dy
        acc, n = np.zeros(3), 0
        for k in range(-ancho, ancho + 1):
            x, y = int(round_c(cx + k * px)), int(round_c(cy + k * py))
            if 0 <= x < w and 0 <= y < h:
                acc += img[y, x]; n += 1
        acc /= max(n, 1)
        out[i] = rasgo(*acc)
    return out


def round_c(v):          # lroundf de C: redondea .5 lejos de cero
    return math.floor(v + 0.5) if v >= 0 else -math.floor(-v + 0.5)


def segmentar(p):
    cuerpo = np.median(p, axis=0)
    d = np.sqrt(((p - cuerpo) ** 2).sum(1))
    umbral = max(UMBRAL_MIN, 3.0 * float(np.median(d)))
    bandas, i = [], 0
    while i < N_PERFIL:
        if d[i] <= umbral:
            i += 1; continue
        ini = i
        while i < N_PERFIL and d[i] > umbral:
            i += 1
        if len(bandas) >= MAX_BANDAS:
            return None
        a, b = ini, i
        if b - a >= 4:
            a, b = a + 1, b - 1
        bandas.append(p[a:b].mean(0))
    return bandas


def knn(f, X, y):
    d = ((X - f) ** 2).sum(1)
    orden = np.argsort(d, kind="stable")[:K]
    votos = np.bincount(y[orden], minlength=12)
    mejor = int(np.argmax(votos))
    if votos[y[orden[0]]] == votos[mejor]:
        mejor = int(y[orden[0]])
    return mejor, votos[mejor] / len(orden)


def decodificar(col):
    n = len(col)
    if n < 3 or n > 5:
        return None
    nd = 3 if n == 5 else 2
    if any(c > BLANCO for c in col[:nd]) or col[0] == NEGRO:
        return None
    v = 0
    for c in col[:nd]:
        v = v * 10 + c
    cm = col[nd]
    mult = 0.1 if cm == ORO else 0.01 if cm == PLATA else (10.0 ** cm if cm <= BLANCO else None)
    if mult is None:
        return None
    if n == 3:
        return v * mult, 20.0
    tol = {1: 1.0, 2: 2.0, 5: 0.5, 6: 0.25, 7: 0.1, ORO: 5.0, PLATA: 10.0}.get(col[nd + 1])
    return (v * mult, tol) if tol else None


def leer(img, linea, X, y):
    bandas = segmentar(perfil(img, linea))
    if bandas is None or not 3 <= len(bandas) <= 5:
        return None, 0.0, len(bandas or [])
    col, cmin = [], 1.0
    for b in bandas:
        c, conf = knn(b, X, y)
        col.append(c); cmin = min(cmin, conf)
    r = decodificar(col)
    return (r, cmin, len(bandas)) if r else (None, 0.0, len(bandas))


# ------------------------------------------------------------- utilidades
def colores_de(valor, tol, n):
    """Colores esperados de una resistencia de 'valor' ohm con n bandas."""
    nd = n - 2 if n >= 4 else 2
    e = math.floor(math.log10(valor)) - (nd - 1)
    dig = round(valor / 10 ** e)
    if dig >= 10 ** nd:
        dig //= 10; e += 1
    mult = {-2: PLATA, -1: ORO}.get(e, e)
    if not (isinstance(mult, int) and (mult in (ORO, PLATA) or 0 <= mult <= 9)):
        raise ValueError(f"valor {valor} no representable")
    cols = [int(c) for c in str(dig).zfill(nd)] + [mult]
    if n >= 4:
        cols.append(TOL_COLOR[float(tol)])
    return cols


def a_rgb565(img):
    """Cuantiza como lo hace la OV2640 (5-6-5 bits) para que Python y C coincidan."""
    r = (img[..., 0] >> 3).astype(np.float32) * (255 / 31)
    g = (img[..., 1] >> 2).astype(np.float32) * (255 / 63)
    b = (img[..., 2] >> 3).astype(np.float32) * (255 / 31)
    return np.stack([r, g, b], -1)


def cargar_imagen(ruta):
    from PIL import Image
    return a_rgb565(np.asarray(Image.open(ruta).convert("RGB"), dtype=np.uint8))


def referencia():
    X = np.array([rasgo(*c) for c in REFERENCIA], np.float32)
    return X, np.arange(12)


# ------------------------------------------------------------- dataset sintetico
def dibujar(valor, tol, n_b, rng):
    """Dibujo ARTIFICIAL 160x120 de una resistencia de cuerpo azul (prueba y modo demo)."""
    from PIL import Image, ImageDraw
    cols = colores_de(valor, tol, n_b)
    luz = rng.uniform(0.85, 1.15)
    im = Image.new("RGB", (160, 120), (200, 200, 190)); d = ImageDraw.Draw(im)
    d.line([(10, 60), (150, 60)], fill=(170, 170, 170), width=3)          # patas
    d.rounded_rectangle([40, 50, 120, 70], 8, fill=(70, 120, 200))         # cuerpo azul
    xs = [48, 58, 68, 78, 104] if n_b == 5 else [50, 62, 74, 102]
    for x, c in zip(xs, cols):
        d.rectangle([x, 50, x + 5, 70], fill=REFERENCIA[c])
    a = np.asarray(im, np.float32) * luz + rng.normal(0, 6, (120, 160, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def sintetico(n, rng):
    """Fotos ARTIFICIALES de resistencias de cuerpo azul (como las del usuario),
    solo para probar el programa. No sustituyen a las fotos reales."""
    DATOS.mkdir(exist_ok=True)
    linea = {"x0": 42, "y0": 60, "x1": 118, "y1": 60, "ancho": 2}
    (DATOS / "linea.json").write_text(json.dumps(linea, indent=1))
    E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
    etiquetas = {}
    for k in range(1, n + 1):
        valor = int(rng.choice(E12)) * 10 ** int(rng.integers(0, 5))
        n_b = 5 if rng.random() < 0.7 else 4
        tol = 1.0 if n_b == 5 else 5.0
        cols = colores_de(valor, tol, n_b)
        if 6 in cols[:-1]:
            cols_ok = False          # una banda azul sobre cuerpo azul: se ve igual
        else:
            cols_ok = True
        im = dibujar(valor, tol, n_b, rng)
        nombre = f"R_{k:04d}.png"
        im.save(DATOS / nombre)
        etiquetas[nombre] = {"valor": valor, "tol": tol, "bandas": n_b, "sintetico": True,
                             **({} if cols_ok else {"nota": "banda azul sobre cuerpo azul"})}
    (DATOS / "etiquetas.json").write_text(json.dumps(etiquetas, indent=1))
    print(f"Creadas {n} fotos SINTETICAS en {DATOS} (solo para probar el programa)")


# ------------------------------------------------------------- entrenamiento
def entrenar():
    if not (DATOS / "linea.json").exists() or not (DATOS / "etiquetas.json").exists():
        sys.exit(f"Falta {DATOS}/linea.json o etiquetas.json: tome las fotos de bandas en el panel (pestana Dataset)")
    linea = json.loads((DATOS / "linea.json").read_text())
    etiquetas = json.loads((DATOS / "etiquetas.json").read_text())
    print(f"1) {len(etiquetas)} fotos con etiqueta | linea ({linea['x0']},{linea['y0']})-({linea['x1']},{linea['y1']})")

    fotos, omitidas = [], []
    for nombre, et in sorted(etiquetas.items()):
        ruta = DATOS / nombre
        if not ruta.exists():
            continue
        img = cargar_imagen(ruta)
        try:
            esperado = colores_de(et["valor"], et.get("tol", 5), et.get("bandas", 4))
        except (ValueError, KeyError) as e:
            omitidas.append((nombre, str(e))); continue
        bandas = segmentar(perfil(img, et.get("linea", linea)))   # fotos externas: linea propia
        if bandas is None or len(bandas) != len(esperado):
            omitidas.append((nombre, f"se ven {0 if bandas is None else len(bandas)} bandas, se esperaban {len(esperado)}"))
            fotos.append((nombre, img, et, None)); continue
        fotos.append((nombre, img, et, list(zip(bandas, esperado))))
    utiles = [f for f in fotos if f[3]]
    print(f"2) Segmentacion correcta en {len(utiles)} de {len(fotos)} fotos")
    for nombre, motivo in omitidas[:10]:
        print(f"   - {nombre}: {motivo}")
    if len(utiles) < 3:
        sys.exit("Muy pocas fotos utiles: revise la linea (debe ir sobre el cuerpo, de la 1a banda a la de tolerancia) y la luz")

    X = np.array([b for f in utiles for b, _ in f[3]], np.float32)
    y = np.array([c for f in utiles for _, c in f[3]], np.int64)
    origen = np.array([i for i, f in enumerate(utiles) for _ in f[3]])
    print(f"3) {len(y)} muestras de color: " + ", ".join(f"{NOMBRES[c]} {int((y == c).sum())}" for c in range(12) if (y == c).any()))

    # Validacion dejando una foto fuera (lectura completa del valor)
    # (solo con fotos de la ESP32-CAM si las hay: las externas solo entrenan)
    aciertos, leidas, total, conf_ok = 0, 0, 0, []
    hay_cam = any(et.get("origen", "camara") == "camara" for _, _, et, _ in utiles)
    for i, (nombre, img, et, _) in enumerate(utiles):
        if hay_cam and et.get("origen", "camara") != "camara":
            continue
        m = origen != i
        if m.sum() < 3:
            continue
        r, conf, _ = leer(img, et.get("linea", linea), X[m], y[m])
        total += 1
        if r and conf >= 0.66:
            leidas += 1
            ok = abs(r[0] - et["valor"]) / et["valor"] < 1e-3 and abs(r[1] - et.get("tol", 5)) < 1e-6
            aciertos += ok
    exact = aciertos / leidas if leidas else 0.0
    cobertura = leidas / total if total else 0.0
    print(f"4) Validacion (dejando una foto fuera): lee {leidas}/{total} ({cobertura:.0%}) y acierta {aciertos}/{leidas} ({exact:.0%})")

    # Muestras para la ESP32: balanceadas por color, a lo sumo MAX_MUESTRAS
    rng = np.random.default_rng(0)
    por_color = max(3, MAX_MUESTRAS // max(1, len(set(y.tolist()))))
    elegidas = []
    for c in sorted(set(y.tolist())):
        idx = np.flatnonzero(y == c)
        elegidas += list(rng.choice(idx, min(len(idx), por_color), replace=False))
    elegidas = sorted(elegidas)
    escribir_h(linea, X[elegidas], y[elegidas], exact, cobertura, len(utiles))
    RESULTADOS.mkdir(exist_ok=True)
    sinteticas = any(et.get("sintetico") for _, _, et, _ in fotos)
    (RESULTADOS / "metricas_colores.json").write_text(json.dumps({
        "fotos": len(fotos), "fotos_utiles": len(utiles), "muestras": len(elegidas),
        "cobertura": cobertura, "exactitud_valor": exact, "sinteticas": sinteticas,
        "evaluado_con": "camara" if hay_cam else "externas"}, indent=1))
    if not hay_cam:
        print("   AVISO: no hay fotos de la ESP32-CAM; la validacion uso fotos externas y no representa a la camara real.")
    if sinteticas:
        print("   AVISO: el dataset es SINTETICO; estas metricas NO son resultados reales.")
    print(f"5) Escrito {SALIDA_H}")


def escribir_h(linea, X, y, exact, cobertura, n_fotos):
    filas = ",\n".join(f"  {{{{{a:.5f}f, {b:.5f}f, {c:.5f}f}}, {int(e)}}}" for (a, b, c), e in zip(X, y))
    SALIDA_H.write_text(f"""// Generado por python/entrenar_colores.py - NO editar a mano.
// Lector de bandas: {len(y)} muestras de color de {n_fotos} fotos.
// Validacion (dejando una foto fuera): lee {cobertura:.0%} de las fotos y acierta {exact:.0%} de las leidas.
#pragma once
#include "bandas.h"
#define MODELO_COLORES_DISPONIBLE 1
static const LineaBandas LINEA_BANDAS = {{{linea['x0']}, {linea['y0']}, {linea['x1']}, {linea['y1']}, {linea['ancho']}}};
static const int N_MUESTRAS_COLOR = {len(y)};
static const MuestraColor MUESTRAS_COLOR[{len(y)}] = {{
{filas}
}};
""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sintetico", type=int, metavar="N", help="crea N fotos sinteticas de prueba y sale")
    ap.add_argument("--datos", help="carpeta del dataset (por defecto python/dataset_bandas)")
    ap.add_argument("--salida", help="archivo .h de salida (por defecto el del firmware)")
    a = ap.parse_args()
    global DATOS, SALIDA_H, RESULTADOS
    if a.datos:
        DATOS = pathlib.Path(a.datos); RESULTADOS = DATOS / "resultados"
    if a.salida:
        SALIDA_H = pathlib.Path(a.salida)
    if a.sintetico:
        sintetico(a.sintetico, np.random.default_rng(1)); return
    entrenar()


if __name__ == "__main__":
    main()
