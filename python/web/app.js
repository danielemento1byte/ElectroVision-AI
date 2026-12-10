// ElectroVision AI - interfaz del panel local (sin librerias externas: funciona sin Internet)
"use strict";
const $ = (s) => document.querySelector(s);
const ESTADOS = ["COINCIDE", "REVISAR", "NO CONCLUYENTE"];
const ICONO = { "COINCIDE": "✓", "REVISAR": "!", "NO CONCLUYENTE": "?" };
const CLASES = ["RES", "CAP", "DIO", "TRA"];
const META_FOTOS = 150;
// Rampa secuencial (un solo tono, claro -> oscuro) para las matrices
const RAMPA = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
               "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"];
let estado = null, historial = [], totalEpocas = 60, rafagaActiva = false;

// ----------------------------------------------------------------- utilidades
async function api(ruta, cuerpo) {
  const op = cuerpo === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) };
  const r = await fetch(ruta, op);
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || `Error ${r.status}`);
  return d;
}
let tAviso;
function aviso(msg, error = false) {
  const a = $("#aviso");
  a.textContent = msg; a.className = "aviso" + (error ? " error" : ""); a.hidden = false;
  clearTimeout(tAviso); tAviso = setTimeout(() => (a.hidden = true), error ? 7000 : 3500);
}
function el(tag, props = {}, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v; else if (k === "text") e.textContent = v;
    else if (k === "style") e.style.cssText = v; else e.setAttribute(k, v);
  }
  for (const h of hijos) e.append(h);
  return e;
}
const pct = (x, d = 1) => (x === null || x === undefined) ? "—" : `${(x * 100).toFixed(d)} %`;
const claseEstado = (s) => (s || "").replace(" ", "_");
async function conBoton(boton, fn) {
  boton.disabled = true;
  try { await fn(); } catch (e) { aviso(e.message, true); } finally { boton.disabled = false; }
}

// ----------------------------------------------------------------- tooltip
const tip = $("#tip");
function mostrarTip(ev, filas) {
  tip.replaceChildren(...filas.map(([valor, etiqueta, color]) => {
    const r = el("div", { class: "r" });
    if (color) r.append(el("i", { class: "k", style: `background:${color}` }));
    r.append(el("span", { class: "v", text: valor }), el("span", { class: "l", text: etiqueta }));
    return r;
  }));
  tip.hidden = false;
  const x = Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 8);
  const y = Math.min(ev.clientY + 14, innerHeight - tip.offsetHeight - 8);
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const ocultarTip = () => (tip.hidden = true);

// ----------------------------------------------------------------- pestanas
document.querySelectorAll(".pestanas button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll(".pestanas button").forEach((x) => x.setAttribute("aria-selected", x === b));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("activo", p.id === "p-" + b.dataset.p));
  if (b.dataset.p === "diagnostico") cargarPuertos();
}));

// ----------------------------------------------------------------- matriz de confusion
function matriz(contenedor, filasEt, colsEt, valor, { tituloFilas, tituloCols, diagonal = true } = {}) {
  const total = filasEt.reduce((s, r) => s + colsEt.reduce((t, c) => t + valor(r, c), 0), 0);
  if (!total) { contenedor.replaceChildren(el("p", { class: "vacio", text: "Sin datos etiquetados todavía." })); return; }
  const tope = Math.max(...filasEt.flatMap((r) => colsEt.map((c) => valor(r, c))), 1);
  const t = el("table", { role: "grid" });
  const cab = el("tr", {}, el("th", { class: "eje", text: tituloFilas + " \\ " + tituloCols }));
  colsEt.forEach((c) => cab.append(el("th", { text: c })));
  if (diagonal) cab.append(el("th", { text: "Acierto" }));
  t.append(cab);
  for (const r of filasEt) {
    const tr = el("tr", {}, el("th", { class: "fila", text: r }));
    const nFila = colsEt.reduce((s, c) => s + valor(r, c), 0);
    for (const c of colsEt) {
      const v = valor(r, c);
      const i = v ? Math.min(RAMPA.length - 1, Math.round((v / tope) * (RAMPA.length - 1))) : -1;
      const td = el("td", { class: "celda", tabindex: "0", text: v,
        style: i < 0 ? "background:#f4f4f2;color:#9c9c9c" : `background:${RAMPA[i]};color:${i >= 6 ? "#fff" : "#191919"}` });
      const info = (ev) => mostrarTip(ev, [[String(v), `${tituloFilas} ${r} → ${tituloCols} ${c}`],
        [nFila ? pct(v / nFila) : "—", `de la fila ${r}`]]);
      td.addEventListener("pointermove", info); td.addEventListener("pointerleave", ocultarTip);
      td.addEventListener("focus", (ev) => { const b = td.getBoundingClientRect(); info({ clientX: b.right, clientY: b.top }); });
      td.addEventListener("blur", ocultarTip);
      tr.append(td);
    }
    if (diagonal) tr.append(el("td", { class: "acierto", text: nFila ? pct(valor(r, r) / nFila, 0) : "—" }));
    t.append(tr);
  }
  contenedor.replaceChildren(t);
}

// ----------------------------------------------------------------- barras horizontales
function barras(contenedor, datos, { max = 1, meta = null, formato = String, umbrales = [] } = {}) {
  contenedor.replaceChildren(...datos.map(([nombre, v]) => {
    const pista = el("div", { class: "pista2" }, el("span", { class: "base" }),
      el("div", { class: "b", style: `width:${Math.min(100, (v / max) * 100)}%` }));
    if (meta !== null) pista.append(el("span", { class: "meta", style: `left:${(meta / max) * 100}%`, title: `meta ${meta}` }));
    umbrales.forEach((u) => pista.append(el("span", { class: "meta", style: `left:${(u / max) * 100}%`, title: `umbral ${u}` })));
    const fila = el("div", { class: "barra-fila" }, el("span", { class: "nom", text: nombre }), pista,
      el("span", { class: "num", text: formato(v) }));
    fila.addEventListener("pointermove", (ev) => mostrarTip(ev, [[formato(v), nombre]]));
    fila.addEventListener("pointerleave", ocultarTip);
    return fila;
  }));
}

