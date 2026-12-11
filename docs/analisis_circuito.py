# Figuras del analisis electrico del circuito (monografia, secciones 2.3 y 3.5).
# Uso: python docs/analisis_circuito.py docs/img/analisis
import math, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import schemdraw
import schemdraw.elements as elm
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PLACA = "#0E2420"; COBRE = "#C8742F"; SENAL = "#1B8FB0"; GRIS = "#555555"
schemdraw.config(fontsize=13, lw=1.6)
VCC, RL, RH, RP = 5.0, 1000.0, 470000.0, 22.0


def componer(dibujar, texto, nombre, ancho=11.5, alto=3.8, ratio=(1, 1.15)):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(ancho, alto), gridspec_kw={"width_ratios": ratio})
    tmp = os.path.join(OUT, "_tmp_" + nombre)
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.6)
        dibujar(d)
    d.save(tmp, dpi=220)
    ax1.imshow(plt.imread(tmp)); ax1.axis("off"); os.remove(tmp)
    ax2.axis("off")
    ax2.text(0.0, 0.5, texto, fontsize=12.5, va="center", ha="left", family="DejaVu Sans",
             bbox=dict(boxstyle="round,pad=0.6", fc="#F4EFE6", ec=COBRE, lw=1.2))
    fig.tight_layout(); fig.savefig(os.path.join(OUT, nombre), dpi=200); plt.close(fig)

def guardar(d, nombre):
    d.save(os.path.join(OUT, nombre), dpi=200)

# ---------- 1. Resistencia: divisor de tension ----------
Rx = 10000.0
Va = VCC * Rx / (RL + RP + Rx); N = round(Va / VCC * 1023)
Rcalc = (RL + RP) * N / (1023 - N); I = VCC / (RL + RP + Rx)
def d_res(d):
    d += (v := elm.SourceV().up().label("5 V", loc="top"))
    d += elm.Resistor().right().label("Rpin 22 Ω", loc="top")
    d += elm.Resistor().right().label("RL 1 kΩ", loc="top").color(COBRE)
    d += (a := elm.Dot().label("V_A → A0", loc="right").color(SENAL))
    d += elm.Resistor().down().label("Rx", loc="bottom").color(SENAL)
    d += elm.Line().left().tox(v.start)
    d += elm.Ground()
componer(d_res, "Divisor de tensión (pin D4 en alto, T3 a GND)\n\n"
    f"Ejemplo Rx = 10 kΩ:\n"
    f"V_A = 5 · Rx / (RL + Rpin + Rx) = {Va:.3f} V\n"
    f"N = 1023 · V_A / 5 = {N} cuentas\n"
    f"Rx = 1022 · N / (1023 − N) = {Rcalc/1000:.2f} kΩ\n"
    f"I = 5 / (1022 + Rx) = {I*1000:.2f} mA\n"
    f"P en la pieza = I² · Rx = {I*I*Rx*1000:.1f} mW", "eq_resistencia.png")

# ---------- 2. Diodo ----------
Vf = 0.65; Id = (VCC - Vf) / (RL + RP)
def d_dio(d):
    d += (v := elm.SourceV().up().label("5 V", loc="top"))
    d += elm.Resistor().right().label("RL + Rpin = 1022 Ω", loc="top").color(COBRE)
    d += (a := elm.Dot().label("ánodo → ADC", loc="right").color(SENAL))
    d += elm.Diode().down().label("1N4007", loc="bottom").color(SENAL)
    d += elm.Line().left().tox(v.start)
    d += elm.Ground()
componer(d_dio, "Prueba de la unión PN (dos sentidos)\n\n"
    f"Directa: V_A = Vf ≈ {Vf} V\n"
    f"I = (5 − Vf) / 1022 Ω = {Id*1000:.2f} mA\n"
    "Inversa: I ≈ 0  →  V_A ≈ 5 V\n\n"
    "Conduce en un solo sentido ⇒ diodo\n"
    "Vf entre 1.5 y 3.6 V ⇒ LED", "eq_diodo.png")

