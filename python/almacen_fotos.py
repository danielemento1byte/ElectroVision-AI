"""
Almacen de fotos de entrenamiento de ElectroVision AI.

Junta en un solo lugar las fotos de las DOS IAs, venga de donde vengan, y
las deja en el formato que usa la ESP32-CAM:

  origen "camara"      fotos tomadas con la ESP32-CAM desde el panel (ya estan en formato)
  origen "celular"     fotos de sus piezas tomadas con el celular
  origen "repositorio" fotos de un dataset publico (Roboflow, Hugging Face, Kaggle...)
                       que USTED descargo, respetando su licencia

Cada foto importada queda registrada en un manifiesto con su origen, fuente,
licencia, fecha y huella (sha1), para saber siempre de donde salio y no
repetirla. Las fotos externas se usan SOLO para entrenar: la exactitud se
mide con fotos de la propia ESP32-CAM, que es la camara que se usara.

Uso (dentro de la carpeta python):
  python almacen_fotos.py resumen
  python almacen_fotos.py importar CARPETA --clase RES --origen celular
  python almacen_fotos.py importar CARPETA --clase auto --origen repositorio --fuente URL --licencia "CC BY 4.0"
  python almacen_fotos.py importar-bandas CARPETA --origen celular [--valor 4.7k --tol 1 --bandas 5]
  python almacen_fotos.py empaquetar           (respaldo .zip para guardar o compartir)
  python almacen_fotos.py verificar            (duplicados y archivos ilegibles)

--clase auto  usa el nombre de la subcarpeta (resistor, capacitor, diode, led,
              transistor, resistencia, diodo...) como hacen las exportaciones
              en formato "carpetas por clase" de los repositorios.
Para las bandas, el valor puede ir en el nombre del archivo: 4k7_01.jpg,
10k_1pct_5b.jpg, 220R_5pct_4b.jpg (sin --valor).

Solo usa numpy y Pillow (ya instalados). Memoria: una foto a la vez.
"""
import argparse, csv, datetime, hashlib, json, math, pathlib, re, sys, zipfile

import numpy as np
from PIL import Image, ImageOps

AQUI = pathlib.Path(__file__).resolve().parent
EXT = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
CLASES = ["RES", "CAP", "DIO", "TRA", "NADA"]
SINONIMOS = {
    "RES": ["res", "resistor", "resistors", "resistencia", "resistencias", "resistance"],
    "CAP": ["cap", "capacitor", "capacitors", "capacitores", "condensador", "condensadores", "electrolytic", "ceramic"],
    "DIO": ["dio", "diode", "diodes", "diodo", "diodos", "led", "leds"],
    "TRA": ["tra", "transistor", "transistors", "transistores", "bjt", "npn", "pnp"],
    "NADA": ["nada", "fondo", "background", "empty", "vacio"],
}
CAMPOS = ["archivo", "ia", "clase", "origen", "fuente", "licencia", "fecha", "sha1", "original"]


def carpeta_ia1(demo=False):
    return AQUI / ("dataset_demo" if demo else "dataset")


def carpeta_ia2(demo=False):
    return AQUI / ("dataset_bandas_demo" if demo else "dataset_bandas")


# ----------------------------------------------------------------- manifiesto
def leer_manifiesto(raiz):
    m = raiz / "manifiesto.csv"
    if not m.exists():
        return []
    with m.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def agregar_manifiesto(raiz, filas):
    m = raiz / "manifiesto.csv"
    nuevo = not m.exists()
    raiz.mkdir(parents=True, exist_ok=True)
    with m.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CAMPOS)
        if nuevo:
            w.writeheader()
        w.writerows(filas)


def sha1(ruta):
    return hashlib.sha1(ruta.read_bytes()).hexdigest()


def fotos_de(carpeta):
    return sorted(p for p in carpeta.rglob("*") if p.suffix.lower() in EXT and p.is_file())


def abrir(ruta):
    im = Image.open(ruta)
    return ImageOps.exif_transpose(im).convert("RGB")    # fotos de celular giradas


def recorte(im, ancho, alto):
    """Recorte central con la proporcion pedida y reescalado (como el encuadre de la ESP32-CAM)."""
    return ImageOps.fit(im, (ancho, alto), Image.BILINEAR, centering=(0.5, 0.5))


def clase_de(ruta, base, clase):
    if clase != "auto":
        return clase
    for parte in [p.lower() for p in ruta.relative_to(base).parts[:-1]][::-1] + [ruta.stem.lower()]:
        for c, nombres in SINONIMOS.items():
            if parte in nombres or any(re.split(r"[^a-z]+", parte)[0] == n for n in nombres):
                return c
    return None


