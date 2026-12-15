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

const context = {window: {}};
vm.runInNewContext(script[1], context);
const hoja = context.window.HOJA;

const gastosExcluidos = [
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

console.log("CAC frontend classification tests passed");