// ----------------------------------------------------------------- curva de aprendizaje
function curva(hist) {
  const cont = $("#curva");
  const W = 620, H = 270, m = { l: 46, r: 64, t: 12, b: 34 };
  const n = Math.max(totalEpocas, hist.length, 2);
  const x = (e) => m.l + ((e - 1) / (n - 1)) * (W - m.l - m.r);
  const y = (v) => m.t + (1 - v) * (H - m.t - m.b);
  const NS = "http://www.w3.org/2000/svg";
  const s = (tag, a) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); return e; };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Exactitud por época" });
  for (const v of [0, 0.25, 0.5, 0.75, 1]) {
    svg.append(s("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "#e7e7e7" : "#c2c2c2", "stroke-width": 1 }));
    const t = s("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }); t.textContent = `${v * 100}%`; svg.append(t);
  }
  const paso = n <= 20 ? 5 : n <= 60 ? 10 : 20;
  for (let e = paso; e <= n; e += paso) {
    const t = s("text", { x: x(e), y: H - m.b + 18, "text-anchor": "middle" }); t.textContent = e; svg.append(t);
  }
  const tx = s("text", { x: (m.l + W - m.r) / 2, y: H - 2, "text-anchor": "middle" }); tx.textContent = "época"; svg.append(tx);
  if (!hist.length) {
    const t = s("text", { x: (m.l + W - m.r) / 2, y: H / 2, "text-anchor": "middle" });
    t.textContent = "La curva aparece aquí durante el entrenamiento"; svg.append(t);
    cont.replaceChildren(svg); return;
  }
  const series = [["acc", "var(--serie-1)", "Entrenamiento"], ["val_acc", "var(--serie-2)", "Validación"]];
  const ultimo = hist[hist.length - 1];
  const yEnd = series.map(([k]) => y(ultimo[k]));
  const separados = Math.abs(yEnd[0] - yEnd[1]) >= 14;     // si chocan, la leyenda y el tooltip bastan
  series.forEach(([k, color, nombre], i) => {
    const d = hist.map((p, j) => `${j ? "L" : "M"}${x(p.epoca).toFixed(1)},${y(p[k]).toFixed(1)}`).join("");
    svg.append(s("path", { d, fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    svg.append(s("circle", { cx: x(ultimo.epoca), cy: yEnd[i], r: 4, fill: color, stroke: "#fff", "stroke-width": 2 }));
    if (separados || i === 1) {
      const t = s("text", { x: x(ultimo.epoca) + 9, y: yEnd[i] + 4, fill: "#191919" });
      t.textContent = `${(ultimo[k] * 100).toFixed(0)}%`; svg.append(t);
    }
  });
  const cruz = s("line", { y1: m.t, y2: H - m.b, stroke: "#191919", "stroke-width": 1, opacity: 0 });
  svg.append(cruz);
  const zona = s("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent" });
  zona.addEventListener("pointermove", (ev) => {
    const b = svg.getBoundingClientRect();
    const ex = ((ev.clientX - b.left) / b.width) * W;
    const ep = Math.round(1 + ((ex - m.l) / (W - m.l - m.r)) * (n - 1));
    const p = hist.reduce((a, q) => Math.abs(q.epoca - ep) < Math.abs(a.epoca - ep) ? q : a, hist[0]);
    cruz.setAttribute("x1", x(p.epoca)); cruz.setAttribute("x2", x(p.epoca)); cruz.setAttribute("opacity", 0.35);
    mostrarTip(ev, [[`Época ${p.epoca}`, ""], [pct(p.acc), "Entrenamiento", "var(--serie-1)"],
      [pct(p.val_acc), "Validación", "var(--serie-2)"], [p.perdida.toFixed(3), "pérdida"]]);
  });
  zona.addEventListener("pointerleave", () => { cruz.setAttribute("opacity", 0); ocultarTip(); });
  svg.append(zona);
  cont.replaceChildren(svg);
}

// ----------------------------------------------------------------- inspeccion
function ultimo(f) {
  $("#ultimo-vacio").hidden = true; $("#ultimo-contenido").hidden = false;
  const e = $("#u-estado");
  e.className = "estado " + claseEstado(f.estado);
  e.querySelector(".icono").textContent = ICONO[f.estado] || "?";
  e.querySelector(".texto").textContent = f.estado;
  $("#u-motivo").textContent = `${f.motivo} · inspección #${f.n}`;
  $("#u-vision").textContent = f.vision; $("#u-conf").textContent = `Pmax ${f.conf}`;
  $("#u-elec").textContent = f.electrico; $("#u-valor").textContent = f.valor;
  $("#u-term").textContent = f.terminales;
  $("#u-tiempo").textContent = `${f.ms_total} ms (visión ${f.ms_vision} ms)`;
  $("#u-barra").style.width = `${Math.min(100, parseFloat(f.conf) * 100)}%`;
  const nom = parseFloat(f.nominal || 0);
  $("#u-bandas").textContent = nom > 0 ? `${fmtOhm(nom)} ±${+parseFloat(f.tol)} % (leído por la cámara)` : "—";
  if (f.modo) ponerModo(f.modo);
}
// Modo VISION: solo la camara (el Arduino envia "VISION,...")
function ultimoVision(v) {
  $("#ultimo-vacio").hidden = true; $("#ultimo-contenido").hidden = false;
  const conf = parseFloat(v.conf), segura = v.clase !== "---" && v.clase !== "NADA" && conf >= 0.8;
  const e = $("#u-estado");
  e.className = "estado VISION";
  e.querySelector(".icono").textContent = "◉";
  e.querySelector(".texto").textContent = `CÁMARA VE ${v.clase}`;
  $("#u-motivo").textContent = segura ? "Modo visión: la cámara está segura" : "Modo visión: la cámara tiene dudas";
  $("#u-vision").textContent = v.clase; $("#u-conf").textContent = `Pmax ${v.conf}`;
  $("#u-elec").textContent = "—"; $("#u-valor").textContent = "(modo visión: no se mide)";
  $("#u-term").textContent = "—"; $("#u-tiempo").textContent = `visión ${v.ms} ms`;
  $("#u-barra").style.width = `${Math.min(100, conf * 100)}%`;
  const nom = parseFloat(v.nominal || 0);
  $("#u-bandas").textContent = nom > 0 ? `${fmtOhm(nom)} ±${+parseFloat(v.tol)} %` : "no leídas";
  if (nom > 0) { aplicarValor(nom, parseFloat(v.tol)); mostrarFuente("camara"); }
  if (vozOn.checked) hablar(`La cámara ve ${NOMBRE_HABLADO[v.clase] || "nada"}` +
    (nom > 0 ? `, con bandas de ${ohmiosHablados(nom)}, más o menos ${numeroHablado(parseFloat(v.tol))} por ciento.` : ".") +
    (segura ? "" : " No está segura."));
}
const NOMBRE_HABLADO = { RES: "una resistencia", CAP: "un capacitor", DIO: "un diodo o LED", TRA: "un transistor" };

// ----------------------------------------------------------------- modos
function ponerModo(m) {
  if (!m) return;
  $("#chip-modo").textContent = `Modo ${{ COMPARACION: "Comparación", FISICO: "Físico", VISION: "Visión" }[m] || m}`;
  document.querySelectorAll(".modo-b").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.modo === m)));
}
document.querySelectorAll(".modo-b").forEach((b) => b.addEventListener("click", () => conBoton(b, async () => {
  await api("/api/modo", { modo: b.dataset.modo });
  aviso(`Cambiando a modo ${b.querySelector("b").textContent}…`);
})));
function resumen(r) {
  $("#m-n").textContent = r.n;
  $("#m-dec").textContent = pct(r.exactitud_decision);
  $("#m-vis").textContent = pct(r.exactitud_vision);
  $("#m-t").textContent = r.t_media_ms ? `${(r.t_media_ms / 1000).toFixed(2)} s` : "—";
  matriz($("#mat-decision"), ESTADOS, ESTADOS, (a, b) => r.matriz_decision[a][b], { tituloFilas: "esperado", tituloCols: "sistema" });
  const cols = [...CLASES, "NADA", "---"];
  matriz($("#mat-vision"), CLASES, cols, (a, b) => r.matriz_vision[a][b], { tituloFilas: "real", tituloCols: "CNN" });
}
function historialTabla(filas) {
  $("#tabla-hist tbody").replaceChildren(...filas.slice().reverse().map((f) => el("tr", {},
    el("td", { text: f.n }), el("td", { text: (f.modo || "—").slice(0, 4) }), el("td", { text: f.clase_real || "—" }), el("td", { text: f.esperado || "—" }),
    el("td", { text: f.vision }), el("td", { text: f.conf }), el("td", { text: f.electrico }), el("td", { text: f.valor }),
    el("td", { text: parseFloat(f.nominal || 0) > 0 ? `${fmtOhm(parseFloat(f.nominal))} ±${+parseFloat(f.tol)}%` : "—" }),
    el("td", {}, el("span", { class: "pill " + claseEstado(f.estado), text: `${ICONO[f.estado] || ""} ${f.estado}` })),
    el("td", { text: f.ms_total }))));
}
async function guardarEtiqueta() {
  try {
    await api("/api/etiqueta", { clase_real: $("#et-clase").value, esperado: $("#et-esperado").value, nota: $("#et-nota").value });
  } catch (e) { aviso(e.message, true); }
}
["#et-clase", "#et-esperado", "#et-nota"].forEach((s) => $(s).addEventListener("change", guardarEtiqueta));
$("#b-inspeccionar").addEventListener("click", (ev) => conBoton(ev.target, async () => {
  await guardarEtiqueta(); await api("/api/arduino", { cmd: "i" }); aviso("Inspeccionando… (≈ 2–4 s)");
}));

// ----------------------------------------------------------------- voz (modo Jarvis)
// Usa la sintesis de voz que ya trae el navegador (sin Internet ni instalar
// nada). Dice el tipo de pieza, su valor, el cajon y si sirve.
const E24 = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91, 100];
function numeroHablado(x) {
  const r = x >= 100 ? Math.round(x) : x >= 10 ? Math.round(x * 10) / 10 : Math.round(x * 100) / 100;
  return String(r).replace(".", " coma ");
}
function ohmiosHablados(r) {
  if (r >= 1e6) return `${numeroHablado(r / 1e6)} megaohmios`;
  if (r >= 1e3) return `${numeroHablado(r / 1e3)} kiloohmios`;
  return `${numeroHablado(r)} ohmios`;
}
function valorComercial(r) {
  let dec = 1;
  while (r / dec >= 100) dec *= 10;
  while (r / dec < 10) dec /= 10;
  const m = r / dec;
  const e = E24.reduce((a, b) => (Math.abs(Math.log(m / b)) < Math.abs(Math.log(m / a)) ? b : a));
  return e * dec;
}
function frasePieza(f) {
  const num = parseFloat((f.valor.match(/-?[\d.]+/) || [])[0]);
  const unidad = (f.valor.match(/Mohm|kohm|ohm|uF|nF/) || [""])[0];
  switch (f.electrico) {
    case "RES": {
      const r = num * ({ Mohm: 1e6, kohm: 1e3, ohm: 1 }[unidad] || 1);
      return `Resistencia de ${ohmiosHablados(r)}. Cajón de ${ohmiosHablados(valorComercial(r))}.`;
    }
    case "CAP": return `Capacitor de ${numeroHablado(num)} ${unidad === "uF" ? "microfaradios" : "nanofaradios"}.`;
    case "DIO": {
      const vf = parseFloat((f.valor.match(/Vf=([\d.]+)/) || [])[1]);
      return `${vf >= 1.5 ? "LED" : "Diodo"}, con caída de ${numeroHablado(vf)} voltios.`;
    }
    case "TRA": {
      const tipo = /PNP/.test(f.valor) ? "P N P" : "N P N";
      const hfe = (f.valor.match(/hFE=([\d.]+)/) || [])[1];
      return `Transistor ${tipo}, ganancia ${hfe}.`;
    }
    case "CORTO": return "Cortocircuito.";
    case "ABIERTO": return "No detecto conducción: pieza abierta o mal puesta.";
    default: return "No pude identificar la pieza.";
  }
}
function fraseResultado(f, fraseBandas, fraseLed) {
  let s = frasePieza(f) + " ";
  if (fraseLed) s += fraseLed + " ";
  if (fraseBandas && f.electrico === "RES" && f.estado === "COINCIDE") {
    // con bandas: el veredicto es la tolerancia (el cajon sobra)
    return `Resistencia de ${ohmiosHablados(parseFloat(f.valor) * ({ Mohm: 1e6, kohm: 1e3 }[(f.valor.match(/Mohm|kohm/) || [])[0]] || 1))}. ` +
      fraseBandas + (/Fuera/.test(fraseBandas) ? " Funciona, pero no la use donde importe el valor exacto." : " Pieza apta para reutilizar.");
  }
  if (fraseBandas) s += fraseBandas + " ";
  if (f.estado === "COINCIDE") {
    s += "Pieza apta para reutilizar.";
    if (/vision/i.test(f.motivo)) s += " La cámara lo confirma.";
  } else if (f.estado === "REVISAR") {
    s += "Pieza no apta.";
    if (/hFE/.test(f.motivo)) s += " Ganancia baja: transistor degradado.";
    else if (/tolerancia/.test(f.motivo)) s += " Su valor real se salió de su tolerancia.";
    else if (/Vision/.test(f.motivo)) s += " La cámara ve otro tipo de pieza.";
  } else s += "Resultado no concluyente. Vuelva a insertarla.";
  return s;
}
function vozEspanol() {
  const voces = speechSynthesis.getVoices();
  return voces.find((v) => v.lang === "es-PE") || voces.find((v) => v.lang === "es-MX" || v.lang === "es-US") ||
         voces.find((v) => v.lang.startsWith("es")) || null;
}
function hablar(texto) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(texto);
  const v = vozEspanol();
  if (v) u.voice = v;
  u.lang = v ? v.lang : "es-ES"; u.rate = 1.05;
  speechSynthesis.speak(u);
}
const vozOn = $("#voz-on");
vozOn.checked = localStorage.getItem("voz") !== "0";
vozOn.addEventListener("change", () => localStorage.setItem("voz", vozOn.checked ? "1" : "0"));
$("#b-voz-prueba").addEventListener("click", () => {
  hablar("Sistema ElectroVision en línea. Inserte un componente.");
  if ("speechSynthesis" in window && !vozEspanol())
    aviso("No hay voz en español instalada: Windows usará otra. Agréguela en Configuración → Hora e idioma → Voz.", true);
});
if ("speechSynthesis" in window) speechSynthesis.getVoices();   // carga la lista de voces

