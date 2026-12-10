"""
ElectroVision AI - Registro de pruebas experimentales y metricas
================================================================
Se conecta al Arduino Uno por USB, guarda cada inspeccion en un CSV junto con
la etiqueta REAL que usted indica, y al terminar calcula:

  * Matriz de confusion de la DECISION (COINCIDE / REVISAR / NO CONCLUYENTE)
  * Matriz de confusion de la VISION (RES / CAP / DIO / TRA)
  * Acierto del ensayo electrico, exactitud global y tiempo de respuesta

Estos son los datos que van en la seccion "Pruebas experimentales" del informe.

Uso:
    python registrar_pruebas.py --puerto COM3                 # registrar
    python registrar_pruebas.py --analizar pruebas_xxx.csv    # solo analizar

Durante el registro:
    [Enter]   fuerza una inspeccion (tambien se registran las automaticas)
    s         cambia el escenario esperado y la clase real del componente
    q         termina y muestra las metricas
"""
import argparse
import csv
import datetime
import pathlib
import queue
import sys
import threading
import time

CLASES = ["RES", "CAP", "DIO", "TRA"]
ESTADOS = ["COINCIDE", "REVISAR", "NO CONCLUYENTE"]
CAMPOS_ARDUINO = ["n", "vision", "conf", "ms_vision", "electrico", "valor", "terminales",
                  "estado", "motivo", "ms_total"]
CAMPOS_CSV = ["fecha", "clase_real", "estado_esperado", "nota"] + CAMPOS_ARDUINO

ESCENARIOS = {
    "c": ("COINCIDE", "componente sano, bien colocado"),
    "r": ("REVISAR", "componente danado / abierto / en corto / mal rotulado"),
    "n": ("NO CONCLUYENTE", "mala colocacion, oclusion o iluminacion deficiente"),
}


# ----------------------------------------------------------------------------
def pedir_etiquetas(actual=None):
    print("\nEscenario esperado:")
    for k, (e, d) in ESCENARIOS.items():
        print(f"  {k} = {e:15s} ({d})")
    while True:
        k = input("  > ").strip().lower() or (actual and actual[2]) or ""
        if k in ESCENARIOS:
            break
    while True:
        c = input(f"Clase real del componente {CLASES}: ").strip().upper()
        if c in CLASES:
            break
    nota = input("Nota opcional (ej. 'R 10k', 'diodo quemado'): ").strip()
    return [c, ESCENARIOS[k][0], k, nota]


def lector(ser, cola, parar):
    while not parar.is_set():
        try:
            linea = ser.readline().decode(errors="ignore").strip()
        except Exception:
            break
        if linea.startswith("RESULTADO,"):
            cola.put(linea)
        elif linea:
            print(f"   [arduino] {linea}")


def registrar(puerto: str, salida: pathlib.Path):
    import serial
    ser = serial.Serial(puerto, 115200, timeout=0.5)
    print("Esperando reinicio del Arduino...")
    time.sleep(2.5)
    etiquetas = pedir_etiquetas()
    cola, parar = queue.Queue(), threading.Event()
    hilo = threading.Thread(target=lector, args=(ser, cola, parar), daemon=True)
    hilo.start()

    nuevo = not salida.exists()
    f = salida.open("a", newline="", encoding="utf-8")
    w = csv.writer(f)
    if nuevo:
        w.writerow(CAMPOS_CSV)
    total = 0

    def vaciar_cola():
        nonlocal total
        while not cola.empty():
            campos = cola.get().split(",")[1:]
            if len(campos) != len(CAMPOS_ARDUINO):
                print("   [!] linea con formato inesperado:", campos)
                continue
            fila = [datetime.datetime.now().isoformat(timespec="seconds"),
                    etiquetas[0], etiquetas[1], etiquetas[3]] + campos
            w.writerow(fila); f.flush()
            total += 1
            d = dict(zip(CAMPOS_ARDUINO, campos))
            ok = "OK " if d["estado"] == etiquetas[1] else "X  "
            print(f"   {ok}#{total}: real={etiquetas[0]} vision={d['vision']}({d['conf']}) "
                  f"elec={d['electrico']} {d['valor']} -> {d['estado']}  [{d['ms_total']} ms]")

    print("\nListo. Inserte componentes (modo automatico) o presione Enter para inspeccionar.")
    try:
        while True:
            cmd = input(f"[{etiquetas[1]} | {etiquetas[0]}] Enter=inspeccionar  s=cambiar  q=terminar > ").strip().lower()
            vaciar_cola()
            if cmd == "q":
                break
            if cmd == "s":
                etiquetas = pedir_etiquetas(etiquetas)
                continue
            ser.write(b"i")
            t0 = time.time()
            while cola.empty() and time.time() - t0 < 40:
                time.sleep(0.05)
            vaciar_cola()
    except (KeyboardInterrupt, EOFError):
        pass
    time.sleep(0.3)
    vaciar_cola()
    parar.set()
    ser.close()
    f.close()
    print(f"\n{total} pruebas nuevas guardadas en {salida}")