# ---------- 3. Capacitor RC (esquema + curva) ----------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.4)
    d += (v := elm.SourceV().up().label("5 V", loc="top"))
    d += elm.Resistor().right().label("R = 470 kΩ (o 1 kΩ)", loc="top").color(COBRE)
    d += (a := elm.Dot().label("ADC", loc="right").color(SENAL))
    d += elm.Capacitor().down().label("C", loc="bottom").color(SENAL)
    d += elm.Line().left().tox(v.start)
    d += elm.Ground()
d.save(os.path.join(OUT, "_tmp_rc.png"), dpi=220)
ax1.imshow(plt.imread(os.path.join(OUT, "_tmp_rc.png"))); ax1.axis("off"); os.remove(os.path.join(OUT, "_tmp_rc.png"))
ax1.set_title("Circuito de carga", fontsize=12)
C = 100e-9; tau = RH * C; t = [i * tau / 100 for i in range(0, 501)]
vt = [VCC * (1 - math.exp(-x / tau)) for x in t]
ax2.plot([x * 1000 for x in t], vt, color=SENAL, lw=2.2, label="v(t) = 5·(1 − e^(−t/RC))")
ax2.axhline(VCC * 0.632, color=COBRE, ls="--", lw=1.4); ax2.axvline(tau * 1000, color=COBRE, ls="--", lw=1.4)
ax2.annotate(f"63.2 % = 3.16 V (647 cuentas)\nt = τ = RC = {tau*1000:.0f} ms\n⇒ C = τ / R = 100 nF", xy=(tau * 1000, VCC * 0.632),
             xytext=(tau * 1000 * 1.4, 1.2), fontsize=10.5, arrowprops=dict(arrowstyle="->", color=GRIS))
ax2.set_xlabel("t (ms)"); ax2.set_ylabel("Tensión en el capacitor (V)"); ax2.set_ylim(0, 5.3); ax2.grid(alpha=0.3)
ax2.set_title("Ejemplo: C = 100 nF con R = 470 kΩ", fontsize=12); ax2.legend(loc="lower right", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "eq_rc.png"), dpi=200); plt.close(fig)

# ---------- 4. Transistor NPN: hFE ----------
VBE = 0.65; IB = (VCC - VBE) / RH; beta = 200; IC = beta * IB; VC = VCC - IC * RL; ICsat = (VCC - 0.2) / RL
def d_bjt(d):
    d.config(unit=2.2)
    d += (q := elm.BjtNpn(circle=True).anchor("base").label("NPN", loc="right").color(SENAL))
    d += elm.Resistor().at(q.base).left().label("RH 470 kΩ", loc="top").color(COBRE)
    d += elm.Line().up().length(1.0)
    d += elm.Vdd().label("5 V")
    d += elm.Resistor().at(q.collector).up().label("RL 1 kΩ", loc="bottom").color(COBRE)
    d += elm.Vdd().label("5 V")
    d += elm.Ground().at(q.emitter)
componer(d_bjt, "Ganancia de corriente h_FE (NPN)\n\n"
    f"I_B = (5 − 0.65) / 470 kΩ = {IB*1e6:.2f} µA\n"
    f"Con β = {beta}:  I_C = β · I_B = {IC*1000:.2f} mA\n"
    f"V_C = 5 − I_C · RL = {VC:.2f} V\n"
    "h_FE = I_C / I_B (se mide V_B y V_C)\n\n"
    f"Límite: I_C ≤ (5 − 0.2) / 1 kΩ = {ICsat*1000:.1f} mA\n"
    f"⇒ mide h_FE hasta ≈ {ICsat/IB:.0f} sin saturar", "eq_bjt.png", alto=4.4)