# ----------------------------------------------------------------- IA 1
def importar(args):
    base = pathlib.Path(args.carpeta)
    if not base.is_dir():
        sys.exit(f"No existe la carpeta {base}")
    raiz = carpeta_ia1(args.demo)
    vistos = {f["sha1"] for f in leer_manifiesto(raiz)}
    filas, saltadas, sin_clase, n = [], 0, 0, {}
    for ruta in fotos_de(base):
        c = clase_de(ruta, base, args.clase)
        if c not in CLASES:
            sin_clase += 1; continue
        h = sha1(ruta)
        if h in vistos:
            saltadas += 1; continue
        try:
            im = recorte(abrir(ruta), 96, 96).convert("L")     # mismo formato que la CNN: gris 96x96
        except OSError:
            print(f"   ilegible: {ruta.name}"); continue
        destino = raiz / c / f"ext_{args.origen}_{h[:10]}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        im.save(destino)
        vistos.add(h); n[c] = n.get(c, 0) + 1
        filas.append(dict(archivo=f"{c}/{destino.name}", ia="IA1", clase=c, origen=args.origen, fuente=args.fuente,
                          licencia=args.licencia, fecha=datetime.date.today().isoformat(), sha1=h, original=ruta.name))
    agregar_manifiesto(raiz, filas)
    print(f"Importadas {len(filas)} fotos a {raiz}: " + (", ".join(f"{c} {k}" for c, k in n.items()) or "ninguna"))
    if saltadas:
        print(f"   {saltadas} ya estaban (misma huella): no se repiten")
    if sin_clase:
        print(f"   {sin_clase} sin clase reconocible: use --clase RES|CAP|DIO|TRA|NADA o nombre las subcarpetas")
    if args.origen != "camara":
        print("   Nota: las fotos externas solo se usan para ENTRENAR; la exactitud se mide con fotos de la ESP32-CAM.")


# ----------------------------------------------------------------- IA 2
def valor_de_texto(txt):
    """'4k7', '4.7k', '220R', '1M', '10k' -> ohmios (o None)."""
    m = re.match(r"^(\d+(?:[.,]\d+)?)([rkm]?)(\d*)$", txt.lower())
    if not m:
        return None
    f = {"": 1, "r": 1, "k": 1e3, "m": 1e6}[m.group(2)]
    num = m.group(1).replace(",", ".")
    return float(f"{num}.{m.group(3)}" if m.group(3) else num) * f


def etiqueta_de_nombre(stem):
    partes = re.split(r"[_\s-]+", stem.lower())
    v = valor_de_texto(partes[0]) if partes else None
    tol = next((float(p[:-3]) for p in partes if re.fullmatch(r"\d+(\.\d+)?pct", p)), None)
    nb = next((int(p[:-1]) for p in partes if re.fullmatch(r"[345]b", p)), None)
    return v, tol, nb


def linea_auto(im):
    """Busca la fila mas 'coloreada' (el cuerpo) y sus extremos: linea de la 1a banda a la de tolerancia."""
    a = np.asarray(im, np.float32)
    sat = a.max(2) - a.min(2)
    fila = int(np.argmax(np.convolve(sat.mean(1), np.ones(5) / 5, "same")))
    perfil = np.convolve(sat[fila], np.ones(5) / 5, "same")
    cuerpo = np.flatnonzero(perfil > max(25.0, 0.45 * perfil.max()))
    if len(cuerpo) < 20:
        return None
    x0, x1 = int(cuerpo[0]) + 4, int(cuerpo[-1]) - 4
    return {"x0": x0, "y0": fila, "x1": x1, "y1": fila, "ancho": 2} if x1 - x0 >= 20 else None


def importar_bandas(args):
    base = pathlib.Path(args.carpeta)
    if not base.is_dir():
        sys.exit(f"No existe la carpeta {base}")
    raiz = carpeta_ia2(args.demo); raiz.mkdir(parents=True, exist_ok=True)
    arch_et = raiz / "etiquetas.json"
    etiquetas = json.loads(arch_et.read_text(encoding="utf-8")) if arch_et.exists() else {}
    vistos = {f["sha1"] for f in leer_manifiesto(raiz)}
    linea_fija = None
    if args.linea:
        x0, y0, x1, y1 = (int(v) for v in args.linea.split(","))
        linea_fija = {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "ancho": args.ancho}
    filas, problemas = [], []
    for ruta in fotos_de(base):
        h = sha1(ruta)
        if h in vistos:
            continue
        v, tol, nb = etiqueta_de_nombre(ruta.stem)
        v = valor_de_texto(args.valor) if args.valor else v
        tol = args.tol if args.tol is not None else (tol if tol is not None else 1.0)
        nb = args.bandas or nb or (5 if tol < 5 else 4)
        if not v:
            problemas.append(f"{ruta.name}: sin valor (use --valor o nombre tipo 4k7_01.jpg)"); continue
        im = recorte(abrir(ruta), 160, 120)                   # mismo tamano que la foto a color de la ESP32-CAM
        L = linea_fija or linea_auto(im)
        if not L:
            problemas.append(f"{ruta.name}: no se encontro el cuerpo (foto horizontal, resistencia centrada)"); continue
        nombre = f"ext_{args.origen}_{h[:10]}.png"
        im.save(raiz / nombre)
        etiquetas[nombre] = {"valor": v, "tol": tol, "bandas": nb, "origen": args.origen, "linea": L}
        vistos.add(h)
        filas.append(dict(archivo=nombre, ia="IA2", clase=f"{v:g} ohm {tol:g}%", origen=args.origen, fuente=args.fuente,
                          licencia=args.licencia, fecha=datetime.date.today().isoformat(), sha1=h, original=ruta.name))
    arch_et.write_text(json.dumps(etiquetas, indent=1), encoding="utf-8")
    agregar_manifiesto(raiz, filas)
    print(f"Importadas {len(filas)} fotos de bandas a {raiz}")
    for p in problemas[:15]:
        print("   -", p)
    print("   Cada foto externa lleva su propia linea de lectura (automatica): revise unas cuantas en el panel.")


