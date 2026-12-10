"""
ElectroVision AI - Panel de control (backend + interfaz web local)
=================================================================
Un solo programa para todo el flujo del proyecto:

  Diagnostico  -> conecta el Arduino Uno y la ESP32-CAM por USB, consola serie
  Dataset      -> toma fotos con la ESP32-CAM y las guarda por clase
  Entrenamiento-> entrena la CNN (entrenar_modelo.py) y muestra curvas y metricas
  Inspeccion   -> muestra cada resultado del Arduino, lo etiqueta y calcula
                  la matriz de confusion y la exactitud de la sesion

Uso:
    python app_electrovision.py            (abre http://127.0.0.1:8765)
    python app_electrovision.py --demo     (sin hardware: datos SIMULADOS para ensayar)

Por que asi:
  * Solo biblioteca estandar + pyserial (ya requerido): nada nuevo que instalar,
    ~30 MB de RAM, sin paquetes de terceros que auditar.
  * Escucha SOLO en 127.0.0.1 (no es visible desde la red) y acepta solo
    peticiones JSON con Host local (bloquea paginas web ajenas).
  * El entrenamiento corre en un proceso aparte con prioridad BAJA y 2 hilos,
    para que la PC siga respondiendo.
"""
import argparse
import base64
import csv
import datetime
import io
import json
import pathlib
import queue
import random
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

AQUI = pathlib.Path(__file__).resolve().parent
WEB = AQUI / "web"
CLASES = ["RES", "CAP", "DIO", "TRA"]
CLASES_DATASET = CLASES + ["NADA"]
ESTADOS = ["COINCIDE", "REVISAR", "NO CONCLUYENTE"]
CAMPOS_ARDUINO = ["n", "vision", "conf", "ms_vision", "electrico", "valor", "terminales",
                  "estado", "motivo", "ms_total", "nominal", "tol", "modo"]
COMANDOS_ARDUINO = set("iedvhmr")        # los que entiende el firmware del Uno
MODOS = ["COMPARACION", "FISICO", "VISION"]   # mismo orden que el firmware (boton / 'm')
TOLERANCIAS = [0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]
TIPOS_WEB = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
             ".js": "text/javascript; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml"}


# =============================================================================
#                         EVENTOS EN VIVO (Server-Sent Events)
# =============================================================================
class Bus:
    def __init__(self):
        self.clientes, self.lock = [], threading.Lock()

    def suscribir(self):
        q = queue.Queue(maxsize=500)
        with self.lock:
            self.clientes.append(q)
        return q

    def salir(self, q):
        with self.lock:
            if q in self.clientes:
                self.clientes.remove(q)

    def publicar(self, tipo, **datos):
        msg = json.dumps({"tipo": tipo, **datos}, ensure_ascii=False)
        with self.lock:
            for q in self.clientes:
                try:
                    q.put_nowait(msg)
                except queue.Full:       # cliente lento: se descarta el evento
                    pass


BUS = Bus()


# =============================================================================
#                 PUERTOS SERIE (reales o simulados en modo demo)
# =============================================================================
def abrir_serie(puerto, baud):
    import serial
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = puerto, baud, 0.3
    s.dtr = False            # no reiniciar la ESP32-CAM al abrir el puerto
    s.rts = False
    s.open()
    return s


