// Banco de pruebas: ejecuta el .hex REAL del Arduino Uno en el emulador avr8js
// con un modelo electrico del zocalo T1-T2-T3, una ESP32-CAM simulada (UART por
// software en D2/D3) y una OLED I2C simulada.
const fs = require("fs");
const path = require("path");
const avr = require("avr8js");
const { CPU, avrInstruction, AVRIOPort, portBConfig, portCConfig, portDConfig, AVRTimer, timer0Config,
  timer1Config, timer2Config, AVRUSART, usart0Config, AVRADC, adcConfig, AVRTWI, twiConfig, PinState } = avr;

const HEX = process.argv[2];
const R_H = Number(process.argv[3] || 470000);
const MODO_LEDS = process.argv[4] === "leds";   // firmware compilado con INDICADOR_LEDS 1
const FREQ = 16e6;

// ---------------------------------------------------------------- carga .hex
function cargarHex(texto) {
  const prog = new Uint8Array(0x8000);
  for (const linea of texto.split("\n")) {
    if (!linea.startsWith(":")) continue;
    const n = parseInt(linea.substr(1, 2), 16), dir = parseInt(linea.substr(3, 4), 16), tipo = parseInt(linea.substr(7, 2), 16);
    if (tipo !== 0) continue;
    for (let i = 0; i < n; i++) prog[dir + i] = parseInt(linea.substr(9 + i * 2, 2), 16);
  }
  return new Uint16Array(prog.buffer);
}

// ---------------------------------------------------------------- circuito
const VCC = 5, RPIN = 25, RPU = 35000, VT = 0.02585, R_L = 1000;
const expl = (x) => Math.exp(Math.min(x, 80));
let comps = [];
let v = [0, 0, 0];
const Res = (a, b, R) => ({ i(v, h, I) { const c = (v[a] - v[b]) / R; I[a] += c; I[b] -= c; } });
const Dio = (a, k, Is, n) => ({ i(v, h, I) { const d = v[a] - v[k]; const c = Is * (expl(d / (n * VT)) - 1) + 1e-12 * d; I[a] += c; I[k] -= c; } });
const Cap = (a, b, C) => ({ din: true, vp: 0,
  i(v, h, I) { const d = v[a] - v[b]; const c = C * (d - this.vp) / h + 1e-11 * d; I[a] += c; I[b] -= c; },
  ok(v) { this.vp = v[a] - v[b]; } });
const BJT = (b, c, e, npn, bF = 200) => ({ i(v, h, I) {
  const s = npn ? 1 : -1, Is = 1e-14, bR = 2;
  const ef = expl(s * (v[b] - v[e]) / VT) - 1, er = expl(s * (v[b] - v[c]) / VT) - 1;
  const ic = Is * (ef - er) - Is / bR * er + 1e-12 * s * (v[c] - v[e]);
  const ib = Is / bF * ef + Is / bR * er;
  I[c] += s * ic; I[b] += s * ib; I[e] -= s * (ic + ib); } });

