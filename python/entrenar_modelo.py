"""
ElectroVision AI - Entrenamiento y cuantizacion int8 de la CNN (solo numpy)
===========================================================================
No necesita TensorFlow: funciona en cualquier PC con Python + numpy + pillow
(incluida una PC con "Control inteligente de aplicaciones" de Windows).

1. Carga dataset/RES, dataset/CAP, dataset/DIO, dataset/TRA (imagenes de la ESP32-CAM)
   y, si existe, dataset/NADA (zocalo vacio / pieza tapada: clase de rechazo).
2. Divide 70 % entrenamiento / 15 % validacion / 15 % prueba (estratificado).
3. Entrena una CNN compacta (4 convoluciones 3x3 + 2 densas) con aumento de datos.
4. Cuantiza a int8 (pesos) / uint8 (activaciones):  r = S (q - Z)
5. Evalua el modelo ENTERO tal como lo ejecuta la ESP32-CAM (matriz de confusion).
6. Calibra la confianza con "temperature scaling" (Guo et al., 2017) para que
   Pmax se pueda comparar con los umbrales 0.55 / 0.80 del Arduino.
7. Genera firmware/ElectroVision_ESP32CAM/modelo_cnn.h

Uso:
    python entrenar_modelo.py                      (usa ./dataset)
    python entrenar_modelo.py --datos dataset --epocas 60
"""
import argparse
import json
import os
import pathlib
import time

import sys

# No saturar la PC: numpy usa como maximo 2 nucleos (--hilos N para cambiarlo).
# Debe fijarse ANTES de importar numpy.
_hilos = sys.argv[sys.argv.index("--hilos") + 1] if "--hilos" in sys.argv[:-1] else "2"
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = _hilos

import numpy as np
from PIL import Image

CLASES_BASE = ["RES", "CAP", "DIO", "TRA"]
CLASE_RECHAZO = "NADA"          # opcional: carpeta dataset/NADA
CLASES = list(CLASES_BASE)      # se amplia con NADA si existe esa carpeta
IMG = 96
EXTENSIONES = {".png", ".jpg", ".jpeg", ".bmp"}
# (tipo, salidas, paso, pool) ; la ultima densa da los logits
def arquitectura():
    return [("conv", 8, 2, 0), ("conv", 16, 1, 1), ("conv", 32, 1, 1), ("conv", 32, 1, 1),
            ("densa", 32, 0, 0), ("densa", len(CLASES), 0, 0)]


# =============================================================================
#                                   DATOS
# =============================================================================
def imagenes_de(carpeta: pathlib.Path):
    return sorted(p for p in carpeta.glob("*") if p.suffix.lower() in EXTENSIONES)


MIN_FOTOS = 10   # una clase con menos fotos se deja fuera del modelo


def cargar_dataset(raiz: pathlib.Path):
    global CLASES
    # Solo entran las clases que tienen fotos: si no tiene capacitores, el
    # modelo se entrena con RES/DIO/TRA. El Arduino ignora lo que el modelo no
    # conoce: el ensayo electrico sigue identificando todas las piezas.
    presentes = [c for c in CLASES_BASE if len(imagenes_de(raiz / c)) >= MIN_FOTOS]
    omitidas = [c for c in CLASES_BASE if c not in presentes]
    if omitidas:
        print(f"   (sin fotos suficientes, se omiten: {', '.join(omitidas)})")
    if len(presentes) < 2:
        raise SystemExit(f"[ERROR] Se necesitan al menos 2 clases con {MIN_FOTOS}+ fotos en {raiz}")
    CLASES = presentes + ([CLASE_RECHAZO] if imagenes_de(raiz / CLASE_RECHAZO) else [])
    X, y, externa = [], [], []
    for i, c in enumerate(CLASES):
        rutas = imagenes_de(raiz / c)
        for p in rutas:
            externa.append(p.name.startswith("ext_"))   # celular o repositorio (almacen_fotos.py)
            im = Image.open(p).convert("L")
            if im.size != (IMG, IMG):
                im = im.resize((IMG, IMG), Image.BILINEAR)
            X.append(np.asarray(im, dtype=np.uint8))
            y.append(i)
        n_ext = sum(p.name.startswith("ext_") for p in rutas)
        print(f"   {c}: {len(rutas)} imagenes" + (f" ({n_ext} externas: solo para entrenar)" if n_ext else ""))
    return np.stack(X), np.array(y, dtype=np.int64), np.array(externa, dtype=bool)