// ----------------------------------------------------------------- codigo de colores
// Valor teorico (bandas) vs. valor real (medido por el circuito del Arduino).
const COL = [
  { n: "negro", c: "#151515" }, { n: "marrón", c: "#7b3f12" }, { n: "rojo", c: "#d32020" },
  { n: "naranja", c: "#f07c12" }, { n: "amarillo", c: "#f5d10f" }, { n: "verde", c: "#1f9a3a" },
  { n: "azul", c: "#1f5fd1" }, { n: "violeta", c: "#7d3cc4" }, { n: "gris", c: "#8a8a8a" }, { n: "blanco", c: "#f4f4f4" }];
const ORO = { n: "oro", c: "#c9a227" }, PLATA = { n: "plata", c: "#c0c0c0" };
const MULT = [{ ...PLATA, f: 0.01 }, { ...ORO, f: 0.1 }, ...COL.map((k, i) => ({ ...k, f: 10 ** i }))];
const TOL = [{ ...COL[1], t: 1 }, { ...COL[2], t: 2 }, { ...ORO, t: 5 }, { ...PLATA, t: 10 },
  { ...COL[5], t: 0.5 }, { ...COL[6], t: 0.25 }, { n: "sin banda", c: "#e8d3a8", t: 20 }];
const PRECISION_CIRCUITO = 2.5;   // % error del circuito (peor caso 2.3 %); igual que PRECISION_PCT del firmware
const bd = { d: [1, 0, 0], m: 4, t: 0 };   // 10 kOhm +-1 % (marron negro negro rojo marron): resistencia azul tipica
const bdOn = $("#bd-on"), bd5 = $("#bd-5");
function mostrarFuente(f) {
  $("#bd-fuente").textContent = f === "camara" ? "Bandas leídas por la cámara (IA 2)." :
    bdOn.checked ? "Bandas elegidas a mano." : "Esperando una lectura de la cámara (o elija las bandas a mano).";
}
$("#bd-azul").addEventListener("change", (ev) => $("#bd-cuerpo").setAttribute("fill", ev.target.checked ? "#4f7fc8" : "#e8d3a8"));