// estado de los pines que tocan cada terminal: [directo(PCx), RL, RH]
let cfg = [[null, null, null], [null, null, null], [null, null, null]];
function residuo(vv, h, F) {
  const I = [0, 0, 0];
  for (const c of comps) c.i(vv, h, I);
  const rs = [RPIN, R_L + RPIN, R_H + RPIN];
  for (let k = 0; k < 3; k++) {
    let f = -1e-10 * vv[k] - I[k];
    for (let p = 0; p < 3; p++) {
      const st = cfg[k][p];
      if (st === PinState.High) f += (VCC - vv[k]) / rs[p];
      else if (st === PinState.Low) f += (0 - vv[k]) / rs[p];
      else if (st === PinState.InputPullUp) f += (VCC - vv[k]) / (RPU + rs[p] - RPIN);
    }
    F[k] = f;
  }
}
function resolver(h) {
  for (let it = 0; it < 400; it++) {
    const F = [0, 0, 0]; residuo(v, h, F);
    const J = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (let j = 0; j < 3; j++) {
      const vv = v.slice(); const d = 1e-7; vv[j] += d; const F2 = [0, 0, 0]; residuo(vv, h, F2);
      for (let k = 0; k < 3; k++) J[k][j] = (F2[k] - F[k]) / d;
    }
    const A = J.map((r, k) => [...r, -F[k]]);
    for (let c = 0; c < 3; c++) {
      let p = c; for (let r = c + 1; r < 3; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
      [A[c], A[p]] = [A[p], A[c]];
      if (Math.abs(A[c][c]) < 1e-30) A[c][c] = 1e-30;
      for (let r = 0; r < 3; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let j = 0; j < 4; j++) A[r][j] -= f * A[c][j]; }
    }
    let md = 0;
    for (let k = 0; k < 3; k++) { let dx = A[k][3] / A[k][k]; dx = Math.max(-0.2, Math.min(0.2, dx)); v[k] += dx; md = Math.max(md, Math.abs(dx)); }
    if (md < 1e-9) break;
  }
}
let tCirc = 0;
function avanzarCircuito(t) {
  const din = comps.some((c) => c.din);
  if (!din) { tCirc = t; return; }
  while (t - tCirc > 1e-12) {
    const h = Math.min(t - tCirc, 20e-6);
    resolver(h); for (const c of comps) if (c.ok) c.ok(v);
    tCirc += h;
  }
}

// ---------------------------------------------------------------- MCU
const cpu = new CPU(cargarHex(fs.readFileSync(HEX, "utf8")));
const portB = new AVRIOPort(cpu, portBConfig), portC = new AVRIOPort(cpu, portCConfig), portD = new AVRIOPort(cpu, portDConfig);
new AVRTimer(cpu, timer0Config); new AVRTimer(cpu, timer1Config); new AVRTimer(cpu, timer2Config);
const usart = new AVRUSART(cpu, usart0Config, FREQ);
const adc = new AVRADC(cpu, adcConfig);
const twi = new AVRTWI(cpu, twiConfig, FREQ);
const ahora = () => cpu.cycles / FREQ;

// OLED simulada: responde ACK en 0x3C y decodifica el protocolo SSD1306
// (byte de control 0x00 = comandos, 0x40 = datos; paginas 0xB0-0xB7 y
// columna 0x00-0x1F) en una imagen 128x64 para revisar lo que se dibuja.
let oledBytes = 0, oledPrimero = true, oledDatos = false, oledPag = 0, oledCol = 0;
const oledRAM = new Uint8Array(128 * 8);
function oledComando(b) {
  if (b >= 0xb0 && b <= 0xb7) oledPag = b & 7;
  else if (b <= 0x0f) oledCol = (oledCol & 0xf0) | b;
  else if (b >= 0x10 && b <= 0x1f) oledCol = (oledCol & 0x0f) | ((b & 0x0f) << 4);
}
twi.eventHandler = {
  start() { twi.completeStart(); }, stop() { twi.completeStop(); },
  connectToSlave(addr) { oledPrimero = true; twi.completeConnect(addr === 0x3c); },
  writeByte(b) {
    oledBytes++;
    if (oledPrimero) { oledDatos = (b & 0x40) !== 0; oledPrimero = false; }
    else if (oledDatos) { if (oledCol < 128) oledRAM[oledPag * 128 + oledCol] = b; oledCol++; }
    else oledComando(b);
    twi.completeWrite(true);
  },
  readByte() { twi.completeRead(0xff); },
};
// Guarda la pantalla como imagen PBM (P1) si se define la variable OLED_DUMP=carpeta
function guardarOLED(nombre) {
  const dir = process.env.OLED_DUMP; if (!dir) return;
  let s = "P1\n128 64\n";
  for (let y = 0; y < 64; y++) {
    const fila = [];
    for (let x = 0; x < 128; x++) fila.push((oledRAM[(y >> 3) * 128 + x] >> (y & 7)) & 1);
    s += fila.join(" ") + "\n";
  }
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(`${dir}/${nombre.replace(/[^\w.-]+/g, "_")}.pbm`, s);
}

