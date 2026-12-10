# -*- coding: utf-8 -*-
"""Diagramas de cableado paso a paso para INSTALACION.md (ElectroVision AI).
Unidad = 0.1 pulgada (paso de la protoboard). Uso: python diagramas.py <carpeta_salida>"""
import sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

FILAS = "abcdefghij"
Y_FILA = {"a": 12, "b": 11, "c": 10, "d": 9, "e": 8, "f": 5, "g": 4, "h": 3, "i": 2, "j": 1}
Y_RAIL = {"+": -1.2, "-": -2.2}           # rieles inferiores (los que se usan)
Y_RAIL_SUP = {"+": 15.2, "-": 14.2}       # rieles superiores (no se usan)
NCOL = 63

def hoyo(ref):
    """'e24' -> (x, y);  '+12' / '-40' -> riel inferior."""
    if ref[0] in "+-":
        return float(ref[1:]), Y_RAIL[ref[0]]
    return float(ref[1:]), float(Y_FILA[ref[0]])

# ---------- Arduino Uno (digital arriba, USB a la izquierda) ----------
AX0, AY0, AW, AH = 2, -28, 28, 21
PIN = {}
sup = ["SCL", "SDA", "AREF", "GND·", "13", "12", "11", "10", "9", "8"]
for i, n in enumerate(sup):
    PIN[n] = (AX0 + 9.5 + i, AY0 + AH - 1.2)
for i, n in enumerate(["7", "6", "5", "4", "3", "2", "1", "0"]):
    PIN[n] = (AX0 + 20 + i, AY0 + AH - 1.2)
inf = ["--", "IOREF", "RESET", "3.3V", "5V", "GND", "GND2", "Vin"]
for i, n in enumerate(inf):
    PIN[n] = (AX0 + 10 + i, AY0 + 1.2)
for i, n in enumerate(["A0", "A1", "A2", "A3", "A4", "A5"]):
    PIN[n] = (AX0 + 19.5 + i, AY0 + 1.2)

# ---------- ESP32-CAM (vista de los pines) ----------
EX0, EY0 = 47, -27
ESP_IZQ = ["5V", "GND", "IO12", "IO13", "IO15", "IO14", "IO2", "IO4"]
ESP_DER = ["3V3", "IO16", "IO0", "GND ", "VCC", "U0R", "U0T", "GND  "]
EPIN = {}
for i, n in enumerate(ESP_IZQ):
    EPIN[n] = (EX0 + 1.5, EY0 + 17 - 2 * i)
for i, n in enumerate(ESP_DER):
    EPIN[n] = (EX0 + 9.5, EY0 + 17 - 2 * i)

# ---------- OLED y servo ----------
OPIN = {n: (35 + 2 * i, -9.5) for i, n in enumerate(["GND", "VCC", "SCL", "SDA"])}
SPIN = {n: (36 + 2 * i, -25.5) for i, n in enumerate(["marrón", "rojo", "naranja"])}

COL = {"5V": "#d62728", "GND": "#222222", "RL": "#1f77b4", "RH": "#2ca02c", "AN": "#9467bd",
       "SKT": "#e377c2", "OLED": "#17becf", "SRV": "#ff7f0e", "BUZ": "#8c564b", "BTN": "#bcbd22",
       "UART": "#ff7f0e", "UART2": "#1f77b4", "PROG": "#e6007e"}
GRIS = "#c9c9c9"

# ======================= Definición del circuito ===========================
# Cada elemento: dict(tipo, paso, ...). paso = número de figura en la que aparece.
EL = []
def cable(paso, pts, color, et=None, desde=None, hasta=None, ancho=2.6):
    EL.append(dict(t="cable", paso=paso, pts=pts, color=color, et=et, desde=desde, hasta=hasta, ancho=ancho))
def resis(paso, a, b, valor, bandas):
    EL.append(dict(t="res", paso=paso, a=a, b=b, valor=valor, bandas=bandas))
def puente(paso, a, b, color):
    EL.append(dict(t="cable", paso=paso, pts=[hoyo(a), hoyo(b)], color=color, et=None, desde=a, hasta=b, ancho=3))

def ruta_inf(pin, destino, carril):
    """Cable desde un pin del conector inferior del Arduino: baja, rodea por la derecha y sube."""
    x0, y0 = PIN[pin]
    xd, yd = destino
    yb = AY0 - 1.5 - 0.8 * carril
    xr = AX0 - 2.6 - 0.8 * carril
    return [(x0, y0), (x0, yb), (xr, yb), (xr, -4.5 - 0.0 * carril), (xd, -4.5), (xd, yd)] if False else \
           [(x0, y0), (x0, yb), (xr, yb), (xr, -4.2 - 0.35 * carril), (xd, -4.2 - 0.35 * carril), (xd, yd)]

def ruta_sup(pin, destino, nivel):
    x0, y0 = PIN[pin]
    xd, yd = destino
    ym = -4.0 - 0.45 * nivel
    return [(x0, y0), (x0, ym), (xd, ym), (xd, yd)]

M1K = ["#8B4513", "#000000", "#ff0000"]       # 1 kΩ  marrón-negro-rojo
M470K = ["#ffd700", "#8a2be2", "#ffd700"]     # 470 kΩ amarillo-violeta-amarillo
M2K = ["#ff0000", "#000000", "#ff0000"]       # 2 kΩ  rojo-negro-rojo

# Paso 1: alimentación
cable(1, ruta_inf("5V", hoyo("+40"), 0), COL["5V"], "5V → riel rojo (+)")
cable(1, ruta_inf("GND", hoyo("-38"), 1), COL["GND"], "GND → riel azul (−)")