function fmtOhm(r) {
  const [v, u] = r >= 1e6 ? [r / 1e6, " MΩ"] : r >= 1e3 ? [r / 1e3, " kΩ"] : [r, " Ω"];
  return `${+v.toPrecision(3)}${u}`;
}
function nominal() {
  const dig = bd5.checked ? bd.d[0] * 100 + bd.d[1] * 10 + bd.d[2] : bd.d[0] * 10 + bd.d[1];
  return { r: +(dig * MULT[bd.m].f).toPrecision(4), tol: TOL[bd.t].t };
}
function bandasActuales() {
  const n = bd5.checked ? 3 : 2;
  return [...bd.d.slice(0, n).map((i) => COL[i]), MULT[bd.m], TOL[bd.t]];
}
function dibujarBandas() {
  const bs = bandasActuales();
  const xs = bs.length === 5 ? [80, 108, 136, 164, 210] : [84, 116, 148, 206];
  $("#bd-rayas").replaceChildren(...bs.map((b, i) => {
    const r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    Object.entries({ x: xs[i], y: 12, width: 14, height: 46, fill: b.c }).forEach(([k, v]) => r.setAttribute(k, v));
    if (b.n === "sin banda") r.setAttribute("opacity", 0);
    return r;
  }));
  const { r, tol } = nominal();
  $("#bd-nominal").textContent = `${fmtOhm(r)} ±${tol} %`;
  $("#bd-rango").textContent = `Debe medir entre ${fmtOhm(r * (1 - tol / 100))} y ${fmtOhm(r * (1 + tol / 100))} · ` +
    bs.map((b) => b.n).join(" · ");
  if (bdOn.checked && false) {
    const nota = $("#et-nota");
    if (!nota.value || nota.value.startsWith("bandas ")) { nota.value = `bandas ${fmtOhm(r)} ±${tol}%`; guardarEtiqueta(); }
  }
}
function filaColores(titulo, lista, sel, alElegir) {
  const cont = el("div", { class: "bd-colores" });
  lista.forEach((k, i) => {
    const b = el("button", { type: "button", title: k.n, "aria-label": `${titulo}: ${k.n}`, "aria-pressed": String(i === sel) });
    b.style.background = k.c;
    if (["negro", "azul", "violeta", "marrón", "rojo", "verde"].includes(k.n)) b.style.color = "#fff";
    b.textContent = k.t !== undefined ? `${k.t}%` : k.f !== undefined ? (k.f >= 1e6 ? `${k.f / 1e6}M` : k.f >= 1e3 ? `${k.f / 1e3}k` : `×${k.f}`) : String(i);
    b.addEventListener("click", () => { alElegir(i); construirFilas(); });
    cont.append(b);
  });
  return el("div", { class: "bd-fila" }, el("span", { text: titulo }), cont);
}
function construirFilas() {
  const filas = [];
  const n = bd5.checked ? 3 : 2;
  for (let k = 0; k < n; k++)
    filas.push(filaColores(`${k + 1}ª banda`, COL, bd.d[k], (i) => (bd.d[k] = i)));
  filas.push(filaColores("Multiplicador", MULT, bd.m, (i) => (bd.m = i)));
  filas.push(filaColores("Tolerancia", TOL, bd.t, (i) => (bd.t = i)));
  $("#bd-filas").replaceChildren(...filas);
  dibujarBandas();
}
// "4.7k", "4k7", "220", "1M", "22 k" -> bandas
function valorEscrito(txt) {
  const m = txt.trim().toLowerCase().replace(",", ".").replace(/\s|Ω|ohm(ios)?/g, "")
    .match(/^(\d+(?:\.\d+)?)([rkm]?)(\d*)$/);
  if (!m) return null;
  const f = { "": 1, r: 1, k: 1e3, m: 1e6 }[m[2]];
  return parseFloat(m[3] ? `${m[1]}.${m[3]}` : m[1]) * f;
}
// Pone las bandas que corresponden a un valor (y tolerancia). Devuelve false si no se puede.
function aplicarValor(r, tol) {
  if (tol !== undefined) {
    bd5.checked = tol < 5;                       // 1 %, 2 %... = 5 bandas (azul); 5 % / 10 % = 4 bandas
    $("#bd-azul").checked = tol < 5;
    $("#bd-cuerpo").setAttribute("fill", tol < 5 ? "#4f7fc8" : "#e8d3a8");
    const it = TOL.findIndex((k) => Math.abs(k.t - tol) < 1e-6);
    if (it >= 0) bd.t = it;
  }
  const n = bd5.checked ? 3 : 2;
  let e = Math.floor(Math.log10(r)) - (n - 1);
  let dig = Math.round(r / 10 ** e);
  if (dig >= 10 ** n) { dig /= 10; e += 1; }
  const im = MULT.findIndex((k) => Math.abs(Math.log10(k.f) - e) < 1e-6);
  if (im < 0) return false;
  bd.m = im;
  String(dig).padStart(n, "0").split("").forEach((c, i) => (bd.d[i] = +c));
  construirFilas();
  return true;
}
$("#bd-texto").addEventListener("change", (ev) => {
  const r = valorEscrito(ev.target.value);
  if (!r || r < 0.1) { aviso("Valor no válido: escriba por ejemplo 4.7k, 220 o 1M", true); return; }
  if (!aplicarValor(r)) { aviso("Ese valor no se puede escribir con bandas", true); return; }
  bdOn.checked = true; mostrarFuente("manual");
});
bd5.addEventListener("change", () => { if (bd5.checked) bd.d[2] = 0; construirFilas(); });
bdOn.addEventListener("change", () => { dibujarBandas(); mostrarFuente("manual"); if (!bdOn.checked) $("#bd-veredicto").hidden = true; });