# ---------- 5. LED indicador ----------
VLED = 2.0; ILED = (VCC - VLED) / 330; PR = ILED**2 * 330
def d_led(d):
    d += (v := elm.SourceV().up().label("5 V", loc="top"))
    d += elm.Resistor().right().label("330 Ω", loc="top").color(COBRE)
    d += (a := elm.Dot())
    d += elm.LED().down().label("LED", loc="bottom").color(SENAL)
    d += elm.Line().left().tox(v.start)
    d += elm.Ground()
componer(d_led, "Indicador (pines D9, A3 y D13)\n\n"
    f"I = (5 − 2) / 330 Ω = {ILED*1000:.1f} mA  (< 20 mA por pin)\n"
    f"P_R = I² · R = {PR*1000:.0f} mW  (< 250 mW, resistencia de ¼ W)\n"
    "Un solo LED encendido a la vez", "eq_led.png")

# ---------- 6. Problema -> solucion ----------
fig, ax = plt.subplots(figsize=(12, 3.6)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 3.6)
cajas = [(0.2, "PROBLEMA", "Aparato desechado\n(RAEE) con piezas\nque aún sirven", "#B03A2E"),
         (2.6, "HOY", "Multímetro: lento,\nhay que saber qué\npieza es, sin registro", "#7A7A7A"),
         (5.0, "SOLUCIÓN", "Zócalo T1-T2-T3\n6 resistencias +\nADC del Arduino", COBRE),
         (7.4, "DECIDE", "Identifica, mide\ny aplica el criterio\nde aptitud", SENAL),
         (9.8, "RESULTADO", "LED + buzzer + OLED\napta / revisar /\nrepetir + registro", PLACA)]
for x, t1, t2, c in cajas:
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 0.4), 2.0, 2.6, boxstyle="round,pad=0.06", fc=c, ec="none"))
    ax.text(x + 1.0, 2.6, t1, color="white", ha="center", va="center", fontsize=12.5, weight="bold")
    ax.text(x + 1.0, 1.45, t2, color="white", ha="center", va="center", fontsize=10.5)
for x in (2.2, 4.6, 7.0, 9.4):
    ax.annotate("", xy=(x + 0.38, 1.7), xytext=(x + 0.02, 1.7), arrowprops=dict(arrowstyle="-|>", color=GRIS, lw=2))
fig.tight_layout(); fig.savefig(os.path.join(OUT, "problema_solucion.png"), dpi=200); plt.close(fig)

print("Va", Va, "N", N, "Rcalc", Rcalc, "I", I, "Id", Id, "tau", tau, "IB", IB, "IC", IC, "VC", VC, "ICsat", ICsat, "ILED", ILED, "PR", PR)

# ---------- 7. Como se conecta un terminal ----------
def d_term(d):
    d.config(unit=2.4)
    d += (t := elm.Dot().label("T1\n(zócalo a8)", loc="left").color(SENAL))
    d += elm.Line().up().length(1.6)
    d += elm.Line().right().length(1.0)
    d += elm.Line().right().length(2.6).label("directo", loc="top")
    d += elm.Dot(open=True).label("A0: ADC, o 0 V / 5 V", loc="right")
    d += elm.Line().at(t.center).right().length(1.0)
    d += elm.Resistor().right().length(2.6).label("RL 1 kΩ", loc="top").color(COBRE)
    d += elm.Dot(open=True).label("D4", loc="right")
    d += elm.Line().at(t.center).down().length(1.6)
    d += elm.Line().right().length(1.0)
    d += elm.Resistor().right().length(2.6).label("RH 470 kΩ", loc="top").color(COBRE)
    d += elm.Dot(open=True).label("D5", loc="right")