# Pasos 2-4: los 3 terminales
TERM = [  # (paso, columna del nodo, pinRL, pinRH, pinA, nombre, niveles de los cables RL/RH)
    (2, 8, "4", "5", "A0", "T1", (0.0, 0.6)),
    (3, 13, "6", "7", "A1", "T2", (1.2, 1.7)),
    (4, 18, "10", "11", "A2", "T3", (2.7, 3.2)),
]
# Circuito con el MINIMO de cables: la mitad de arriba de la columna N ES el
# nodo del terminal (5 agujeros unidos por dentro), sin puentes:
#   aN = zocalo (la pieza) · bN = cable del pin A · cN = pata de la 1 kOhm
#   dN = pata de la 470 kOhm, que cruza el canal hasta gN · el pin RH llega a jN
#   la 1 kOhm va de c(N-4) a cN y su pin llega a a(N-4)
for k, (p, n, prl, prh, pa, nom, (nv_rl, nv_rh)) in enumerate(TERM):
    resis(p, f"c{n - 4}", f"c{n}", "1 kΩ", M1K)
    resis(p, f"d{n}", f"g{n}", "470 kΩ", M470K)
    cable(p, ruta_sup(prl, hoyo(f"a{n - 4}"), nv_rl), COL["RL"], f"pin {prl}")
    cable(p, ruta_sup(prh, hoyo(f"j{n}"), nv_rh), COL["RH"], f"pin {prh}")
    ri = ruta_inf(pa, hoyo(f"b{n}"), 2 + k)
    # sube entre columnas (x = N - 1.5) para no tapar la 470 kOhm vertical
    cable(p, ri[:-2] + [(n - 1.5, ri[-2][1]), (n - 1.5, 11), hoyo(f"b{n}")], COL["AN"], pa)
    EL.append(dict(t="zocalo", paso=p, col=n, nombre=nom))

# Paso 5: OLED
cable(5, [OPIN["GND"], (35, -6.5), (35, -2.2)], COL["GND"])
cable(5, [OPIN["VCC"], (37, -6.5), (37, -1.2)], COL["5V"])
cable(5, [OPIN["SCL"], (39, -11.5), (AX0 + AW + 6.0, -11.5), (AX0 + AW + 6.0, AY0 - 6.0), (PIN["A5"][0], AY0 - 6.0), PIN["A5"]], COL["OLED"], "SCL → A5")
cable(5, [OPIN["SDA"], (41, -12.3), (AX0 + AW + 6.6, -12.3), (AX0 + AW + 6.6, AY0 - 6.6), (PIN["A4"][0], AY0 - 6.6), PIN["A4"]], "#0b6e99", "SDA → A4")

# Paso 6: servo, buzzer, botón
cable(6, [SPIN["marrón"], (36, -20), (33.5, -20), (33.5, -2.2), (33, -2.2)], COL["GND"])
cable(6, [SPIN["rojo"], (38, -19.2), (34.2, -19.2), (34.2, -1.2), (34, -1.2)], COL["5V"])
cable(6, [SPIN["naranja"], (40, -18.4), (31.8, -18.4), (31.8, -5.6), (PIN["9"][0], -5.6), PIN["9"]], COL["SRV"], "pin 9")
for _e in EL[-3:]:
    _e["var"] = "servo"
# Indicador de 3 LEDs (opción recomendada): ánodo en la fila f, cátodo al lado, 330 Ω del cátodo (fila j) al riel −
LEDS = [  # (pin, ruta, col_anodo, color, nombre)
    ("13", [PIN["13"], (PIN["13"][0], -5.6), (20, -5.6), (20, 4)], 20, "#d62728", "rojo"),
    ("9", [PIN["9"], (PIN["9"][0], -6.0), (30, -6.0), (30, 4)], 30, "#2ca02c", "verde"),
    ("A3", [PIN["A3"], (PIN["A3"][0], AY0 - 1.3), (32.6, AY0 - 1.3), (32.6, -3.0), (39, -3.0), (39, 4)], 39, "#e0b000", "amarillo"),
]
M330 = ["#ff7f0e", "#ff7f0e", "#8B4513"]      # 330 Ω naranja-naranja-marrón
for pin, ruta, ca, colr, nom in LEDS:
    cable(6, ruta, colr, f"pin {pin}")
    EL[-1]["var"] = "led"
    EL.append(dict(t="led", paso=6, a=ca, k=ca + 1, color=colr, nombre=nom, var="led"))
EL.append(dict(t="buzzer", paso=6, a="h33", b="h36"))
cable(6, ruta_sup("8", hoyo("j33"), 2.2), COL["BUZ"], "pin 8")
puente(6, "j36", "-36", COL["GND"])
# El boton es opcional (la deteccion automatica inspecciona al insertar la
# pieza): no se dibuja en el circuito recomendado para ahorrar 2 cables.
EL.append(dict(t="boton", paso=6, cols=(43, 45), var="boton"))
cable(6, [PIN["12"], (PIN["12"][0], -5.0), (42.2, -5.0), (42.2, 13.4), (43, 13.4), hoyo("a43")], COL["BTN"], "pin 12")
EL[-1]["var"] = "boton"
puente(6, "j45", "-45", COL["GND"])
EL[-1]["var"] = "boton"

