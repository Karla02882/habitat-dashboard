"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

function cargarHoja(nombre, datos, periodo) {
  const html = fs.readFileSync(path.join(__dirname, "..", "design", nombre), "utf8");
  const script = html.match(/<script>([\s\S]*?)<\/script>/);
  assert(script);
  const contexto = {
    window: {}, D: datos, RS: "", OBRA: "",
    perPartes: () => periodo,
    entraBanco: () => true,
    ordenCuenta: (a, b) => a.localeCompare(b),
    esc: String, ent: String, soles: n => Number(n).toFixed(2),
    solesM: n => Number(n).toFixed(2), fmt1: n => Number(n).toFixed(1)
  };
  vm.runInNewContext(script[1], contexto);
  return contexto.window.HOJA;
}

function filas(html) {
  return [...html.matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)].map(row =>
    [...row[1].matchAll(/<t[dh][^>]*>([\s\S]*?)<\/t[dh]>/g)]
      .map(cell => cell[1].replace(/<[^>]+>/g, "").trim())
  );
}

const cuenta = "BCP - CORPORACION HABITAT SAC";
const meses = Array.from({length: 12}, (_, i) => ({
  m: i + 1, ax: i === 11 ? 855.4 : 1909.33,
  e: i === 11 ? 21050 : 0, v: i === 11 ? 21050 : 0, tr: 0,
  s: i === 11 ? 21847.44 : 0, tr_entrada: 0,
  tr_salida: i === 11 ? 256.49 : 0, n: 1
}));
const anterior = {cu: cuenta, banco: "BCP", ap: 15158.33, meses};
const actual = {cu: cuenta, banco: "BCP", ap: 855.4, meses: [{
  m: 1, ax: 955.4, e: 0, v: 0, tr: 0, s: 0, tr_entrada: 100, tr_salida: 0, n: 1
}]};
const datos = {
  flujo: {anio: 2027, meses: []},
  control_cuentas: {anio: 2027, cuentas: [actual], anteriores: {"2026": {cuentas: [anterior]}}},
  libro: {filas: {cuenta: [], obra: [], mov: [], f: []}},
  saldos_iniciales: {}, generado: "2027-01-01", publicado: "2027-01-01"
};
const caja = cargarHoja("caja.html", datos, {hist: false, anio: 2026, mes: 12});
const resumen = caja.pintar({}, datos);
const tabla = filas(caja.detalle("k-tengo"));
assert.deepStrictEqual(tabla[0], ["Cuenta", "Cierre Noviembre", "Ingresos Diciembre",
  "Egresos Diciembre", "Traspasos recibidos", "Traspasos enviados", "Cierre Diciembre"]);
assert.deepStrictEqual(tabla.find(r => r[0] === cuenta),
  [cuenta, "1909.33", "21050.00", "21847.44", "0.00", "256.49", "855.40"]);
assert.deepStrictEqual(tabla.find(r => r[0] === "TOTAL").slice(2),
  ["21050.00", "21847.44", "0.00", "256.49", "855.40"]);
assert.deepStrictEqual(filas(resumen).find(r => r[0] === "BCP").slice(2),
  ["21050.00", "21847.44", "0.00", "256.49", "855.40"]);

const cajaActual = cargarHoja("caja.html", datos, {hist: false, anio: 2027, mes: 1});
cajaActual.pintar({}, datos);
assert.deepStrictEqual(filas(cajaActual.detalle("k-tengo")).find(r => r[0] === cuenta),
  [cuenta, "855.40", "0.00", "0.00", "100.00", "0.00", "955.40"]);

const historico = {...datos, libro: {filas: {
  cuenta: [cuenta], obra: [], mov: ["Movimiento entre cuentas"],
  f: [["2025-12-01", 0, 0, "", 42, 0, 0, "otro", "Egreso"]]
}}};
const cajaHistorica = cargarHoja("caja.html", historico, {hist: false, anio: 2025, mes: 12});
assert.deepStrictEqual(filas(cajaHistorica.pintar({}, historico)).find(r => r[0] === "BCP"),
  ["BCP", "0.00", "0.00", "0.00", "42.00"]);

const sinTipo = {...datos, libro: {filas: {
  cuenta: [cuenta], obra: [], mov: ["Movimiento entre cuentas"],
  f: [["2025-12-01", 0, 0, "", 42, 0, 0, "otro", ""]]
}}};
const cajaSinTipo = cargarHoja("caja.html", sinTipo, {hist: false, anio: 2025, mes: 12});
assert(filas(cajaSinTipo.pintar({}, sinTipo)).find(r => r[0] === "BCP")
  .some(c => c.includes("traspasos sin sentido: 1")));