componer(d_term, "Cada pin del Arduino puede ser:\n"
    "   salida en alto (5 V), salida en bajo (0 V)\n"
    "   o entrada (alta impedancia, «desconectado»)\n\n"
    "D4 en alto  →  5 V a T1 a través de 1 kΩ\n"
    "D5 en alto  →  5 V a T1 a través de 470 kΩ\n"
    "A0 en bajo  →  T1 a tierra directa\n"
    "A0 como entrada  →  el ADC lee la tensión de T1\n\n"
    "T2 (A1, D6, D7) y T3 (A2, D10, D11) son iguales:\n"
    "9 pines y 6 resistencias forman todo el probador", "funcionamiento_terminal.png", alto=4.2)

# ---------- 8. Secuencia de una inspeccion ----------
fig, ax = plt.subplots(figsize=(12, 3.0)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 3.0)
pasos = [("1 · Detecta", "conducción por 470 kΩ\ndurante ~0.9 s:\nhay una pieza"),
         ("2 · Descarga", "los 3 terminales a\ntierra por 1 kΩ\n(< 5 mA)"),
         ("3 · Prueba pares", "T1-T2, T1-T3, T2-T3\nen los dos sentidos\ncon 1 kΩ y 470 kΩ"),
         ("4 · Clasifica", "abierto, corto,\nresistivo, diodo o\ncapacitivo por par"),
         ("5 · Mide", "R (divisor), C (RC),\nVf (unión PN) o\nhFE (transistor)"),
         ("6 · Decide e indica", "COINCIDE / REVISAR /\nNO CONCLUYENTE\nLED, buzzer, OLED")]
cols = [GRIS, GRIS, COBRE, COBRE, SENAL, PLACA]
for k, ((t1, t2), c) in enumerate(zip(pasos, cols)):
    x = 0.15 + k * 1.98
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 0.15), 1.7, 2.7, boxstyle="round,pad=0.05", fc=c, ec="none"))
    ax.text(x + 0.85, 2.45, t1, color="white", ha="center", va="center", fontsize=11.5, weight="bold")
    ax.text(x + 0.85, 1.25, t2, color="white", ha="center", va="center", fontsize=9.6)
    if k < 5:
        ax.annotate("", xy=(x + 1.95, 1.5), xytext=(x + 1.72, 1.5), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.8))
fig.tight_layout(); fig.savefig(os.path.join(OUT, "funcionamiento_pasos.png"), dpi=200); plt.close(fig)

# ---------- 9. Principios del curso usados ----------
fig, ax = plt.subplots(figsize=(13, 6.2)); ax.axis("off"); ax.set_xlim(0, 13); ax.set_ylim(0, 6.2)
cols = [("CIRCUITOS ELÉCTRICOS I", COBRE, [
            ("Ley de Ohm", "V = I·R en cada resistencia"),
            ("Kirchhoff de tensiones", "malla pin–RL–pieza–tierra"),
            ("Kirchhoff de corrientes", "consumo total = suma de ramas"),
            ("Divisor de tensión", "mide R: Rx = RL·N/(1023−N)"),
            ("Equivalente de Thévenin", "pin + RL = 5 V con 1022 Ω"),
            ("Potencia", "P = I²R, máx. ≈ 6 mW en la pieza")]),
        ("CIRCUITOS ELÉCTRICOS II", SENAL, [
            ("Circuito RC de 1er orden", "v(t) = 5·(1 − e^(−t/RC))"),
            ("Constante de tiempo τ", "63.2 % en t = τ ⇒ C = τ/R"),
            ("Respuesta transitoria", "carga y descarga del capacitor"),
            ("Régimen permanente", "lectura estable a los 50 ms")]),
        ("COMPONENTES ELECTRÓNICOS", PLACA, [
            ("Diodo (unión PN)", "conduce en un sentido, Vf ≈ 0.6 V"),
            ("LED", "Vf 1.8–3.3 V, I = (5 − Vf)/330"),
            ("Transistor BJT", "hFE = IC/IB, zona activa"),
            ("Resistencias y capacitores", "código de colores, tolerancia"),
            ("Microcontrolador y ADC", "10 bits: 1 cuenta = 4.89 mV")])]