# Paso 7: ESP32-CAM (modo USO)
cable(7, [EPIN["5V"], (EX0 - 1.5, EPIN["5V"][1]), (EX0 - 1.5, -1.2), (52, -1.2)], COL["5V"], "5V ← riel +")
cable(7, [EPIN["GND"], (EX0 - 0.8, EPIN["GND"][1]), (EX0 - 0.8, -2.2), (53, -2.2)], COL["GND"], "GND → riel −")
cable(7, [EPIN["IO14"], (EX0 - 2.4, EPIN["IO14"][1]), (EX0 - 2.4, -6.3), (PIN["2"][0], -6.3), PIN["2"]], COL["UART"], "IO14 → pin 2")
# Divisor 1k/2k y cable de vuelta pin 3 -> IO15: OPCIONALES. Con MODO_CONTINUO
# la ESP32-CAM envia su clasificacion sola y basta el cable IO14 -> pin 2.
_n0 = len(EL)
resis(7, "h50", "h54", "1 kΩ", M1K)
resis(7, "i54", "i58", "2 kΩ", M2K)
cable(7, [PIN["3"], (PIN["3"][0], -7.0), (50, -7.0), hoyo("j50")], COL["UART2"], "pin 3")
puente(7, "j58", "-58", COL["GND"])
cable(7, [EPIN["IO15"], (EX0 - 3.2, EPIN["IO15"][1]), (EX0 - 3.2, -3.6), (54, -3.6), hoyo("g54")], "#6a3d9a", "IO15 ← g54")
for _e in EL[_n0:]:
    _e["var"] = "divisor"
EL.append(dict(t="cap", paso=7, x=60))

# Paso 8: cables del MODO PROGRAMAR / FOTOS (se quitan después)
cable(8, [PIN["RESET"], (PIN["RESET"][0], AY0 - 2.0), (AX0 - 1.2, AY0 - 2.0), (AX0 - 1.2, -3.2), (61, -3.2), (61, -2.2)], COL["PROG"], "RESET → riel −")
cable(8, [PIN["0"], (PIN["0"][0], -5.3), (EX0 + 13.5, -5.3), (EX0 + 13.5, EPIN["U0R"][1]), EPIN["U0R"]], COL["PROG"], "pin 0 → U0R")
cable(8, [PIN["1"], (PIN["1"][0], -4.7), (EX0 + 14.3, -4.7), (EX0 + 14.3, EPIN["U0T"][1]), EPIN["U0T"]], "#b8005c", "pin 1 → U0T")
EL.append(dict(t="io0", paso=8))

# ======================= Dibujo ===========================
def dibujar_protoboard(ax):
    ax.add_patch(FancyBboxPatch((-0.5, -3.4), NCOL + 2, 19.9, boxstyle="round,pad=0.2", fc="#f7f4ec", ec="#b9b2a0", lw=1.2, zorder=0))
    ax.add_patch(Rectangle((0, 6.1), NCOL + 1, 1.8, fc="#e8e3d6", ec="none", zorder=0))
    for lado, ys in (("inf", Y_RAIL), ("sup", Y_RAIL_SUP)):
        for sig, y in ys.items():
            c = "#d62728" if sig == "+" else "#1f77b4"
            alfa = 1 if lado == "inf" else 0.35
            ax.plot([0.5, NCOL + 0.5], [y + 0.5, y + 0.5], color=c, lw=1.4, alpha=alfa, zorder=1)
            for col in range(1, NCOL + 1):
                if (col - 1) % 6 == 5:
                    continue
                ax.add_patch(Rectangle((col - 0.18, y - 0.18), 0.36, 0.36, fc="#555" if lado == "inf" else "#bbb", ec="none", zorder=1))
            ax.text(-1.2, y, sig if sig == "+" else "−", ha="center", va="center", fontsize=11, color=c, weight="bold", alpha=alfa)
    ax.text(NCOL + 1.6, 14.7, "rieles de arriba:\nno se usan", fontsize=7, color="#999", va="center")
    ax.text(NCOL + 1.6, -1.7, "riel rojo  (+) = 5 V\nriel azul (−) = GND", fontsize=7.5, color="#333", va="center")
    for f, y in Y_FILA.items():
        ax.text(-1.0, y, f, ha="center", va="center", fontsize=8, color="#555")
        for col in range(1, NCOL + 1):
            ax.add_patch(Rectangle((col - 0.18, y - 0.18), 0.36, 0.36, fc="#555", ec="none", zorder=1))
    for col in (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60):
        ax.text(col, 13.0, str(col), ha="center", va="center", fontsize=7, color="#555")
        ax.text(col, 0.05, str(col), ha="center", va="center", fontsize=7, color="#555")

def dibujar_arduino(ax, resaltar=()):
    ax.add_patch(FancyBboxPatch((AX0, AY0), AW, AH, boxstyle="round,pad=0.3", fc="#0f7c8c", ec="#08515c", lw=1.5, zorder=2))
    ax.add_patch(Rectangle((AX0 - 1.5, AY0 + 12), 5, 5, fc="#b7b7b7", ec="#666", zorder=3))
    ax.text(AX0 + 1, AY0 + 14.5, "USB", fontsize=7, ha="center", va="center", zorder=4)
    ax.add_patch(Rectangle((AX0 - 0.8, AY0 + 2), 3.5, 4, fc="#222", ec="#000", zorder=3))
    ax.text(AX0 + 14, AY0 + 10.5, "ARDUINO UNO", color="white", fontsize=13, weight="bold", ha="center", zorder=4)
    ax.text(AX0 + 14, AY0 + 8.5, "(visto desde arriba)", color="#d8f3f6", fontsize=8, ha="center", zorder=4)
    for n, (x, y) in PIN.items():
        if n == "--":
            continue
        on = n in resaltar
        ax.add_patch(Rectangle((x - 0.42, y - 0.42), 0.84, 0.84, fc="#ffd400" if on else "#111", ec="#000", lw=0.5, zorder=4))
        et = n.replace("·", "").replace("GND2", "GND")
        arriba = y > AY0 + AH / 2
        ax.text(x, y + (-1.3 if arriba else 1.3), et, fontsize=6.3 if len(et) > 2 else 7, rotation=90 if len(et) > 2 else 0,
                ha="center", va="top" if arriba else "bottom", color="#ffd400" if on else "white", zorder=4,
                weight="bold" if on else "normal")
    ax.text(AX0 + 23.5, AY0 + AH - 4.6, "DIGITAL", color="white", fontsize=7, ha="center", zorder=4)
    ax.text(AX0 + 14, AY0 + 4.6, "POWER", color="white", fontsize=7, ha="center", zorder=4)
    ax.text(AX0 + 22, AY0 + 4.6, "ANALOG IN", color="white", fontsize=7, ha="center", zorder=4)

