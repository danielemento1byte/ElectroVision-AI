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
}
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
    el("td", { text: f.n }), el("td", { text: f.clase_real || "—" }), el("td", { text: f.esperado || "—" }),
    el("td", { text: f.vision }), el("td", { text: f.conf }), el("td", { text: f.electrico }), el("td", { text: f.valor }),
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
function fraseResultado(f) {
  let s = frasePieza(f) + " ";
  if (f.estado === "COINCIDE") {
    s += "Pieza apta para reutilizar.";
    if (/vision/i.test(f.motivo)) s += " La cámara lo confirma.";
  } else if (f.estado === "REVISAR") {
    s += "Pieza no apta.";
    if (/hFE/.test(f.motivo)) s += " Ganancia baja: transistor degradado.";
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
      if (vozOn.checked) hablar(fraseResultado(d.fila));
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
  if (estado.inspecciones.length) ultimo(estado.inspecciones[estado.inspecciones.length - 1]);
  dataset(estado.dataset);
  historial = estado.historial || [];
  metricas(estado.metricas);
  curva(historial);
  entrenando(estado.entrenando);
  cargarPuertos();
  const q = new URLSearchParams(location.search);
  if (q.get("pestana")) document.querySelector(`.pestanas button[data-p="${CSS.escape(q.get("pestana"))}"]`)?.click();
  if (!q.has("estatico")) conectarEventos();      // ?estatico: sin eventos en vivo (para capturas)
}
iniciar();
