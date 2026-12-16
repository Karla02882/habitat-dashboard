"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const html = fs.readFileSync(
  path.join(__dirname, "..", "design", "hoy.html"),
  "utf8"
);
const script = html.match(/<script>([\s\S]*?)<\/script>/);
assert(script, "design/hoy.html must contain its application script");

const context = {
  window: {},
  esc: String,
  ent: String,
  soles: String,
  fmt1: String,
  filaOtros: function (nombre, celdas, detalle) {
    return nombre + celdas + detalle.join("");
  }
};
vm.runInNewContext(script[1], context);
const hoja = context.window.HOJA;

const gastosExcluidos = [
  "Comision transpaso O/P",
  "Comisión traspaso O/P",
  "Adelanto de viniles para ventanas de entrada - Manzanos",
  "Cancelación de sillas para sed de grabación - hábitat",
  "bebidas Halloween - Habitat",
  "Flores y bocaditos alfombra sr. De los milagros",
  "Cancelación de viniles para ventanas - Área de Ventas Hábitat",
  "Bocaditos Halloween",
  "Bocaditos para decorar mesa de Halloween, Impresion de anexo de Jardines de SC - Registros publicos, Bidon de agua mineral - oficina Galvez ventas, Impresion de solicitud inscrpcion de predio Casachuna, Impresion de planos"
];

gastosExcluidos.forEach(function (concepto) {
  assert.strictEqual(
    hoja._decisionGastoCAC("Gasto", concepto, ""),
    "",
    concepto + " must be excluded from CAC"
  );
});

const computadora = "Computadora para Habitat Concept";
assert.strictEqual(
  hoja._decisionGastoCAC("Gasto operativo", computadora, "Oficina"),
  "incluido"
);
assert.strictEqual(
  hoja._clasificarGastoCAC("Gasto operativo", computadora, "Oficina"),
  "Equipamiento comercial"
);

[
  "Presupuesto área de I + D",
  "Presupuesto área TIC",
  "Presupuesto I+D",
  "Presupuesto - área de I + D"
].forEach(function (concepto) {
  assert.strictEqual(
    hoja._decisionGastoCAC("Gasto operativo", concepto, ""),
    "incluido",
    concepto + " must be included in CAC"
  );
  assert.strictEqual(
    hoja._clasificarGastoCAC("Gasto operativo", concepto, ""),
    "Marketing (presupuesto)"
  );
});
assert.strictEqual(
  hoja._decisionGastoCAC("Gasto operativo", "Compra TIC", ""),
  "",
  "TIC outside a budget concept must not be included as a CAC budget"
);
assert.strictEqual(
  hoja._mesDevengadoCAC("2026-12-15", "Cancelación de comisiones noviembre 2026"),
  "2026-11"
);
assert.strictEqual(
  hoja._mesDevengadoCAC("2026-12-15", "Remuneracion Kevin Velasco - 11/2026"),
  "2026-11"
);
assert.strictEqual(
  hoja._mesDevengadoCAC("2026-12-15", "Comision por ventas 01/2026"),
  "2026-01"
);
assert.strictEqual(
  hoja._mesDevengadoCAC("2026-12-15", "Comision por ventas 01/26"),
  "2026-01"
);
const remuneracionesPorMes = hoja._remuneracionesPorMesCAC(
  {"2026-12": 347.76},
  {"2026-12": [{
    fecha: "2026-12-03",
    concepto: "Remuneracion Kevin Velasco - 11/26",
    monto: 347.76
  }]}
);
assert.strictEqual(remuneracionesPorMes["2026-11"].monto, 347.76);
assert.strictEqual(remuneracionesPorMes["2026-12"], undefined);

hoja._cac = {
  gastos: [{
    fecha: "2026-11-02",
    concepto: "Sueldo Casey Example",
    monto: 1200.25,
    clasificacion: "Remuneración comercial"
  }],
  porValidar: [],
  monto: 1200.25,
  ventas: 1,
  periodo: "2026-11"
};
const detalleCAC = hoja.detalle("d-cac");
assert(detalleCAC.includes("Casey Example"));
assert(detalleCAC.includes("1200.25"));

console.log("CAC frontend classification tests passed");