def dibujar_esp32(ax, resaltar=()):
    ax.add_patch(FancyBboxPatch((EX0, EY0), 11, 19, boxstyle="round,pad=0.3", fc="#1b1b1b", ec="#000", zorder=2))
    ax.text(EX0 + 5.5, EY0 + 20.3, "ESP32-CAM", fontsize=11, weight="bold", ha="center")
    ax.text(EX0 + 5.5, EY0 - 1.6, "(lado de los pines; la cámara\nqueda en el soporte, mirando al zócalo)", fontsize=6.5, ha="center", va="top", color="#444")
    for n, (x, y) in EPIN.items():
        on = n in resaltar
        ax.add_patch(Rectangle((x - 0.45, y - 0.45), 0.9, 0.9, fc="#ffd400" if on else "#c0c0c0", ec="#000", lw=0.5, zorder=4))
        izq = x < EX0 + 5
        ax.text(x + (1.0 if izq else -1.0), y, n.strip(), fontsize=7, ha="left" if izq else "right", va="center",
                color="#ffd400" if on else "white", zorder=4, weight="bold" if on else "normal")

def dibujar_oled(ax, on):
    ax.add_patch(FancyBboxPatch((33.5, -16.5), 10, 6.2, boxstyle="round,pad=0.2", fc="#1d1d3a" if on else "#eee", ec="#000", zorder=2))
    ax.add_patch(Rectangle((34.5, -15.8), 8, 4.0, fc="#0a0a14" if on else "#ddd", ec="#444", zorder=3))
    ax.text(38.5, -13.8, "OLED", color="#7fd3ff" if on else "#999", fontsize=9, ha="center", va="center", zorder=4)
    for n, (x, y) in OPIN.items():
        ax.add_patch(Rectangle((x - 0.4, y - 0.4), 0.8, 0.8, fc="#ffd400" if on else "#aaa", ec="#000", zorder=4))
        ax.text(x, y - 1.0, n, fontsize=6, ha="center", va="top", color="white" if on else "#999", zorder=4)

def dibujar_servo(ax, on):
    ax.add_patch(FancyBboxPatch((35, -30.5), 7, 3.6, boxstyle="round,pad=0.2", fc="#2a5db0" if on else "#eee", ec="#000", zorder=2))
    ax.text(38.5, -28.7, "SERVO SG90", color="white" if on else "#999", fontsize=7, ha="center", va="center", zorder=3)
    for n, (x, y) in SPIN.items():
        c = {"marrón": "#6b3a1e", "rojo": "#d62728", "naranja": "#ff7f0e"}[n]
        ax.plot([x, x], [y, -26.9], color=c if on else "#ccc", lw=3, zorder=2)
        ax.add_patch(Rectangle((x - 0.4, y - 0.4), 0.8, 0.8, fc="#222" if on else "#ccc", zorder=3))