const datosHoy = {
  control_cuentas: {anio: 2026, cuentas: [anterior]},
  libro: {filas: {cuenta: [cuenta], mov: ["Movimiento entre cuentas"],
    f: [["2026-12-30", 0, 0, "Prueba", 256.49, 0, 0, "otro", "Egreso"]]}}
};
const hoy = cargarHoja("hoy.html", datosHoy, {hist: false, anio: 2026, mes: 12});
const detalle = filas(hoy.detalle("cm-0-12"));
assert.deepStrictEqual(detalle.find(r => r[0] === "2026-12-30").slice(3),
  ["", "", "", "256.49"]);
const totalDetalle = detalle.filter(r => r[0] === "TOTAL").pop();
assert.deepStrictEqual(totalDetalle.slice(3), ["21050.00", "21847.44", "0.00", "256.49"]);

const filtroPrincipal = {hist: false, anio: 2026, mes: 12};
const hoyHistorico = cargarHoja("hoy.html", datos, filtroPrincipal);
const saldoHistorico = hoyHistorico.detalle("d-saldo");
assert(!saldoHistorico.includes('data-refiltra="d-saldo"'));
assert(saldoHistorico.includes("Diciembre 2026"));
assert.deepStrictEqual(filas(saldoHistorico).find(r => r[0] === cuenta),
  [cuenta, "1909.33", "21050.00", "21847.44", "0.00", "256.49", "855.40"]);
assert.deepStrictEqual(filas(saldoHistorico).find(r => r[0] === "TOTAL").slice(1),
  ["1909.33", "21050.00", "21847.44", "0.00", "256.49", "855.40"]);
const mesMes = hoyHistorico.detalle("d-mesmes");
assert.deepStrictEqual(filas(mesMes)[0], ["Cuenta", "31-dic-2025", "DIC"]);
filtroPrincipal.anio = 2027;
filtroPrincipal.mes = 1;
assert.deepStrictEqual(filas(hoyHistorico.detalle("d-saldo")).find(r => r[0] === cuenta),
  [cuenta, "855.40", "0.00", "0.00", "100.00", "0.00", "955.40"]);
filtroPrincipal.anio = 2026;
filtroPrincipal.mes = null;
assert.deepStrictEqual(filas(hoyHistorico.detalle("d-saldo")).find(r => r[0] === cuenta),
  [cuenta, "15158.33", "21050.00", "21847.44", "0.00", "256.49", "855.40"]);
filtroPrincipal.anio = 2025;
filtroPrincipal.mes = 12;
assert(hoyHistorico.detalle("d-saldo").includes("No hay saldos por cuenta disponibles"));
assert(!hoyHistorico.detalle("d-saldo").includes("955.40"));
const cuentaSinApertura = {...actual, ap: null};
const datosSinApertura = {...datos, control_cuentas: {anio: 2027, cuentas: [cuentaSinApertura]}};
const hoySinApertura = cargarHoja("hoy.html", datosSinApertura, {hist: false, anio: 2027, mes: 1});
const filaSinApertura = filas(hoySinApertura.detalle("d-saldo"))[1];
assert(filaSinApertura[0].includes("sin saldo inicial"));
assert.strictEqual(filaSinApertura[1], "No existe");
assert.strictEqual(filas(hoySinApertura.detalle("d-saldo")).find(r => r[0] === "TOTAL")[1], "No existe");

const cuenta2025 = {cu: cuenta, banco: "BCP", ap: 100, meses: [{
  m: 1, ax: 115, v: 40, tr: 0, s: 0, tr_entrada: 0, tr_salida: 25, n: 2
}]};
const datos2025 = {...datos, control_cuentas: {...datos.control_cuentas,
  anteriores: {...datos.control_cuentas.anteriores, "2025": {cuentas: [cuenta2025]}}},
  libro: {filas: {cuenta: [cuenta], mov: ["Venta al detalle"], recortado: 1,
    f: [["2025-02-01", 0, 0, "Prueba", 10, 0, 0, "venta", "Ingreso"]]}}};
const hoy2025 = cargarHoja("hoy.html", datos2025, {hist: false, anio: 2025, mes: 1});
assert.deepStrictEqual(filas(hoy2025.detalle("d-saldo")).find(r => r[0] === cuenta),
  [cuenta, "100.00", "40.00", "0.00", "0.00", "25.00", "115.00"]);
const caja2025 = cargarHoja("caja.html", datos2025, {hist: false, anio: 2025, mes: 1});
caja2025.pintar({}, datos2025);
assert.deepStrictEqual(filas(caja2025.detalle("k-tengo")).find(r => r[0] === cuenta),
  [cuenta, "100.00", "40.00", "0.00", "0.00", "25.00", "115.00"]);
assert(hoy2025.detalle("cm-0-1").includes("Detalle incompleto"));
assert(!hoy.detalle("cm-0-12").includes("Detalle incompleto"));

console.log("Separación de traspasos: pruebas aprobadas");