# ----------------------------------------------------------------------------
def matriz(filas, real, pred, etiquetas_r, etiquetas_p):
    m = {r: {p: 0 for p in etiquetas_p} for r in etiquetas_r}
    for f in filas:
        if f[real] in m and f[pred] in m[f[real]]:
            m[f[real]][f[pred]] += 1
    return m


def imprimir_matriz(titulo, m, etiquetas_p):
    print(f"\n{titulo}")
    ancho = max(14, *(len(p) + 2 for p in etiquetas_p))
    print(" " * 16 + "".join(f"{p:>{ancho}}" for p in etiquetas_p) + f"{'Acierto':>{ancho}}")
    for r, fila in m.items():
        n = sum(fila.values())
        acierto = f"{100 * fila.get(r, 0) / n:.1f} %" if n else "-"
        print(f"{r:>16}" + "".join(f"{v:>{ancho}}" for v in fila.values()) + f"{acierto:>{ancho}}")


def graficar_matriz(m, etiquetas_p, titulo, ruta):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    filas = list(m.keys())
    datos = [[m[r][p] for p in etiquetas_p] for r in filas]
    fig, ax = plt.subplots(figsize=(1.6 + 1.4 * len(etiquetas_p), 1.2 + 1.0 * len(filas)))
    ax.imshow(datos, cmap="Blues")
    tope = max(max(r) for r in datos) or 1
    for i, r in enumerate(datos):
        for j, v in enumerate(r):
            ax.text(j, i, v, ha="center", va="center", color="white" if v > tope / 2 else "black")
    ax.set_xticks(range(len(etiquetas_p)), etiquetas_p)
    ax.set_yticks(range(len(filas)), filas)
    ax.set_xlabel("Prediccion del sistema"); ax.set_ylabel("Clase real"); ax.set_title(titulo)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)


def analizar(ruta: pathlib.Path):
    with ruta.open(encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        print("CSV vacio"); return
    n = len(filas)
    print(f"\n=== ANALISIS DE {n} PRUEBAS ({ruta.name}) ===")

    md = matriz(filas, "estado_esperado", "estado", ESTADOS, ESTADOS)
    imprimir_matriz("Matriz de confusion de la DECISION (filas = esperado)", md, ESTADOS)
    aciertos = sum(md[e][e] for e in ESTADOS)
    print(f"\nExactitud global de la decision: {aciertos}/{n} = {100 * aciertos / n:.2f} %")

    vis_cols = CLASES + ["NADA", "---"]
    mv = matriz(filas, "clase_real", "vision", CLASES, vis_cols)
    imprimir_matriz("Matriz de confusion de la VISION (CNN)", mv, vis_cols)
    nv = sum(sum(f.values()) for f in mv.values())
    av = sum(mv[c][c] for c in CLASES)
    if nv:
        print(f"Exactitud visual: {av}/{nv} = {100 * av / nv:.2f} %")

    sanos = [f for f in filas if f["estado_esperado"] == "COINCIDE"]
    if sanos:
        ae = sum(f["electrico"] == f["clase_real"] for f in sanos)
        print(f"\nEnsayo electrico (componentes sanos): {ae}/{len(sanos)} = {100 * ae / len(sanos):.2f} % identificados")

    t = sorted(float(f["ms_total"]) for f in filas if f["ms_total"])
    tv = [float(f["ms_vision"]) for f in filas if f["ms_vision"] not in ("", "0")]
    if t:
        print(f"Tiempo total de inspeccion: media {sum(t)/len(t):.0f} ms | "
              f"mediana {t[len(t)//2]:.0f} ms | max {t[-1]:.0f} ms")
    if tv:
        print(f"Tiempo de vision (captura + CNN): media {sum(tv)/len(tv):.0f} ms")

    base = ruta.with_suffix("")
    graficar_matriz(md, ESTADOS, "Decision del sistema", f"{base}_matriz_decision.png")
    graficar_matriz(mv, vis_cols, "Clasificacion visual (CNN)", f"{base}_matriz_vision.png")
    print(f"\nGraficas guardadas como {base.name}_matriz_*.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", help="Puerto del Arduino Uno, ej. COM3")
    ap.add_argument("--salida", help="CSV de salida (por defecto pruebas_FECHA.csv)")
    ap.add_argument("--analizar", help="Solo analiza un CSV existente")
    args = ap.parse_args()

    if args.analizar:
        analizar(pathlib.Path(args.analizar)); return
    if not args.puerto:
        ap.error("indique --puerto COMx o --analizar archivo.csv")
    salida = pathlib.Path(args.salida or f"pruebas_{datetime.date.today():%Y%m%d}.csv")
    registrar(args.puerto, salida)
    analizar(salida)


if __name__ == "__main__":
    sys.exit(main())