# ----------------------------------------------------------------- resumen / respaldo
def resumen(args):
    r1, r2 = carpeta_ia1(args.demo), carpeta_ia2(args.demo)
    print(f"IA 1 - tipo de pieza ({r1})   meta: 150+ por clase, la mayoria de la ESP32-CAM")
    for c in CLASES:
        fotos = [p for p in (r1 / c).glob("*") if p.suffix.lower() in EXT] if (r1 / c).exists() else []
        ext = sum(p.name.startswith("ext_") for p in fotos)
        print(f"   {c:5} {len(fotos):4} fotos  (camara {len(fotos) - ext}, externas {ext})")
    et = json.loads((r2 / "etiquetas.json").read_text(encoding="utf-8")) if (r2 / "etiquetas.json").exists() else {}
    por = {}
    for e in et.values():
        o = "sintetico" if e.get("sintetico") else e.get("origen", "camara")
        por[o] = por.get(o, 0) + 1
    valores = {round(e["valor"], 3) for e in et.values()}
    print(f"IA 2 - bandas ({r2})   meta: 30+ resistencias distintas")
    print(f"   {len(et)} fotos, {len(valores)} valores distintos  " + ", ".join(f"{o} {n}" for o, n in por.items()))
    lic = {f["licencia"] or "(sin dato)" for f in leer_manifiesto(r1) + leer_manifiesto(r2) if f["origen"] == "repositorio"}
    if lic:
        print("Licencias de las fotos de repositorios: " + "; ".join(sorted(lic)))


def empaquetar(args):
    hoy = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    destino = AQUI / f"respaldo_fotos_{hoy}.zip"
    n = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for raiz in (carpeta_ia1(args.demo), carpeta_ia2(args.demo)):
            if not raiz.exists():
                continue
            for p in raiz.rglob("*"):
                if p.is_file() and "_descartadas" not in p.parts:
                    z.write(p, p.relative_to(AQUI)); n += 1
    print(f"Respaldo: {destino.name} ({n} archivos, {destino.stat().st_size / 1e6:.1f} MB)")
    print("Guardelo en su Drive o USB. Para restaurarlo, descomprimalo dentro de la carpeta python.")
    return destino


def verificar(args):
    malos, huellas, dup = 0, {}, 0
    for raiz in (carpeta_ia1(args.demo), carpeta_ia2(args.demo)):
        if not raiz.exists():
            continue
        for p in fotos_de(raiz):
            if "_descartadas" in p.parts:
                continue
            try:
                Image.open(p).verify()
            except Exception:
                malos += 1; print("   ilegible:", p.relative_to(AQUI)); continue
            h = sha1(p)
            if h in huellas:
                dup += 1; print(f"   duplicada: {p.relative_to(AQUI)} = {huellas[h].relative_to(AQUI)}")
            huellas[h] = p
    print(f"Revisadas {len(huellas) + dup + malos} fotos: {malos} ilegibles, {dup} duplicadas")


def main():
    ap = argparse.ArgumentParser(description="Almacen de fotos de entrenamiento (IA 1 y IA 2)")
    ap.add_argument("--demo", action="store_true", help="usa las carpetas del modo demo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nombre in ("importar", "importar-bandas"):
        s = sub.add_parser(nombre)
        s.add_argument("carpeta")
        s.add_argument("--origen", choices=["camara", "celular", "repositorio"], default="celular")
        s.add_argument("--fuente", default="", help="URL o descripcion del repositorio")
        s.add_argument("--licencia", default="", help="licencia del repositorio, p. ej. CC BY 4.0")
        if nombre == "importar":
            s.add_argument("--clase", default="auto", help="RES, CAP, DIO, TRA, NADA o auto (por subcarpeta)")
        else:
            s.add_argument("--valor", help="valor de TODAS las fotos (si no va en el nombre)")
            s.add_argument("--tol", type=float, help="tolerancia en %% (azules: 1)")
            s.add_argument("--bandas", type=int, choices=[3, 4, 5])
            s.add_argument("--linea", help="x0,y0,x1,y1 en la foto 160x120 (si no, se busca sola)")
            s.add_argument("--ancho", type=int, default=2)
    for nombre in ("resumen", "empaquetar", "verificar"):
        sub.add_parser(nombre)
    args = ap.parse_args()
    {"importar": importar, "importar-bandas": importar_bandas, "resumen": resumen,
     "empaquetar": empaquetar, "verificar": verificar}[args.cmd](args)


if __name__ == "__main__":
    main()