// Compara el valor medido con el de las bandas: las que leyo la camara (IA 2)
// o, si no las leyo, las elegidas a mano. Devuelve la frase para la voz (o null).
function compararBandas(f) {
  const caja = $("#bd-veredicto");
  const nomCam = parseFloat(f.nominal || 0);
  if (nomCam > 0) { aplicarValor(nomCam, parseFloat(f.tol)); mostrarFuente("camara"); }
  else if (!bdOn.checked) { caja.hidden = true; mostrarFuente(); return null; }
  else mostrarFuente("manual");
  const { r: nom, tol } = nomCam > 0 ? { r: nomCam, tol: parseFloat(f.tol) } : nominal();
  caja.hidden = false;
  if (f.electrico !== "RES") {
    caja.className = "bd-veredicto otro";
    caja.textContent = `Las bandas dicen resistencia de ${fmtOhm(nom)}, pero el circuito detecta ${f.electrico}: no se puede comparar.`;
    return "Según las bandas era una resistencia, pero el circuito detecta otra cosa.";
  }
  const num = parseFloat((f.valor.match(/-?[\d.]+/) || [])[0]);
  const unidad = (f.valor.match(/Mohm|kohm|ohm/) || ["ohm"])[0];
  const med = num * { Mohm: 1e6, kohm: 1e3, ohm: 1 }[unidad];
  const dev = ((med - nom) / nom) * 100;
  const dentro = Math.abs(dev) <= tol + PRECISION_CIRCUITO;   // mismo criterio que el firmware
  const signo = dev >= 0 ? "+" : "−";
  caja.className = "bd-veredicto " + (dentro ? "bien" : "mal");
  caja.replaceChildren(el("b", { text: dentro ? "CUMPLE SU VALOR · " : "FUERA DE TOLERANCIA · " }),
    `Bandas ${fmtOhm(nom)} ±${tol} %  →  medido ${fmtOhm(med)} (${signo}${Math.abs(dev).toFixed(1)} %). ` +
    `Límite: ±${+(tol + PRECISION_CIRCUITO).toFixed(2)} % (tolerancia + ${PRECISION_CIRCUITO} % de error del circuito).`);
  const devHablada = `${dev >= 0 ? "más" : "menos"} ${String(+Math.abs(dev).toFixed(1)).replace(".", " coma ")} por ciento`;
  return `Según sus bandas debería medir ${ohmiosHablados(nom)}, más o menos ${numeroHablado(tol)} por ciento. ` +
    `Desviación de ${devHablada}. ` + (dentro ? "Dentro de tolerancia." : "Fuera de tolerancia: su valor se desvió.");
}
construirFilas();
mostrarFuente();

// ----------------------------------------------------------------- LED: voltaje esperado
// Rangos tipicos de Vf con la corriente de prueba (~3 mA): el LED funciona y
// ademas su caida corresponde a su color.
const LED_VF = { rojo: [1.6, 2.2], amarillo: [1.8, 2.3], verde: [1.8, 2.4], "verde-b": [2.5, 3.4], azul: [2.5, 3.4] };
$("#led-color").value = localStorage.getItem("ledColor") || "";
$("#led-color").addEventListener("change", (ev) => localStorage.setItem("ledColor", ev.target.value));
function compararLed(f) {
  const caja = $("#led-veredicto"), color = $("#led-color").value;
  if (!color || f.electrico !== "DIO") { caja.hidden = true; return null; }
  const vf = parseFloat((f.valor.match(/Vf=([\d.]+)/) || [])[1]);
  const [a, b] = LED_VF[color];
  const nombre = $("#led-color").selectedOptions[0].textContent.split(" (")[0];
  caja.hidden = false;
  if (vf < 1.5) {
    caja.className = "bd-veredicto mal";
    caja.replaceChildren(el("b", { text: "NO ES UN LED · " }), `Vf = ${vf.toFixed(2)} V: es un diodo común (o un LED dañado).`);
    return "Su caída es de diodo común, no de LED.";
  }
  const ok = vf >= a && vf <= b;
  caja.className = "bd-veredicto " + (ok ? "bien" : "otro");
  caja.replaceChildren(el("b", { text: ok ? "FUNCIONA Y CORRESPONDE · " : "FUNCIONA, PERO NO CORRESPONDE · " }),
    `LED ${nombre}: Vf medida ${vf.toFixed(2)} V, esperada ${a}–${b} V.`);
  return ok ? `Su voltaje corresponde a un LED ${nombre}.` : `Su voltaje no corresponde a un LED ${nombre}: revise el color.`;
}