class SerieSimulada:
    """Imita al Arduino o a la ESP32-CAM para ensayar la interfaz sin hardware.
    TODO lo que produce es inventado y la interfaz lo marca como DEMO."""

    def __init__(self, rol):
        self.rol, self.buf, self.lock = rol, bytearray(), threading.Lock()
        self.n, self.rng = 0, random.Random(7)
        self.clase_foto = "RES"
        self.modo = 0
        self.color = (4700, 1.0, 5)       # resistencia que "ve" la camara simulada (valor, tol, bandas)
        self._poner(b"[DEMO] dispositivo simulado listo\n")

    def _poner(self, datos):
        with self.lock:
            self.buf += datos

    def write(self, datos):
        c = datos.decode(errors="ignore").strip()[:1]
        if self.rol == "arduino":
            if c == "i":
                threading.Timer(1.2, self._inspeccion).start()
            elif c == "m":
                self.modo = (self.modo + 1) % 3
                self._poner(f"MODO,{MODOS[self.modo]}\n".encode())
            elif c == "d":
                self._poner(b"OLED: OK en 0x3C\nCamara: PONG en 180 ms\nZocalo: vacio\n")
            elif c:
                self._poner(f"[DEMO] comando '{c}' recibido\n".encode())
        else:
            if c == "c":
                img = imagen_demo(self.clase_foto, self.rng)
                self._poner(b"IMG 96 96\n" + img.tobytes() + b"\n")
            elif c == "k":
                import numpy as np
                import entrenar_colores as ec
                a = np.asarray(ec.dibujar(*self.color, np.random.default_rng(self.rng.randrange(1 << 30))), np.uint16)
                v = ((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)
                raw = np.stack([(v >> 8) & 255, v & 255], -1).astype(np.uint8).tobytes()
                self._poner(b"IMGC 160 120\n" + raw + b"\n")
            elif c == "p":
                p = [self.rng.random() ** 3 for _ in CLASES]
                k = self.rng.randrange(len(CLASES)); p[k] += 2.5
                s = sum(p)
                partes = " ".join(f"{c}={v/s:.3f}" for c, v in zip(CLASES, p))
                self._poner(f"PRED {partes} -> {CLASES[k]} (412 ms)\n".encode())

    def _inspeccion(self):
        self.n += 1
        r = self.rng
        real = r.choice(CLASES)
        vis = real if r.random() < 0.85 else r.choice(CLASES)
        conf = round(r.uniform(0.82, 0.99) if r.random() < 0.8 else r.uniform(0.4, 0.8), 2)
        ele = real if r.random() < 0.9 else r.choice(["ABIERTO", "CORTO"])
        valores = {"RES": ("10.02 kohm", "T1-T3"), "CAP": ("100.1 nF", "+T1 -T3"),
                   "DIO": ("Vf=0.64 V", "A:T1 K:T3"), "TRA": ("NPN hFE=231", "B:T2 C:T1 E:T3")}
        valor, term = valores.get(ele, ("-", "T1-T3"))
        nominal, tol = 0.0, 0.0
        if ele == "RES" and r.random() < 0.7:          # la camara leyo las bandas
            nominal, tol = 10000.0, 5.0
            if r.random() < 0.25:                       # pieza que se desvio de su valor
                valor = "11.32 kohm"
        if r.random() < 0.04:
            ele = "INDET"
        modo = MODOS[self.modo]
        if modo == "VISION":
            self._poner(f"VISION,{vis},{conf:.2f},{r.randint(380, 460)},{nominal:.1f},{tol:.2f},{r.randint(400, 600)}\n".encode())
            return
        if modo == "FISICO":
            vis, conf, nominal, tol = "---", 0.0, 0.0, 0.0
        # misma regla que el firmware v3: decide el ensayo electrico y la camara
        # solo marca REVISAR si ve con confianza (>= 0.55) otra clase
        if ele == "INDET":
            est, mot = "NO CONCLUYENTE", "Ensayo indetermin."
        elif ele in ("ABIERTO", "CORTO"):
            est, mot = "REVISAR", "Abierto/mal puesto" if ele == "ABIERTO" else "Cortocircuito"
        elif conf >= 0.55 and ele != vis:
            est, mot = "REVISAR", "Vision != electrico"
        elif ele == "RES" and nominal > 0:
            desv = abs(float(valor.split()[0]) * 1000 - nominal) / nominal * 100
            est, mot = ("COINCIDE", "Cumple su codigo") if desv <= tol + 2.5 else ("REVISAR", "Fuera de tolerancia")
        elif conf >= 0.80:
            est, mot = "COINCIDE", "Funcional + vision"
        else:
            est, mot = "COINCIDE", "Funcional (electrico)"
        linea = (f"RESULTADO,{self.n},{vis},{conf:.2f},{r.randint(380, 460)},{ele},{valor},{term},{est},{mot},"
                 f"{r.randint(1500, 2900)},{nominal:.1f},{tol:.2f},{modo}\n")
        self._poner(linea.encode())

    def readline(self):
        for _ in range(30):
            with self.lock:
                i = self.buf.find(b"\n")
                if i >= 0:
                    linea = bytes(self.buf[:i + 1]); del self.buf[:i + 1]
                    return linea
            time.sleep(0.01)
        return b""

    def read(self, n):
        with self.lock:
            d = bytes(self.buf[:n]); del self.buf[:n]
        return d

    def reset_input_buffer(self):
        with self.lock:
            self.buf.clear()

    def close(self):
        pass


def imagen_demo(clase, rng):
    """Dibujo esquematico 96x96 (NO es una foto: solo para ensayar el flujo)."""
    from PIL import Image, ImageDraw
    f = rng.randint(150, 210)
    im = Image.new("L", (96, 96), f); d = ImageDraw.Draw(im)
    if clase == "RES":
        d.line([(5, 48), (91, 48)], fill=230, width=2); d.rounded_rectangle([28, 40, 68, 56], 6, fill=rng.randint(60, 110))
    elif clase == "CAP":
        d.ellipse([30, 22, 66, 58], fill=rng.randint(30, 90)); d.line([(42, 58), (42, 90)], fill=235, width=2); d.line([(54, 58), (54, 90)], fill=235, width=2)
    elif clase == "DIO":
        d.line([(5, 48), (91, 48)], fill=230, width=2); d.rectangle([32, 43, 64, 53], fill=rng.randint(10, 50)); d.rectangle([56, 43, 60, 53], fill=235)
    elif clase == "TRA":
        d.chord([30, 22, 66, 58], 180, 360, fill=rng.randint(10, 50)); d.rectangle([30, 40, 66, 48], fill=rng.randint(10, 50))
        for x in (38, 48, 58):
            d.line([(x, 48), (x, 90)], fill=235, width=2)
    else:
        for x in (38, 48, 58):
            d.ellipse([x - 2, 62, x + 2, 66], fill=rng.randint(20, 60))
    return im.rotate(rng.uniform(-180, 180), fillcolor=f)


# =============================================================================
#                                 ESTADO
# =============================================================================
class App:
    def __init__(self, demo):
        self.demo = demo
        self.dataset = AQUI / ("dataset_demo" if demo else "dataset")
        self.bandas = AQUI / ("dataset_bandas_demo" if demo else "dataset_bandas")
        self.salida_colores = (AQUI / "resultados_demo" / "modelo_colores_demo.h" if demo else
                               AQUI.parent / "firmware" / "ElectroVision_ESP32CAM" / "modelo_colores.h")
        self.modo = None
        self.resultados = AQUI / ("resultados_demo" if demo else "resultados_entrenamiento")
        # En demo el modelo NO se escribe en el firmware (no es un modelo real)
        self.salida_modelo = (self.resultados / "modelo_cnn_demo.h" if demo else
                              AQUI.parent / "firmware" / "ElectroVision_ESP32CAM" / "modelo_cnn.h")
        self.csv = AQUI / (f"pruebas_demo.csv" if demo else f"pruebas_{datetime.date.today():%Y%m%d}.csv")
        self.arduino = self.camara = None
        self.lock_cam = threading.Lock()
        self.inspecciones = []
        self.etiqueta = {"clase_real": "", "esperado": "", "nota": ""}
        self.proc = None
        self.historial = []
        self._cargar_csv()

    # ---------------------------------------------------------------- conexion
    def conectar(self, rol, puerto):
        self.desconectar(rol)
        s = SerieSimulada(rol) if self.demo else abrir_serie(puerto, 115200)
        setattr(self, rol, s)
        if rol == "arduino":
            threading.Thread(target=self._leer_arduino, args=(s,), daemon=True).start()
        BUS.publicar("conexion", rol=rol, puerto=puerto if not self.demo else "DEMO", ok=True)

    def desconectar(self, rol):
        s = getattr(self, rol)
        setattr(self, rol, None)
        if s:
            try:
                s.close()
            except Exception:
                pass
            BUS.publicar("conexion", rol=rol, ok=False)

    def _leer_arduino(self, s):
        while self.arduino is s:
            try:
                linea = s.readline().decode(errors="ignore").strip()
            except Exception as e:
                BUS.publicar("linea", origen="arduino", texto=f"[error de puerto] {e}")
                self.desconectar("arduino")
                return
            if not linea:
                continue
            BUS.publicar("linea", origen="arduino", texto=linea)
            if linea.startswith("RESULTADO,"):
                self._registrar(linea)
            elif linea.startswith("MODO,"):
                self.modo = linea.split(",")[1].strip()
                BUS.publicar("modo", modo=self.modo)
            elif linea.startswith("VISION,"):
                c = linea.split(",")
                if len(c) >= 7:
                    BUS.publicar("vision", clase=c[1], conf=c[2], ms=c[3], nominal=c[4], tol=c[5])

    # ------------------------------------------------------------- inspeccion
    def _registrar(self, linea):
        campos = linea.split(",")[1:]
        if len(campos) == 10:                      # firmware anterior: sin codigo de colores ni modo
            campos += ["0", "0", ""]
        if len(campos) != len(CAMPOS_ARDUINO):
            return
        if campos[-1]:
            self.modo = campos[-1]
        fila = {"fecha": datetime.datetime.now().isoformat(timespec="seconds"), **self.etiqueta,
                **dict(zip(CAMPOS_ARDUINO, campos))}
        self.inspecciones.append(fila)
        nuevo = not self.csv.exists()
        if not nuevo:
            with self.csv.open(encoding="utf-8") as f:
                cab = f.readline().strip().split(",")
            if "modo" not in cab:                 # CSV de una version anterior: se empieza uno nuevo
                self.csv.rename(self.csv.with_name(self.csv.stem + f"_v3_{int(time.time())}.csv"))
                nuevo = True
        with self.csv.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["fecha", "clase_real", "esperado", "nota"] + CAMPOS_ARDUINO)
            if nuevo:
                w.writeheader()
            w.writerow(fila)
        BUS.publicar("inspeccion", fila=fila, resumen=self.resumen())

    def _cargar_csv(self):
        if self.csv.exists():
            with self.csv.open(encoding="utf-8") as f:
                self.inspecciones = list(csv.DictReader(f))

    def resumen(self):
        """Metricas de la sesion (solo filas con etiqueta real)."""
        filas = self.inspecciones
        md = {r: {p: 0 for p in ESTADOS} for r in ESTADOS}
        mv = {r: {p: 0 for p in CLASES + ["NADA", "---"]} for r in CLASES}
        for f in filas:
            if f.get("esperado") in md and f.get("estado") in md:
                md[f["esperado"]][f["estado"]] += 1
            if f.get("clase_real") in mv and f.get("vision") in mv[f["clase_real"]]:
                mv[f["clase_real"]][f["vision"]] += 1
        nd = sum(sum(r.values()) for r in md.values())
        nv = sum(sum(r.values()) for r in mv.values())
        t = sorted(float(f["ms_total"]) for f in filas if f.get("ms_total"))
        return {
            "n": len(filas), "n_etiquetadas": nd,
            "matriz_decision": md, "matriz_vision": mv,
            "exactitud_decision": (sum(md[e][e] for e in ESTADOS) / nd) if nd else None,
            "exactitud_vision": (sum(mv[c][c] for c in CLASES) / nv) if nv else None,
            "t_media_ms": (sum(t) / len(t)) if t else None,
            "t_max_ms": t[-1] if t else None,
            "conteo_estados": {e: sum(f.get("estado") == e for f in filas) for e in ESTADOS},
        }

    def poner_modo(self, modo):
        """El firmware cambia de modo en ciclo ('m' = pulsacion larga del boton)."""
        if modo not in MODOS:
            raise ValueError("modo no valido")
        if not self.arduino:
            raise RuntimeError("Conecte el Arduino (pestana Diagnostico)")
        actual = MODOS.index(self.modo) if self.modo in MODOS else 0
        for _ in range((MODOS.index(modo) - actual) % 3):
            self.arduino.write(b"m"); time.sleep(0.6)

    # ------------------------------------------------- bandas de color (IA 2)
    def _leer_imagen(self, s, cmd, prefijo, bpp):
        s.reset_input_buffer()
        s.write(cmd)
        t0 = time.time()
        while time.time() - t0 < 10:
            linea = s.readline().decode(errors="ignore").strip()
            if not linea.startswith(prefijo + " "):
                continue
            _, w, h = linea.split()
            w, h = int(w), int(h)
            n = w * h * bpp
            datos, t1 = b"", time.time()
            while len(datos) < n and time.time() - t1 < 8:
                datos += s.read(n - len(datos))
            if len(datos) != n:
                raise RuntimeError(f"imagen incompleta ({len(datos)}/{n} bytes)")
            return w, h, datos
        raise RuntimeError("La ESP32-CAM no respondio (revise el puerto o pulse RST)")

    def foto_color(self, valor, tol, bandas):
        """Foto a color de una resistencia de valor CONOCIDO (dataset del lector de bandas)."""
        import numpy as np
        from PIL import Image
        import entrenar_colores as ec
        valor, tol, bandas = float(valor), float(tol), int(bandas)
        if not (0.1 <= valor <= 1e9) or tol not in TOLERANCIAS or bandas not in (4, 5):
            raise ValueError("valor, tolerancia o numero de bandas no valido")
        ec.colores_de(valor, tol, bandas)          # comprueba que se pueda escribir con bandas
        if not self.camara:
            raise RuntimeError("Conecte la ESP32-CAM (pestana Diagnostico)")
        with self.lock_cam:
            s = self.camara
            if isinstance(s, SerieSimulada):
                s.color = (valor, tol, bandas)
            w, h, datos = self._leer_imagen(s, b"k", "IMGC", 2)
        v = np.frombuffer(datos, np.uint8).reshape(h, w, 2).astype(np.uint16)
        v = (v[..., 0] << 8) | v[..., 1]
        rgb = np.stack([((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], -1)
        self.bandas.mkdir(parents=True, exist_ok=True)
        et = self._etiquetas_bandas()
        nums = [int(n[2:6]) for n in et if re.fullmatch(r"R_\d{4}\.png", n)]
        nombre = f"R_{(max(nums) + 1 if nums else 1):04d}.png"
        Image.fromarray(rgb.astype(np.uint8)).save(self.bandas / nombre)
        et[nombre] = {"valor": valor, "tol": tol, "bandas": bandas}
        (self.bandas / "etiquetas.json").write_text(json.dumps(et, indent=1), encoding="utf-8")
        info = self.info_bandas()
        BUS.publicar("bandas", info=info)
        return nombre

    def _etiquetas_bandas(self):
        p = self.bandas / "etiquetas.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def guardar_linea(self, d):
        linea = {k: int(d[k]) for k in ("x0", "y0", "x1", "y1")}
        linea["ancho"] = max(1, min(6, int(d.get("ancho", 2))))
        if not all(0 <= linea[k] < (160 if k[0] == "x" else 120) for k in ("x0", "y0", "x1", "y1")):
            raise ValueError("linea fuera de la imagen")
        self.bandas.mkdir(parents=True, exist_ok=True)
        (self.bandas / "linea.json").write_text(json.dumps(linea, indent=1), encoding="utf-8")
        BUS.publicar("bandas", info=self.info_bandas())

    def info_bandas(self):
        et = self._etiquetas_bandas()
        p = self.bandas / "linea.json"
        m = self.bandas / "resultados" / "metricas_colores.json"
        return {"n": len(et), "ultimas": sorted(et)[-8:][::-1], "etiquetas": {k: et[k] for k in sorted(et)[-8:]},
                "linea": json.loads(p.read_text(encoding="utf-8")) if p.exists() else None,
                "metricas": json.loads(m.read_text(encoding="utf-8")) if m.exists() else None}

    def descartar_banda(self, nombre):
        if not re.fullmatch(r"(R_\d{4}|ext_[a-z]+_[0-9a-f]{10})\.png", nombre):
            raise ValueError("nombre no valido")
        et = self._etiquetas_bandas()
        et.pop(nombre, None)
        (self.bandas / "etiquetas.json").write_text(json.dumps(et, indent=1), encoding="utf-8")
        destino = self.bandas / "_descartadas"; destino.mkdir(exist_ok=True)
        if (self.bandas / nombre).exists():
            (self.bandas / nombre).replace(destino / f"{int(time.time()*1000)}_{nombre}")
        BUS.publicar("bandas", info=self.info_bandas())

    def entrenar_colores(self):
        import os
        cmd = [sys.executable, "-u", str(AQUI / "entrenar_colores.py"), "--datos", str(self.bandas),
               "--salida", str(self.salida_colores)]
        self.salida_colores.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(cmd, cwd=AQUI, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=600,
                           creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
        info = self.info_bandas()
        BUS.publicar("bandas", info=info)
        return {"ok": r.returncode == 0, "log": (r.stdout + r.stderr)[-4000:], "info": info}

    # ---------------------------------------------------------------- almacen de fotos
    def almacen(self, accion, d=None):
        """Importa fotos de una carpeta (celular o repositorio), hace respaldo o resumen (almacen_fotos.py)."""
        import os
        d = d or {}
        cmd = [sys.executable, "-u", str(AQUI / "almacen_fotos.py")] + (["--demo"] if self.demo else [])
        if accion == "importar":
            carpeta = pathlib.Path(str(d.get("carpeta", "")).strip().strip('"'))
            if not carpeta.is_dir():
                raise ValueError(f"No existe la carpeta: {carpeta}")
            origen = d.get("origen", "celular")
            if origen not in ("celular", "repositorio"):
                raise ValueError("origen no valido")
            extra = ["--origen", origen, "--fuente", str(d.get("fuente", ""))[:200], "--licencia", str(d.get("licencia", ""))[:60]]
            if d.get("ia") == "IA2":
                cmd += ["importar-bandas", str(carpeta)] + extra
                if str(d.get("valor", "")).strip():
                    cmd += ["--valor", str(d["valor"]).strip()[:12]]
                if d.get("tol"):
                    cmd += ["--tol", str(float(d["tol"]))]
            else:
                clase = d.get("clase", "auto")
                if clase not in CLASES_DATASET + ["auto"]:
                    raise ValueError("clase no valida")
                cmd += ["importar", str(carpeta), "--clase", clase] + extra
        elif accion in ("resumen", "empaquetar", "verificar"):
            cmd.append(accion)
        else:
            raise ValueError("accion no valida")
        r = subprocess.run(cmd, cwd=AQUI, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=900,
                           creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
        if accion == "importar":
            BUS.publicar("dataset", info=self.info_dataset())
            BUS.publicar("bandas", info=self.info_bandas())
        return {"ok": r.returncode == 0, "log": (r.stdout + r.stderr)[-4000:]}

    # ---------------------------------------------------------------- camara
    def foto(self, clase):
        if clase not in CLASES_DATASET:
            raise ValueError("clase no valida")
        if not self.camara:
            raise RuntimeError("Conecte la ESP32-CAM (pestana Diagnostico)")
        from PIL import Image
        with self.lock_cam:
            s = self.camara
            if isinstance(s, SerieSimulada):
                s.clase_foto = clase
            s.reset_input_buffer()
            s.write(b"c")
            t0 = time.time()
            while time.time() - t0 < 8:
                linea = s.readline().decode(errors="ignore").strip()
                if not linea.startswith("IMG"):
                    continue
                _, w, h = linea.split()
                w, h = int(w), int(h)
                datos, t1 = b"", time.time()
                while len(datos) < w * h and time.time() - t1 < 4:
                    datos += s.read(w * h - len(datos))
                if len(datos) != w * h:
                    raise RuntimeError(f"imagen incompleta ({len(datos)}/{w*h} bytes)")
                img = Image.frombytes("L", (w, h), datos)
                break
            else:
                raise RuntimeError("La ESP32-CAM no respondio (revise el puerto o pulse RST)")
        carpeta = self.dataset / clase
        carpeta.mkdir(parents=True, exist_ok=True)
        nums = [int(p.stem.split("_")[-1]) for p in carpeta.glob(f"{clase}_*.png") if p.stem.split("_")[-1].isdigit()]
        ruta = carpeta / f"{clase}_{(max(nums) + 1 if nums else 1):04d}.png"
        img.save(ruta)
        BUS.publicar("dataset", info=self.info_dataset())
        return ruta.name

    def predecir(self):
        if not self.camara:
            raise RuntimeError("Conecte la ESP32-CAM (pestana Diagnostico)")
        with self.lock_cam:
            s = self.camara
            s.reset_input_buffer(); s.write(b"p")
            t0 = time.time()
            while time.time() - t0 < 10:
                linea = s.readline().decode(errors="ignore").strip()
                if linea.startswith("PRED"):
                    prob = {k: float(v) for k, v in re.findall(r"(\w+)=([0-9.]+)", linea)}
                    m = re.search(r"\((\d+) ms\)", linea)
                    return {"prob": prob, "ms": int(m.group(1)) if m else None, "texto": linea}
                if linea.startswith(("Sin modelo", "ERR")):
                    raise RuntimeError(linea)
        raise RuntimeError("La ESP32-CAM no respondio")

    def info_dataset(self):
        info = {}
        for c in CLASES_DATASET:
            arch = sorted((self.dataset / c).glob("*.png"), key=lambda p: p.stat().st_mtime) if (self.dataset / c).exists() else []
            info[c] = {"n": len(arch), "ultimas": [p.name for p in arch[-12:]][::-1]}
        return info

    def descartar(self, clase, nombre):
        """Mueve la foto a dataset/_descartadas (no se borra: se puede recuperar)."""
        ruta = self._ruta_dataset(clase, nombre)
        destino = self.dataset / "_descartadas"
        destino.mkdir(parents=True, exist_ok=True)
        ruta.replace(destino / f"{clase}_{int(time.time()*1000)}_{nombre}")
        BUS.publicar("dataset", info=self.info_dataset())

    def _ruta_dataset(self, clase, nombre):
        if clase not in CLASES_DATASET or not re.fullmatch(r"[A-Za-z0-9_\-]+\.png", nombre):
            raise ValueError("ruta no valida")
        ruta = self.dataset / clase / nombre
        if not ruta.exists():
            raise FileNotFoundError(nombre)
        return ruta

    # ----------------------------------------------------------- entrenamiento
    def entrenar(self, epocas):
        if self.proc and self.proc.poll() is None:
            raise RuntimeError("Ya hay un entrenamiento en curso")
        info = self.info_dataset()
        con_fotos = [c for c in CLASES if info[c]["n"] >= 10]
        if len(con_fotos) < 2:
            raise RuntimeError("Faltan fotos: se necesitan al menos 2 clases con 10+ fotos (recomendado 150+). "
                               "Las clases sin fotos (por ejemplo CAP si no tiene capacitores) se omiten.")
        cmd = [sys.executable, "-u", str(AQUI / "entrenar_modelo.py"), "--datos", str(self.dataset),
               "--salida", str(self.salida_modelo), "--resultados", str(self.resultados),
               "--epocas", str(int(epocas)), "--hilos", "2"]
        flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)   # Windows: prioridad baja
        self.historial = []
        import os
        entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
        self.proc = subprocess.Popen(cmd, cwd=AQUI, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=entorno,
                                     text=True, encoding="utf-8", errors="replace", creationflags=flags)
        threading.Thread(target=self._seguir_entrenamiento, args=(self.proc, int(epocas)), daemon=True).start()

    def _seguir_entrenamiento(self, proc, epocas):
        patron = re.compile(r"epoca\s+(\d+)/(\d+)\s+perdida ([\d.]+)\s+exactitud ([\d.]+)\s+val_exactitud ([\d.]+)")
        BUS.publicar("entreno", fase="inicio", epocas=epocas)
        for linea in proc.stdout:
            linea = linea.rstrip()
            m = patron.search(linea)
            if m:
                ep, tot, perd, acc, vacc = m.groups()
                punto = {"epoca": int(ep), "perdida": float(perd), "acc": float(acc), "val_acc": float(vacc)}
                self.historial.append(punto)
                BUS.publicar("entreno", fase="epoca", total=int(tot), punto=punto)
            BUS.publicar("entreno", fase="log", texto=linea)
        codigo = proc.wait()
        BUS.publicar("entreno", fase="fin", ok=codigo == 0, codigo=codigo, metricas=self.metricas())

    def detener(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def metricas(self):
        p = self.resultados / "metricas.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def estado(self):
        return {"demo": self.demo, "arduino": self.arduino is not None, "camara": self.camara is not None,
                "dataset": self.info_dataset(), "metricas": self.metricas(),
                "entrenando": bool(self.proc and self.proc.poll() is None), "historial": self.historial,
                "inspecciones": self.inspecciones[-50:], "resumen": self.resumen(),
                "etiqueta": self.etiqueta, "csv": self.csv.name, "salida_modelo": str(self.salida_modelo),
                "modo": self.modo, "bandas": self.info_bandas(), "salida_colores": str(self.salida_colores)}


# =============================================================================
#                                  HTTP
# =============================================================================
APP: App = None
PUERTO = 8765


class Manejador(BaseHTTPRequestHandler):
    server_version = "ElectroVision/1.0"

    def log_message(self, *a):          # silencioso
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _archivo(self, ruta: pathlib.Path):
        tipo = TIPOS_WEB.get(ruta.suffix.lower())
        if not tipo or not ruta.is_file():
            return self._json({"error": "no encontrado"}, 404)
        datos = ruta.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        if not self._host_ok():
            return self._json({"error": "host no permitido"}, 403)
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path in ("/", "/index.html"):
                return self._archivo(WEB / "index.html")
            if u.path.startswith("/web/"):
                nombre = u.path[5:]
                if not re.fullmatch(r"[a-z0-9_\-]+\.(css|js|svg|png)", nombre):
                    return self._json({"error": "no encontrado"}, 404)
                return self._archivo(WEB / nombre)
            if u.path == "/api/estado":
                return self._json(APP.estado())
            if u.path == "/api/puertos":
                try:
                    from serial.tools import list_ports
                    puertos = [{"puerto": p.device, "desc": p.description} for p in list_ports.comports()]
                except ImportError:
                    puertos = []
                return self._json({"puertos": puertos})
            if u.path == "/api/foto":
                return self._archivo(APP._ruta_dataset(q["clase"][0], q["nombre"][0]))
            if u.path == "/api/foto-color":
                nombre = q.get("nombre", [""])[0]
                if not re.fullmatch(r"(R_\d{4}|ext_[a-z]+_[0-9a-f]{10})\.png", nombre):
                    raise ValueError("nombre no valido")
                return self._archivo(APP.bandas / nombre)
            if u.path == "/api/resultado-imagen":       # curvas / matriz de entrenamiento
                nombre = q.get("nombre", [""])[0]
                if nombre not in ("curvas_entrenamiento.png", "matriz_confusion_cnn.png"):
                    return self._json({"error": "no encontrado"}, 404)
                return self._archivo(APP.resultados / nombre)
            if u.path == "/api/eventos":
                return self._eventos()
            return self._json({"error": "no encontrado"}, 404)
        except (ValueError, KeyError, FileNotFoundError) as e:
            return self._json({"error": str(e)}, 400)

    def do_POST(self):
        if not self._host_ok():
            return self._json({"error": "host no permitido"}, 403)
        # Solo JSON: un formulario de otra pagina web no puede enviar este tipo sin permiso (CORS)
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._json({"error": "se espera JSON"}, 415)
        n = min(int(self.headers.get("Content-Length") or 0), 10000)
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "JSON invalido"}, 400)
        ruta = urlparse(self.path).path
        try:
            if ruta == "/api/conectar":
                if d.get("rol") not in ("arduino", "camara"):
                    raise ValueError("rol no valido")
                APP.conectar(d["rol"], d.get("puerto", ""))
                return self._json({"ok": True})
            if ruta == "/api/desconectar":
                if d.get("rol") not in ("arduino", "camara"):
                    raise ValueError("rol no valido")
                APP.desconectar(d["rol"])
                return self._json({"ok": True})
            if ruta == "/api/arduino":
                c = str(d.get("cmd", ""))[:1]
                if c not in COMANDOS_ARDUINO:
                    raise ValueError("comando no valido")
                if not APP.arduino:
                    raise RuntimeError("Conecte el Arduino (pestana Diagnostico)")
                APP.arduino.write(c.encode())
                return self._json({"ok": True})
            if ruta == "/api/foto":
                nombre = APP.foto(d.get("clase", ""))
                return self._json({"ok": True, "nombre": nombre, "dataset": APP.info_dataset()})
            if ruta == "/api/modo":
                APP.poner_modo(d.get("modo", ""))
                return self._json({"ok": True})
            if ruta == "/api/foto-color":
                nombre = APP.foto_color(d.get("valor", 0), d.get("tol", 5), d.get("bandas", 4))
                return self._json({"ok": True, "nombre": nombre, "bandas": APP.info_bandas()})
            if ruta == "/api/linea":
                APP.guardar_linea(d)
                return self._json({"ok": True, "bandas": APP.info_bandas()})
            if ruta == "/api/descartar-banda":
                APP.descartar_banda(d.get("nombre", ""))
                return self._json({"ok": True, "bandas": APP.info_bandas()})
            if ruta == "/api/almacen":
                return self._json(APP.almacen(d.get("accion", ""), d))
            if ruta == "/api/entrenar-colores":
                return self._json(APP.entrenar_colores())
            if ruta == "/api/descartar":
                APP.descartar(d.get("clase", ""), d.get("nombre", ""))
                return self._json({"ok": True, "dataset": APP.info_dataset()})
            if ruta == "/api/predecir":
                return self._json(APP.predecir())
            if ruta == "/api/etiqueta":
                cr, es = d.get("clase_real", ""), d.get("esperado", "")
                if cr not in CLASES + [""] or es not in ESTADOS + [""]:
                    raise ValueError("etiqueta no valida")
                APP.etiqueta = {"clase_real": cr, "esperado": es, "nota": str(d.get("nota", ""))[:80].replace(",", ";")}
                return self._json({"ok": True})
            if ruta == "/api/entrenar":
                APP.entrenar(max(5, min(200, int(d.get("epocas", 60)))))
                return self._json({"ok": True})
            if ruta == "/api/detener":
                APP.detener()
                return self._json({"ok": True})
            return self._json({"error": "no encontrado"}, 404)
        except (ValueError, KeyError, FileNotFoundError) as e:
            return self._json({"error": str(e)}, 400)
        except Exception as e:            # errores de hardware: se muestran en la interfaz
            return self._json({"error": str(e)}, 409)

    def _eventos(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        q = BUS.suscribir()
        try:
            while True:
                try:
                    msg = q.get(timeout=15)
                    self.wfile.write(f"data: {msg}\n\n".encode("utf-8"))
                except queue.Empty:
                    self.wfile.write(b": latido\n\n")        # mantiene viva la conexion
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            BUS.salir(q)


def main():
    global APP
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="Sin hardware: dispositivos SIMULADOS")
    ap.add_argument("--puerto-web", type=int, default=PUERTO)
    ap.add_argument("--no-abrir", action="store_true", help="No abrir el navegador")
    args = ap.parse_args()
    APP = App(args.demo)
    srv = ThreadingHTTPServer(("127.0.0.1", args.puerto_web), Manejador)
    srv.daemon_threads = True
    url = f"http://127.0.0.1:{args.puerto_web}/"
    print(f"ElectroVision AI - panel en {url}" + ("   [MODO DEMO: datos simulados]" if args.demo else ""))
    print("Cierre esta ventana (o Ctrl+C) para salir.")
    if not args.no_abrir:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        APP.detener()


if __name__ == "__main__":
    main()