for k, (tit, c, items) in enumerate(cols):
    x = 0.15 + k * 4.3
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 0.15), 4.0, 5.9, boxstyle="round,pad=0.04", fc="#F4EFE6", ec=c, lw=2))
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 5.35), 4.0, 0.7, boxstyle="round,pad=0.04", fc=c, ec=c))
    ax.text(x + 2.0, 5.7, tit, ha="center", va="center", color="white", fontsize=12.5, weight="bold")
    for j, (a, b) in enumerate(items):
        y = 4.85 - j * 0.8
        ax.text(x + 0.2, y, a, fontsize=11.5, weight="bold", color="#15211e", va="center")
        ax.text(x + 0.2, y - 0.3, b, fontsize=10.5, color="#3b4744", va="center")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "principios.png"), dpi=200); plt.close(fig)

# ---------- 10. Equivalente de Thevenin del pin ----------
def d_th(d):
    d += (v := elm.SourceV().up().label("V_TH = 5 V", loc="top"))
    d += elm.Resistor().right().label("R_TH = RL + Rpin = 1022 Ω", loc="top").color(COBRE)
    d += elm.Dot(open=True).label("terminal T", loc="right").color(SENAL)
    d += elm.Line().down().length(0.6)
    d += elm.Resistor().down().length(1.8).label("pieza", loc="bottom").color(SENAL)
    d += elm.Line().down().length(0.2)
    d += elm.Line().left().tox(v.start)
    d += elm.Ground()
componer(d_th, "Pin en alto + resistencia de referencia\n= fuente de Thévenin\n\n"
    "V_TH = 5 V (tensión en vacío)\n"
    "R_TH = 1000 + 22 = 1022 Ω   (o 470 kΩ)\n"
    "I_cc = 5 V / 1022 Ω = 4.9 mA  (máximo)\n"
    "P_máx = V_TH² / (4·R_TH) = 6.1 mW\n\n"
    "Ninguna pieza recibe más que esto:\n"
    "el ensayo es seguro aunque esté en corto", "thevenin.png", alto=4.0)

# ---------- 11. Presupuesto de corriente solo Arduino ----------
fig, ax = plt.subplots(figsize=(10, 2.9))
ramas = [("Arduino Uno", 50, "#0F7A8A"), ("OLED", 20, "#84B6D6"), ("Buzzer sonando", 30, "#8C8C8C"), ("1 LED (330 Ω)", 9, "#2E9E3E")]
for k, (lab, base) in enumerate([("Sin OLED", ["Arduino Uno", "Buzzer sonando", "1 LED (330 Ω)"]), ("Prototipo (con OLED)", ["Arduino Uno", "OLED", "Buzzer sonando", "1 LED (330 Ω)"])]):
    x = 0
    for n, v, c in ramas:
        if n in base:
            ax.barh(k, v, left=x, color=c, edgecolor="white", label=n if k == 1 else None); x += v
    ax.text(x + 6, k, f"{x} mA ({x/5:.0f} % del USB)", va="center", fontsize=11, weight="bold")
ax.axvline(500, color="k", ls="--", lw=1.5); ax.text(497, 1.45, "límite USB 2.0: 500 mA", ha="right", fontsize=9.5)
ax.set_yticks([0, 1]); ax.set_yticklabels(["Sin OLED", "Prototipo (con OLED)"], fontsize=11)
ax.set_xlim(0, 520); ax.set_ylim(-0.6, 1.7); ax.set_xlabel("Corriente pico típica (mA)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(ncol=4, fontsize=9.5, loc="upper center", bbox_to_anchor=(0.45, -0.32), frameon=False)
ax.set_title("Ley de corrientes de Kirchhoff en el nodo de 5 V: I_total = Σ I_ramas", fontsize=12, weight="bold", loc="left")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "an_corriente_ard.png"), dpi=200); plt.close(fig)