// ----------------------------------------------------------------- dataset
function dataset(info) {
  barras($("#ds-barras"), Object.entries(info).map(([c, d]) => [c, d.n]),
    { max: Math.max(250, ...Object.values(info).map((d) => d.n)), meta: META_FOTOS, formato: (v) => `${v}` });
  galeria(info);
}
function galeria(info) {
  const c = $("#ds-clase").value;
  $("#ds-titulo").textContent = c;
  const g = $("#ds-galeria");
  const fotos = (info[c] || { ultimas: [] }).ultimas;
  if (!fotos.length) { g.replaceChildren(el("p", { class: "vacio", text: "Todavía no hay fotos de esta clase." })); return; }
  g.replaceChildren(...fotos.map((nombre) => {
    const b = el("button", { title: `Descartar ${nombre}`, "aria-label": `Descartar ${nombre}` },
      el("img", { src: `/api/foto?clase=${encodeURIComponent(c)}&nombre=${encodeURIComponent(nombre)}`, alt: nombre }));
    b.addEventListener("click", async () => {
      try { const d = await api("/api/descartar", { clase: c, nombre }); estado.dataset = d.dataset; dataset(d.dataset); aviso(`${nombre} descartada`); }
      catch (e) { aviso(e.message, true); }
    });
    return b;
  }));
}
async function unaFoto() {
  const d = await api("/api/foto", { clase: $("#ds-clase").value });
  estado.dataset = d.dataset; dataset(d.dataset);
}
$("#ds-clase").addEventListener("change", () => estado && galeria(estado.dataset));
$("#b-foto").addEventListener("click", (ev) => conBoton(ev.target, unaFoto));
$("#b-rafaga").addEventListener("click", async (ev) => {
  const n = Math.max(1, Math.min(50, +$("#ds-rafaga").value || 10));
  const pausa = Math.max(0.3, +$("#ds-pausa").value || 1) * 1000;
  rafagaActiva = true; ev.target.disabled = true; $("#b-parar-rafaga").hidden = false;
  try {
    for (let i = 0; i < n && rafagaActiva; i++) {
      await unaFoto(); aviso(`Foto ${i + 1} de ${n} — mueva un poco la pieza`);
      await new Promise((r) => setTimeout(r, pausa));
    }
  } catch (e) { aviso(e.message, true); }
  rafagaActiva = false; ev.target.disabled = false; $("#b-parar-rafaga").hidden = true;
});
$("#b-parar-rafaga").addEventListener("click", () => (rafagaActiva = false));

// ----------------------------------------------------------------- dataset de bandas (IA 2)
const lienzo = $("#bc-lienzo"), ctx = lienzo.getContext("2d");
const ESC = 4;                                     // 160x120 -> 640x480
let fotoColor = null, linea = null, clicLinea = null;
function bandasInfo(info) {
  if (!info) return;
  linea = info.linea;
  $("#bc-n").textContent = info.n;
  $("#bc-linea-txt").textContent = linea ? `Línea de lectura: (${linea.x0}, ${linea.y0}) → (${linea.x1}, ${linea.y1}), ancho ${linea.ancho} px.`
    : "Línea de lectura: sin marcar. Haga dos clics sobre la foto: primera banda y banda de tolerancia.";
  if (linea) $("#bc-ancho").value = linea.ancho;
  const g = $("#bc-galeria");
  if (!info.ultimas.length) g.replaceChildren(el("p", { class: "vacio", text: "Todavía no hay fotos de bandas." }));
  else g.replaceChildren(...info.ultimas.map((nombre) => {
    const e = info.etiquetas[nombre] || {};
    const b = el("button", { title: `Descartar ${nombre}`, "aria-label": `Descartar ${nombre}` },
      el("img", { src: `/api/foto-color?nombre=${encodeURIComponent(nombre)}`, alt: nombre }),
      el("span", { class: "et-foto", text: e.valor ? `${fmtOhm(e.valor)} ±${e.tol}%` : nombre }));
    b.addEventListener("click", async () => {
      try { const d = await api("/api/descartar-banda", { nombre }); bandasInfo(d.bandas); aviso(`${nombre} descartada`); }
      catch (err) { aviso(err.message, true); }
    });
    return b;
  }));
  // el lienzo calibra la linea de la ESP32-CAM: usa una foto de la camara, no una importada
  const deCamara = info.ultimas.find((n) => !n.startsWith("ext_"));
  if (!fotoColor && deCamara) cargarFotoColor(deCamara);
  const m = info.metricas;
  $("#kc-fotos").textContent = m ? `${m.fotos_utiles}/${m.fotos}` : "—";
  $("#kc-cob").textContent = m ? pct(m.cobertura, 0) : "—";
  $("#kc-acc").textContent = m ? pct(m.exactitud_valor, 0) : "—";
  $("#kc-m").textContent = m ? m.muestras + (m.sinteticas ? " (sintético)" : "") : "—";
  pintarLienzo();
}
function cargarFotoColor(nombre) {
  const img = new Image();
  img.onload = () => { fotoColor = img; pintarLienzo(); };
  img.src = `/api/foto-color?nombre=${encodeURIComponent(nombre)}&t=${Date.now()}`;
}
function pintarLienzo() {
  $("#bc-lienzo-vacio").hidden = !!fotoColor;
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, lienzo.width, lienzo.height);
  if (fotoColor) ctx.drawImage(fotoColor, 0, 0, lienzo.width, lienzo.height);
  const L = clicLinea ? { x0: clicLinea.x, y0: clicLinea.y, x1: clicLinea.x, y1: clicLinea.y, ancho: 2 } : linea;
  if (!L) return;
  ctx.strokeStyle = "#35d06a"; ctx.lineWidth = Math.max(2, (2 * L.ancho + 1) * ESC); ctx.globalAlpha = .35;
  ctx.beginPath(); ctx.moveTo((L.x0 + .5) * ESC, (L.y0 + .5) * ESC); ctx.lineTo((L.x1 + .5) * ESC, (L.y1 + .5) * ESC); ctx.stroke();
  ctx.globalAlpha = 1; ctx.lineWidth = 2; ctx.stroke();
  ctx.fillStyle = "#35d06a"; ctx.font = "bold 22px Bahnschrift, sans-serif";
  ctx.fillText("1ª", (L.x0 + .5) * ESC - 10, (L.y0 + .5) * ESC - 18);
  if (!clicLinea) ctx.fillText("tol.", (L.x1 + .5) * ESC - 14, (L.y1 + .5) * ESC - 18);
}
lienzo.addEventListener("click", async (ev) => {
  if (!fotoColor) return;
  const b = lienzo.getBoundingClientRect();
  const x = Math.max(0, Math.min(159, Math.floor((ev.clientX - b.left) / b.width * 160)));
  const y = Math.max(0, Math.min(119, Math.floor((ev.clientY - b.top) / b.height * 120)));
  if (linea && !clicLinea) return;                 // ya hay linea: use "Volver a marcar"
  if (!clicLinea) { clicLinea = { x, y }; pintarLienzo(); aviso("Ahora haga clic en la banda de tolerancia"); return; }
  try {
    const d = await api("/api/linea", { x0: clicLinea.x, y0: clicLinea.y, x1: x, y1: y, ancho: +$("#bc-ancho").value || 2 });
    clicLinea = null; bandasInfo(d.bandas); aviso("Línea guardada");
  } catch (err) { aviso(err.message, true); clicLinea = null; pintarLienzo(); }
});
$("#b-linea-borrar").addEventListener("click", () => { linea = null; clicLinea = null; pintarLienzo();
  aviso("Haga clic en la primera banda y luego en la de tolerancia"); });
