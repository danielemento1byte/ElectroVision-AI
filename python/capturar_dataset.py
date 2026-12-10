"""
ElectroVision AI - Captura del conjunto de imagenes (dataset)
=============================================================
Pide imagenes 96x96 en escala de grises a la ESP32-CAM por USB (adaptador
FTDI / ESP32-CAM-MB) y las guarda ordenadas por clase:

    dataset/RES/RES_0001.png
    dataset/CAP/CAP_0001.png ...

Uso:
    python capturar_dataset.py --puerto COM5 --clase RES

Comandos dentro del programa:
    [Enter]      captura 1 imagen
    r <n>        rafaga de n imagenes (gire/mueva el componente entre fotos)
    clase CAP    cambia la clase activa (RES, CAP, DIO, TRA, NADA)
    q            salir
"""
import argparse
import pathlib
import sys
import time

import serial
from PIL import Image

CLASES = ["RES", "CAP", "DIO", "TRA", "NADA"]   # NADA: zocalo vacio / pieza tapada (opcional)


def abrir_puerto(puerto: str, baud: int) -> serial.Serial:
    ser = serial.Serial()
    ser.port = puerto
    ser.baudrate = baud
    ser.timeout = 3
    ser.dtr = False          # evita reiniciar la ESP32-CAM al abrir el puerto
    ser.rts = False
    ser.open()
    time.sleep(1.5)
    ser.reset_input_buffer()
    return ser


def leer_imagen(ser: serial.Serial, timeout: float = 8.0):
    ser.reset_input_buffer()
    ser.write(b"c")
    t0 = time.time()
    while time.time() - t0 < timeout:
        linea = ser.readline().decode(errors="ignore").strip()
        if not linea.startswith("IMG"):
            continue
        _, w, h = linea.split()
        w, h = int(w), int(h)
        datos = ser.read(w * h)
        if len(datos) == w * h:
            return Image.frombytes("L", (w, h), datos)
        print(f"  [!] imagen incompleta ({len(datos)}/{w*h} bytes)")
        return None
    print("  [!] sin respuesta de la ESP32-CAM (revise puerto / pulse RST)")
    return None


def siguiente_indice(carpeta: pathlib.Path, clase: str) -> int:
    existentes = sorted(carpeta.glob(f"{clase}_*.png"))
    if not existentes:
        return 1
    return max(int(p.stem.split("_")[-1]) for p in existentes) + 1


def guardar(img, raiz: pathlib.Path, clase: str) -> pathlib.Path:
    carpeta = raiz / clase
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{clase}_{siguiente_indice(carpeta, clase):04d}.png"
    img.save(ruta)
    return ruta


def resumen(raiz: pathlib.Path):
    partes = [f"{c}={len(list((raiz / c).glob('*.png')))}" for c in CLASES]
    print("  Dataset:", "  ".join(partes))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", required=True, help="Puerto de la ESP32-CAM, ej. COM5")
    ap.add_argument("--clase", default="RES", choices=CLASES)
    ap.add_argument("--salida", default="dataset", help="Carpeta del dataset")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--intervalo", type=float, default=0.8, help="Segundos entre fotos de una rafaga")
    args = ap.parse_args()

    raiz = pathlib.Path(args.salida)
    clase = args.clase
    ser = abrir_puerto(args.puerto, args.baud)
    print(f"Conectado a {args.puerto}. Clase activa: {clase}")
    resumen(raiz)

    while True:
        try:
            cmd = input(f"[{clase}] Enter=foto | r <n>=rafaga | clase X | q=salir > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if cmd == "q":
            break
        if cmd.lower().startswith("clase"):
            nueva = cmd.split()[-1].upper()
            if nueva in CLASES:
                clase = nueva
                print(f"  Clase activa: {clase}")
            else:
                print(f"  Clases validas: {', '.join(CLASES)}")
            continue
        n = 1
        if cmd.startswith("r"):
            try:
                n = int(cmd.split()[1])
            except (IndexError, ValueError):
                n = 10
        for k in range(n):
            img = leer_imagen(ser)
            if img is not None:
                ruta = guardar(img, raiz, clase)
                print(f"  ({k+1}/{n}) guardada {ruta}")
            if n > 1:
                time.sleep(args.intervalo)
        resumen(raiz)

    ser.close()
    resumen(raiz)


if __name__ == "__main__":
    sys.exit(main())