def dividir(y, f_val=0.15, f_test=0.15, semilla=42, externa=None):
    """Validacion y prueba solo con fotos de la ESP32-CAM: las externas (celular,
    repositorio) van siempre a entrenamiento, porque la camara final es otra."""
    rng = np.random.default_rng(semilla)
    externa = np.zeros(len(y), bool) if externa is None else externa
    tr, va, te = list(np.flatnonzero(externa)), [], []
    for c in np.unique(y):
        idx = rng.permutation(np.where((y == c) & ~externa)[0])
        if len(idx) == 0:
            continue
        n_te = max(1, int(round(len(idx) * f_test)))
        n_va = max(1, int(round(len(idx) * f_val)))
        te += list(idx[:n_te]); va += list(idx[n_te:n_te + n_va]); tr += list(idx[n_te + n_va:])
    return np.array(tr), np.array(va), np.array(te)


def aumentar(img_u8: np.ndarray, rng) -> np.ndarray:
    """Rotacion libre, volteo, traslacion, escala, brillo, contraste y ruido."""
    im = Image.fromarray(img_u8)
    fondo = int(np.median(np.concatenate([img_u8[0], img_u8[-1], img_u8[:, 0], img_u8[:, -1]])))
    if rng.random() < 0.5:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    esc = rng.uniform(0.9, 1.1)
    if abs(esc - 1) > 0.01:
        n = int(round(IMG * esc))
        im2 = im.resize((n, n), Image.BILINEAR)
        lienzo = Image.new("L", (max(n, IMG), max(n, IMG)), fondo)
        lienzo.paste(im2, ((lienzo.size[0] - n) // 2, (lienzo.size[1] - n) // 2))
        o = (lienzo.size[0] - IMG) // 2
        im = lienzo.crop((o, o, o + IMG, o + IMG))
    im = im.rotate(rng.uniform(-180, 180), resample=Image.BILINEAR,
                   translate=(int(rng.integers(-8, 9)), int(rng.integers(-8, 9))), fillcolor=fondo)
    x = np.asarray(im, dtype=np.float32)
    m = x.mean()
    x = (x - m) * rng.uniform(0.75, 1.25) + m + rng.uniform(-25, 25)
    x += rng.normal(0, rng.uniform(0, 4), x.shape)
    return np.clip(x, 0, 255)


# =============================================================================
#                         RED NEURONAL EN NUMPY (NHWC)
# =============================================================================
def im2col(x, paso):
    """x: (N,H,W,C) -> columnas (N,Ho,Wo,3,3,C) con relleno 1."""
    N, H, W, C = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
    ho, wo = (H - 1) // paso + 1, (W - 1) // paso + 1
    v = np.lib.stride_tricks.sliding_window_view(xp, (3, 3), axis=(1, 2))  # N,H,W,C,3,3
    v = v[:, :paso * (ho - 1) + 1:paso, :paso * (wo - 1) + 1:paso]
    return v.transpose(0, 1, 2, 4, 5, 3), ho, wo                            # N,ho,wo,3,3,C


class Red:
    def __init__(self, rng):
        self.capas = []
        cin, h = 1, IMG
        for tipo, cout, paso, pool in arquitectura():
            if tipo == "conv":
                fan = 9 * cin
                W = rng.normal(0, np.sqrt(2 / fan), (3, 3, cin, cout)).astype(np.float32)
                h = (h - 1) // paso + 1
                if pool:
                    h //= 2
                self.capas.append(dict(tipo=tipo, W=W, b=np.zeros(cout, np.float32), paso=paso, pool=pool, cin=cin, cout=cout))
                cin = cout
            else:
                nin = cin * h * h if self.capas[-1]["tipo"] == "conv" else cin
                W = rng.normal(0, np.sqrt(2 / nin), (nin, cout)).astype(np.float32)
                self.capas.append(dict(tipo=tipo, W=W, b=np.zeros(cout, np.float32), cin=nin, cout=cout))
                cin, h = cout, 1
        self.adam = [dict(mW=np.zeros_like(c["W"]), vW=np.zeros_like(c["W"]), mb=np.zeros_like(c["b"]), vb=np.zeros_like(c["b"])) for c in self.capas]
        self.t = 0

    def adelante(self, x, entrenando=False, rng=None, guardar_act=False):
        """x: (N,96,96,1) en [0,1]. Devuelve logits; guarda cache para retropropagar."""
        self.cache, acts = [], []
        n_capas = len(self.capas)
        for i, c in enumerate(self.capas):
            if c["tipo"] == "conv":
                cols, ho, wo = im2col(x, c["paso"])
                N = x.shape[0]
                cflat = cols.reshape(N * ho * wo, -1)
                z = (cflat @ c["W"].reshape(-1, c["cout"]) + c["b"]).reshape(N, ho, wo, c["cout"])
                a = np.maximum(z, 0)
                ca = dict(xshape=x.shape, cflat=cflat, ho=ho, wo=wo, z=z)
                if c["pool"]:
                    N_, H_, W_, C_ = a.shape
                    r = a[:, :H_ // 2 * 2, :W_ // 2 * 2].reshape(N_, H_ // 2, 2, W_ // 2, 2, C_)
                    p = r.max(axis=(2, 4))
                    ca["mask"] = (r == p[:, :, None, :, None, :])
                    ca["ashape"] = a.shape
                    a = p
                x = a
            else:
                xin = x.reshape(x.shape[0], -1)
                ca = dict(xshape=x.shape)
                if i == n_capas - 2 and entrenando:                     # dropout antes de la densa oculta
                    ca["drop"] = (rng.random(xin.shape) > 0.4).astype(np.float32) / 0.6
                    xin = xin * ca["drop"]
                ca["xin"] = xin
                z = xin @ c["W"] + c["b"]
                ca["z"] = z
                x = np.maximum(z, 0) if i < n_capas - 1 else z
            self.cache.append(ca)
            if guardar_act:
                acts.append(x)
        return (x, acts) if guardar_act else x

    def atras(self, dlog):
        grads = [None] * len(self.capas)
        d = dlog
        for i in range(len(self.capas) - 1, -1, -1):
            c, ca = self.capas[i], self.cache[i]
            if c["tipo"] == "densa":
                if i < len(self.capas) - 1:
                    d = d * (ca["z"] > 0)
                grads[i] = (ca["xin"].T @ d, d.sum(0))
                d = d @ c["W"].T
                if "drop" in ca:
                    d = d * ca["drop"]
                d = d.reshape(ca["xshape"])
            else:
                if c["pool"]:
                    N_, H_, W_, C_ = ca["ashape"]
                    g = ca["mask"] * d[:, :, None, :, None, :]
                    da = np.zeros(ca["ashape"], np.float32)
                    da[:, :H_ // 2 * 2, :W_ // 2 * 2] = g.reshape(N_, H_ // 2 * 2, W_ // 2 * 2, C_)
                    d = da
                d = d * (ca["z"] > 0)
                N = d.shape[0]
                dflat = d.reshape(-1, c["cout"])
                grads[i] = ((ca["cflat"].T @ dflat).reshape(c["W"].shape), dflat.sum(0))
                if i == 0:
                    break
                dcols = (dflat @ c["W"].reshape(-1, c["cout"]).T).reshape(N, ca["ho"], ca["wo"], 3, 3, c["cin"])
                _, H, W, C = ca["xshape"]
                dxp = np.zeros((N, H + 2, W + 2, C), np.float32)
                s = c["paso"]
                for ky in range(3):
                    for kx in range(3):
                        dxp[:, ky:ky + s * (ca["ho"] - 1) + 1:s, kx:kx + s * (ca["wo"] - 1) + 1:s] += dcols[:, :, :, ky, kx]
                d = dxp[:, 1:-1, 1:-1]
        return grads

    def paso_adam(self, grads, lr, b1=0.9, b2=0.999, eps=1e-8, l2=1e-4):
        self.t += 1
        for c, g, st in zip(self.capas, grads, self.adam):
            gW, gb = g[0] + l2 * c["W"], g[1]
            for k, gg, p in (("W", gW, "W"), ("b", gb, "b")):
                st["m" + k] = b1 * st["m" + k] + (1 - b1) * gg
                st["v" + k] = b2 * st["v" + k] + (1 - b2) * gg * gg
                mh = st["m" + k] / (1 - b1 ** self.t)
                vh = st["v" + k] / (1 - b2 ** self.t)
                c[p] -= (lr * mh / (np.sqrt(vh) + eps)).astype(np.float32)

    def predecir(self, X_u8, lote=64):
        out = []
        for i in range(0, len(X_u8), lote):
            out.append(self.adelante(X_u8[i:i + lote, :, :, None].astype(np.float32) / 255.0))
        return np.concatenate(out)


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


# =============================================================================
#                 CUANTIZACION INT8 (identica al motor cnn_int8.h)
# =============================================================================
def percentiles_altos(red: Red, X_u8, q=99.99, lote=32):
    """Percentil q de las activaciones de cada capa, EXACTO (igual a np.percentile)
    pero procesando de a 'lote' imagenes: solo se guardan los valores mas altos
    de cada capa, asi la RAM no crece con el numero de imagenes de calibracion."""
    n, tops, tam, k = len(X_u8), None, None, None
    for i in range(0, n, lote):
        _, acts = red.adelante(X_u8[i:i + lote, :, :, None].astype(np.float32) / 255.0, guardar_act=True)
        red.cache = []
        if tops is None:
            tam = [a[0].size for a in acts]
            k = [int((1 - q / 100) * (n * t - 1)) + 3 for t in tam]
            tops = [np.empty(0, np.float32) for _ in acts]
        for j, a in enumerate(acts):
            v = np.concatenate([tops[j], a.ravel()])
            tops[j] = np.partition(v, len(v) - k[j])[len(v) - k[j]:] if len(v) > k[j] else v
    res = []
    for j, t in enumerate(tops):
        N = n * tam[j]
        pos = q / 100 * (N - 1)
        lo = int(np.floor(pos)); hi = min(lo + 1, N - 1)
        srt = np.sort(t)
        a, b = srt[len(srt) - (N - lo)], srt[len(srt) - (N - hi)]
        res.append(float(a + (pos - lo) * (b - a)))
    return res


def cuantizar(red: Red, X_cal_u8):
    """Pesos int8 simetricos por canal; activaciones uint8 con Z = 0."""
    p_altos = percentiles_altos(red, X_cal_u8)
    s_x = 1.0 / 255.0
    capas_q = []
    for i, c in enumerate(red.capas):
        ultima = i == len(red.capas) - 1
        if c["tipo"] == "conv":
            Wm = c["W"].transpose(3, 0, 1, 2).reshape(c["cout"], -1)            # [cout][ky][kx][cin]
        else:
            Wm = c["W"].T                                                       # [cout][cin]
        s_w = np.maximum(np.abs(Wm).max(1), 1e-8) / 127.0
        q_w = np.clip(np.round(Wm / s_w[:, None]), -127, 127).astype(np.int8)
        q_b = np.round(c["b"] / (s_x * s_w)).astype(np.int64).astype(np.int32)
        if ultima:
            m = (s_x * s_w).astype(np.float32)                                  # logits = acc * m
            s_y = None
        else:
            amax = p_altos[i]
            s_y = max(amax, 1e-6) / 255.0
            m = (s_x * s_w / s_y).astype(np.float32)
        capas_q.append(dict(tipo=c["tipo"], cin=c["cin"], cout=c["cout"], paso=c.get("paso", 0),
                            pool=c.get("pool", 0), relu=0 if ultima else 1, w=q_w, b=q_b, m=m))
        if s_y is not None:
            s_x = s_y
    return capas_q


def inferir_entero(capas_q, X_u8, lote=16):
    """Simulacion exacta (entera) del motor C. Devuelve acumuladores int32 de la ultima capa.
    Procesa de a 'lote' imagenes para no usar mucha RAM."""
    if len(X_u8) > lote:
        return np.concatenate([inferir_entero(capas_q, X_u8[i:i + lote], lote) for i in range(0, len(X_u8), lote)])
    x = X_u8[:, :, :, None].astype(np.int64)
    for L in capas_q:
        if L["tipo"] == "conv":
            cols, ho, wo = im2col(x, L["paso"])
            N = x.shape[0]
            acc = cols.reshape(N * ho * wo, -1) @ L["w"].astype(np.int64).T + L["b"].astype(np.int64)
            q = np.rint(acc.astype(np.float32) * L["m"]).clip(0, 255).astype(np.int64)
            x = q.reshape(N, ho, wo, L["cout"])
            if L["pool"]:
                N_, H_, W_, C_ = x.shape
                x = x[:, :H_ // 2 * 2, :W_ // 2 * 2].reshape(N_, H_ // 2, 2, W_ // 2, 2, C_).max(axis=(2, 4))
        else:
            acc = x.reshape(x.shape[0], -1) @ L["w"].astype(np.int64).T + L["b"].astype(np.int64)
            if L["relu"]:
                x = np.rint(acc.astype(np.float32) * L["m"]).clip(0, 255).astype(np.int64)
            else:
                return acc.astype(np.int32)
    raise RuntimeError("la red no termina en una capa densa")


def prob_entero(capas_q, acc):
    return softmax(acc.astype(np.float32) * capas_q[-1]["m"])


def calibrar_temperatura(logits, y):
    """Temperature scaling (Guo et al., 2017): un solo parametro T > 0 que
    minimiza la log-verosimilitud negativa en VALIDACION. No cambia la clase
    predicha (argmax), solo hace que Pmax refleje la probabilidad real de acierto."""
    def nll(T):
        p = softmax(logits / T)
        return float(-np.log(p[np.arange(len(y)), y] + 1e-12).mean())
    grilla = np.exp(np.linspace(np.log(0.25), np.log(8.0), 121))
    T = float(grilla[np.argmin([nll(t) for t in grilla])])
    return T, nll(1.0), nll(T)


def ece(p, y, bins=10):
    """Error de calibracion esperado: |exactitud - confianza| promediado por tramos de Pmax."""
    conf, pred = p.max(1), p.argmax(1)
    e = 0.0
    for a in range(bins):
        sel = (conf > a / bins) & (conf <= (a + 1) / bins)
        if sel.any():
            e += sel.mean() * abs((pred[sel] == y[sel]).mean() - conf[sel].mean())
    return float(e)


def cobertura(p, y, umbral):
    """Fraccion de piezas con Pmax >= umbral y exactitud dentro de esa fraccion."""
    sel = p.max(1) >= umbral
    exa = float((p.argmax(1)[sel] == y[sel]).mean()) if sel.any() else 0.0
    return round(float(sel.mean()), 4), round(exa, 4)


def bytes_buffer(capas_q):
    h, mayor = IMG, IMG * IMG
    for L in capas_q:
        if L["tipo"] == "conv":
            h = (h - 1) // L["paso"] + 1
            mayor = max(mayor, h * h * L["cout"])
            if L["pool"]:
                h //= 2
        else:
            mayor = max(mayor, L["cout"])
    return mayor


# =============================================================================
#                          EXPORTAR A C (modelo_cnn.h)
# =============================================================================
def arr_c(nombre, tipo, datos, por_linea=16):
    datos = np.asarray(datos).ravel()
    fmt = (lambda v: f"{float(v):.9g}f") if tipo == "float" else (lambda v: str(int(v)))
    filas = [", ".join(fmt(v) for v in datos[i:i + por_linea]) for i in range(0, len(datos), por_linea)]
    return f"static const {tipo} {nombre}[{len(datos)}] = {{\n  " + ",\n  ".join(filas) + "\n};\n"


def escribir_header(capas_q, ruta: pathlib.Path, img_prueba, acc_prueba, metricas):
    partes = [f"""// ============================================================================
//  modelo_cnn.h - GENERADO por python/entrenar_modelo.py (no editar a mano)
//  CNN cuantizada int8 | entrada {IMG}x{IMG} gris | exactitud int8 en prueba: {metricas['exactitud_int8']*100:.1f} %
//  Confianza calibrada: T = {metricas['temperatura']:.2f} (ya incluida en CNN_M de la ultima capa)
//  Entrenado: {time.strftime('%Y-%m-%d %H:%M')} | imagenes: {metricas['n_total']}
// ============================================================================
#pragma once
#include "cnn_int8.h"

#define MODELO_DISPONIBLE 1

const int MODELO_NUM_CLASES = {len(CLASES)};
const char* const MODELO_ETIQUETAS[MODELO_NUM_CLASES] = {{{", ".join(f'"{c}"' for c in CLASES)}}};
const int MODELO_ANCHO = {IMG};
const int MODELO_ALTO  = {IMG};
const int MODELO_BUFFER_BYTES = {bytes_buffer(capas_q)};

"""]
    filas = []
    for i, L in enumerate(capas_q):
        partes.append(arr_c(f"CNN_W{i}", "int8_t", L["w"]))
        partes.append(arr_c(f"CNN_B{i}", "int32_t", L["b"], 8))
        partes.append(arr_c(f"CNN_M{i}", "float", L["m"], 6))
        tipo = "CAPA_CONV3X3" if L["tipo"] == "conv" else "CAPA_DENSA"
        filas.append(f"  {{{tipo}, {L['cin']}, {L['cout']}, {L['paso']}, {L['pool']}, {L['relu']}, CNN_W{i}, CNN_B{i}, CNN_M{i}}},")
    partes.append(f"static const CapaCNN MODELO_CAPAS[] = {{\n" + "\n".join(filas) + "\n};\n")
    partes.append(f"const int MODELO_NUM_CAPAS = {len(capas_q)};\n")
    partes.append(f"static const float *const MODELO_ESCALA_LOGITS = CNN_M{len(capas_q) - 1};\n\n")
    partes.append("// Autoprueba: imagen de prueba y acumuladores esperados (la ESP32 la verifica al encender)\n")
    partes.append(arr_c("MODELO_TEST_IMG", "uint8_t", img_prueba, 32))
    partes.append(arr_c("MODELO_TEST_ACC", "int32_t", acc_prueba, 8))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("".join(partes), encoding="utf-8")


def graficar(hist, m, out: pathlib.Path, titulo):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("   (matplotlib no instalado: se omiten las graficas)")
        return
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].plot(hist["acc"], label="entrenamiento"); ax[0].plot(hist["val_acc"], label="validacion")
    ax[0].set_xlabel("epoca"); ax[0].set_ylabel("exactitud"); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[1].plot(hist["loss"], label="entrenamiento"); ax[1].plot(hist["val_loss"], label="validacion")
    ax[1].set_xlabel("epoca"); ax[1].set_ylabel("perdida"); ax[1].legend(); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(out / "curvas_entrenamiento.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.imshow(m, cmap="Blues")
    for i in range(len(CLASES)):
        for j in range(len(CLASES)):
            ax.text(j, i, m[i, j], ha="center", va="center", color="white" if m[i, j] > m.max() / 2 else "black")
    ax.set_xticks(range(len(CLASES)), CLASES); ax.set_yticks(range(len(CLASES)), CLASES)
    ax.set_xlabel("Prediccion CNN int8"); ax.set_ylabel("Clase real"); ax.set_title(titulo)
    fig.tight_layout(); fig.savefig(out / "matriz_confusion_cnn.png", dpi=160); plt.close(fig)


# =============================================================================
def main():
    aqui = pathlib.Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", default="dataset")
    ap.add_argument("--salida", default=str(aqui.parent / "firmware" / "ElectroVision_ESP32CAM" / "modelo_cnn.h"))
    ap.add_argument("--resultados", default="resultados_entrenamiento")
    ap.add_argument("--epocas", type=int, default=60)
    ap.add_argument("--lote", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--paciencia", type=int, default=15)
    ap.add_argument("--semilla", type=int, default=42)
    ap.add_argument("--hilos", type=int, default=2, help="Nucleos de CPU para numpy (por defecto 2)")
    args = ap.parse_args()

    rng = np.random.default_rng(args.semilla)
    out = pathlib.Path(args.resultados); out.mkdir(parents=True, exist_ok=True)

    print("1) Cargando imagenes")
    X, y, externa = cargar_dataset(pathlib.Path(args.datos))
    tr, va, te = dividir(y, semilla=args.semilla, externa=externa)
    sin_cam = [c for i, c in enumerate(CLASES) if not ((y == i) & ~externa).any()]
    if sin_cam:
        print(f"   [AVISO] {', '.join(sin_cam)} no tiene fotos de la ESP32-CAM: no se puede medir su exactitud real")
    pocos = [c for i, c in enumerate(CLASES) if (y == i).sum() < 100]
    if pocos:
        print(f"   [AVISO] menos de 100 fotos en {', '.join(pocos)}: las metricas seran poco confiables (meta 150-250)")
    print(f"   entrenamiento={len(tr)}  validacion={len(va)}  prueba={len(te)}")

    print("2) Entrenando CNN (numpy)")
    red = Red(rng)
    conteo = np.bincount(y[tr], minlength=len(CLASES)).astype(np.float32)
    peso_clase = (len(tr) / (len(CLASES) * np.maximum(conteo, 1))).astype(np.float32)
    hist = dict(loss=[], acc=[], val_loss=[], val_acc=[])
    mejor, mejor_pesos, sin_mejora = -1.0, None, 0
    for ep in range(1, args.epocas + 1):
        t0 = time.time()
        lr = args.lr * (0.5 * (1 + np.cos(np.pi * (ep - 1) / args.epocas)))   # coseno
        orden = rng.permutation(tr)
        perd, aciertos = 0.0, 0
        for i in range(0, len(orden), args.lote):
            idx = orden[i:i + args.lote]
            xb = np.stack([aumentar(X[k], rng) for k in idx])[:, :, :, None] / 255.0
            yb = y[idx]
            logits = red.adelante(xb.astype(np.float32), entrenando=True, rng=rng)
            p = softmax(logits)
            w = peso_clase[yb]
            perd += float(-(w * np.log(p[np.arange(len(yb)), yb] + 1e-9)).sum())
            aciertos += int((p.argmax(1) == yb).sum())
            d = p.copy(); d[np.arange(len(yb)), yb] -= 1
            d *= (w / w.sum())[:, None]
            red.paso_adam(red.atras(d.astype(np.float32)), lr)
        lv = red.predecir(X[va]); pv = softmax(lv)
        val_loss = float(-np.log(pv[np.arange(len(va)), y[va]] + 1e-9).mean())
        val_acc = float((pv.argmax(1) == y[va]).mean())
        hist["loss"].append(perd / len(tr)); hist["acc"].append(aciertos / len(tr))
        hist["val_loss"].append(val_loss); hist["val_acc"].append(val_acc)
        print(f"   epoca {ep:3d}/{args.epocas}  perdida {perd/len(tr):.3f}  exactitud {aciertos/len(tr):.3f}  "
              f"val_exactitud {val_acc:.3f}  ({time.time()-t0:.1f} s)")
        if val_acc > mejor + 1e-6 or (val_acc >= mejor and val_loss < min(hist["val_loss"][:-1] or [9e9])):
            mejor, sin_mejora = val_acc, 0
            mejor_pesos = [(c["W"].copy(), c["b"].copy()) for c in red.capas]
        else:
            sin_mejora += 1
            if sin_mejora >= args.paciencia:
                print("   parada temprana")
                break
    for c, (W, b) in zip(red.capas, mejor_pesos):
        c["W"], c["b"] = W, b

    acc_float = float((red.predecir(X[te]).argmax(1) == y[te]).mean())
    print(f"   Exactitud float32 en prueba: {acc_float:.4f}")

    print("3) Cuantizando a int8")
    cal = tr[rng.permutation(len(tr))[:min(300, len(tr))]]
    capas_q = cuantizar(red, X[cal])
    n_bytes = sum(L["w"].size + 4 * L["b"].size + 4 * L["m"].size for L in capas_q)
    print(f"   Tamano del modelo int8: {n_bytes/1024:.1f} KB | buffer de activaciones: {bytes_buffer(capas_q)} B x 2")

    print("4) Calibrando la confianza (temperature scaling sobre validacion)")
    acc_va = inferir_entero(capas_q, X[va])
    logit_va = acc_va.astype(np.float32) * capas_q[-1]["m"]
    T, nll_antes, nll_desp = calibrar_temperatura(logit_va, y[va])
    ece_antes = ece(prob_entero(capas_q, inferir_entero(capas_q, X[te])), y[te])
    capas_q[-1]["m"] = (capas_q[-1]["m"] / T).astype(np.float32)   # gratis en la ESP32
    print(f"   T = {T:.2f}  | NLL validacion {nll_antes:.3f} -> {nll_desp:.3f}")

    print("5) Evaluando el modelo ENTERO (igual que la ESP32-CAM)")
    acc_te = inferir_entero(capas_q, X[te])
    p = prob_entero(capas_q, acc_te)
    y_pred = p.argmax(1)
    m = np.zeros((len(CLASES), len(CLASES)), dtype=int)
    for a, b in zip(y[te], y_pred):
        m[a, b] += 1
    acc_int8 = float((y_pred == y[te]).mean())
    pmax = p.max(1)
    print(f"   Exactitud int8 en prueba: {acc_int8:.4f}")
    ece_desp = ece(p, y[te])
    cob55, exa55 = cobertura(p, y[te], 0.55)
    cob80, exa80 = cobertura(p, y[te], 0.80)
    print(f"   Error de calibracion (ECE): {ece_antes:.3f} -> {ece_desp:.3f}")
    print(f"   Pmax >= 0.80: {cob80*100:.0f} % de las piezas, exactitud {exa80*100:.1f} %")
    print(f"   Pmax >= 0.55: {cob55*100:.0f} % de las piezas, exactitud {exa55*100:.1f} %")
    print("   Matriz de confusion (filas = real, columnas = prediccion):")
    print("        " + " ".join(f"{c:>5}" for c in CLASES))
    for i, c in enumerate(CLASES):
        print(f"   {c:>4} " + " ".join(f"{v:5d}" for v in m[i]))

    metricas = {
        "clases": CLASES, "n_total": int(len(y)),
        "n_entrenamiento": int(len(tr)), "n_validacion": int(len(va)), "n_prueba": int(len(te)),
        "epocas_ejecutadas": len(hist["loss"]),
        "exactitud_float32": round(acc_float, 4), "exactitud_int8": round(acc_int8, 4),
        "acierto_por_clase": {c: round(float(m[i, i] / max(1, m[i].sum())), 4) for i, c in enumerate(CLASES)},
        "pmax_media": round(float(pmax.mean()), 4),
        "fraccion_pmax_bajo_0.55": round(float((pmax < 0.55).mean()), 4),
        "temperatura": round(T, 4), "ece_antes": round(ece_antes, 4), "ece_despues": round(ece_desp, 4),
        "cobertura_0.80": cob80, "exactitud_si_pmax_0.80": exa80,
        "cobertura_0.55": cob55, "exactitud_si_pmax_0.55": exa55,
        "tamano_modelo_bytes": int(n_bytes),
        "parametros": int(sum(c["W"].size + c["b"].size for c in red.capas)),
        "matriz_confusion": m.tolist(),
        "historial": [{"epoca": i + 1, "perdida": round(l, 4), "acc": round(a, 4), "val_acc": round(v, 4)}
                      for i, (l, a, v) in enumerate(zip(hist["loss"], hist["acc"], hist["val_acc"]))],
    }
    (out / "metricas.json").write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez(out / "modelo_int8.npz", **{f"{k}{i}": L[k] for i, L in enumerate(capas_q) for k in ("w", "b", "m")})
    np.savez(out / "prueba.npz", X=X[te], y=y[te], acc=acc_te)
    graficar(hist, m, out, f"CNN int8 - exactitud {acc_int8*100:.1f} %")

    print("6) Generando modelo_cnn.h para la ESP32-CAM")
    escribir_header(capas_q, pathlib.Path(args.salida), X[te[0]], acc_te[0], metricas)
    print(f"   Escrito: {args.salida}")
    print(f"   Resultados en: {out}/ (metricas.json, curvas_entrenamiento.png, matriz_confusion_cnn.png)")
    print("\nSiguiente paso: abra ElectroVision_ESP32CAM.ino en el Arduino IDE y carguelo en la ESP32-CAM.")


if __name__ == "__main__":
    main()