$("#bc-ancho").addEventListener("change", async (ev) => {
  if (!linea) return;
  try { const d = await api("/api/linea", { ...linea, ancho: +ev.target.value || 2 }); bandasInfo(d.bandas); }
  catch (err) { aviso(err.message, true); }
});
$("#bc-bandas").addEventListener("change", (ev) => ($("#bc-tol").value = ev.target.value === "5" ? "1" : "5"));
$("#b-foto-color").addEventListener("click", (ev) => conBoton(ev.target, async () => {
  const r = valorEscrito($("#bc-valor").value);
  if (!r) throw new Error("Escriba el valor de la resistencia, por ejemplo 4.7k");
  const d = await api("/api/foto-color", { valor: r, tol: +$("#bc-tol").value, bandas: +$("#bc-bandas").value });
  fotoColor = null; bandasInfo(d.bandas); cargarFotoColor(d.nombre);
  aviso(`Foto ${d.nombre} guardada (${fmtOhm(r)}). Cambie de resistencia.`);
  $("#bc-valor").select();
}));
$("#b-entrenar-colores").addEventListener("click", (ev) => conBoton(ev.target, async () => {
  $("#bc-log").textContent = "Entrenando…";
  const d = await api("/api/entrenar-colores", {});
  $("#bc-log").textContent = d.log; bandasInfo(d.info);
  aviso(d.ok ? "Lector de bandas entrenado: cargue el programa en la ESP32-CAM" : "El entrenamiento del lector de bandas falló (vea el registro)", !d.ok);
}));

// ----------------------------------------------------------------- almacen de fotos
const alIa = $("#al-ia"), alOrigen = $("#al-origen");
function alVista() {
  $("#al-clase-l").hidden = alIa.value !== "IA1";
  $("#al-valor-l").hidden = alIa.value !== "IA2";
  $("#al-repo").hidden = alOrigen.value !== "repositorio";
}
alIa.addEventListener("change", alVista); alOrigen.addEventListener("change", alVista); alVista();
async function almacen(accion, datos = {}) {
  $("#al-log").textContent = "Trabajando…";
  const d = await api("/api/almacen", { accion, ...datos });
  $("#al-log").textContent = d.log || "(sin salida)";
  if (!d.ok) aviso("La operación falló: vea el registro", true);
  return d;
}
$("#b-importar").addEventListener("click", (ev) => conBoton(ev.target, async () => {
  const carpeta = $("#al-carpeta").value.trim();
  if (!carpeta) throw new Error("Pegue la ruta de la carpeta con las fotos");
  if (alOrigen.value === "repositorio" && !$("#al-licencia").value.trim())
    throw new Error("Anote la licencia del repositorio (por ejemplo CC BY 4.0)");
  const d = await almacen("importar", { carpeta, ia: alIa.value, clase: $("#al-clase").value, origen: alOrigen.value,
    valor: $("#al-valor").value, tol: alIa.value === "IA2" ? 1 : undefined,
    fuente: $("#al-fuente").value, licencia: $("#al-licencia").value });
  if (d.ok) { aviso("Fotos importadas"); const e = await api("/api/estado"); dataset(e.dataset); bandasInfo(e.bandas); }
}));
$("#b-al-resumen").addEventListener("click", (ev) => conBoton(ev.target, () => almacen("resumen")));
$("#b-al-verificar").addEventListener("click", (ev) => conBoton(ev.target, () => almacen("verificar")));
$("#b-al-respaldo").addEventListener("click", (ev) => conBoton(ev.target, () => almacen("empaquetar")));

// ----------------------------------------------------------------- entrenamiento
function metricas(m) {
  if (!m) {
    $("#mat-cnn").replaceChildren(el("p", { class: "vacio", text: "Aparece al terminar el primer entrenamiento." }));
    return;
  }
  $("#k-acc").textContent = pct(m.exactitud_int8);
  $("#k-acc-n").textContent = m.n_prueba < 100 ? `solo ${m.n_prueba} fotos de prueba: tome más` : `${m.n_prueba} fotos de prueba`;
  $("#k-acc80").textContent = m.exactitud_si_pmax_0_80 !== undefined ? pct(m.exactitud_si_pmax_0_80) :
    (m["exactitud_si_pmax_0.80"] !== undefined ? pct(m["exactitud_si_pmax_0.80"]) : "—");
  const cob = m["cobertura_0.80"];
  $("#k-cob80").textContent = cob !== undefined ? `en el ${pct(cob, 0)} de las piezas` : "";
  $("#k-ece").textContent = m.ece_despues !== undefined ? m.ece_despues.toFixed(3) : "—";
  $("#k-T").textContent = m.temperatura !== undefined ? `antes ${m.ece_antes.toFixed(3)} · T = ${m.temperatura.toFixed(2)}` : "";
  $("#k-n").textContent = m.n_total;
  $("#k-kb").textContent = `${(m.tamano_modelo_bytes / 1024).toFixed(1)} KB`;
  $("#k-par").textContent = `${m.parametros.toLocaleString("es")} parámetros`;
  const cl = m.clases;
  matriz($("#mat-cnn"), cl, cl, (a, b) => m.matriz_confusion[cl.indexOf(a)][cl.indexOf(b)], { tituloFilas: "real", tituloCols: "CNN" });
  if (m.historial && !historial.length) { historial = m.historial; totalEpocas = m.historial.length; curva(historial); }
}
function entrenando(si) {
  $("#b-entrenar").disabled = si; $("#b-detener").hidden = !si;
}
const logEnt = $("#en-log");
function logLinea(t) {
  logEnt.textContent += t + "\n";
  if (logEnt.textContent.length > 60000) logEnt.textContent = logEnt.textContent.slice(-40000);
  logEnt.scrollTop = logEnt.scrollHeight;
}
$("#b-entrenar").addEventListener("click", async () => {
  totalEpocas = Math.max(5, Math.min(200, +$("#en-epocas").value || 60));
  try {
    await api("/api/entrenar", { epocas: totalEpocas });
    historial = []; logEnt.textContent = ""; curva(historial); entrenando(true);
  } catch (e) { aviso(e.message, true); }
});
$("#b-detener").addEventListener("click", () => api("/api/detener", {}).catch((e) => aviso(e.message, true)));