def dibujar_resistencia(ax, a, b, valor, bandas, on):
    (x1, y1), (x2, y2) = hoyo(a), hoyo(b)
    c = "#999" if not on else "#444"
    ax.plot([x1, x2], [y1, y2], color=c, lw=1.6, zorder=5)
    xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
    vertical = abs(x1 - x2) < 1e-6
    if vertical:   # cruza el canal: cuerpo vertical
        ax.add_patch(FancyBboxPatch((xm - 0.38, ym - 1.3), 0.76, 2.6, boxstyle="round,pad=0.08", fc="#e9d3a7" if on else "#eee", ec=c, zorder=6))
        for i, bc in enumerate(bandas + ["#c9a227"]):
            ax.add_patch(Rectangle((xm - 0.38, ym + 0.73 - i * 0.5), 0.76, 0.22, fc=bc if on else "#ddd", ec="none", zorder=7))
    else:
        ax.add_patch(FancyBboxPatch((xm - 1.3, ym - 0.38), 2.6, 0.76, boxstyle="round,pad=0.08", fc="#e9d3a7" if on else "#eee", ec=c, zorder=6))
        for i, bc in enumerate(bandas + ["#c9a227"]):
            ax.add_patch(Rectangle((xm - 0.95 + i * 0.5, ym - 0.38), 0.22, 0.76, fc=bc if on else "#ddd", ec="none", zorder=7))
    if on:
        if vertical:
            ax.text(xm + 0.6, ym, valor, fontsize=6.5, ha="left", va="center", zorder=12,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        else:
            ax.text(min(x1, x2) + 0.5, ym + 0.55, valor, fontsize=6.5, ha="left", va="bottom", zorder=12,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for x, y in ((x1, y1), (x2, y2)):
        ax.add_patch(Circle((x, y), 0.25, fc=c, zorder=6))

def dibujar_cable(ax, e, on):
    xs, ys = zip(*e["pts"])
    ax.plot(xs, ys, color=e["color"] if on else GRIS, lw=e["ancho"] if on else 1.6, solid_capstyle="round",
            solid_joinstyle="round", zorder=9 if on else 3, alpha=1 if on else 0.9)
    for x, y in (e["pts"][0], e["pts"][-1]):
        ax.add_patch(Circle((x, y), 0.3, fc=e["color"] if on else GRIS, ec="black" if on else "none", lw=0.6, zorder=10 if on else 3))

def dibujar_extra(ax, e, on):
    if e["t"] == "zocalo":
        x = e["col"]
        ax.add_patch(Circle((x, 12), 0.55, fc="none", ec=COL["SKT"] if on else "#bbb", lw=2.5, zorder=11))
        ax.text(x, 13.1, e["nombre"], fontsize=9, weight="bold", ha="center", va="center", zorder=12,
                color=COL["SKT"] if on else "#999")
    elif e["t"] == "buzzer":
        (x1, y1), (x2, _) = hoyo(e["a"]), hoyo(e["b"])
        xm = (x1 + x2) / 2
        ax.add_patch(Circle((xm, y1 + 0.3), 2.0, fc="#151515" if on else "#e5e5e5", ec="#000", zorder=6))
        ax.text(xm, y1 + 0.3, "BUZZER", color="white" if on else "#aaa", fontsize=5.5, ha="center", va="center", zorder=7)
        ax.text(x1 - 0.2, y1 + 2.5, "+", fontsize=11, weight="bold", color="#d62728" if on else "#bbb", ha="center", zorder=7)
        for x in (x1, x2):
            ax.add_patch(Circle((x, y1), 0.28, fc="#999", zorder=8))
    elif e["t"] == "boton":
        c1, c2 = e["cols"]
        ax.add_patch(Rectangle((c1 - 0.6, 4.4), c2 - c1 + 1.2, 4.2, fc="#333" if on else "#e5e5e5", ec="#000", zorder=6))
        ax.add_patch(Circle(((c1 + c2) / 2, 6.5), 0.9, fc="#d62728" if on else "#ddd", ec="#000", zorder=7))
        for x in (c1, c2):
            for y in (8, 5):
                ax.add_patch(Circle((x, y), 0.28, fc="#999", zorder=8))
        if on:
            ax.text(c2 + 1.0, 6.5, "botón\n(cruza el canal)", fontsize=6.5, va="center")
    elif e["t"] == "led":
        a, k = e["a"], e["k"]
        cc = e["color"] if on else "#e5e5e5"
        ax.plot([a, a], [5, 6.3], color="#888", lw=1.2, zorder=5)
        ax.plot([k, k], [5, 6.3], color="#888", lw=1.2, zorder=5)
        ax.add_patch(Circle((a + 0.5, 6.9), 0.95, fc=cc, ec="#000", lw=0.8, zorder=7))
        for x, y in ((a, 5), (k, 5)):
            ax.add_patch(Circle((x, y), 0.26, fc="#999", zorder=8))
        # 330 Ω vertical de j(k) al riel −
        c2 = "#444" if on else "#bbb"
        ax.plot([k, k], [1, -2.2], color=c2, lw=1.5, zorder=5)
        ax.add_patch(FancyBboxPatch((k - 0.32, -0.95), 0.64, 1.6, boxstyle="round,pad=0.05", fc="#e9d3a7" if on else "#eee", ec=c2, zorder=6))
        for i, bc in enumerate(M330):
            ax.add_patch(Rectangle((k - 0.32, 0.3 - i * 0.4), 0.64, 0.17, fc=bc if on else "#ddd", ec="none", zorder=7))
        for x, y in ((k, 1), (k, -2.2)):
            ax.add_patch(Circle((x, y), 0.25, fc=c2, zorder=8))
        if on:
            ax.text(a + 0.5, 8.3, "LED " + e["nombre"], fontsize=6.5, ha="center", va="bottom", zorder=12, weight="bold",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    elif e["t"] == "cap":
        x = e["x"]
        ax.plot([x, x], [-1.2, 1.6], color="#666", lw=1.2, zorder=5)
        ax.plot([x + 1, x + 1], [-2.2, 1.6], color="#666", lw=1.2, zorder=5)
        ax.add_patch(FancyBboxPatch((x - 0.6, 1.6), 2.2, 3.6, boxstyle="round,pad=0.1", fc="#1f3a93" if on else "#e5e5e5", ec="#000", zorder=6))
        ax.add_patch(Rectangle((x + 1.0, 1.6), 0.5, 3.6, fc="#cfd8ff" if on else "#eee", zorder=7))
        ax.text(x + 0.4, 3.4, "470µF", color="white" if on else "#aaa", fontsize=5, rotation=90, ha="center", va="center", zorder=8)
        if on:
            ax.text(x + 2.2, 4.2, "pata larga → riel +\nfranja (−) → riel −", fontsize=6.3, va="center")
    elif e["t"] == "io0":
        x1, y1 = EPIN["IO0"]; x2, y2 = EPIN["GND "]
        ax.plot([x1 + 0.5, x1 + 1.3, x2 + 1.3, x2 + 0.5], [y1, y1, y2, y2], color=COL["PROG"] if on else GRIS, lw=3, zorder=9)
        if on:
            ax.text(x1 + 6.5, (y1 + y2) / 2 + 2.5, "puente IO0–GND\n(solo al PROGRAMAR)", fontsize=6.5, ha="left", va="center",
                    color=COL["PROG"], weight="bold", zorder=10,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=COL["PROG"]))

def figura(paso_max, resaltar_paso, titulo, nombre, notas=(), mostrar_oled=None, mostrar_servo=None, var="led"):
    fig, ax = plt.subplots(figsize=(17, 11.5), dpi=100)
    ax.set_xlim(-8, NCOL + 12)
    ax.set_ylim(AY0 - 12.5, 17.5)
    ax.set_aspect("equal")
    ax.axis("off")
    dibujar_protoboard(ax)
    pines_ard, pines_esp = set(), set()
    usados = [e for e in EL if e["paso"] <= paso_max and e.get("var", var) == var]
    for e in usados:
        on = e["paso"] == resaltar_paso if resaltar_paso is not None else True
        if e["t"] == "cable" and on:
            for p in (e["pts"][0], e["pts"][-1]):
                for n, q in PIN.items():
                    if q == p:
                        pines_ard.add(n)
                for n, q in EPIN.items():
                    if q == p:
                        pines_esp.add(n)
    if resaltar_paso == 8 or (resaltar_paso is None and paso_max >= 8):
        pines_esp |= {"IO0", "GND "}
    dibujar_arduino(ax, pines_ard)
    if paso_max >= 7:
        dibujar_esp32(ax, pines_esp)
    if paso_max >= 5:
        dibujar_oled(ax, resaltar_paso in (5, None))
    if paso_max >= 6 and var == "servo":
        dibujar_servo(ax, resaltar_paso in (6, None))
    for e in sorted(usados, key=lambda e: (e["paso"] == resaltar_paso or resaltar_paso is None)):
        on = e["paso"] == resaltar_paso if resaltar_paso is not None else True
        if e["t"] == "cable":
            dibujar_cable(ax, e, on)
        elif e["t"] == "res":
            dibujar_resistencia(ax, e["a"], e["b"], e["valor"], e["bandas"], on)
        else:
            dibujar_extra(ax, e, on)
    # etiquetas de los cables resaltados
    for e in usados:
        on = e["paso"] == resaltar_paso if resaltar_paso is not None else True
        if e["t"] == "cable" and on and e["et"] and resaltar_paso is not None:
            x, y = e["pts"][1] if len(e["pts"]) > 2 else e["pts"][0]
            pass
    ax.set_title(titulo, fontsize=17, weight="bold", loc="left", pad=12)
    if notas:
        ax.text(-7.5, AY0 - 7.4, "\n".join(notas), fontsize=10.5, va="top", ha="left",
                bbox=dict(boxstyle="round,pad=0.5", fc="#fff8d6", ec="#e0c040"))
    if resaltar_paso is not None:
        ax.text(NCOL + 11.5, AY0 - 7.4, "En color: lo que se agrega en este paso\nEn gris: lo que ya estaba", fontsize=9, ha="right", va="top", color="#555")
    fig.savefig(os.path.join(OUT, nombre), bbox_inches="tight", facecolor="white")
    plt.close(fig)

# ---------------- Figuras de referencia ----------------
def fig_protoboard():
    fig, ax = plt.subplots(figsize=(17, 6.3), dpi=100)
    ax.set_xlim(-3, NCOL + 9); ax.set_ylim(-4, 17.5); ax.set_aspect("equal"); ax.axis("off")
    dibujar_protoboard(ax)
    # columna de ejemplo
    for col, (y0, y1), c, txt in ((10, (8, 12), "#2ca02c", "a10, b10, c10, d10 y e10\nestán unidos por dentro"),
                                 (10, (1, 5), "#ff7f0e", "f10 … j10 también están unidos,\npero NO con a10 … e10 (el canal los separa)")):
        ax.add_patch(FancyBboxPatch((col - 0.5, y0 - 0.5), 1.0, y1 - y0 + 1.0, boxstyle="round,pad=0.05", fc="none", ec=c, lw=3, zorder=5))
    ax.annotate("a10 … e10 están unidos\npor dentro (una columna de 5)", xy=(10.6, 10), xytext=(16, 10.5), fontsize=11, color="#2ca02c",
                weight="bold", arrowprops=dict(arrowstyle="->", color="#2ca02c", lw=2), va="center")
    ax.annotate("f10 … j10 también están unidos,\npero NO con a10 … e10 (el canal los separa)", xy=(10.6, 3), xytext=(16, 3.2), fontsize=11,
                color="#ff7f0e", weight="bold", arrowprops=dict(arrowstyle="->", color="#ff7f0e", lw=2), va="center")
    ax.add_patch(FancyBboxPatch((0.4, -1.65), NCOL + 0.2, 0.9, boxstyle="round,pad=0.05", fc="none", ec="#d62728", lw=3, zorder=5))
    ax.annotate("todo el riel rojo (+) está unido a lo largo", xy=(45, -0.6), xytext=(40, 3.5), fontsize=11, color="#d62728",
                weight="bold", arrowprops=dict(arrowstyle="->", color="#d62728", lw=2))
    ax.add_patch(Circle((24, 8), 0.55, fc="none", ec="#e6007e", lw=3, zorder=6))
    ax.annotate("Cómo se nombra un agujero:\nfila + columna  →  «e24»", xy=(24.5, 8.4), xytext=(30, 11.5), fontsize=11, color="#e6007e",
                weight="bold", arrowprops=dict(arrowstyle="->", color="#e6007e", lw=2))
    ax.set_title("La protoboard: qué agujeros están conectados entre sí", fontsize=16, weight="bold", loc="left")
    fig.savefig(os.path.join(OUT, "00_protoboard.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

def fig_arduino():
    fig, ax = plt.subplots(figsize=(12, 9.5), dpi=100)
    ax.set_xlim(AX0 - 4, AX0 + AW + 3); ax.set_ylim(AY0 - 3, AY0 + AH + 3); ax.set_aspect("equal"); ax.axis("off")
    usados = {"SCL", "SDA", "13", "A3", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "RESET", "5V", "GND", "A0", "A1", "A2", "A4", "A5", "0", "1"}
    dibujar_arduino(ax, usados)
    ax.set_title("Arduino Uno: nombres de los pines (en amarillo los que usa el proyecto)", fontsize=13, weight="bold", loc="left")
    ax.text(AX0 + 14, AY0 - 2.2, "Conector de ARRIBA: pines digitales 0-13.   Conector de ABAJO: 5V, GND, RESET y analógicos A0-A5.\n"
            "A4 y A5 se usan para la OLED; los pines 0 y 1 solo en los modos PROGRAMAR/FOTOS.", fontsize=9, ha="center", va="top")
    fig.savefig(os.path.join(OUT, "00_arduino_pines.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

def fig_esp32():
    fig, ax = plt.subplots(figsize=(8, 8), dpi=100)
    ax.set_xlim(EX0 - 7, EX0 + 18); ax.set_ylim(EY0 - 4, EY0 + 22); ax.set_aspect("equal"); ax.axis("off")
    dibujar_esp32(ax, {"5V", "GND", "IO14", "IO15", "IO0", "U0R", "U0T"})
    ax.set_title("ESP32-CAM (AI-Thinker): pines que se usan", fontsize=13, weight="bold", loc="left")
    fig.savefig(os.path.join(OUT, "00_esp32_pines.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

def fig_soporte():
    fig, ax = plt.subplots(figsize=(11, 7), dpi=100)
    ax.set_xlim(0, 110); ax.set_ylim(0, 70); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((5, 5), 100, 3, fc="#d9c7a3", ec="#8a7a5a"))
    ax.text(55, 2.5, "mesa", ha="center", fontsize=10, color="#555")
    ax.add_patch(Rectangle((30, 8), 50, 4, fc="#f7f4ec", ec="#999"))
    ax.text(55, 10, "protoboard", ha="center", va="center", fontsize=9)
    ax.add_patch(Rectangle((53.5, 12), 3, 3, fc="#e9d3a7", ec="#444"))
    ax.text(62, 14, "pieza en el zócalo\n(T1-T2-T3)", fontsize=9, va="center")
    ax.add_patch(Rectangle((15, 8), 5, 55, fc="#c8a26a", ec="#7a5c30"))
    ax.add_patch(Rectangle((15, 58), 47, 5, fc="#c8a26a", ec="#7a5c30"))
    ax.text(17.5, 30, "soporte: cartón grueso, regla o\nsoporte de celular, bien fijo", rotation=90, ha="center", va="center", fontsize=8)
    ax.add_patch(Rectangle((48, 53), 15, 5, fc="#1b1b1b", ec="#000"))
    ax.text(55.5, 55.5, "ESP32-CAM", color="white", ha="center", va="center", fontsize=8)
    ax.add_patch(Circle((55, 51.8), 1.4, fc="#333", ec="#000"))
    ax.add_patch(Polygon([(55, 50.4), (46, 15), (64, 15)], closed=True, fc="#ffe680", alpha=0.35, ec="none"))
    ax.annotate("", xy=(85, 15), xytext=(85, 51), arrowprops=dict(arrowstyle="<->", lw=1.5))
    ax.text(87, 33, "10 a 15 cm", fontsize=11, va="center", weight="bold")
    ax.text(48, 66, "cámara mirando HACIA ABAJO, con cinta o liga", fontsize=10, ha="center")
    ax.add_patch(Circle((95, 60), 3, fc="#fff3a0", ec="#c9a227"))
    ax.text(95, 54, "luz blanca fija", ha="center", fontsize=9)
    ax.plot([63, 70, 70], [55, 55, 13], color="#888", lw=1.5, ls="--")
    ax.text(71, 40, "cables hembra-macho\nhacia la protoboard\ny el Arduino", fontsize=8, color="#555")
    ax.set_title("Soporte de la cámara (vista de costado): no se mueve nunca", fontsize=14, weight="bold", loc="left")
    fig.savefig(os.path.join(OUT, "09_soporte_camara.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

def fig_divisor():
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=100)
    ax.set_xlim(0, 100); ax.set_ylim(0, 34); ax.set_aspect("equal"); ax.axis("off")
    def r(x, y, txt, bandas):
        ax.add_patch(FancyBboxPatch((x, y - 2), 12, 4, boxstyle="round,pad=0.3", fc="#e9d3a7", ec="#444"))
        for i, c in enumerate(bandas + ["#c9a227"]):
            ax.add_patch(Rectangle((x + 2 + i * 2.4, y - 2), 1.1, 4, fc=c))
        ax.text(x + 6, y + 3.5, txt, ha="center", fontsize=10, weight="bold")
    ax.plot([8, 30], [20, 20], color="#1f77b4", lw=3); ax.text(2, 23, "Arduino\npin 3 (5 V)", fontsize=10, va="bottom")
    r(30, 20, "1 kΩ", M1K)
    ax.plot([42, 60], [20, 20], color="#444", lw=3)
    ax.add_patch(Circle((56, 20), 1.0, fc="#6a3d9a"))
    ax.plot([56, 56, 85], [20, 30, 30], color="#6a3d9a", lw=3); ax.text(86, 30, "ESP32-CAM IO15\n(recibe 3.3 V)", fontsize=10, va="center")
    r(60, 20, "2 kΩ", M2K)
    ax.plot([72, 85], [20, 20], color="#222", lw=3); ax.text(86, 20, "GND (riel −)", fontsize=10, va="center")
    ax.text(50, 6, "5 V × 2 kΩ / (1 kΩ + 2 kΩ) = 3.3 V   → protege la entrada de 3.3 V de la ESP32-CAM", ha="center", fontsize=10)
    ax.set_title("Divisor de tensión del pin 3 → IO15", fontsize=13, weight="bold", loc="left")
    fig.savefig(os.path.join(OUT, "07b_divisor.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

fig_protoboard(); fig_arduino(); fig_esp32(); fig_soporte(); fig_divisor()
figura(1, 1, "Paso 1 · Alimentación: 5V y GND del Arduino a los rieles de abajo", "01_alimentacion.png",
       ["Cable ROJO:  pin 5V del Arduino  →  cualquier agujero del riel rojo (+) de abajo",
        "Cable NEGRO: pin GND del Arduino  →  cualquier agujero del riel azul (−) de abajo"])
figura(2, 2, "Paso 2 · Terminal T1: columna 8 (zócalo en a8) · 2 resistencias y 3 cables", "02_terminal_T1.png",
       ["Resistencia 1 kΩ (marrón-negro-rojo): de c4 a c8   ·   Resistencia 470 kΩ (amarillo-violeta-amarillo): de d8 a g8 (cruza el canal)",
        "Cable AZUL: pin 4 → a4   ·   Cable VERDE: pin 5 → j8   ·   Cable VIOLETA: pin A0 → b8",
        "a8, b8, c8 y d8 están unidos por dentro: esa media columna ES el terminal T1 (no hace falta ningún puente)."])
figura(3, 3, "Paso 3 · Terminal T2: columna 13 (zócalo en a13)", "03_terminal_T2.png",
       ["Resistencia 1 kΩ: de c9 a c13   ·   Resistencia 470 kΩ: de d13 a g13 (cruza el canal)",
        "Cable AZUL: pin 6 → a9   ·   Cable VERDE: pin 7 → j13   ·   Cable VIOLETA: pin A1 → b13"])
figura(4, 4, "Paso 4 · Terminal T3: columna 18 (zócalo en a18)", "04_terminal_T3.png",
       ["Resistencia 1 kΩ: de c14 a c18   ·   Resistencia 470 kΩ: de d18 a g18 (cruza el canal)",
        "Cable AZUL: pin 10 → a14   ·   Cable VERDE: pin 11 → j18   ·   Cable VIOLETA: pin A2 → b18",
        "El zócalo de prueba son los agujeros a8 (T1), a13 (T2) y a18 (T3)."])
figura(5, 5, "Paso 5 · Pantalla OLED (cables hembra-macho)", "05_oled.png",
       ["OLED GND → riel azul (−)   ·   OLED VCC → riel rojo (+)",
        "OLED SCL → pin A5 del Arduino   ·   OLED SDA → pin A4 del Arduino",
        "¡Lea las letras de SU pantalla! En algunas el orden es VCC-GND-SCL-SDA."])
figura(6, 6, "Paso 6 · LEDs indicadores y buzzer", "06_leds_buzzer_boton.png",
       ["LED rojo: pata larga en f20, corta en f21 · 330 Ω de j21 al riel − · pin 13 → g20   (pata larga = + = ánodo)",
        "LED verde: f30 / f31 · 330 Ω de j31 al riel − · pin 9 → g30      LED amarillo: f39 / f40 · 330 Ω de j40 al riel − · pin A3 → g39",
        "Buzzer: + en h33, − en h36 · pin 8 → j33 · j36 al riel −      (El botón es opcional: el inspector mide solo al insertar la pieza)"])
figura(6, 6, "Paso 6 (alternativa) · Servo en lugar de los LEDs", "06b_servo_opcional.png",
       ["Solo si prefiere la aguja del servo: ponga INDICADOR_LEDS 0 en el programa y NO arme los 3 LEDs.",
        "Servo: marrón → riel −,  rojo → riel +,  naranja → pin 9.   Buzzer: igual que con LEDs.",
        "Ojo: el servo consume ~250 mA al moverse; con la cámara se supera el límite del USB (500 mA)."], var="servo")
figura(7, 7, "Paso 7 · ESP32-CAM: solo 3 cables (conexión de USO, queda siempre)", "07_esp32cam.png",
       ["ESP32 5V → riel rojo (+)   ·   ESP32 GND → riel azul (−)   ·   ESP32 IO14 → pin 2 del Arduino (directo)",
        "Capacitor 470 µF entre el riel + y el riel − (columna 60): evita que la cámara se reinicie por caídas de tensión.",
        "La cámara envía su resultado sola cada 0.3 s (MODO_CONTINUO): no hace falta cable de vuelta ni divisor de tensión."])
figura(8, 8, "Paso 8 · Cables de los modos PROGRAMAR y FOTOS (se ponen y se quitan)", "08_modo_programar_fotos.png",
       ["Cable RESET del Arduino → riel azul (−): así el Arduino solo «pasa» los datos de la PC a la ESP32-CAM",
        "Pin 0 del Arduino → U0R de la ESP32-CAM   ·   Pin 1 del Arduino → U0T de la ESP32-CAM",
        "Puente IO0 → GND (en la misma ESP32-CAM): SOLO para cargar el programa. Para tomar fotos se quita."])
figura(8, None, "Circuito completo (los cables magenta son solo para los modos PROGRAMAR y FOTOS)", "10_circuito_completo.png")
print("ok", sorted(os.listdir(OUT)))