// mapeo de pines del zocalo
const PINES = [ // [puerto, bit] de directo, RL, RH
  [[portC, 0], [portD, 4], [portD, 5]],
  [[portC, 1], [portD, 6], [portD, 7]],
  [[portC, 2], [portB, 2], [portB, 3]],
];
function leerCfg() { for (let k = 0; k < 3; k++) for (let p = 0; p < 3; p++) { const [pt, b] = PINES[k][p]; cfg[k][p] = pt.pinState(b); } }
const alCambiar = () => { avanzarCircuito(ahora()); leerCfg(); };
portB.addListener(alCambiar); portC.addListener(alCambiar); portD.addListener(alCambiar);
leerCfg();

adc.onADCRead = (input) => {
  avanzarCircuito(ahora()); leerCfg(); resolver(20e-6);
  const ch = input.channel;
  const volt = ch <= 2 ? v[ch] : 0;
  const res = Math.min(1023, Math.max(0, Math.floor(volt / VCC * 1024)));
  cpu.addClockEvent(() => adc.completeADCRead(res), adc.sampleCycles);
};

// pulsador D12 sin presionar, RX de camara (D2) en reposo alto
portB.setPin(4, true);
portD.setPin(2, true);

// USB serie
let rxPC = "";
usart.onByteTransmit = (b) => { rxPC += String.fromCharCode(b); };
function enviarPC(texto) { for (const ch of texto) usart.writeByte(ch.charCodeAt(0)); }

// ESP32-CAM simulada (9600 8N1) sobre D3 (TX del Arduino) -> D2 (RX del Arduino)
const BIT = FREQ / 9600;
let respuestaCam = null, lineaCam = "", rxActivo = false, pedidosINS = 0, ultimoD3 = 1;
portD.addListener(() => {
  const nivel = portD.pinState(3) === PinState.High ? 1 : 0;
  if (ultimoD3 === 1 && nivel === 0 && !rxActivo) {
    rxActivo = true; let byte = 0;
    for (let i = 0; i < 8; i++) cpu.addClockEvent(() => { if (portD.pinState(3) === PinState.High) byte |= 1 << i; }, Math.round(BIT * (1.5 + i)));
    cpu.addClockEvent(() => {
      rxActivo = false;
      const ch = String.fromCharCode(byte);
      if (ch === "\n") {
        if (lineaCam === "INS") { pedidosINS++; if (respuestaCam !== null) enviarCam(respuestaCam); }
        if (lineaCam === "PING" && respuestaCam !== null) enviarCam("PONG\n");
        lineaCam = "";
      } else lineaCam += ch;
    }, Math.round(BIT * 9.5));
  }
  ultimoD3 = nivel;
});
function enviarCam(texto) {
  let t = Math.round(FREQ * 0.05); // la camara responde 50 ms despues
  for (const ch of texto) {
    const b = ch.charCodeAt(0);
    const bits = [0, ...[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (b >> i) & 1), 1, 1];
    for (const bit of bits) { const tt = t; cpu.addClockEvent(() => portD.setPin(2, !!bit), tt); t += BIT; }
  }
}

// servo: ancho del ultimo pulso en D9
let servoSubida = 0, servoPulso = 0, d9 = 0;
portB.addListener(() => {
  const n = portB.pinState(1) === PinState.High ? 1 : 0;
  if (n && !d9) servoSubida = cpu.cycles;
  if (!n && d9) servoPulso = (cpu.cycles - servoSubida) / FREQ * 1e6;
  d9 = n;
});
const anguloServoReal = () => Math.round((servoPulso - 544) / (2400 - 544) * 180);
// En modo LEDs se traduce el LED encendido al "angulo" equivalente: verde 0, amarillo 90, rojo 180
const anguloServo = () => {
  if (!MODO_LEDS) return anguloServoReal();
  const on = [portB.pinState(1), portC.pinState(3), portB.pinState(5)].map((x) => x === PinState.High);
  return on.filter(Boolean).length !== 1 ? -999 : on[0] ? 0 : on[1] ? 90 : 180;
};