// ----------------------------------------------------------------- diagnostico
const consola = $("#consola");
function consolaLinea(t) {
  consola.textContent += t + "\n";
  if (consola.textContent.length > 60000) consola.textContent = consola.textContent.slice(-40000);
  consola.scrollTop = consola.scrollHeight;
}
async function cargarPuertos() {
  try {
    const { puertos } = await api("/api/puertos");
    for (const rol of ["arduino", "camara"]) {
      const s = $("#sel-" + rol), previo = s.value;
      const ops = estado && estado.demo ? [el("option", { value: "DEMO", text: "DEMO (simulado)" })] :
        puertos.length ? puertos.map((p) => el("option", { value: p.puerto, text: `${p.puerto} — ${p.desc}` })) :
        [el("option", { value: "", text: "No se detectan puertos COM" })];
      s.replaceChildren(...ops);
      if (previo) s.value = previo;
    }
  } catch (e) { aviso(e.message, true); }
}
$("#b-puertos").addEventListener("click", cargarPuertos);
document.querySelectorAll("[data-conectar]").forEach((b) => b.addEventListener("click", () => conBoton(b, async () => {
  const rol = b.dataset.conectar;
  await api("/api/conectar", { rol, puerto: $("#sel-" + rol).value });
  aviso(`${rol === "arduino" ? "Arduino" : "ESP32-CAM"} conectado`);
})));
document.querySelectorAll("[data-desconectar]").forEach((b) => b.addEventListener("click", () =>
  api("/api/desconectar", { rol: b.dataset.desconectar }).catch((e) => aviso(e.message, true))));
document.querySelectorAll("[data-cmd]").forEach((b) => b.addEventListener("click", () =>
  api("/api/arduino", { cmd: b.dataset.cmd }).catch((e) => aviso(e.message, true))));
$("#b-predecir").addEventListener("click", (ev) => conBoton(ev.target, async () => {
  const d = await api("/api/predecir", {});
  barras($("#pred-barras"), Object.entries(d.prob), { max: 1, umbrales: [0.55, 0.8], formato: (v) => v.toFixed(2) });
  $("#pred-ms").textContent = d.ms ? `Tiempo en la ESP32-CAM: ${d.ms} ms (3 cuadros). Líneas verticales: umbrales 0.55 y 0.80.` : "";
}));

function chip(rol, on) { $("#chip-" + rol).classList.toggle("on", on); }

// ----------------------------------------------------------------- eventos en vivo
function conectarEventos() {
  const es = new EventSource("/api/eventos");
  es.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.tipo === "conexion") chip(d.rol, d.ok);
    else if (d.tipo === "dataset") { estado.dataset = d.info; dataset(d.info); }
    else if (d.tipo === "linea") consolaLinea(`[${d.origen}] ${d.texto}`);
    else if (d.tipo === "inspeccion") {
      estado.inspecciones.push(d.fila); ultimo(d.fila); resumen(d.resumen); historialTabla(estado.inspecciones.slice(-50));
      const fraseBandas = compararBandas(d.fila), fraseLed = compararLed(d.fila);
      if (vozOn.checked) hablar(fraseResultado(d.fila, fraseBandas, fraseLed));
    } else if (d.tipo === "modo") { ponerModo(d.modo); aviso(`Modo ${d.modo}`);
    } else if (d.tipo === "vision") { ultimoVision(d);
    } else if (d.tipo === "bandas") { estado.bandas = d.info; bandasInfo(d.info);
    } else if (d.tipo === "entreno") {
      if (d.fase === "inicio") { entrenando(true); totalEpocas = d.epocas; }
      if (d.fase === "log") logLinea(d.texto);
      if (d.fase === "epoca") {
        historial.push(d.punto); totalEpocas = d.total; curva(historial);
        $("#en-barra").style.width = `${(d.punto.epoca / d.total) * 100}%`;
        $("#en-texto").textContent = `Época ${d.punto.epoca} de ${d.total} · validación ${pct(d.punto.val_acc)}`;
      }
      if (d.fase === "fin") {
        entrenando(false);
        $("#en-barra").style.width = d.ok ? "100%" : "0";
        $("#en-texto").textContent = d.ok ? "Entrenamiento terminado: modelo_cnn.h generado" : `Detenido o con error (código ${d.codigo})`;
        if (d.ok && d.metricas) { historial = d.metricas.historial || historial; metricas(d.metricas); curva(historial); }
        aviso(d.ok ? "Entrenamiento terminado" : "El entrenamiento no terminó", !d.ok);
      }
    }
  };
  es.onerror = () => {};   // EventSource se reconecta solo
}

// ----------------------------------------------------------------- arranque
async function iniciar() {
  try { estado = await api("/api/estado"); }
  catch (e) { aviso("No se pudo hablar con el servidor: " + e.message, true); return; }
  $("#chip-demo").hidden = !estado.demo;
  chip("arduino", estado.arduino); chip("camara", estado.camara);
  $("#csv-nombre").textContent = estado.csv;
  $("#en-salida").textContent = estado.salida_modelo;
  const et = estado.etiqueta;
  $("#et-clase").value = et.clase_real; $("#et-esperado").value = et.esperado; $("#et-nota").value = et.nota;
  resumen(estado.resumen); historialTabla(estado.inspecciones);
  if (estado.inspecciones.length) {
    const u = estado.inspecciones[estado.inspecciones.length - 1];
    ultimo(u); compararBandas(u); compararLed(u);
  }
  dataset(estado.dataset);
  historial = estado.historial || [];
  metricas(estado.metricas);
  curva(historial);
  entrenando(estado.entrenando);
  ponerModo(estado.modo || "COMPARACION");
  $("#bc-salida").textContent = estado.salida_colores;
  bandasInfo(estado.bandas);
  cargarPuertos();
  const q = new URLSearchParams(location.search);
  if (q.get("pestana")) document.querySelector(`.pestanas button[data-p="${CSS.escape(q.get("pestana"))}"]`)?.click();
  if (!q.has("estatico")) conectarEventos();      // ?estatico: sin eventos en vivo (para capturas)
}
iniciar();