function correr(seg) { const fin = cpu.cycles + seg * FREQ; while (cpu.cycles < fin) { avrInstruction(cpu); cpu.tick(); } }
function esperarLinea(prefijo, maxSeg) {
  const fin = cpu.cycles + maxSeg * FREQ;
  while (cpu.cycles < fin) {
    for (let k = 0; k < 20000; k++) { avrInstruction(cpu); cpu.tick(); }
    const i = rxPC.indexOf(prefijo);
    if (i >= 0) { const j = rxPC.indexOf("\n", i); if (j > 0) { const l = rxPC.slice(i, j).trim(); rxPC = rxPC.slice(j + 1); return l; } }
  }
  return null;
}
const montar = (lista) => { avanzarCircuito(ahora()); comps = lista; v = [0, 0, 0]; };

// ---------------------------------------------------------------- pruebas
let ok = 0, total = 0;
function verificar(cond, txt) { total++; if (cond) ok++; console.log(`${cond ? "OK   " : "FALLA"} ${txt}`); }

const t0 = Date.now();
const arranque = esperarLinea("ElectroVision AI", 5);
verificar(!!arranque && oledBytes > 100, `Arranque: "${arranque}" | bytes enviados a la OLED: ${oledBytes}`);
const dOled = esperarLinea("OLED:", 5), dCam = esperarLinea("ESP32-CAM:", 5);
verificar(/OK en 0x3C/.test(dOled || "") && /NO responde/.test(dCam || ""), `Diagnostico al encender (camara apagada): ${dOled} | ${dCam}`);
correr(3);
respuestaCam = "RES,0.90,400\n"; enviarPC("d");
const dCam2 = esperarLinea("ESP32-CAM:", 6);
verificar(/OK/.test(dCam2 || ""), `Diagnostico con camara conectada: ${dCam2}`);
respuestaCam = null; correr(0.5);

const D4148 = (a, k) => Dio(a, k, 2.5e-9, 1.8);
const casos = [
  ["Zocalo vacio", [], "ABIERTO"],
  ["Corto T1-T3", [Res(0, 2, 0.05)], "CORTO"],
  ["R 47 ohm T1-T3", [Res(0, 2, 47)], "RES", 47, 0.1],
  ["R 220 ohm T1-T3", [Res(0, 2, 220)], "RES", 220, 0.05],
  ["R 1 k T1-T3", [Res(0, 2, 1000)], "RES", 1000, 0.03],
  ["R 10 k T1-T2", [Res(0, 1, 1e4)], "RES", 1e4, 0.03],
  ["R 22 k T1-T3", [Res(0, 2, 22e3)], "RES", 22e3, 0.03],
  ["R 33 k T1-T3", [Res(0, 2, 33e3)], "RES", 33e3, 0.03],
  ["R 47 k T2-T3", [Res(1, 2, 47e3)], "RES", 47e3, 0.05],
  ["R 100 k T1-T3", [Res(0, 2, 1e5)], "RES", 1e5, 0.05],
  ["R 1 M T1-T3", [Res(0, 2, 1e6)], "RES", 1e6, 0.05],
  ["R 4.7 M T1-T3", [Res(0, 2, 4.7e6)], "RES", 4.7e6, 0.1],
  ["Diodo 1N4148 A=T1 K=T3", [D4148(0, 2)], "DIO", 0.65, 0.2],
  ["Diodo 1N4148 A=T3 K=T1", [D4148(2, 0)], "DIO", 0.65, 0.2],
  ["Schottky A=T1 K=T3", [Dio(0, 2, 2e-6, 1.05)], "DIO", 0.3, 0.5],
  ["LED rojo A=T1 K=T3", [Dio(0, 2, 1e-19, 2)], "DIO", 1.9, 0.2],
  ["LED azul A=T1 K=T3", [Dio(0, 2, 2e-27, 2)], "DIO", 2.9, 0.2],
  ["C 2.2 nF", [Cap(0, 2, 2.2e-9)], "CAP", 2.2, 0.3],
  ["C 10 nF", [Cap(0, 2, 10e-9)], "CAP", 10, 0.15],
  ["C 100 nF", [Cap(0, 2, 100e-9)], "CAP", 100, 0.1],
  ["C 1 uF", [Cap(0, 2, 1e-6)], "CAP", 1000, 0.1],
  ["C 10 uF", [Cap(0, 2, 10e-6)], "CAP", 1e4, 0.1],
  ["C 100 uF", [Cap(0, 2, 100e-6)], "CAP", 1e5, 0.1],
  ["C 1000 uF", [Cap(0, 2, 1000e-6)], "CAP", 1e6, 0.1],
  ["NPN B=T2 C=T1 E=T3", [BJT(1, 0, 2, true)], "TRA", "B:T2 C:T1 E:T3"],
  ["NPN B=T1 C=T3 E=T2", [BJT(0, 2, 1, true)], "TRA", "B:T1 C:T3 E:T2"],
  ["NPN B=T3 C=T2 E=T1", [BJT(2, 1, 0, true)], "TRA", "B:T3 C:T2 E:T1"],
  ["PNP B=T2 C=T3 E=T1", [BJT(1, 2, 0, false)], "TRA", "B:T2 C:T3 E:T1"],
  ["PNP B=T1 C=T2 E=T3", [BJT(0, 1, 2, false)], "TRA", "B:T1 C:T2 E:T3"],
];
// transistor degradado (hFE ~ 12): debe salir REVISAR aun sin camara
const casosDegradado = [["NPN degradado hFE~12", [BJT(1, 0, 2, true, 12)]]];
function valorNum(txt) {
  const m = txt.match(/(-?[\d.]+)\s*(Mohm|kohm|ohm|uF|nF|V)?/); if (!m) return NaN;
  const x = parseFloat(m[1]);
  return { Mohm: 1e6, kohm: 1e3, ohm: 1, uF: 1000, nF: 1, V: 1 }[m[2]] * x || x;
}
console.log(`\n--- Ensayo electrico (comando 'e'), R_H = ${R_H} ohm ---`);
for (const [nombre, comp, clase, esp, tol] of casos) {
  montar(comp);
  const tIni = ahora();
  enviarPC("e");
  const l = esperarLinea("RESULTADO,", 40);
  if (!l) { verificar(false, `${nombre}: sin respuesta`); continue; }
  const f = l.split(",");
  let bien = f[5] === clase;
  if (bien && typeof esp === "number") bien = Math.abs(valorNum(f[6]) - esp) <= tol * esp;
  if (bien && typeof esp === "string") bien = f[7] === esp;
  // sin camara el inspector igual decide: pieza funcional -> COINCIDE, abierta/corto -> REVISAR
  const estadoEsp = clase === "ABIERTO" || clase === "CORTO" ? "REVISAR" : "COINCIDE";
  bien = bien && f[8] === estadoEsp;
  verificar(bien, `${nombre.padEnd(24)} -> ${f[5].padEnd(7)} ${f[6].padEnd(16)} ${f[7].padEnd(15)} ${f[8].padEnd(9)} ${((ahora() - tIni) * 1000).toFixed(0)} ms`);
  correr(0.3); guardarOLED(nombre);
  montar([]); correr(0.4);
}

for (const [nombre, comp] of casosDegradado) {
  montar(comp); enviarPC("e");
  const l = esperarLinea("RESULTADO,", 40); const f = l ? l.split(",") : [];
  verificar(f[5] === "TRA" && f[8] === "REVISAR", `${nombre.padEnd(24)} -> ${f[5]} ${f[6]} ${f[8]} (${f[9]})`);
  correr(0.3); guardarOLED(nombre);
  montar([]); correr(0.4);
}

console.log("\n--- Inspeccion completa con camara simulada (comando 'i') ---");
// La decision la toma el ensayo electrico; la camara solo puede marcar REVISAR
// cuando ve con confianza (>= 0.55) una clase distinta de la medida.
const fus = [
  ["R 10k + vision RES 0.93", [Res(0, 2, 1e4)], "RES,0.93,410\n", "COINCIDE", 0],
  ["R 10k + vision DIO 0.91", [Res(0, 2, 1e4)], "DIO,0.91,410\n", "REVISAR", 90],
  ["R 10k + vision DIO 0.60", [Res(0, 2, 1e4)], "DIO,0.60,410\n", "REVISAR", 90],
  ["R 10k + vision DIO 0.40 (se ignora)", [Res(0, 2, 1e4)], "DIO,0.40,410\n", "COINCIDE", 0],
  ["R 10k + vision RES 0.70", [Res(0, 2, 1e4)], "RES,0.70,410\n", "COINCIDE", 0],
  ["Resistencia abierta + RES 0.95", [], "RES,0.95,410\n", "REVISAR", 90],
  ["Diodo en corto + DIO 0.90", [Res(0, 2, 0.05)], "DIO,0.90,410\n", "REVISAR", 90],
  ["NPN + TRA 0.88", [BJT(1, 0, 2, true)], "TRA,0.88,410\n", "COINCIDE", 0],
  ["NPN degradado + TRA 0.95", [BJT(1, 0, 2, true, 12)], "TRA,0.95,410\n", "REVISAR", 90],
  ["C 100 nF + CAP 0.85", [Cap(0, 2, 100e-9)], "CAP,0.85,410\n", "COINCIDE", 0],
  ["Diodo + camara desconectada", [D4148(0, 2)], null, "COINCIDE", 0],
  ["Diodo + linea ajena y DIO 0.97", [D4148(0, 2)], "[OK] boot\nDIO,0.97,380\n", "COINCIDE", 0],
  ["Diodo + camara responde ERR", [D4148(0, 2)], "ERR,0.00,0\n", "COINCIDE", 0],
  ["R 10k + vision NADA 0.95", [Res(0, 2, 1e4)], "NADA,0.95,300\n", "COINCIDE", 0],
  // modelo entrenado sin capacitores: la vision no puede juzgar un CAP
  ["C 100 nF + modelo sin CAP (ve RES 0.95)", [Cap(0, 2, 100e-9)], "RES,0.95,300,RES|DIO|TRA|NADA\n", "COINCIDE", 0],
  ["R 10k + modelo sin CAP (ve DIO 0.90)", [Res(0, 2, 1e4)], "DIO,0.90,300,RES|DIO|TRA|NADA\n", "REVISAR", 90],
];
for (const [nombre, comp, resp, estado, ang] of fus) {
  montar(comp); respuestaCam = resp;
  enviarPC("i");
  const l = esperarLinea("RESULTADO,", 40);
  correr(0.8); // tiempo para mover el servo
  guardarOLED(nombre);
  const f = l ? l.split(",") : [];
  verificar(f[8] === estado && Math.abs(anguloServo() - ang) <= 3,
    `${nombre.padEnd(36)} -> ${String(f[8]).padEnd(15)} ${MODO_LEDS ? "LED" : "servo"} ${anguloServo()}°  vision=${f[2]} ${f[3]}  ${f[9]}`);
  montar([]); correr(0.4);
}

console.log("\n--- Codigo de colores (camara) vs valor medido (circuito) ---");
// La camara agrega ",NOMINAL,TOL" cuando lee las bandas. Cumple si la desviacion
// no supera la tolerancia + 2.5 % (error del circuito).
const cod = [
  ["R 22k, bandas 22k 5%", [Res(0, 2, 22000)], "RES,0.93,410,RES|DIO|TRA|NADA,22000,5\n", "COINCIDE", "Cumple su codigo"],
  ["R 26.1k, bandas 22k 5% (se desvio)", [Res(0, 2, 26100)], "RES,0.93,410,RES|DIO|TRA|NADA,22000,5\n", "REVISAR", "Fuera de tolerancia"],
  ["R 10k, bandas 10k 1% (azul)", [Res(0, 2, 10000)], "RES,0.91,410,RES|DIO|TRA|NADA,10000,1\n", "COINCIDE", "Cumple su codigo"],
  ["R 10.6k, bandas 10k 1% (azul)", [Res(0, 2, 10600)], "RES,0.91,410,RES|DIO|TRA|NADA,10000,1\n", "REVISAR", "Fuera de tolerancia"],
  ["R 4.7k, bandas 4.7k sin camara segura", [Res(0, 2, 4700)], "RES,0.40,410,RES|DIO|TRA|NADA,4700,5\n", "COINCIDE", "Cumple su codigo"],
  ["Diodo, la camara lee bandas por error", [D4148(0, 2)], "DIO,0.90,410,RES|DIO|TRA|NADA,4700,5\n", "COINCIDE", "Funcional + vision"],
];
for (const [nombre, comp, resp, estado, motivo] of cod) {
  montar(comp); respuestaCam = resp;
  enviarPC("i");
  const l = esperarLinea("RESULTADO,", 40);
  correr(0.8);
  guardarOLED(nombre);
  const f = l ? l.split(",") : [];
  verificar(f[8] === estado && f[9] === motivo,
    `${nombre.padEnd(36)} -> ${String(f[8]).padEnd(9)} ${f[9]} | medido ${f[6]} nominal ${f[11]} tol ${f[12]}`);
  montar([]); correr(0.4);
}

console.log("\n--- Modos (comando 'm' = pulsacion larga del boton) ---");
montar([Res(0, 2, 1e4)]); respuestaCam = "DIO,0.91,410\n";
rxPC = ""; enviarPC("m");
const m1 = esperarLinea("MODO,", 5);
enviarPC("i");
const lf = esperarLinea("RESULTADO,", 40); correr(0.8); guardarOLED("Modo FISICO, R 10k, camara ve DIO");
const ff = lf ? lf.split(",") : [];
verificar(/FISICO/.test(m1 || "") && ff[8] === "COINCIDE" && ff[2] === "---" && /FISICO/.test(ff[13] || ""),
  `Modo FISICO ignora la camara: ${m1} -> ${ff[8]} vision=${ff[2]} modo=${ff[13]}`);
respuestaCam = "RES,0.93,410,RES|DIO|TRA|NADA,10000,1\n";
enviarPC("m");
const m2 = esperarLinea("MODO,", 5);
enviarPC("i");
const lv = esperarLinea("VISION,", 40); correr(0.5); guardarOLED("Modo VISION, R 10k bandas 10k 1%");
const fv = lv ? lv.split(",") : [];
verificar(/VISION/.test(m2 || "") && fv[1] === "RES" && Math.abs(parseFloat(fv[4]) - 10000) < 1 && anguloServo() <= 3,
  `Modo VISION: ${m2} -> ${lv && lv.trim()} indicador ${anguloServo()}° (0 = verde)`);
enviarPC("m");
const m3 = esperarLinea("MODO,", 5);
verificar(/COMPARACION/.test(m3 || ""), `Vuelve a COMPARACION: ${m3}`);
montar([]); correr(0.4);

console.log("\n--- Deteccion automatica al insertar una pieza ---");
respuestaCam = "RES,0.92,400\n"; rxPC = "";
montar([]); correr(2);
const vacio = (rxPC.match(/RESULTADO,/g) || []).length;
montar([Res(0, 2, 4700)]); correr(4);
const inserto = (rxPC.match(/RESULTADO,/g) || []).length - vacio;
montar([]); correr(1.5);
montar([Res(0, 2, 22000)]); correr(4);
const total2 = (rxPC.match(/RESULTADO,/g) || []).length - vacio;
verificar(vacio === 0 && inserto === 1 && total2 === 2, `vacio=${vacio} inspecciones, al insertar=${inserto}, tras reinsertar=${total2} (esperado 0/1/2)`);

console.log(`\nRESULTADO: ${ok}/${total} pruebas correctas | ${(cpu.cycles / FREQ).toFixed(1)} s simulados en ${((Date.now() - t0) / 1000).toFixed(0)} s reales`);
process.exit(ok === total ? 0 : 1);
